import sys
import time
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from bbintel.evaluation_budget import Budget, BoundedPlanner, BudgetExceeded, Limits

class BudgetTests(unittest.TestCase):
    def test_model_without_hard_token_control_is_never_invoked(self):
        class Planner:
            decision_source = 'model'
            invocations = []
            def decide(self, context): raise AssertionError('must not invoke')
        budget = Budget(Limits())
        with self.assertRaisesRegex(BudgetExceeded, 'no_enforceable_total_token_cap'):
            BoundedPlanner(Planner(), budget).decide({})
        self.assertEqual(budget.calls, 0)

    def test_identical_admission_limits_and_no_post_cap_call(self):
        class Bounded:
            decision_source = 'model'
            invocations = []
            def decide_with_total_token_cap(self, context, total_token_cap, timeout):
                return {'test_fixture': True}, total_token_cap
        budget = Budget(Limits(model_calls=1, tokens=10))
        planner = BoundedPlanner(Bounded(), budget)
        planner.decide({})
        with self.assertRaisesRegex(BudgetExceeded, 'model_call_cap'): planner.decide({})
        self.assertEqual((budget.calls, budget.tokens), (1, 10))

    def test_transport_rejects_before_call_and_deadline_is_enforced(self):
        import libbb
        budget = Budget(Limits(http_requests=1, seconds=1))
        budget.http = 1
        with budget.transport():
            with self.assertRaisesRegex(BudgetExceeded, 'http_request_cap'):
                libbb.http_exchange('http://127.0.0.1', 'GET', '/', {}, None, 1,
                                    platform='lab', target='test-lab', lab=True)
        deadline = Budget(Limits(seconds=0.01))
        with self.assertRaisesRegex(BudgetExceeded, 'wall_time_cap'):
            with deadline.transport(): time.sleep(0.1)
