"""Adversarial regressions for the Phase 3.1.1 security hardening."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel.agent_runner import CodexResearchPlanner
from bbintel.auth_context import AuthContextStore
from bbintel.experiment import ExperimentExecutor
from bbintel.generic_validation import IndependentComparisonValidator
from bbintel.observations import ObservationGraph
from bbintel.surface import SurfaceCatalog
from bbintel.workflow import DurableWorkflowJournal, WorkflowLedger
from bbintel.web_research import _isolate_model_planner


def reference_binding(location: str, name: str, ref: str) -> dict[str, str]:
    return {"location": location, "name": name, "value_ref": ref,
            "literal": "", "value_type": "reference"}


def ownership_fixture():
    catalog = SurfaceCatalog()
    collection = catalog.add("/api/items", methods=["GET", "POST"], source="test",
                             source_type="har", confidence="observed")
    mutation = catalog.add("/api/items/{itemId}?cover=", methods=["DELETE"], source="test",
                           source_type="javascript", confidence="observed")
    graph = ObservationGraph()
    a = graph.observe(actor="A", endpoint_id=collection["id"], method="GET", path="/api/items",
                      status=200, request_key="a", legitimate_workflow=True,
                      response_text='[{"itemId":"A-1"}]')["resource_handles"][0]
    b = graph.observe(actor="B", endpoint_id=collection["id"], method="GET", path="/api/items",
                      status=200, request_key="b", legitimate_workflow=True,
                      response_text='[{"itemId":"B-1"}]')["resource_handles"][0]
    auth = AuthContextStore.from_config({"actors": {
        "A": {"token_env": "OWN_A"}, "B": {"token_env": "OWN_B"},
    }}, {"OWN_A": "alpha", "OWN_B": "beta"})
    executor = ExperimentExecutor(base_url="http://127.0.0.1:1", platform="lab",
                                  target="phase311", lab=True, catalog=catalog,
                                  graph=graph, auth=auth, allow_writes=True)
    return catalog, graph, executor, mutation, a, b


class PlannerIsolationTests(unittest.TestCase):
    def test_actor_credentials_and_execution_tools_are_removed_before_inference(self):
        captured = {}

        def fake_run(cmd, **kwargs):
            captured["cmd"] = cmd
            captured["env"] = kwargs["env"]
            return CompletedProcess(cmd, 1, "", "planner fixture stopped")

        with patch.dict(os.environ, {
            "ACTOR_A_SECRET": "phase311-actor-secret",
            "UNRELATED_SECRET_ALIAS": "phase311-actor-secret",
        }, clear=False), patch(
            "bbintel.agent_runner.shutil.which", return_value="/usr/bin/codex"
        ), patch("bbintel.agent_runner._run_codex_command", side_effect=fake_run):
            planner = CodexResearchPlanner(timeout=1)
            planner.configure_isolation(
                credential_env_names={"ACTOR_A_SECRET"},
                credential_values={"phase311-actor-secret"},
            )
            with self.assertRaises(RuntimeError):
                planner.decide({"recent_decisions": []})

        self.assertNotIn("ACTOR_A_SECRET", captured["env"])
        self.assertNotIn("UNRELATED_SECRET_ALIAS", captured["env"])
        self.assertNotIn("phase311-actor-secret", captured["env"].values())
        self.assertIn("--ignore-user-config", captured["cmd"])
        self.assertIn("--ignore-rules", captured["cmd"])
        self.assertIn("--strict-config", captured["cmd"])
        self.assertIn("features.shell_tool=false", captured["cmd"])
        self.assertIn('web_search="disabled"', captured["cmd"])


class AuthIsolationTests(unittest.TestCase):
    def test_reserved_anonymous_actor_is_rejected(self):
        config = {"actors": {
            "anonymous": {"token_env": "ACTOR_ANONYMOUS"},
            "A": {"token_env": "ACTOR_A"},
        }}
        with self.assertRaisesRegex(ValueError, "reserved"):
            AuthContextStore.from_config(config, {
                "ACTOR_ANONYMOUS": "secret-anonymous",
                "ACTOR_A": "secret-a",
            })

    def test_store_provides_complete_private_isolation_material(self):
        store = AuthContextStore.from_config({"actors": {
            "A": {"token_env": "ISOLATE_A"},
            "B": {"auth": {"kind": "cookie", "env": "ISOLATE_B"}},
        }}, {"ISOLATE_A": "actor-secret-a", "ISOLATE_B": "actor-secret-b"})

        self.assertEqual(store.credential_environment_names(), {"ISOLATE_A", "ISOLATE_B"})
        self.assertEqual(store.credential_values(), {"actor-secret-a", "actor-secret-b"})
        self.assertNotIn("actor-secret", str(store.public_context()))

    def test_model_planner_isolation_is_mandatory_and_receives_all_credentials(self):
        store = AuthContextStore.from_config({"actors": {
            "A": {"token_env": "ISOLATE_A"}, "B": {"token_env": "ISOLATE_B"},
        }}, {"ISOLATE_A": "actor-secret-a", "ISOLATE_B": "actor-secret-b"})

        class ModelPlannerWithoutIsolation:
            decision_source = "model"

        with self.assertRaisesRegex(RuntimeError, "isolation"):
            _isolate_model_planner(ModelPlannerWithoutIsolation(), store)

        seen = {}

        class IsolatedModelPlanner(ModelPlannerWithoutIsolation):
            def configure_isolation(self, **kwargs):
                seen.update(kwargs)

        _isolate_model_planner(IsolatedModelPlanner(), store)
        self.assertEqual(seen["credential_env_names"], {"ISOLATE_A", "ISOLATE_B"})
        self.assertEqual(seen["credential_values"], {"actor-secret-a", "actor-secret-b"})


class WriteAuthorizationTests(unittest.TestCase):
    def test_state_changing_path_cannot_target_another_actors_resource(self):
        _catalog, _graph, executor, mutation, _a_ref, b_ref = ownership_fixture()
        intention = {"endpoint": mutation["id"], "method": "DELETE", "actor": "A",
                     "bindings": [reference_binding("path", "itemId", b_ref)]}

        with self.assertRaisesRegex(ValueError, "same actor"):
            executor.prepare(intention)

    def test_cleanup_cover_reference_cannot_authorize_a_different_path_target(self):
        catalog, graph, _executor, mutation, a_ref, b_ref = ownership_fixture()
        graph.mark_created(a_ref, actor="A", action_id="W-001", request_key="create-a",
                           basis_kind="observed_write_response")
        intention = {"endpoint": mutation["id"], "method": "DELETE", "actor": "A",
                     "bindings": [reference_binding("path", "itemId", b_ref),
                                  reference_binding("query", "cover", a_ref)]}

        with self.assertRaisesRegex(ValueError, "target"):
            WorkflowLedger(["A", "B"]).authorize_cleanup(intention, catalog, graph)

    def test_state_changing_identifier_query_cannot_use_an_unobserved_literal(self):
        catalog, graph, executor, _mutation, _a_ref, _b_ref = ownership_fixture()
        action = catalog.add("/api/items/archive?itemId=", methods=["POST"], source="test",
                             source_type="javascript", confidence="observed")
        intention = {"endpoint": action["id"], "method": "POST", "actor": "A",
                     "bindings": [{"location": "query", "name": "itemId", "value_ref": "",
                                   "literal": "B-1", "value_type": "string"}]}

        with self.assertRaisesRegex(ValueError, "targets require observed"):
            executor.prepare(intention)

    def test_pathless_create_allows_ordinary_code_and_number_literals(self):
        catalog, graph, executor, _mutation, _a_ref, _b_ref = ownership_fixture()
        create = catalog.add("/api/items", methods=["POST"], source="test",
                             source_type="har", confidence="observed",
                             body_fields=["postalCode", "phoneNumber", "verificationCode",
                                          "valid", "paid"])
        intention = {"endpoint": create["id"], "method": "POST", "actor": "A",
                     "bindings": [
                         {"location": "json", "name": "postalCode", "value_ref": "",
                          "literal": "90210", "value_type": "string"},
                         {"location": "json", "name": "phoneNumber", "value_ref": "",
                          "literal": "5550100", "value_type": "string"},
                         {"location": "json", "name": "verificationCode", "value_ref": "",
                          "literal": "123456", "value_type": "string"},
                         {"location": "json", "name": "valid", "value_ref": "",
                          "literal": "true", "value_type": "boolean"},
                         {"location": "json", "name": "paid", "value_ref": "",
                          "literal": "false", "value_type": "boolean"},
                     ]}

        request = executor.prepare(intention)

        self.assertEqual(request["body"]["postalCode"], "90210")
        self.assertTrue(request["body"]["valid"])
        self.assertFalse(request["body"]["paid"])

    def test_pathless_mutation_keeps_resource_code_behind_reference_gate(self):
        catalog, _graph, executor, _mutation, _a_ref, _b_ref = ownership_fixture()
        update = catalog.add("/api/items/update", methods=["PATCH"], source="test",
                             source_type="har", confidence="observed",
                             body_fields=["itemCode"])
        intention = {"endpoint": update["id"], "method": "PATCH", "actor": "A",
                     "bindings": [{"location": "json", "name": "itemCode",
                                   "value_ref": "", "literal": "B-ITEM",
                                   "value_type": "string"}]}

        with self.assertRaisesRegex(ValueError, "targets require observed"):
            executor.prepare(intention)

    def test_nested_cleanup_only_requires_leaf_resource_to_be_created(self):
        catalog = SurfaceCatalog()
        collection = catalog.add("/api/workspaces/{workspaceId}/documents", methods=["GET"],
                                 source="test", source_type="har", confidence="observed")
        cleanup = catalog.add("/api/workspaces/{workspaceId}/documents/{documentId}",
                              methods=["GET", "DELETE"],
                              source="test", source_type="har", confidence="observed")
        graph = ObservationGraph()
        profile = graph.observe(
            actor="A", endpoint_id=collection["id"], method="GET",
            path="/api/workspaces/W-1/documents", status=200, request_key="nested",
            legitimate_workflow=True,
            response_text='{"workspaceId":"W-1","documentId":"DOC-1"}',
        )
        account_ref = next(ref for ref in profile["resource_handles"]
                           if graph.resource(ref)["field"] == "workspaceId")
        item_ref = next(ref for ref in profile["resource_handles"]
                        if graph.resource(ref)["field"] == "documentId")
        graph.mark_created(item_ref, actor="A", action_id="W-001", request_key="create",
                           basis_kind="observed_write_response")
        intention = {"endpoint": cleanup["id"], "method": "DELETE", "actor": "A",
                     "bindings": [reference_binding("path", "workspaceId", account_ref),
                                  reference_binding("path", "documentId", item_ref)]}

        eligible = WorkflowLedger(["A", "B"]).authorize_cleanup(intention, catalog, graph)

        self.assertEqual(eligible, [item_ref])

        cleanup_row = {"id": "W-002", "kind": "cleanup", "actor": "A",
                       "path_template": cleanup["path_template"],
                       "outcome": "pending_verification", "resource_handles": [item_ref],
                       "bindings": intention["bindings"]}
        verification = WorkflowLedger(["A", "B"]).cleanup_verification_intention(
            cleanup_row, catalog, graph)
        self.assertEqual(verification["bindings"], intention["bindings"])

    def test_cleanup_rejects_created_reference_of_wrong_identifier_type(self):
        catalog = SurfaceCatalog()
        collection = catalog.add("/api/items", methods=["GET"], source="test",
                                 source_type="har", confidence="observed")
        cleanup = catalog.add("/api/items/{itemId}", methods=["DELETE"], source="test",
                              source_type="har", confidence="observed")
        graph = ObservationGraph()
        profile = graph.observe(
            actor="A", endpoint_id=collection["id"], method="GET", path="/api/items",
            status=200, request_key="ids", legitimate_workflow=True,
            response_text='{"itemId":"ITEM-1","versionId":"VERSION-1"}',
        )
        version_ref = next(ref for ref in profile["resource_handles"]
                           if graph.resource(ref)["field"] == "versionId")
        graph.mark_created(version_ref, actor="A", action_id="W-001", request_key="create",
                           basis_kind="observed_write_response")
        intention = {"endpoint": cleanup["id"], "method": "DELETE", "actor": "A",
                     "bindings": [reference_binding("path", "itemId", version_ref)]}

        with self.assertRaisesRegex(ValueError, "does not match"):
            WorkflowLedger(["A", "B"]).authorize_cleanup(intention, catalog, graph)


class CleanupVerificationTests(unittest.TestCase):
    def test_success_status_does_not_clear_cleanup_without_observed_absence(self):
        catalog, graph, _executor, mutation, a_ref, _b_ref = ownership_fixture()
        graph.mark_created(a_ref, actor="A", action_id="W-001", request_key="create-a",
                           basis_kind="observed_write_response")
        ledger = WorkflowLedger(["A", "B"])
        ledger.actions.append({
            "id": "W-001", "kind": "write", "actor": "A", "endpoint": mutation["id"],
            "method": "POST", "path_template": "/api/items", "http_status": 201,
            "dependencies": [], "known_handles_before": [], "created_resources": [a_ref],
            "status": "resource_observed", "cleanup_action": None,
            "cleanup_status": "outstanding",
        })
        result = {
            "request": {"key": "cleanup-a", "endpoint": mutation["id"], "method": "DELETE",
                        "actor": "A", "path": "/api/items/A-1", "bindings": [
                            reference_binding("path", "itemId", a_ref)],
                        "resource_refs": [a_ref]},
            "observation": {"status": 202, "resource_handles": []},
        }

        row = ledger.record(action="cleanup", result=result, catalog=catalog, graph=graph,
                            known_handles_before=set(graph.resources))

        self.assertEqual(row["outcome"], "pending_verification")
        self.assertEqual(len(ledger.outstanding()), 1)

    def test_exact_readback_absence_closes_cleanup_obligation(self):
        catalog, graph, _executor, mutation, a_ref, _b_ref = ownership_fixture()
        detail = catalog.add("/api/items/{itemId}", methods=["GET"], source="test",
                             source_type="har", confidence="observed")
        graph.mark_created(a_ref, actor="A", action_id="W-001", request_key="create-a",
                           basis_kind="observed_write_response")
        ledger = WorkflowLedger(["A", "B"])
        ledger.actions.extend([
            {"id": "W-001", "kind": "write", "actor": "A", "endpoint": mutation["id"],
             "method": "POST", "path_template": "/api/items", "http_status": 201,
             "dependencies": [], "known_handles_before": [], "created_resources": [a_ref],
             "status": "resource_observed", "cleanup_action": "W-002",
             "cleanup_status": "pending_verification"},
            {"id": "W-002", "kind": "cleanup", "actor": "A", "endpoint": mutation["id"],
             "method": "DELETE", "path_template": mutation["path_template"], "status": 202,
             "resource_handles": [a_ref], "outcome": "pending_verification", "request_key": "clean"},
        ])
        readback = {
            "request": {"key": "verify-a", "endpoint": detail["id"], "method": "GET",
                        "actor": "A", "path": "/api/items/A-1", "bindings": [
                            reference_binding("path", "itemId", a_ref)],
                        "resource_refs": [a_ref]},
            "observation": {"status": 404, "resource_handles": []},
        }

        ledger.record(action="experiment", result=readback, catalog=catalog, graph=graph,
                      known_handles_before=set(graph.resources))

        self.assertEqual(ledger.actions[1]["outcome"], "compensation_observed")
        self.assertEqual(ledger.outstanding(), [])
        self.assertEqual(graph.resource(a_ref)["cleanup"][0]["verification_status"], 404)

    def test_cleanup_verifier_selects_related_exact_read_endpoint(self):
        catalog, graph, _executor, mutation, a_ref, _b_ref = ownership_fixture()
        detail = catalog.add("/api/items/{itemId}", methods=["GET"], source="test",
                             source_type="har", confidence="observed")
        cleanup = {"id": "W-002", "kind": "cleanup", "actor": "A",
                   "path_template": mutation["path_template"], "resource_handles": [a_ref],
                   "outcome": "pending_verification"}

        intention = WorkflowLedger(["A", "B"]).cleanup_verification_intention(
            cleanup, catalog, graph)

        self.assertEqual(intention["endpoint"], detail["id"])
        self.assertEqual(intention["method"], "GET")
        self.assertEqual(intention["actor"], "A")
        self.assertEqual(intention["bindings"], [reference_binding("path", "itemId", a_ref)])

    def test_cleanup_verifier_rejects_related_route_with_wrong_identifier_slot(self):
        catalog, graph, _executor, mutation, a_ref, _b_ref = ownership_fixture()
        wrong = catalog.add("/api/items/{accountId}", methods=["GET"], source="test",
                            source_type="har", confidence="observed")
        correct = catalog.add("/api/items/{itemId}", methods=["GET"], source="test",
                              source_type="har", confidence="observed")
        cleanup = {"id": "W-002", "kind": "cleanup", "actor": "A",
                   "path_template": mutation["path_template"], "resource_handles": [a_ref],
                   "outcome": "pending_verification"}

        intention = WorkflowLedger(["A", "B"]).cleanup_verification_intention(
            cleanup, catalog, graph)

        self.assertNotEqual(intention["endpoint"], wrong["id"])
        self.assertEqual(intention["endpoint"], correct["id"])

    def test_related_status_404_cannot_close_exact_resource_cleanup(self):
        catalog, graph, _executor, mutation, a_ref, _b_ref = ownership_fixture()
        status_endpoint = catalog.add("/api/items/{itemId}/status", methods=["GET"],
                                      source="test", source_type="har", confidence="observed")
        graph.mark_created(a_ref, actor="A", action_id="W-001", request_key="create-a",
                           basis_kind="observed_write_response")
        ledger = WorkflowLedger(["A", "B"])
        ledger.actions.extend([
            {"id": "W-001", "kind": "write", "actor": "A", "endpoint": mutation["id"],
             "method": "POST", "path_template": "/api/items", "http_status": 201,
             "dependencies": [], "known_handles_before": [], "created_resources": [a_ref],
             "status": "resource_observed", "cleanup_action": "W-002",
             "cleanup_status": "pending_verification"},
            {"id": "W-002", "kind": "cleanup", "actor": "A", "endpoint": mutation["id"],
             "method": "DELETE", "path_template": mutation["path_template"], "status": 202,
             "resource_handles": [a_ref], "bindings": [
                 reference_binding("path", "itemId", a_ref)],
             "outcome": "pending_verification", "request_key": "clean"},
        ])
        cleanup = ledger.actions[1]
        self.assertIsNone(ledger.cleanup_verification_intention(cleanup, catalog, graph))
        readback = {
            "request": {"key": "status-404", "endpoint": status_endpoint["id"],
                        "method": "GET", "actor": "A", "path": "/api/items/A-1/status",
                        "bindings": [reference_binding("path", "itemId", a_ref)],
                        "resource_refs": [a_ref]},
            "observation": {"status": 404, "resource_handles": [], "resource_groups": []},
        }

        ledger.record(action="experiment", result=readback, catalog=catalog, graph=graph,
                      known_handles_before=set(graph.resources))

        self.assertEqual(cleanup["outcome"], "pending_verification")


class DurableRecoveryTests(unittest.TestCase):
    def test_prepared_write_survives_restart_and_is_never_replayable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "workflow-journal.json"
            request = {"key": "write-key", "endpoint": "ep-create", "method": "POST",
                       "actor": "A", "path": "/api/items", "body": {"quantity": 1},
                       "bindings": [], "resource_refs": []}
            DurableWorkflowJournal(path).prepare(request)

            restarted = DurableWorkflowJournal(path)

            self.assertEqual(restarted.unresolved()[0]["status"], "prepared")
            self.assertFalse(restarted.may_execute("write-key"))

    def test_completed_request_key_can_be_reused_in_a_later_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "workflow-journal.json"
            request = {"key": "repeatable-key", "endpoint": "ep-create", "method": "POST",
                       "actor": "A", "path": "/api/items", "body": None,
                       "bindings": [], "resource_refs": []}
            journal = DurableWorkflowJournal(path)
            journal.prepare(request)
            journal.response_observed("repeatable-key", status=201)
            journal.mark_compensated("repeatable-key", cleanup_action_id="W-002")

            restarted = DurableWorkflowJournal(path)

            self.assertTrue(restarted.may_execute("repeatable-key"))
            restarted.prepare(request)
            restarted.response_observed("repeatable-key", status=201)

    def test_recovery_builds_same_actor_cleanup_from_durable_provenance(self):
        catalog, graph, _executor, mutation, a_ref, _b_ref = ownership_fixture()
        graph.mark_created(a_ref, actor="A", action_id="W-001", request_key="create-a",
                           basis_kind="observed_write_response")
        ledger = WorkflowLedger(["A", "B"])
        ledger.actions.append({
            "id": "W-001", "kind": "write", "actor": "A", "endpoint": mutation["id"],
            "method": "POST", "path_template": "/api/items", "http_status": 201,
            "dependencies": [], "known_handles_before": [], "created_resources": [a_ref],
            "status": "resource_observed", "cleanup_action": None,
            "cleanup_status": "outstanding",
        })

        intentions = ledger.recovery_cleanup_intentions(catalog, graph)

        self.assertEqual(len(intentions), 1)
        self.assertEqual(intentions[0]["actor"], "A")
        self.assertEqual(intentions[0]["endpoint"], mutation["id"])
        self.assertEqual(intentions[0]["bindings"], [reference_binding("path", "itemId", a_ref)])


class CreationProvenanceTests(unittest.TestCase):
    def test_single_rotating_collection_diff_is_not_marked_created(self):
        catalog = SurfaceCatalog()
        collection = catalog.add("/api/items", methods=["GET", "POST"], source="test",
                                 source_type="har", confidence="observed")
        graph = ObservationGraph()
        ledger = WorkflowLedger(["A", "B"])

        def result(method, key, status, profile):
            return {"request": {"key": key, "endpoint": collection["id"], "method": method,
                                "actor": "A", "path": "/api/items", "bindings": [],
                                "resource_refs": []},
                    "observation": {"status": status, **profile}}

        baseline = graph.observe(actor="A", endpoint_id=collection["id"], method="GET",
                                 path="/api/items", status=200, request_key="baseline",
                                 legitimate_workflow=True,
                                 response_text='{"items":[{"itemId":"OLD-1"}]}')
        ledger.record(action="experiment", result=result("GET", "baseline", 200, baseline),
                      catalog=catalog, graph=graph, known_handles_before=set())
        known = set(graph.resources)
        accepted = graph.observe(actor="A", endpoint_id=collection["id"], method="POST",
                                 path="/api/items", status=202, request_key="write",
                                 legitimate_workflow=True, response_text='{"accepted":true}')
        ledger.record(action="experiment", result=result("POST", "write", 202, accepted),
                      catalog=catalog, graph=graph, known_handles_before=known)
        after = graph.observe(actor="A", endpoint_id=collection["id"], method="GET",
                              path="/api/items", status=200, request_key="after",
                              legitimate_workflow=True,
                              response_text='{"items":[{"itemId":"OLD-2"}]}')
        ledger.record(action="experiment", result=result("GET", "after", 200, after),
                      catalog=catalog, graph=graph, known_handles_before=set(graph.resources))
        old2 = next(handle for handle, row in graph.resources.items()
                    if row["field"] == "itemId" and graph.resolve(handle) == "OLD-2")

        self.assertEqual(graph.resource(old2)["created_by"], [])
        self.assertEqual(ledger.created_by_actor()["A"], [])

    def test_write_response_only_marks_identifier_matching_related_resource_slot(self):
        catalog = SurfaceCatalog()
        collection = catalog.add("/api/items", methods=["POST"], source="test",
                                 source_type="har", confidence="observed")
        catalog.add("/api/items/{itemId}", methods=["GET", "DELETE"], source="test",
                    source_type="har", confidence="observed")
        graph = ObservationGraph()
        profile = graph.observe(actor="A", endpoint_id=collection["id"], method="POST",
                                path="/api/items", status=201, request_key="write",
                                legitimate_workflow=True,
                                response_text='{"itemId":"NEW-1","ownerId":"ACCOUNT-OLD"}')
        result = {"request": {"key": "write", "endpoint": collection["id"], "method": "POST",
                              "actor": "A", "path": "/api/items", "bindings": [],
                              "resource_refs": []},
                  "observation": {"status": 201, **profile}}

        row = WorkflowLedger(["A", "B"]).record(
            action="experiment", result=result, catalog=catalog, graph=graph,
            known_handles_before=set())

        self.assertEqual([graph.resource(ref)["field"] for ref in row["created_resources"]],
                         ["itemId"])

    def test_generic_id_route_does_not_treat_owner_id_as_created_resource(self):
        catalog = SurfaceCatalog()
        collection = catalog.add("/api/items", methods=["POST"], source="test",
                                 source_type="har", confidence="observed")
        detail = catalog.add("/api/items/{id}", methods=["GET", "DELETE"], source="test",
                             source_type="har", confidence="observed")
        graph = ObservationGraph()
        profile = graph.observe(
            actor="A", endpoint_id=collection["id"], method="POST", path="/api/items",
            status=201, request_key="write", legitimate_workflow=True,
            response_text='{"id":"ITEM-1","ownerId":"USER-1"}',
        )
        result = {"request": {"key": "write", "endpoint": collection["id"],
                              "method": "POST", "actor": "A", "path": "/api/items",
                              "bindings": [], "resource_refs": []},
                  "observation": {"status": 201, **profile}}
        ledger = WorkflowLedger(["A", "B"])

        row = ledger.record(action="experiment", result=result, catalog=catalog, graph=graph,
                            known_handles_before=set())

        self.assertEqual([(graph.resource(ref)["field"], graph.resolve(ref))
                          for ref in row["created_resources"]], [("id", "ITEM-1")])
        recovery = ledger.recovery_cleanup_intentions(catalog, graph)
        self.assertEqual(len(recovery), 1)
        self.assertEqual(recovery[0]["endpoint"], detail["id"])
        self.assertEqual(graph.resolve(recovery[0]["bindings"][0]["value_ref"]), "ITEM-1")

    def test_async_collection_inference_filters_unrelated_owner_identifier(self):
        catalog = SurfaceCatalog()
        collection = catalog.add("/api/items", methods=["GET", "POST"], source="test",
                                 source_type="har", confidence="observed")
        catalog.add("/api/items/{itemId}", methods=["GET", "DELETE"], source="test",
                    source_type="har", confidence="observed")
        teams = catalog.add("/api/teams", methods=["GET"], source="test",
                            source_type="har", confidence="observed")
        graph = ObservationGraph()
        ledger = WorkflowLedger(["A", "B"])

        def result(endpoint, method, key, status, profile, refs=None):
            return {"request": {"key": key, "endpoint": endpoint["id"], "method": method,
                                "actor": "A", "path": endpoint["path_template"],
                                "bindings": [], "resource_refs": refs or []},
                    "observation": {"status": status, **profile}}

        team_profile = graph.observe(
            actor="A", endpoint_id=teams["id"], method="GET", path="/api/teams",
            status=200, request_key="team", legitimate_workflow=True,
            response_text='{"teamId":"TEAM-1"}',
        )
        team_ref = team_profile["resource_handles"][0]
        baseline = graph.observe(
            actor="A", endpoint_id=collection["id"], method="GET", path="/api/items",
            status=200, request_key="baseline", legitimate_workflow=True,
            response_text='{"items":[{"itemId":"OLD-1"}]}',
        )
        ledger.record(action="experiment", result=result(
            collection, "GET", "baseline", 200, baseline), catalog=catalog, graph=graph,
            known_handles_before=set())
        known = set(graph.resources)
        accepted = graph.observe(
            actor="A", endpoint_id=collection["id"], method="POST", path="/api/items",
            status=202, request_key="write", legitimate_workflow=True,
            response_text='{"accepted":true}',
        )
        ledger.record(action="experiment", result=result(
            collection, "POST", "write", 202, accepted, [team_ref]), catalog=catalog,
            graph=graph, known_handles_before=known)
        for index in (1, 2):
            after = graph.observe(
                actor="A", endpoint_id=collection["id"], method="GET", path="/api/items",
                status=200, request_key=f"after-{index}", legitimate_workflow=True,
                response_text=(
                    '{"items":[{"itemId":"OLD-1"},'
                    '{"itemId":"NEW-1","teamId":"TEAM-1"},'
                    '{"itemId":"UNRELATED-1","ownerId":"OWNER-OTHER"}]}'
                ),
            )
            ledger.record(action="experiment", result=result(
                collection, "GET", f"after-{index}", 200, after), catalog=catalog,
                graph=graph, known_handles_before=set(graph.resources))

        created = ledger.created_by_actor()["A"]
        self.assertEqual([(graph.resource(ref)["field"], graph.resolve(ref)) for ref in created],
                         [("itemId", "NEW-1")])


class PrivacyIntentTests(unittest.TestCase):
    def test_fixture_oracle_is_lab_only_and_evidence_source_must_be_nonempty(self):
        catalog = SurfaceCatalog()
        detail = catalog.add("/api/items/{itemId}", methods=["GET"], source="test",
                             source_type="har", confidence="observed")

        with self.assertRaisesRegex(ValueError, "only for local lab"):
            catalog.classify_access_intent(
                detail["path_template"], intent="owner_only", source="fixture policy",
                evidence_kind="fixture_oracle", lab=False)
        with self.assertRaisesRegex(ValueError, "non-empty source"):
            catalog.classify_access_intent(
                detail["path_template"], intent="owner_only", source="   ",
                evidence_kind="operator_policy")

        catalog.classify_access_intent(
            detail["path_template"], intent="owner_only", source="fixture policy",
            evidence_kind="fixture_oracle", lab=True)
        self.assertEqual(catalog.get(detail["id"])["access_intent"], "owner_only")

    def test_unknown_access_intent_cannot_reach_independent_validation(self):
        catalog, graph, executor, _mutation, a_ref, _b_ref = ownership_fixture()
        detail = catalog.add("/api/items/{itemId}", methods=["GET"], source="test",
                             source_type="har", confidence="observed")
        experiment = {"endpoint": detail["id"], "method": "GET", "actor": "B",
                      "bindings": [reference_binding("path", "itemId", a_ref)]}

        result = IndependentComparisonValidator(executor, graph).validate(
            {"resource_ref": a_ref, "owner_actor": "A", "reader_actor": "B"}, experiment)

        self.assertEqual(result["verdict"], "inconclusive")
        self.assertIn("access_intent_owner_only", result["missing"])

    def test_shared_and_public_policy_evidence_are_negative_controls_not_findings(self):
        for intent in ("authenticated_shared", "public"):
            with self.subTest(intent=intent):
                catalog, graph, executor, _mutation, a_ref, _b_ref = ownership_fixture()
                detail = catalog.add("/api/items/{itemId}", methods=["GET"], source="test",
                                     source_type="har", confidence="observed")
                catalog.classify_access_intent(
                    detail["path_template"], intent=intent, source="reviewed feature policy",
                    evidence_kind="operator_policy")
                experiment = {"endpoint": detail["id"], "method": "GET", "actor": "B",
                              "bindings": [reference_binding("path", "itemId", a_ref)]}

                result = IndependentComparisonValidator(executor, graph).validate(
                    {"resource_ref": a_ref, "owner_actor": "A", "reader_actor": "B"},
                    experiment)

                self.assertEqual(result["verdict"], "inconclusive")
                self.assertIn("access_intent_owner_only", result["missing"])


class BenchmarkIntegrityTests(unittest.TestCase):
    def test_false_positive_metric_remains_unknown_without_an_oracle(self):
        from eval_generalized_loop import report

        row = {"mode": "deterministic", "failure": None, "verified_root_causes": 0,
               "independently_validated_root_causes": 1, "false_confirmations": None,
               "false_positive_candidates": None, "actual_http_experiments": 2,
               "model_invocations": 0, "runtime_seconds": 0.1, "completion": True}

        summary = report([row])["summary"]["by_mode"]["deterministic"]

        self.assertIsNone(summary["false_confirmations"])
        self.assertIsNone(summary["false_positive_candidates"])


if __name__ == "__main__":
    unittest.main()
