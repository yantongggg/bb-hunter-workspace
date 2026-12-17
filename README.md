# BB Hunter Workspace

An opt-in independent CTF lane for a dual-solver private workspace is
documented in [`docs/DUAL_CTF_LANE.md`](docs/DUAL_CTF_LANE.md). It does not
change the default research engine or the planning-only SATOKI2 bridge.

BB Hunter is a private, evidence-first workspace for authorised Web and API bug
bounty research. It combines target and scope records, controlled A/B cases,
bounded model planning, deterministic comparators, resumable research state,
independent validation and sanitized reporting.

The project is designed around a simple rule: an HTTP status or model claim is
not a finding. Live-program candidates require scope authorization, linked run
evidence, controls, reproduction and independent semantic review.

## Knowledge base and CVEs · 知识库

**[中文学习手册](knowledge/LEARNING.md)** · [Agent 阅读规则](knowledge/README.md#learning) ·
**[查 CVE / CVE register](knowledge/INDEX.md#cve-register)** ·
[其他来源 / Other sources](knowledge/INDEX.md#other-sources) ·
[收录规则 / KB guide](knowledge/README.md)

在索引里搜索完整 CVE 编号。点编号查看公开登记页，点 **Open** 查看中文摘要、报道日期和原文。
**Primary** 表示报道重点，**Background** 表示历史背景，**Reference only** 表示仓库资料仅提到了这个编号。
这三种标签都不代表已在项目中验证。点 **学习卡** 查看登记分类、公告出处、维护建议和验收标准。
所有遵循 `AGENTS.md` 的 Agent 共用这套阅读规则。

Use [`knowledge/`](knowledge/) as the shared KB. The [index](knowledge/INDEX.md)
lists each CVE once and links every public source record. Source counts include
standards and documentation. CVE counts also include citations without a source
record. Keep project notes in their original folders.

A device-side Codex task checks The Hacker News daily at **09:00 Asia/Kuala_Lumpur**.
When records change, it updates the index and handbook and pushes the reviewed file set to
`main`. The cross-branch citation snapshot is dated separately. See the
[update instructions](knowledge/README.md#updates) for local checks.

### 每日学习与复习

[今日队列与成绩](knowledge/study/README.md) · [错题记录](knowledge/study/MISTAKES.md) · [评分与复习规则](knowledge/README.md#daily-study)

吉隆坡时间每天 **09:00** 更新公开资料，**10:00** 由独立的本机 Codex 定时任务学习与复习。即使当天没有新闻，复习仍按计划进行。

| 模块 | 每天做什么 |
|---|---|
| Learning Queue | 最多 5 张新卡或改版卡，另加最多 30 张到期卡。未核对登记的卡片暂缓。 |
| Agent Examiner | Agent 先作答，独立的 Python 评分程序按卡片内容核对每张 5 道选择题。 |
| Mistake Memory | 记录错选内容和更正依据，次日重考。复习通过后保留更正历史。 |

按计划通过的卡片在第 3、7、14、30 天复习，之后每隔 30 天复习。
成绩反映对卡片内容的识别能力。首次阅读后的得分和隔日复习结果分别记录。
定时任务绑定当前设备，克隆仓库只会取得脚本与学习记录。

## Current state

As of 2026-10-30 the main research engine supports:

- program scope and path authorization enforced again in the shared transport;
- actor-separated bearer or cookie contexts without exposing credentials to
  the model planner;
- surface ingestion from HTML, JavaScript, HAR and OpenAPI;
- source-to-runtime lead prioritization without treating static hints as findings;
- deterministic and bounded model-driven experiment selection;
- resumable closure coverage that preserves open proof gaps and provenance;
- authorization, business-logic and multi-step workflow research;
- one-delta A/B cases, negative/public controls and independent reproduction;
- a write-ahead workflow journal with conservative same-actor cleanup;
- evidence hashes whose later mutation revokes verification;
- local Web and binary fixtures plus saved, scrubbed benchmark artifacts.

The current benchmark does **not** establish live bounty discovery uplift. On
the recorded Phase 3 fixture, the deterministic comparator found two validated
root causes while the model run found none despite substantially higher token
and runtime cost. See [review findings](docs/REVIEW_AND_OPEN_ISSUES_20261030.md).

## Repository layout

```text
.agents/skills/              coordinator and specialist research skills
knowledge/                   shared KB, CVE index and source records
platforms/<platform>/<name>/ target, scope, cases, research and sanitized runs
templates/case-library/      reusable authorization and business-logic cases
tools/bbintel/               research engine, evidence, scope and workflow core
tools/bbctl.py               status, model, hypothesis, session and finding CLI
tools/run_cases.py           dry-run/execute case runner
tools/run_web_research.py    bounded generalized research entry point
artifacts/                   scrubbed benchmark outputs with recorded provenance
tests/                       deterministic safety and regression contracts
docs/                        workflow, architecture, benchmark and audit records
```

## Quick start

Create a target and inspect cases without sending HTTP:

```bash
python3 tools/new_target.py --platform hackerone --target example-bank
python3 tools/run_cases.py --platform hackerone --target example-bank
python3 tools/bbctl.py status
python3 tools/bbctl.py coverage --platform hackerone --target example-bank --gaps
```

Before any live request:

1. record the official program policy in `research/scope.json`;
2. configure only self-owned test identities through environment variables;
3. review every case's baseline, one modification, expected invariant and
   negative control;
4. use `--execute` only for an explicitly authorized HTTPS origin.

Example:

```bash
export BB_TOKEN_A='owned-test-token-a'
export BB_TOKEN_B='owned-test-token-b'
python3 tools/run_cases.py \
  --platform hackerone --target example-bank --execute
```

Secrets, cookies, response bodies, private evidence and customer data must not
be committed, even to this private repository.

## Independent DeepSeek review

An optional DeepSeek integration acts only as an adversarial reviewer while
Codex remains the primary planner. The API key is stored interactively in macOS
Keychain, the first request is a harmless connectivity probe, and real candidate
review is blocked until a synthetic review succeeds. DeepSeek records model,
token usage, latency, and disagreement but has no finding-confirmation authority.
The native macOS worker uses `deepseek-v4-pro` with maximum thinking effort,
reviews changed mature candidates independently, checks balance before
inference, and notifies the desktop when funds are exhausted.

```bash
python3 tools/bbctl.py deepseek setup-key
python3 tools/bbctl.py deepseek ping
python3 tools/bbctl.py deepseek automation bootstrap \
  --model deepseek-v4-pro \
  --approve-external-transfer
```

See [independent DeepSeek reviewer](docs/DEEPSEEK_REVIEWER.md) for the gated
canonical-hypothesis command and data-transfer boundary.

## Tests

Run the suite in a disposable clone outside the active worktree set:

```bash
python3 -m unittest discover -s tests -v
git diff --check
```

The current suite passes, but some benchmark tests write research state under
tracked fixture directories and can resolve the canonical checkout even when
invoked from a linked Git worktree. Until test isolation is fixed, do not run
the full suite from this worktree set or from a working copy containing
irreplaceable uncommitted research.

Useful local evaluations:

```bash
python3 tools/bbctl.py evaluate
python3 tools/eval_unseen_integrity.py --generation-only
python3 tools/eval_generalized_loop.py --help
python3 tools/eval_chain_research.py --help
```

Treat generated hypotheses as candidates. Recall without precision is not a
useful bounty outcome.

## Skills

Open the repository in Codex, Claude Code or Grok and start with `$bb-hunter`.
Specialists include API surface, authorization/session, input contracts,
business logic, races, GraphQL, SSRF, source-assisted review, adversarial
reasoning, knowledge curation and false-positive validation.

`$ctf-solver` and the ScopeWeaver integration are separate capabilities.
ScopeWeaver is not running merely because its operator Skill is installed.

## Evidence and reporting boundary

- Lab findings may be machine-confirmed against fixture ground truth.
- Live-program findings remain candidates until independent semantic review.
- A response hash proves artifact consistency, not whether a resource was
  intended to be public or whether a program accepts the impact.
- Vendor acceptance or bounty payment must be recorded separately from local
  reproduction status.

Read [AGENTS.md](AGENTS.md), [workflow](docs/WORKFLOW.md),
[evidence integrity](docs/evidence-integrity.md), and
[research engine](docs/RESEARCH_ENGINE.md) before active testing. Repository
authority and host boundaries are recorded in [SOURCE_OF_TRUTH.md](SOURCE_OF_TRUTH.md).
The deliberately narrow SATOKI2 interoperability contract is documented in
[SATOKI2 integration boundary](docs/SATOKI2_INTEGRATION_BOUNDARY.md). The
default-off implementation and its current validation limits are documented in
[the SATOKI2 bridge integration guide](integrations/satoki2/README.md). The
narrow, independently implemented ideas adapted from Strix are recorded in
[Strix capability adaptation](docs/STRIX_ADAPTATION.md).

## Development priorities

1. Make all tests and evaluations hermetic and non-mutating by default.
2. Improve top-k precision and validated findings per request/hour rather than
   generating more hypotheses.
3. Add CI, automated secret scanning and a repository-wide licence.
4. Separate large benchmark artifacts from the core review diff and define a
   retention policy.
5. Reconcile the independent `research-engagements` branch through its own
   evidence and privacy review; it was not implicitly merged here.
