## 2026-12-24 — PR #560: action-pin policy tests synchronized with Dependabot bump

Dependabot PR #560 bumped `astral-sh/setup-uv` v10.4.0 → v10.4.2
(`36300bab3f61b84e19f32b6bd26b7897f3c7e951`) and `github/codeql-action`
v4.39.5 → v4.39.7 (`536ab0cf61cdc964bbc218ac93b5274e7c297b2c`) in the
workflows, but the exact-pin policy tests still asserted the previous SHAs,
so the PR broke itself (`lint-and-test` 1 failed / 665 passed, coverage
2 failed / 5231 passed on the Dependabot head).

Fix on the PR branch only (no merge): `tests/test_codeql_policy.py`
`ACTION_SHA` and `tests/test_dependency_audit_ci.py` setup-uv assertion
updated to the adopted pins, and `docs/operations/github-actions-pins.md`
synchronized (setup-uv v10.4.2, codeql-action v4.39.7). Policy tests were
not weakened; they still assert exact immutable SHAs.

CI on fix head `7ed1f3c184a39a206ce164e88ca5f78f05788b17`:
`lint-and-test` success, `Coverage ratchet (core ≥74%)` success,
CodeQL / Analyze Python success, Reproducible Titan wheel success,
Deterministic lock SBOM success, signal success.
`Dependency vulnerability audit` failed (14s, 2 annotations); it was green
on `main@00cce028` on 2026-12-21 and is not caused by the policy-test SHA
synchronization — root cause (new advisory vs setup-uv bump) not yet
diagnosed, left for a separate decision. Merge remains Velan's decision.

## 2026-12-17 — Entity binding + cross RU↔EN frozen PASS; autobiography layer design/prototype (offline synthetic, no runtime change)

Base `main@80e42192948c88cd4131e8d5a3350dc47ad3585c` (merge of PR #558).
Documentation/research-only EN/RU record plus primary artifacts under
`research/entity_autobiography_2026_12_17_artifacts/`.

Entity/dialogue-binding verifier (query text + dialogue/entity context +
candidate text/provenance only; no relevant id, category, expected answer,
gold entity, or ready-made attributes): dialogue provenance and
entity match after transliteration/RU↔EN alias canonicalisation, with
country/object/direction/number contradiction, supersede-status, and
absent-attribute rejection, otherwise honest `UNKNOWN`. Calibrated on dev
only and frozen before test (`tau_bound=0.78`, `tau_general=0.80`,
`attr_min=0.34`; code/data SHA-256 in frozen config/manifest). Frozen test
on 3 unseen templated synthetic dialogues × 300 turns, 420 questions:
final 300/300, cross RU↔EN 60/60, negative false accepts 0/120, swapped
memory admitted 0/420 (also 0/420 metadata-stripped), empty/closed-book
unknown 420/420; no-verifier ablation final 191/300, false 120/120.
Joint frozen gate PASS on this synthetic set only; proposer thread
candidate@5 remains weak (14/60, candidate@20 60/60).

Parallel autobiography-layer design + prototype for growing dialogues
(person/company/group): episodes with separate voices and provenance,
decisions/causes/consequences, supersede without deletion, open conflicts
without a silent winner, borrowed autobiography ≠ own experience,
extractive narrative with turn citations and honest `UNKNOWN`. Templated
synthetic evidence (3 subjects, 30 turns in 3 growth stages with reload,
30 questions + 2 controls): voices 9/9, timeline 3/3, supersede 6/6,
causal groundedness 9/9, UNKNOWN 3/3, controls 2/2, false biography
claims 0/45.

Neither result proves real long-dialogue memory or understanding, changes
or enables runtime retrieval, or lifts DEF-08/11 HOLD. `OWNER_GO_LIVE=FALSE`.
Non-templated real-material follow-up (exploratory/non-blind; question
authors saw the corpora/journal): joint FAIL. Documents (56 questions)
final 30/40, candidate@20 38/40, cross 7/8, thread 2/8, negative false
1/16 (hard 1/8 above the 10% threshold), swapped 0/56, ablation false
16/16 — FAIL on thread and hard false. Dialogue/journal (42 questions)
final 19/30, candidate@20 29/30, cross 2/6, thread 2/6, negative false
1/12, swapped 0/42, ablation false 12/12 — PASS by its frozen criteria.
Real-journal autobiography 8/10, false biography claims 0/71,
decision+reason+consequence 0/2. Aggregate artifacts only; real corpora,
journal, questions, and per-row excerpts are not vendored (privacy), SHA
manifests retained. Documentation impact: `GITHUB_ONLY`.

## 2026-12-17 — PR #558 review HOLD addressed: bases, ablation labels, primary artifacts

Independent review (Cue) of PR #558 at reviewed head `7eda3b0241e0099471aed39c7059670ac07d3e5c` on base `main@88b80a9a29fac71bec956e052529a80d7e5c2039`: 7/7 check-runs SUCCESS on that exact head, but overall PR status pending — aggregate `Titan aggregate merge evidence` reports "pull request is Draft", so no aggregate success is claimed for a draft head. This follow-up separates the early v1–v3 base (`d4007f85…`) from the v4/v4-blind PR base (`88b80a9a…`) in EN/RU, labels the ablation explicitly (semantic-only without verifier 48/64; with blind verifier 0/64), and adds the primary artifacts under `research/observer_retrieval_2026_12_17_artifacts/` (experiment IDs `OBSERVER-RETRIEVAL-04-VERIFIER` / `OBSERVER-RETRIEVAL-04-BLIND-VERIFIER`, runners, fixture generators, frozen fixtures + manifest SHAs, thresholds, encoder lock, raw `REPORT.md`/`REPORT.json`, frozen params, test rows; encoder files not vendored, SHA-verified download required). Exact-head CI and aggregate state for the new head are recorded on the PR, not claimed here. No runtime/DEF-08/11/HOLD change. Documentation impact: `GITHUB_ONLY`.

## 2026-12-17 — Observer v4-blind: FAIL (recall), safety held, no runtime change

Base `main@88b80a9a29fac71bec956e052529a80d7e5c2039`. Documentation-only EN/RU record: blind verifier (texts only, no oracle fields) ran in full on new frozen fixtures dev 108 / test 216; dev froze A `min_kw=3`, B `tau=0.88`. Test paraphrase/cross-lingual recall@3 5/96 → 0/96 FAIL, conflict 6/8 FAIL, unknown false accepts 56/64 → 0/64 (semantic-only ablation 48/64), exact 48/48. No runtime/DEF-08/11/HOLD change. Documentation impact: `GITHUB_ONLY`.

## 2026-12-17 — Observer v4 diagnostic: oracle verifier, no PASS claimed

Base `main@88b80a9a29fac71bec956e052529a80d7e5c2039`. Documentation-only EN/RU record: v4 semantic
proposer + attribute verifier ran as a diagnostic after a pre-run audit
found the verifier received true entity (oracle). Test proposer
paraphrase/cross-lingual recall@10 33/96, semantic-only unknown false
accepts 64/64, oracle-B recall@3 33/96 and false 0/64 (oracle, not
evidence). Blind verifier NOT tested, no runtime/DEF-08/11/HOLD change.
Documentation impact: `GITHUB_ONLY`.

## 2026-12-17 — Observer retrieval offline experiment: FAIL, no runtime change

Base `main@d4007f8573479287ffd97b996ccb1dd01622ddcb`. Documentation-only
record (EN/RU) of a synthetic offline A/B: semantic-only selection raised
paraphrase/cross-lingual recall@3 0/64 → 52/64 but grew unknown-expected
false accepts 0/22 → 17/22, FAIL under the owner's frozen zero-growth rule.
Safety-first follow-ups: v2 INCONCLUSIVE_DEV (0/168 admissible dev points;
keyword path bypassed abstention, test not opened); v3 fixed the abstention
gate, new frozen split dev 108 / test 216, froze alpha=0.2 tau=0.92
delta=0.06, and FAILED on recall (paraphrase/cross-lingual 0/96 → 0/96)
while holding false accepts at 0/64 (growth 0). No code, wiring, activation, DEF-08/11
status, or HOLD change. Documentation impact: `GITHUB_ONLY`.

## 2026-12-11 — O-5 / P1: reasoning text is no longer returned as the answer (draft, not merged)

Base `main@2a7154cd1f83635c9fb9a0ff6b7a6665102e0ddc`. Branch carries two accepted commits: `ab4b1833f3c949ad1d05c813a770afaf6cdb95da` (structural: `_openai_message_text` returns visible `content` only) and `bea792f852b5a1ac20b144d6884bceec14d1df02` (diagnostics: `reason` / `finish_reason` on the empty-response error), plus this documentation commit.

- Evidence: structural tests 17/17 (13 failed on base), diagnostic tests 16/16 (12 failed on base); existing router/LLM regression files 115/115; full suite on base 4 failed / 4924 passed / 8 collection errors, with the change 4 failed / 4957 passed / 8 collection errors (same failures, no numpy in the author's environment). Independent acceptance (Muse, 12/12 AC): 69/69 targeted tests, T8e 3/3 providers, 5253 passed with the same 4 baseline failures. No live API calls.
- Pre-existing failures (not caused by this change): `tests/test_forgetting.py` x4 in the author's environment; `tests/test_audit_runtime_contracts.py` x3 and `tests/test_production_profile.py` x1 in the acceptance environment.
- Deliberately not changed: streaming (S1), Gemini/Anthropic, `finish_reason` closed set (KL-1), diagnostics in `llm_stream.py:336` (KL-2).
- Documentation impact: `GITHUB_ONLY`. Notion: not updated by this change.

## 2026-12-01 — PR #514 synchronized after #509/#540

Base `a5486a9d27463207f03a539bbe43e4523a4338bd`; prior HEAD `0aa60be364c467d75455816b23d4eaf445c152e4` retained in history. Existing security hunks applied without changing their semantics. Both documentation histories preserved. The sleep-worker regression now uses the real constructor and a temporary NotebookStore rather than object.__new__, so #540 notebook initialization is exercised. No local full-suite run by this actor. Exact-head hosted CI and independent review required. Documentation impact: GITHUB_ONLY. No merge or activation.

## 2026-11-30 — PR #509 candidate synchronized with main

Base `155f20ddecdadca3591cdcbcfcbe6c216ac77ab1`; prior HEAD `1a18c1455729ab8ba4b2b704eed5e9653b064fd4` retained in history. Existing FactsPack/Observer code and tests preserved except the exact-record key hardening and additional regression tests. The doc conflict is resolved by retaining both histories. No full local test run (repository checkout unavailable); exact-head hosted CI and review required. No merge to main, deployment or authorization. Documentation impact: GITHUB_ONLY.

## 2026-11-27 — Draft #540 follow-up: CI failure root cause and regression hardening (not merged)

First exact head `a50639c` failed `lint-and-test` and `Coverage ratchet` with one test: `test_legacy_goal_is_marked_unconfirmed_and_its_data_is_preserved` (`KeyError: 'goal_revision'`). Cause: the #539 test (and its `_revision` helper) implicitly relied on the old GET running `think()` and re-saving the legacy row with the new fields. With GET read-only, the legacy row correctly stays byte-for-byte unchanged; production code already reads a missing `goal_revision` as the dataclass default `0`. Fix is test-only: the legacy test now asserts GET leaves the row identical, and the helper reads revision 0 for a legacy row. Data preservation under background analysis stays covered by `test_background_analysis_never_confirms_a_legacy_goal`.

Added regressions: (1) repeated GET leaves every table of both SQLite files unchanged (`iterdump`), after an accepted goal and an episode; (2) the SAME worker handling an owner decision while its GET awaits the model returns one coherent snapshot. Mutation check: re-adding `think()` to GET fails 6 tests; reading response fields from the live notebook after the await is caught only by (2); reading the stale in-memory cache is caught by the cross-worker tests. The deep copy of the snapshot is defensive: every write goes through `_commit_locked` on a freshly loaded object, so removing it is not observable today. No production code change in this follow-up. Status: **DRAFT — NOT MERGED, NOT ACTIVATED**; exact-head CI recorded on the PR.

## 2026-11-27 — Draft: read-only GET /agent/notebook (not merged)

Base: `main@a83ed9ffba151a93732a5eb6e354e42e23e15b30` (where #523 and #539 are merged). `GET /agent/notebook` currently triggers `think()`, violating the read/write boundary by persisting model proposals and synthesis on a read. This draft makes GET return a fresh immutable-in-response snapshot and non-durable suggested step; the background `think()`, `update_from_episode` and signed goal acceptance are unchanged. Added regressions for no SQLite writes, cross-worker freshness, mutation-gate refusal and a concurrent goal change while the suggestion is generated. Exact-head tests and CI pending; no deployment or activation evidence. Documentation class: `GITHUB_AND_NOTION`; Notion record to be synced.

## 2026-11-27 — Confirmed merge status of the earlier goal-authority patch

PR #539 was merged to `main` as `a83ed9ffba151a93732a5eb6e354e42e23e15b30`, **not** only stacked on #523. The dated draft description below is retained as historical wording. CI, CodeQL and Docker for the merge SHA reported success at verification; this is not production authorization.

## 2026-11-27 — SleepTimeWorker goal authority (draft, stacked on #523)

Base: head of PR #523 (`fix/audit-c07-admission-20261116`, which already contains #525). PR #530 only touches `_llm_complete` and signatures in this file, so it does not overlap `think()`. Changed `core/sleep_time_worker.py`: proposal vs accepted goal (`proposed_goal`, `proposed_goal_id`, `goal_revision`, `goal_decided_by`), `accept_goal(OwnerGoalDecision)` with an HMAC-signed decision bound to project, revision and proposal and an `OwnerGoalAuthority` that the deployment supplies, a single compare-and-swap write path, the notebook row as the authority with `current_goals` as a projection that is reconciled and bypassed on read, `mutation_gate` on notebook and core-block writes, project-scoped `get_system_context`, `UNCONFIRMED_LEGACY` marking, and basis checks for proposal, gaps and synthesis. One existing test that asserted the LLM sets `current_goal` now asserts it only proposes. New `tests/test_sleep_worker_goal_authority.py` (26 cases, SQLite content) and `tests/test_sleep_worker_cross_process.py` (9 cases, separate processes and file SQLite; child `tests/fixtures/sleep_worker_child.py`). Local full suite on Python 3.13 with the CI environment variables: 5017 passed, 18 skipped, 1 xfailed; ruff clean for the changed files, mypy clean for `core/`. The tests were also run against deliberate breakages (no compare-and-swap, no signature check, no basis check, projection read as authority, leaking scoped view, no reconcile on start); each is caught. Hosted checks are resolved separately on the PR. Documentation impact: `GITHUB_ONLY`; Notion synchronization: `NOT_REQUIRED`. Bounded follow-up: the goal projection is aligned for `UNCONFIRMED_LEGACY` and `NONE` goals too (replaced block text archived in the notebook row, nothing deleted), and the signed decision is re-verified after the lock and on every write retry; two targeted regression groups added (8 cases). Keep Draft; no merge, no HTTP/MCP route for accepting goals, no runtime activation, no change to Canon or authority.

## 2026-11-09 — Opt-in per-request evidence labels ([ev_N]) in the `/query` prompt

## 2026-11-17 — Final wired runtime full suite

Code `2282007`: **4988 passed, 17 skipped, 1 xfailed**, Python 3.12, 261.32 seconds. This supersedes the earlier failing multilingual follow-up run and earlier green counts. Personal-domain, research-profile and irrelevant-query controls all remain asserted. Clean mypy core passed without incremental cache; actual startup/server integration and profile defaults were verified. Main is unchanged; fresh exact-head CI remains required.

## 2026-11-17 — Preserve bounded retrieval and scope through multilingual wiring

While verifying role scope through real startup wiring, the multilingual wrapper still called get_all_facts and dropped domain. It now reuses the existing bounded candidate owner, forwards domain, honors use_ngram, filters recall eligibility and returns an explicit lexical retrieval score. **69 focused tests passed**, including wrapper lifecycle, pipeline, restricted recall and runtime regressions; clean mypy core passed (356 files). The earlier full count predates this follow-up; a fresh complete suite is running.

## 2026-11-17 — Runtime clean type-check follow-up

Remote mypy exposed a nullable GraphLab path that the incremental local cache had missed. The path now has an explicit final nonempty default. Clean mypy is rerun with `--no-incremental`; focused graph/bridge regressions are rerun. This does not change a configured nonempty store path. Fresh remote exact-head checks remain required.

## 2026-11-16 — Runtime final full regression

On code commit `c3c2b90`: **4984 passed, 17 skipped, 1 xfailed**, Python 3.12, 225.33 seconds. Command: `python -m pytest tests/ -q -o addopts='' --tb=short --timeout=90`. The earlier coverage-instrumented run measured 78.74% but had two test failures; those were fixed and the full uninstrumented suite rerun green. Fresh remote coverage/CI is required at the published head. No production activation or merge.

## 2026-11-16 — Runtime regression follow-up

Initial full run: 4981 passed, 2 failed, 17 skipped, 1 xfailed; core coverage 78.74%. Failures exposed old test assumptions (source-spelling archive guard and locally constructed branch retriever). Replaced them with executed nested-archive rejection and restricted-result exclusion. Branch consumers additionally reuse recall policy on bounded results; nested child errors/warnings reach the enclosing archive report. Follow-up: **74 passed**, including the independent NetworkX cycle oracle. A fresh full run is required; the initial run is not reported green.

## 2026-11-16 — Audit remediation: runtime data preservation and interface contracts (draft branch, not merged)

Audit A02/A05/A06/A07/A08/A09/A10/A11/A12/A13/A14/A15/A16/A17/A21/A22/A25 and C12: localhost-only dev port; PATCH/idempotency CORS; edge insertion preserves node properties; EventBus has an owned background consumer with inline fallback when absent; SleepTimeWorker start/stop owns all tasks and coalesces bursts; memory blocks read committed snapshots; archive recursion uses context-local depth and preserves complete child text; real MHI fields and DI/store/causal ownership are reconciled; embedding connections close on failure and failed commits report zero; graph loading/cycle search is bounded and failures explicit; roles apply supplied domain/mode through the existing policy owner; branch retrieval uses bounded policy results and reports degradation; facade session bridges use real APIs. Graph domain filtering remains explicitly unsupported rather than silently ignored. This branch is stacked on PR #523; no feature flag is activated.

Base: `main@485c4b0906ec35829ff7231c6276bf7d817f096f`. Implemented and tested in this branch; not merged, deployment not enabled or observed. No production authorization or new canonical owner is introduced.

Focused runtime regressions: **95 passed**; earlier component suite: **104 passed, 5 skipped**. Additional bounded-cycle oracle test and full suite/coverage are running. Ruff core/changed server/tests and mypy core passed. Existing optional parser skips remain explicit. Operational limits: EventBus is volatile process-local delivery, not a durable outbox; mutable injected objects remain caller-owned; GraphLab truncation/budget exhaustion is not proof of no path/cycle.

Decision history synchronized to the Notion record **Titan audit remediation — 2026-11-16 — draft implementation** (internal reference `41aac84d-0547-81b0-955a-d32cb01f6a7a`). Exact commit and PR evidence will be appended there. Fresh exact-head CI remains required; local tests are not CI or deployment evidence.


## 2026-11-16 — PR #523 final local regression evidence

Commit `a4c03a27d6b692754c84e6d75c8b1a121acf6459`: **4969 passed, 17 skipped, 1 xfailed**, core coverage **78.49%** (blocking threshold 74%), Python 3.12, 393.51 seconds. Command: `python -m pytest tests/ -q -o addopts='' --tb=short --timeout=90 --cov=core --cov-report=term --cov-fail-under=74`. This fallback environment has BM25/numpy and no sentence-transformers; embedding-enabled remote CI remains separate. Optional parser skips and the existing expected failure are preserved. No provider request or production activation.

## 2026-11-16 — Audit remediation: canonical admission and evidence integrity (draft branch, not merged)

Both single and batch writes resolve claim/origin before the mandatory gate, reject classification failure and invalid explicit types, and preserve structured durable-write results. BM25 retains matching nonpositive scores without admitting nonmatching documents. The main query path requires FactsPack policy and returns bounded insufficiency when unavailable. Consolidation no longer manufactures confidence from lexical repetition. Explicit invalid promotion modes are rejected before durable reads/writes. This narrows audit A01/C05/C06/C07/C09; semantic support and distinct-record dedup remain separate open PRs.

Base: `main@485c4b0906ec35829ff7231c6276bf7d817f096f`. Implemented and tested in this branch; not merged, deployment not enabled or observed. No production authorization or new canonical owner is introduced.

Focused regression suite: **110 passed** (new regressions plus pipeline, model-free core and consolidation contracts). Earlier full suite with admission/BM25: **4962 passed, 17 skipped, 1 xfailed**; that earlier run does not cover the later FactsPack/consolidation/mode changes. Ruff core and changed tests, mypy (356 core sources), branding, hygiene and project-state checks passed.

Decision history synchronized to the Notion record **Titan audit remediation — 2026-11-16 — draft implementation** (internal reference `41aac84d-0547-81b0-955a-d32cb01f6a7a`). Exact commit and PR evidence will be appended there. Fresh exact-head CI remains required; local tests are not CI or deployment evidence.


- Base: `main@1a7141c6d3a6363ceda856f855d1e5e92ae1924e`. Branch `feat/evidence-labels-20261109`, draft PR, not merged. Independent of PR #509 and PR #514 (disjoint hunks in `server.py`); all three add an entry at the top of this file and of `KNOWN_RISKS.md`, so the later merges need a trivial merge of those headers.
- Change: new `core/evidence_labels.py` (labels, per-request map, neutralization, existence check); `server.py` adds the opt-in request field `evidence_labels`, the labelled prompt builder argument, and the response fields `evidence_labels` and `reference_check`; the map is saved in the request's trace metadata.
- Contract: default behaviour and the PR #453 prompt contract are unchanged. Full text in `KNOWN_RISKS.md`.
- Review follow-up: the `source` field is neutralized like the claim; records that share a `fact_id` but differ in shown content get separate labels and are reported `ambiguous`. A targeted mutation control kills five mutants (see `KNOWN_RISKS.md`).
- Second review (same day): three defects found by probing and fixed. (1) A grouped or otherwise inexact citation (`[ev_1, ev_9]`, `(ev_9)`, `[EV_9]`) was reported as nothing at all; it is now listed in `reference_check.malformed`. (2) With the opt-in on and no labelable record (or every labelled record omitted by a size limit), the record text was not neutralized and the answer was not checked; the opt-in is now the switch. (3) The prompt instruction said the labels were "below" although the records come before it; it now points at the records above, asks for one label per pair of brackets, and uses letter placeholders only. The targeted mutation control now has 14 mutants, all killed; the first run left one alive (the server-side check with an empty map), which got its own `/query` test.
- External review (same day), verified against the code and by probes: (1) the map was published for any request with the opt-in, also when the model was not called, was blocked by the truth policy, rejected the prompt or failed; it is now published only for an answer the model produced, and `evidence_lifecycle` records why it is absent. (2) The map was built for all retrieved records and then restricted, which left gaps (`ev_1`, `ev_3`); it is now built for the records that were sent and numbered without gaps, while the "records not sent" notice and the limit report are kept (a proposed single-loop variant that shrinks the list lost both; shown with a probe). (3) An empty map now gets a short instruction not to invent labels. (4) Full-width and other NFKC-compatible forms of a label are neutralized in the prompt and reported as malformed. (5) The label identity includes the confidence the prompt shows. Not adopted from the review: the name `evidence_status` (the field is `evidence_lifecycle`); the claim that look-alike forms "disappear silently" was only partly true (a form with an ASCII `ev_1` inside was already reported).
- Two commits by the repository owner (Velantim) on top of the review round, both reviewed and measured before this text was updated: (1) the caller creates the `ContextReport` and passes it to `_prepare_evidence_prompt`, so a context-limit refusal while the prompt is built still leaves `/query` with a report (five tests); (2) the line is neutralized after the source is wrapped in brackets, closing a case where a source starting with `ev_2]` produced a real-looking `[ev_2]`, and a new lifecycle value `no_answer` keeps the map unpublished when the call returned no model-authored text (empty, whitespace-only, or the Gemini placeholder), four tests. The new value is a contract addition: clients that switch on `evidence_lifecycle` must treat an unknown value as "not published".
- Evidence: `tests/test_evidence_labels.py` (58 tests) and `tests/test_prompt_epistemic_boundary.py` pass; the default prompt is byte-identical to the unlabelled builder for the records part. Targeted mutation control: 33 mutants, 32 killed, 1 equivalent.
- Not changed: no answer is blocked or rewritten; `/chat`, `/chat/stream`, `/query/roles` are not covered; reference existence is not claim support (issue #512 stays open).
- Documentation impact: `GITHUB_ONLY`. Notion: not updated by this change.
- **PRODUCTION NOT AUTHORIZED. OPERATOR GO NOT ESTABLISHED.**

## 2026-11-09 — No silent LLM context truncation (fixed 4000-character DeepSeek cut removed)

- Base: `main@1a7141c` (#502). Branch `fix/llm-context-no-silent-truncation-20261109`.
- Found: `core/llm_router.py` cut every DeepSeek message to 4000 characters for all DeepSeek models on `chat_complete` (`/query`, Reader, other callers), `chat_complete_messages` (`/chat`) and `stream_chat_events` (`/chat/stream`); the Reader shrank chunks to fit it; `core/console_memory.py` cut the previous-chat summary (4000) and dialogue turns (600); history (20 turns) and `block_memory` (40 notes) were capped without a signal.
- Changed: new `core/llm_context_budget.py`; per-message limit off by default, `DEEPSEEK_MESSAGE_CHAR_LIMIT` opt-in and enforced by refusal or whole-unit omission; `context_report` on `/chat`, `/query`, `/chat/stream` (`context` event + final event); console toast; `LlmContextOverflowError` for provider context rejections; Gemini explicit-cache key/text no longer prefix-cut. Response-length settings (`max_tokens`) unchanged. Access policy (egress lease, data mode, API-key auth) unchanged.
- Tests: `tests/test_llm_context_no_silent_truncation.py` (new); `tests/test_evidence_use_contract.py`, `tests/test_llm_deepseek_thinking.py`, `tests/test_llm_reader_adapter.py` updated from the old truncation contract to the new one. No real model calls.
- Status: implemented, tested; wired into `/chat`, `/chat/stream`, `/query` and the router. Not observed on a running instance. Merge is not deployment.
- Documentation impact: `GITHUB_ONLY` (`docs/ai/KNOWN_RISKS.md`, this log, `config/llm.example.env`).

---

## 2026-11-06 — MCP session serialization merge reconciliation

- Live GitHub confirms [PR #497](https://github.com/velantrian/Velantrim-ExoCortex-Titan/pull/497) **MERGED** at 08:13:18 UTC as `8ff943a7d154f1c1a185917b107e08f89bcc3892` and [PR #504](https://github.com/velantrian/Velantrim-ExoCortex-Titan/pull/504) **MERGED** at 09:56:00 UTC as `109de7be18e5e023d0b7fb6ad43ed47b97af0676`.
- Main code in `core/mcp_transport.py` tracks holders and waiters per process-local lock entry and defers discard until idle. The contract in `docs/ai/MCP_SESSION_SERIALIZATION_V0_1.md` now describes the behavior and authenticated HTTP regression coverage.
- PR #504 reports deterministic handler/HTTP regression tests and 63 MCP gateway and related integration tests passing; Ruff and mypy clean. The combined GitHub commit-status endpoint returned no status entries for merge SHA `109de7b…`, so this note does not claim post-merge Actions results.
- Scope remains process-local. No multi-process/multi-worker serialization, automatic cancellation, runtime activation, Canon mutation, Operator GO, or production authorization is established.
- The dated #504 Draft / no-merge entry below remains historical evidence of the state when written; this entry supersedes it for current status.
- Documentation impact: `GITHUB_ONLY`; docs-only reconciliation, no runtime or authority change.

---

## 2026-11-03 — MCP session serialization for side-effecting tools

- Base: `main@5f8bb8c4a4c72fab6b00762da5c3d0b9acf3b754` (#496 docs reconcile).
- Closes the remaining OpenClaw-adoption invariant for process-local
  per-session serialization of competing side-effecting MCP `tools/call`
  runs. Read-only tools stay unlocked. Anonymous calls fall back to
  `anon:<credential>:<capability>`.
- Complements existing MCP idempotency; does not claim multi-worker,
  cancel-on-supersede, sandbox runtime wiring, or Canon authority.
- Contract: [`MCP_SESSION_SERIALIZATION_V0_1.md`](MCP_SESSION_SERIALIZATION_V0_1.md).
- Focused tests: `tests/test_mcp_session_serialization.py`.
- Docs: refresh stale capability-plane “idempotency/session not yet”
  wording; update OpenClaw adoption required checklist.

## 2026-11-04 — TruthMaintenance.contradict fail-closed on False ESM

- Base: live `main@fd7793a43967fdbc3640443a9e9a57589efd925b` (#498).
- Contract fix: `contradict()` only sets `changed=True` when
  `transition_esm(..., "Contradicted")` returns True. Missing-fact `False`
  and illegal transitions no longer mint CONTRADICTS edges / registry rows.
- Audit actor set to `truth_maintenance.contradict`.
- ADR: `docs/adr/ADR-2026-11-04-truth-maintenance-contradict-esm-fail-closed.md`
  (architecture-freeze coverage for the rewritten existing ESM call).
- Regression: `tests/test_truth_maintenance_contradict_fail_closed.py`.
- Live open-PR note (not evergreen): after #498, #473 and #497 report
  CONFLICTING — verify live before acting.
- Documentation impact: GITHUB_ONLY. Notion: NOT_REQUIRED.
- **PRODUCTION NOT AUTHORIZED. OPERATOR GO NOT ESTABLISHED.**

## 2026-11-04 — Concept promote persist fail-closed + status drift cleanup

- Base: live `main@5f8bb8c4a4c72fab6b00762da5c3d0b9acf3b754`.
- Contract fix: `promote_proto_to_l3` now returns `passed=False` /
  `reason=persist_failed` when `persist_promoted_concept` returns `None`.
  Default flags remain off; no enablement, wiring, or Canon path change.
- Regression: `tests/test_concept_promote_persist_fail_closed.py`.
- Docs: mark historical #490 draft paragraphs as MERGED; live-refresh open PR
  notes for #473 (DRAFT/MERGEABLE) and #497 (OPEN/MERGEABLE).
- Documentation impact: `GITHUB_ONLY`. Notion: `NOT_REQUIRED`.
- **PRODUCTION NOT AUTHORIZED. OPERATOR GO NOT ESTABLISHED.**

## 2026-11-06 — MCP session delete / active side-effect race audit

- Audited PR #497 at `c8d9e3d08bd410eb94305d1ce94d68f2225980ec`.
- Deterministic offline reproduction confirmed that `DELETE /mcp` removed a
  held session lock from the map, allowing operation B with the same ID to
  overlap operation A. The authorized HTTP gateway also reaches this path:
  API-key-authenticated DELETE clears the binding, and an authenticated POST
  can resolve the same ID using its supplied capability header.
- Proposed minimal fix: count holders and waiters; defer lock-map cleanup until
  the last operation leaves. Session deletion and authorization semantics are
  otherwise unchanged.
- Added deterministic handler and HTTP tests. Initial focused run against the
  unfixed transport failed on overlap; after the fix, serialization, session
  deletion, and MCP idempotency regression tests passed.
- Follow-up Draft PR: [#504](https://github.com/velantrian/Velantrim-ExoCortex-Titan/pull/504),
  code/test checkpoint `9f00f7aa1b472bf2431bd59b25bb99bbe54d3f5a`.
- Hosted CI at that exact code/test SHA: CI `42182682140` SUCCESS, Docker
  `42182682137` SUCCESS, Stage 9 `42182682105` SUCCESS, Stage 10 `42182682156`
  SUCCESS. The work-log-only follow-up commit records these results; it does not
  change the tested code or tests.
- No merge, runtime activation, expanded authority, or Canon change.
- Documentation impact: `GITHUB_ONLY`. Notion: `NOT_REQUIRED`.

## 2026-11-03 — Bilingual docs + status reconciliation

- Base: live `main@eb08e9392fe18025b562d66f118fb0d29fb3401c` (#482).
- Restored section/claim parity: `README.md` ↔ `README.ru.md`,
  `SYSTEM_OVERVIEW.en.md` ↔ `SYSTEM_OVERVIEW.md` (including LLM cancel ≠ timeout
  with `provider_outcome` on the English atlas).
- Refreshed `docs/ai/CURRENT_STATE.md` and `docs/project_status/FOR_AI.json` to the
  dated main head; Continuity canary SHA in `docs/state/project_state.json`
  intentionally unchanged (`39ba28db…`).
- Closed stale “draft” risk wording for merged #489/#495 salience and #490
  CoreMemoryBlocks cache publish-after-commit.
- Open residual at that reconciliation said #473 CONFLICTING; later live check
  (2026-11-04) shows #473 DRAFT/MERGEABLE and still not in main — see entry above.
- Documentation impact: `GITHUB_ONLY`. Notion: `NOT_REQUIRED` (status/language
  parity refresh; no architecture owner, runtime activation, or roadmap change).
- **PRODUCTION NOT AUTHORIZED. OPERATOR GO NOT ESTABLISHED.**

## 2026-11-03 — Salience ingest owner-scope audit guards

- Base: post-merge `main` after #489 salience history fix.
- Adds offline synthetic guards proving unscoped ingest cannot mix temporal
  history across callers, while lexical one-shot weights still apply.
- Documentation impact: `GITHUB_ONLY` (audit note + tests). No runtime owner,
  Canon, or activation change. Notion: `NOT_REQUIRED`.


## 2026-10-29 — Salience current streak and detector history · DRAFT

- Base: `main@f44216656673b2a49e64f8cc7c8bca6d32e44d3f`.
- Count the calendar streak ending on the current observation; historical best runs
  no longer grant the bonus after a gap. Each explicit detector owns its tracker.
- Independent A/B synthetic callers demonstrated false streak and return signals
  through the implicit singleton (3.2 vs 1.0 weight). Proposed follow-up hardening:
  the public helper without an explicit detector uses one-shot history;
  persistent temporal signals require a caller-owned detector. The explicit legacy
  process singleton remains opt-in and unsafe for independent owners.
- The ingest bridge has no proven scope and will not accumulate temporal salience
  without a later explicit injection; Velum itself is still process-wide.
- Nine regressions: unchanged baseline 2 failed / 7 passed; correction 9 passed.
  Related salience / experience-replay / decay smoke run: 31 passed locally.
- Contract, paired controls and remaining process-wide singleton / restart limitations:
  [`../SALIENCE_HISTORY_CONTRACT.md`](../SALIENCE_HISTORY_CONTRACT.md).
- Documentation impact: `GITHUB_ONLY`; focused correction of existing behavior, no
  new provider, memory subsystem, Canon admission or activation. Notion is `NOT_REQUIRED`.
- At initial head `a07d8e8941fc`, hosted CI/Docker/CodeQL/Stage 9/Stage 10:
  all success; CI pytest 4778 passed, 17 skipped, 1 xfailed. Follow-up changes
  require fresh exact-head CI and owner review. No production authorization.

## 2026-10-28 — Fixed-payload metadata probe hardening

- Base: `main@f44216656673b2a49e64f8cc7c8bca6d32e44d3f`.
- General `chat_complete` rejects metadata-only modes. `test_connection` owns
  the fixed synthetic probe; each provider adapter checks the payload before
  allowing `none`. Egress normalizes modes before applying the whitelist.
- Focused regressions cover all five providers, normalized mode variants,
  adapters, fixed-probe compatibility, and the missing-key failure path.
- Documentation impact: `GITHUB_ONLY`, enforcement of the existing metadata-only
  contract, with no new policy owner, provider, dependency or activation. Mock
  transport tests do not prove real provider delivery or browser/PWA coverage.
- Historical checkpoints below are preserved; review the actual PR head and CI
  for merge readiness.
- Hosted CI on the initial proposed head found a collection-time test-module
  reference surviving the core.* purge in earlier API tests. The probe fixture
  now patches the live PolicyKernel module. The same network_denied failure
  was reproduced with an isolated module-reload harness before the fixture fix;
  production enforcement is unchanged. Full CI on the revised head is required.

## 2026-09-23 — PR #461 R1 Validated admission boundary · MERGED

> **Reality status:** `MERGED / IMPLEMENTED ON main@c877f1e177dc21687884f73b378213fdd9ef1dbe / EXACT-HEAD PRE-MERGE CI GREEN / POST-MERGE CI NOT YET OBSERVED / PRODUCTION NOT AUTHORIZED / OPERATOR GO NOT ESTABLISHED`.

PR #461 (`fix(memory): close ungated Validated ESM admission (Titan R1)`) merged by squash from exact reviewed head `74c33795322f8279613c6ea912828cf46b5ff351`.

Closure:
- generic ESM transition cannot mint `Validated`;
- promotion helpers route the final hop through existing protected admission;
- direct `SQLiteGraphStore.update_state(..., "Validated")` fails closed before durable mutation;
- async wrapper inherits the guard;
- transitive AnyIO was updated 4.13.0 → 4.14.2 in `uv.lock` only;
- exact-head Full CI, Docker, CodeQL, Stage 9, Stage 10, CAS contention and aggregate merge evidence were SUCCESS before merge.

No runtime activation, Canon authority expansion, Operator GO or production authorization follows from this merge. Post-merge Actions on `c877f1e1…` must be recorded only when directly observed.

---
# 🧾 AI Engineering Work Log

Re-verify exact SHAs, PR state and workflow conclusions before continuing work.
Older detail remains traceable in Git history, merged PRs, issues, ADRs and dated checkpoints.

---

## 2026-09-12 — PH-2A post-merge truth closure

> **Reality status:** `MERGED / IMPLEMENTED / EVIDENCE-BACKED ON main@c7a34cce4c33 (#455) / DOCKER NAMED-VOLUME OBSERVED / ORIGINAL_STATE_ISOLATED=PASS / PRODUCTION NOT AUTHORIZED / OPERATOR GO NOT ESTABLISHED`.

Docs-only. #455 squash-merged as `c7a34cce4c33425b9e9423b5f8fdbfcb3e3aba1d`. This entry does **not** rewrite earlier draft/Ready journal records.

Historical note: final pre-merge aggregate at `77ccbfc6…` was cancelled; post-merge Full CI / Docker / CodeQL / aggregate at `c7a34cce…` = SUCCESS.

Does **not** authorize production or Operator GO. Does not start Doctor / Security Audit / Upgrade / TruthPolicy / Sandbox.

---

## 2026-09-09 — PH-2A R455 remediations on draft #455

> **Reality status:** `IMPLEMENTED ON READY BRANCH / FOCUSED-TESTED / DOCKER NAMED-VOLUME OBSERVED ON ACTIONS (run 34339429696) / ORIGINAL_STATE_ISOLATED=PASS / MERGE AUTHORIZED BY OPERATOR / NO PRODUCTION AUTHORITY`.
> Re-resolve the live PR head after any new push before treating this as evergreen.

Bounded remediations only on #455: `verify_archive` now fails without root `velantrim.db`; tar members are root-bounded before local and Docker extract; snapshots compare `PRAGMA user_version`; `docker-drill` is the production-profile named-volume proof. TestClient data-dir drill is unchanged and still required.

Does **not** enable TruthPolicy, Doctor, Security Audit, Upgrade, Sandbox, or production authorization.

CI follow-up on `81576ce`: restore override now resets `driver: local` (`driver: !reset null`) before `external`+`name`; synthetic drill `.env` no longer stores `VELANTRIM_API_KEY` (process env / compose interpolation only).

R455-05: after restore-boot `/health`, `docker-drill` inspects the named volume at `/app/data` and fails unless it is the requested restore volume and not the original (`ORIGINAL_STATE_ISOLATED`).

---

## 2026-09-09 — PH-2A hardened local backup / fresh-restore proof · DRAFT

> **Reality status:** `IMPLEMENTED ON DRAFT BRANCH / FOCUSED-TESTED / NO DOCKER VOLUME OBSERVATION IN THIS ENVIRONMENT / NO MERGE AUTHORITY / NO PRODUCTION AUTHORITY`.
> Re-resolve the live PR and exact head before treating this draft record as merged reality.

PH-2A only. The documented cold volume tar (`tar czf` of `velantrim_prod_data` after compose stop) had no restore-to-fresh recipe and no automated fail-loud parity proof. Underlying contract is the data directory tar, not a new recovery subsystem.

Change: complete §9 restore-to-fresh in `docs/operations/hardened-production-profile.md`; add `scripts/prod_volume_backup_restore.py` (same tar verify/restore, refuses non-empty target); add self-cleaning `tests/test_prod_volume_backup_restore.py` that seeds diverse Canon via `/facts` + notes + ingest, tars, restores into a new empty dir, boots, and compares facts / fact_versions / L0 provenance / AuditChain `memory_events`. `provenance_chains` was absent on this API path and is not claimed. Response audit remains unclaimed (`ENABLE_RESPONSE_AUDIT=0`). Docker CLI was unavailable in the implementing environment; compose volume wrapping is documented, not observed here.

Does **not** enable TruthPolicy, Doctor, Security Audit, Upgrade Preflight, Sandbox, or production authorization. Does **not** invent RTO/RPO.

Base: `4d6527ae5d25a7e70a5f88ed76f3ab3fe89ae09f` (`main` HEAD / #454). Open PRs at kickoff: none. Draft PR: #455. MERGE NOT AUTHORIZED.

---

## 2026-09-08 — Epistemic wording boundaries in FactsPack / ReasoningTrace · DRAFT

> **Reality status:** `IMPLEMENTED ON DRAFT BRANCH / FOCUSED-TESTED / UNWIRED FACTSPACK REMAINS DORMANT / NO RUNTIME WIRING / NO POLICY CHANGE / NO MERGE AUTHORITY / NO PRODUCTION AUTHORITY`.
> Re-resolve the live PR and exact head before treating this draft record as merged reality.

Bounded P2 wording fix. Dormant `FactsPack.to_llm_prompt_section()` labelled every admitted collection as `VERIFIED FACTS` and instructed the model to base answers only on "verified facts". CognitiveMode admission is not verification: Supported / Hypothesized / Observed must keep their epistemic status. Collection title is now admitted memory context; only Validated and ImmutableCore items may be described as verified.

ReasoningTrace / `server.py` Field descriptions no longer say traces show which facts "supported an answer". Wording now records presence in the answer path and states that trace membership alone does not prove semantic use or answer support. No field rename, schema, storage, or runtime behavior change.

Invariants preserved: RETRIEVAL ≠ EVIDENCE; MEMORY ADMISSION ≠ VERIFICATION; SUPPORTED ≠ VALIDATED; OBSERVED ≠ VERIFIED; HYPOTHESIZED ≠ VERIFIED; TRACE MEMBERSHIP ≠ SEMANTIC USE; SEMANTIC USE ≠ ANSWER SUPPORT.

Does **not** change TruthGate thresholds, evidence scoring, CognitiveMode membership, retrieval/RRF, Canon admission, write gate, ESM, Reader authority, or remote-egress leases. Does **not** wire FactsPack into runtime.

Base: `119c225a6cbb4a929c7f0d7a3e12db174420db06` (`main` HEAD at handoff). Stale branch `fix/epistemic-memory-boundaries` was behind main with no unique fix commits and was not reused.

Local focused evidence: `python3 -m pytest tests/test_truth_kernel.py` → 82 passed; FactsPack A–G plus remote-egress sanitizer consistency passed; `ruff`/`mypy` clean on the Python files this change owns.

GitHub PR: #450 (DRAFT). Notion record: `Titan epistemic memory prompt boundaries — FactsPack / ReasoningTrace wording · 2026-09-08`. Synchronization: `SYNCED` (read-back 2026-09-08). Merge is **not** authorized.

---

## 2026-09-06 — Orientation-pack lifecycle reconcile · DOCS ONLY

> **Reality status:** `DOCUMENTATION RECONCILE / NO RUNTIME CHANGE / NO AUTHORITY CHANGE`.
> Live checkpoint at write time: `main@635d0d6c725db0c7a7df8cfb3ce059c0500a418f`. Re-query GitHub before treating that SHA as evergreen.

Closed documentation false-currents that disagreed with live GitHub:

- `#347` / `#349` are CLOSED / MERGED; `KNOWN_RISKS.md` and `AUDIT_AND_FUTURE_WORK.md` T-FW-001 no longer say OPEN/DRAFT.
- Typed Evidence Reference #355 is MERGED and remains `CONTRACT-ONLY / UNWIRED`.
- Stage 11 / Titan V1 closure PR #372 is on `main`; productization status is `TITAN_V1_DONE` and still ≠ production authorization.
- `CURRENT_STATE.md` / `COMPONENT_MAP.md` / `FOR_AI.json` no longer claim `8ed2fb60…` or `bd1ccb4e…` as the current head.
- `docs/state/project_state.json` Continuity canary SHA roles were **not** rewritten.

Issue #432 remains OPEN. #435/#436 prove bounded later-task reopen capability, not automatic later-task policy. Open Dependabot PRs `#444`/`#415` are maintenance, not an engineering lane.

GitHub PR: #446. Notion hub `Velantrim Titan 9.0` (`398ac84d-0547-81fe-8ca5-d0d2727d1961`)
updated and read back on 2026-09-06. Synchronization: `SYNCED`.

This entry does not admit Phase 3B, Evidence Admission, Operator GO, or runtime enablement.

---

## 2026-08-20 — Typed Evidence Reference v1 · HISTORICAL HARDENING NOTE

> **Current lifecycle:** PR #355 `MERGED` · `CONTRACT-ONLY / LOCAL VALIDATION ONLY / UNWIRED / NOT ENABLED / NO RUNTIME AUTHORITY / NO PRODUCTION AUTHORITY`.
> The `DRAFT` wording below is historical. See `docs/ai/PR355_POSTMERGE_CLOSURE.md`.

This current hardening checkpoint accepts only one canonical EvidenceReference span and
captured-at representation, rejects malformed mapping keys and reference elements through
controlled contract errors, and structurally validates local outcomes/receipts. The receipt
contains no independence result. `validated_reference_count` is diagnostic local validation
cardinality only; it is not evidence sufficiency and has no runtime consumer.

No EvidenceAdmissionDecision, target evidence adapter, policy snapshot, OBSERVE/VERIFY/ENFORCE
runtime mode, TruthGate/WriteGate/PromotionGateway integration, persistence, migration, route,
worker, telemetry pipeline, runtime activation or authority is created here. Validation is not
admission; a receipt is not authority or truth; Titan remains a local resolver/prototype rather
than an evidence sovereign.

---

## 2026-08-19 — Typed Evidence Reference v1 · DRAFT CONTRACT-ONLY IMPLEMENTATION

> **Reality status:** `PROPOSED / IMPLEMENTED ON DRAFT BRANCH / FOCUSED-TESTED / UNWIRED / NOT ENABLED / NO RUNTIME AUTHORITY`.
> Re-resolve the live PR and exact head before treating this draft record as merged reality.

The first bounded increment adds `core/evidence_reference.py` and
`core/evidence_registry.py`, plus a focused test suite and ADR. It defines immutable,
versioned source/fragment/lineage references, strict local validation and deterministic,
content-minimized validation receipts. The in-memory registry is a Python prototype only.

Historical review of the first draft found and removed a self-grant surface:
`EvidenceReference.independence_class` was producer-controlled and affected an effective
lineage count. That early registry-owned classification idea is **superseded by the current
contract truth above**: v1 records no independence result because local validation does not
own that semantic. The corrected reference contains no independence classification.
Conflicting payloads that reuse one `reference_id` fail closed, and validation is ordered
deterministically. No same-lineage or effective-independence policy is implemented here.

It does **not** alter `TruthGate` thresholds or outcomes, `metadata.evidence_refs`,
canonical promotion/CAS, SQLite schema, source ingestion, network/provider behavior,
runtime wiring, feature flags, Operator GO, runtime authority or production authority.
The existing `EvidenceItem` scoring model remains its own owner. A future admission must
separately decide persistence, observe/enforce modes, receipt attachment and producer
migration; no historical fact is auto-converted or reclassified by this draft.

Focused local evidence after this correction: 25 contract tests passed; the combined
EvidenceReference/Evidence authenticity/TruthGate suite passed 55 tests; repository-wide
Ruff and Mypy passed for all 332 `core/` source files. Repository guard checks for
branding, tracked artifacts, project state and KB graph integrity also passed.

The local Python 3.12 full-suite characterization was not green: after excluding one
separately reproduced baseline failure, it completed with 4 failed, 4,323 passed,
17 skipped, 1 deselected and 1 xfailed. The excluded failure and all four completed-run
failures were each reproduced with the same environment against unchanged
`main@588ffe61`; none touches the EvidenceReference files or behavior. This is bounded
baseline/environment evidence, not a waiver. The earlier GitHub checks belong to an
ancestor head.

The corrected code checkpoint
`8a1b3aab56c2aeaa5050872b660aed6fc9df40db` then passed GitHub Main CI #1325,
Docker #872 and CodeQL #164. Aggregate evaluator run 32232797602 completed successfully;
the combined context remains `PENDING` while PR #355 remains a DRAFT. A dedicated Notion
record, `Titan Typed Evidence Reference v1 — Trusted Independence Contract · 2026-08-19`
(`3c1ac84d-0547-811f-8f81-ff62f45b659d`), was created under the Titan hub and verified by
read-back. Fresh CI on the final documentation-sync head and review remain required; no
merge, runtime enablement or authority follows from this synchronization.

---

## 2026-08-16 — #249 hosted CAS characterization · ENGINEERING CHARACTERIZATION COMPLETE

> **Live-state rule:** re-check Issue #249 and current `main` before acting. This dated
> record freezes the engineering classification proven by PR #346; it does not make a
> dated OPEN/CLOSED issue literal evergreen.

```text
characterization issue:            #249 · RE-VERIFY LIVE LIFECYCLE
implementation / evidence PR:      #346 · MERGED
exact accepted PR head:            26fc2e6f8f7712740394d305f79596801eed4045
protected squash merge/checkpoint: fa09bc128b7be2f05fd46a8bd374ebf68ae7f62d
merge parent:                      6120fdbb386a6b90391e05398c19d56e1f576339
merge signature:                   VERIFIED / valid
classification:                    TEST HARNESS SCOPE DEFECT / HISTORICAL RUNNER SENSITIVITY
product CAS defect:                NOT CONFIRMED
separate bootstrap residual:       #347 · OPEN · RE-VERIFY LIVE
production CAS code changed:       NO
runtime / authority changed:       NO
Phase 3B:                          NOT ADMITTED / NOT STARTED
```

### What the hosted evidence established

The historical #249 failure was a `BrokenBarrierError` in the old blind pre-CAS barrier.
PR #250 had already replaced that barrier with stage-aware diagnostics, but local repeated
passes alone were not closure-grade evidence for GitHub-hosted scheduling. PR #346 added
a repeatable hosted matrix for the exact current `[25]` projection-outbox contention test.

The first hosted diagnostic run (`31958543077`) did **not** show a two-winner or duplicate-
intent CAS failure. Instead, three of four independent jobs failed before the CAS gate was
released with `sqlite3.OperationalError: database schema has changed`; stage evidence was
25/25 workers started, 24/25 pre-CAS reached and 0/25 CAS returned. Fresh inspection showed
that the test created 25 fresh `SQLiteGraphStore` instances whose per-instance lazy schema
bootstrap could race before the intended promotion contention. That distinct storage /
lifecycle question is now isolated as Issue #347 rather than hidden inside #249.

The #249 harness was then narrowed to its actual causal question: every contender store is
made schema-ready sequentially before the synchronized real `validate_and_promote()` /
`_promote_to_validated_cas()` race. No product CAS implementation, retry policy, SQLite
timeout, WAL mode, backend or schema was changed.

### Accepted exact-head evidence

```text
hosted CAS characterization #4: 31959073081 · SUCCESS
  Python 3.11 × 2 shards + Python 3.12 × 2 shards
  25/25 repetitions per job = 100/100 exact hosted invariant executions
Full CI #1288:                  31959073075 · SUCCESS
CodeQL #126:                    31959073069 · SUCCESS
post-Ready aggregate #1565:     31959620687 · SUCCESS
Docker:                         NOT SPAWNED · no Docker success claimed
submitted reviews:              0
unresolved review threads:      0
```

### Protected-merge evidence on `main@fa09bc128…`

```text
hosted CAS characterization #5: 31959660584 · SUCCESS
  4/4 required jobs = another 100/100 exact hosted invariant executions
Full CI #1289:                  31959660561 · SUCCESS
CodeQL #127:                    31959660558 · SUCCESS
post-merge aggregate #1568:     31959660557 · SUCCESS
Docker:                         NOT SPAWNED on the #346 exact-main path
```

Every passing exact `[25]` execution retains the product invariants: exactly one winner,
exactly one projection-outbox intent, final `Validated` state, canonical-version binding,
idempotent post-race retry with no second intent, and `PRAGMA integrity_check = ok`.

The evidence therefore supports **TEST HARNESS SCOPE DEFECT / HISTORICAL RUNNER
SENSITIVITY; PRODUCT CAS DEFECT NOT CONFIRMED**. It does **not** prove unlimited SQLite
concurrency, arbitrary multiprocess safety, or that the fresh-store bootstrap residual is
closed. Issue #347 owns that separate P1 characterization.

### Authority boundary unchanged

```text
Continuity:             12/12
project-state schema:   v7
runtime enabled:        false
Operator GO:            false
runtime authority:      false
production authority:   false
Canon:                  local
remote Canon:           forbidden
Phase 3B:               NOT ADMITTED / NOT STARTED
```

---

## 2026-08-16 — #343 post-hardening current-truth convergence · FINAL RECONCILIATION RECORD

> **Live-state rule:** this dated record does not encode the current open/closed state of
> Issue #343. Re-check the live GitHub issue before acting. The block below records the
> verified #344 reconciliation evidence and removes lifecycle-sensitive wording that became
> stale after post-merge closure/reopen activity.

```text
tracking issue:                    #343 · RE-VERIFY LIVE LIFECYCLE
reconciliation base:               8ed2fb60c1edaa96d9af9955184c4abc31ef8500
original reconciliation PR:        #344 · MERGED
#344 exact accepted head:          59d1074f913be4b65d212d7480a0acdf20b28829
#344 protected squash merge/main:  62ab18eb199c90b04401f6da478d5f833e3771f3
#344 post-merge Full CI:           #1282 · 31942430316 · SUCCESS
#344 post-merge CodeQL:            #120  · 31942430394 · SUCCESS
#344 post-merge aggregate:         #1549 · 31942430354 · SUCCESS
#344 Docker:                       NOT SPAWNED · no Docker success claimed
CSM Stage C issue / PR:            #333 CLOSED / #335 MERGED
CSM Stage C merge:                 b4c6f0c16ef9920607d95e590a75df8176d92d71
multilingual lifecycle issue / PR: #340 CLOSED / #341 MERGED
multilingual merge checkpoint:     8ed2fb60c1edaa96d9af9955184c4abc31ef8500
documentation class:               GITHUB_AND_NOTION
project-state schema:              v7 · UNCHANGED
runtime enabled:                   false
Operator GO:                       false
runtime authority:                 false
production authority:              false
Phase 3B:                          NOT ADMITTED / NOT STARTED
```

Fresh reconciliation originally confirmed that implementation closure had advanced beyond
public AI context. PR #344 corrected the mandatory current-state surfaces for protected-
merged CSM Stage C (#335) and multilingual retrieval lifecycle hardening (#341) without
changing runtime behavior or authority.

A post-closure independent audit then found a smaller residual in this same top work-log
block: it still labelled #343 `OPEN / IN PROGRESS`, called the #341 merge checkpoint
`current main`, and left the documentation-drift row open after #344 had already merged.
The audit's proposed patch also referred to aggregate #1548 as post-merge evidence; live
GitHub verification shows #1548 is the successful post-Ready **pre-merge** aggregate on
PR head `59d1074f…`, while #1549 / `31942430354` is the true successful post-merge
aggregate on `main@62ab18eb…`.

This final reconciliation record therefore uses lifecycle-stable wording: the live issue
state is resolved from GitHub, historical merge checkpoints are labelled as checkpoints,
and exact #344 post-merge evidence is bound to the merged main SHA. No Python runtime,
project-state schema, feature flag, Canon, Truth, Policy, CSM behavior, retrieval behavior,
or activation posture changes in this correction.

### CSM Stage C factual closure

PR #335 final accepted head `2be69dc8c9007dd3fd7d9eae998e137095f1d4a1` protected-squash-merged as
`b4c6f0c16ef9920607d95e590a75df8176d92d71`.

```text
exact-head Full CI:        #1273 · 31927808211 · SUCCESS
exact-head Docker:         #855  · 31927808219 · SUCCESS
exact-head CodeQL:         #111  · 31927808241 · SUCCESS
READY aggregate:           #1519 · 31928109777 · SUCCESS
post-merge Full CI:        #1274 · 31928517680 · SUCCESS
post-merge Docker:         #856  · 31928517601 · SUCCESS
post-merge CodeQL:         #112  · 31928517705 · SUCCESS
post-merge aggregate:      #1520 · 31928517687 · SUCCESS
unresolved review threads: 0
```

Current factual Stage C status at the #344 reconciliation checkpoint is:

`IMPLEMENTED · TESTED · PROTECTED-MERGED · POST-MERGE VERIFIED · UNWIRED · NOT ENABLED · NON-CANONICAL`.

CSM remains `DERIVED · REBUILDABLE · REPOSITORY-SCOPED · SNAPSHOT-BOUND`. No Stage D,
runtime route, startup hook, worker, watcher, daemon, MCP adapter, Canon/Truth/Policy owner
or production authority follows from #335.

### Multilingual retrieval patch lifecycle closure

PR #341 final head `848f8c694cc6d884be6a1aa7f5d97d33879450c9` protected-squash-merged as
checkpoint `8ed2fb60c1edaa96d9af9955184c4abc31ef8500`; PR #344 later advanced main to
`62ab18eb199c90b04401f6da478d5f833e3771f3`.

```text
exact-head Full CI:        #1276 · SUCCESS
exact-head Docker:         #858  · SUCCESS
exact-head CodeQL:         #114  · SUCCESS
READY aggregate:           #1532 · SUCCESS
post-merge Full CI:        #1277 · SUCCESS
post-merge Docker:         #859  · SUCCESS
post-merge CodeQL:         #115  · SUCCESS
post-merge aggregate:      #1533 · SUCCESS
submitted reviews:         0
unresolved review threads: 0
```

The existing multilingual patch is idempotent/reversible with exact original identity
restoration, external-replacement non-clobbering and safe stale-ownership cleanup. The
final test-only repair resolved intentionally re-imported `core.*` modules at execution
time; production retrieval semantics were not weakened or altered to make CI green.

### Previous findings reconciliation matrix

| Finding | Current status | Evidence / boundary |
|---|---|---|
| Query read-side purity | **CLOSED** | #331 / #342; query path must not initialize DDL-capable causal schema |
| `/query/roles` LLM provenance | **CLOSED** | #332 / #334; deterministic fallback cannot masquerade as LLM success |
| IndexCoordinator ↔ NGram API contract | **CLOSED** | #336 / #337; real public NGram API + degraded health semantics |
| `storage_info()` stale lifecycle cache | **CLOSED** | #338 / #339; reset clears cached backend metadata |
| multilingual wrapper lifecycle | **CLOSED** | #340 / #341; merge checkpoint `8ed2fb60…` |
| CSM Stage C scanner | **IMPLEMENTED / TESTED / MERGED / UNWIRED / NON-CANONICAL** | #333 / #335; merge `b4c6f0c…` |
| AI-context documentation drift | **RECONCILED** | #343 / #344; live issue lifecycle must be re-verified before action |
| CAS contention characterization | **CHARACTERIZED / HARNESS SCOPE DEFECT** | #249 / #346; product CAS defect not confirmed; separate fresh-store bootstrap residual is #347 |
| independent approval | **KNOWN GOVERNANCE RISK / ACTIVATION PREREQUISITE** | solo ruleset currently requires 0 approvals; green CI is not independent review |
| production-scale evidence | **OPEN** | SLO/recovery/backup-restore/security/real production evidence not established |
| warning/deprecation debt | **P2 / CHARACTERIZE LATER** | separate bounded matrix required; not mixed into #343 |

This matrix is status reconciliation, not a claim that an omitted historical finding is
resolved. Any older finding outside this bounded inventory must be rechecked before it is
used as current truth.

### Why `project_state.json` is intentionally unchanged

`docs/state/project_state.json` schema v7 is a governed machine record whose repository
SHA fields are explicitly bound to the Continuity bounded-observation canary checkpoint.
Neither #335, #341, #344 nor this work-log correction changes Continuity completion,
schema, current enablement, Operator GO, runtime authority, production authority or the
canary semantics represented there. Changing that file merely to mirror the latest
documentation SHA would therefore create a false semantic mutation.

### Risk surface intentionally unchanged

`docs/ai/KNOWN_RISKS.md` already states the current #249 characterization, solo-governance
risk, no current Operator GO, production-readiness gap and other durable residuals. The
transient public-documentation drift is a current-truth reconciliation concern rather than
a new long-lived runtime risk entry.

---

## 2026-08-15 — #53 Phase 3A embedding-space identity · IMPLEMENTED_BOUNDED / POST-MERGE VERIFIED

```text
admission / closure issue:        #327
implementation PR:                #328 · MERGED
final accepted PR head:           96f4aad2ae4a65203cc133dbe2af40ed869c99e8
protected squash merge/main:      4932727c348ec967564d8babf80e25ca82bce8be
implementation parent:            86ed963d2d31b9da174c88f0cf05cc27faced2b9
merge signature:                  VERIFIED / valid
exact-head Full CI:               #1210 · 31882948349 · SUCCESS
exact-head Docker:                #799  · 31882948356 · SUCCESS
exact-head CodeQL:                #48   · 31882948357 · SUCCESS
READY aggregate:                  #1315 · 31883253917 · SUCCESS
post-merge Full CI:               #1211 · 31883324866 · SUCCESS
post-merge Docker:                #800  · 31883324890 · SUCCESS
post-merge CodeQL:                #49   · 31883324957 · SUCCESS
post-merge aggregate:             #1316 · 31883324900 · SUCCESS
submitted reviews:                0
review threads:                   0
PR comments:                      0
Continuity:                       12/12
schema:                           v7
runtime enabled:                  false
Operator GO:                      false
runtime authority:                false
production authority:             false
Canon:                            local
remote Canon:                     forbidden
```

Fresh live admission under parent #53 confirmed that Titan already had an embedding
registry, persistent vector store, rebuildable projection contract and legacy on-demand
DenseRetriever. The real gap was not missing embeddings but missing complete semantic-space
identity across those owners.

Phase 3A evolved the existing `core/embedding_registry.py` instead of creating a second
registry/store. `EmbeddingSpaceDescriptor` binds provider, model, model revision, dimension,
normalization, pooling, distance metric, chunker version and preprocessing version.
Canonical JSON + SHA-256 produces deterministic `embedding-space-v1:<digest>` identity;
equal dimensions alone never imply compatibility.

The existing projection/storage TEXT identity axis is reused, so project schema remains
v7. Historical plain-model rows lack complete typed metadata and fail closed to lexical
fallback rather than being auto-reused.

A separate correctness trap was closed in `DenseRetriever.retrieve()`: the complete
candidate batch is dimension-validated against the query before any similarity
multiplication. Python `zip()` can therefore no longer silently truncate unequal vectors
and yield a dense score.

Focused Phase 3A tests prove all nine identity axes, deterministic hashing,
same-dimension incompatibility, existing storage reuse, legacy fail-close, erasure
preservation, pre-score mismatch rejection and normal equal-dimension scoring. Full CI
also passed blocking mypy, full pytest, coverage ratchet ≥74%, dependency audit,
reproducible wheel, deterministic SBOM and architecture/project-state/KB guards.

The implementation is deliberately **UNWIRED / NOT ENABLED**. It did not change
`pipeline.py`, activate persistent projection, invoke/probe providers, enable network or
remote embeddings, add background indexing, mutate Canon/ESM, grant Operator GO, runtime
authority or production authority. No semantic retrieval-quality claim is made.

The existing Notion `Velantrim Titan 9.0` page was synchronized to the final PR candidate
and read back before Ready. After implementation merge, Issue #327 was temporarily reopened
so documentation/Notion lifecycle could be reconciled before final `CLOSED_COMPLETED`.

---

## 2026-08-14 — #52 C8 closed → C9 World Skills admission · IN PROGRESS

```text
C8 protected squash main:         1909e3f10330c4032641970ad0934a67649681e3
C8 signature:                     VERIFIED / valid
C8 post-merge Full CI:            #1170 · 31829982550 · SUCCESS
C8 post-merge Docker:             #769 · 31829982337 · SUCCESS
C8 post-merge CodeQL:             #8 · 31829982439 · SUCCESS
C8 post-merge aggregate:          #1171 · 31829982414 · SUCCESS
C9 tracking PR:                   #320 · DRAFT
C9 branch:                        agent/issue-52-world-skills-admission
C9 base:                          1909e3f10330c4032641970ad0934a67649681e3
C9 exact candidate head:          RESOLVE LIVE — changes still under review
C9 Notion DRAFT/read-back:        SYNCED
parent #52:                       OPEN
Continuity:                       12/12
schema:                           v7
runtime enabled:                  false
Operator GO:                      false
runtime authority:                false
production authority:             false
Canon:                            local
remote Canon:                     forbidden
```

Fresh #52 audit after C8 confirmed that World Skills remained a real current residual,
not stale issue prose. `core/world_skills_ingest.py` directly called
`promote_to_validated()` for curated rows; the parser did not expose the complete #52
provenance/risk/review metadata contract; the focused ingest test explicitly expected
legacy rows to auto-validate; and the promotion ownership inventory already documented the
route as a `KNOWN_EXCEPTION` requiring separate convergence.

C9 is therefore bounded to that exception. The candidate does **not** weaken TruthGate or
create a second Canon owner. It introduces explicit candidate metadata:

```text
truth_status
source_refs
confidence
risk_domain
limitations
review_status
reviewer
reviewed_at
```

Legacy rows receive safe non-claims and remain quarantined. The proposed admission chain is:

```text
Draft
→ Quarantine
→ Provenance Check
→ Domain Review
→ existing TruthGate precheck
→ legal ESM ladder to Supported
→ existing PromotionGateway
→ existing validate_and_promote()
→ TruthGate recheck + CAS
→ Validated / local Canon
```

A high-risk candidate selects the existing `PRECISION` mode; ordinary explicit risk uses
existing `BALANCED`. Numerical truth/evidence thresholds remain entirely TruthGate-owned.
Candidate and pack SHA-256 identifiers provide deterministic replay/content binding, not
cryptographic reviewer authentication.

Focused candidate tests cover legacy quarantine, successful reviewed low-risk admission,
high-risk TruthGate rejection, self-review rejection and order-independent/content-bound
pack identity. `tests/test_promotion_ownership_guard.py` removes World Skills from the
reviewed direct-promotion allowlist, so a reintroduced business-level bypass fails CI.

C9 also reconciles the promotion ownership inventory, the World Skills authoring/source
rules, ADR and operator documentation. The existing Notion `Velantrim Titan 9.0` page has
a C9 DRAFT checkpoint and was read back. No FINAL/merge claim is made yet: exact-head Full
CI, Docker, CodeQL, review/race audit, Ready aggregate, protected merge, post-merge evidence
and FINAL GitHub/Notion reconciliation remain required.

---

## 2026-08-13 — Phase 2A capability registry · FINAL / POST-MERGE VERIFIED

```text
implementation main:             c1fa13cf8fe6bf82d99dfb507beeac2c1c8f7aca
documentation closure main:      840b5aa231fe7d8cc0383c072ad953ca9bf4f46a
main signature:                   VERIFIED / valid
#50:                              CLOSED_COMPLETED · final REAL_GAP=0
#53:                              OPEN
#299:                             CLOSED_COMPLETED
#300:                             MERGED
#301:                             MERGED
#300 final tested head:           f0b893bac1b6fe1f58a71c70ac631f3c14becb59
#300 protected squash merge:      c1fa13cf8fe6bf82d99dfb507beeac2c1c8f7aca
#301 exact docs head:             b1376ac74c713773fa1fd6fd723bb05d53490bd1
#301 protected squash merge:      840b5aa231fe7d8cc0383c072ad953ca9bf4f46a
pre-merge Full CI:                #1105 · 31735939941 · SUCCESS
pre-merge Docker:                 #723 · 31735939929 · SUCCESS
READY aggregate:                  #981 · 31736858130 · SUCCESS
post-merge Full CI:               #1106 · 31736925690 · SUCCESS
post-merge Docker:                #724 · 31736925695 · SUCCESS
post-merge aggregate:             #982 · 31736925705 · SUCCESS
#301 exact-head Full CI:          #1107 · 31737790013 · SUCCESS
#301 READY aggregate:             #987 · 31738384462 · SUCCESS
#301 post-merge Full CI:          #1108 · 31738432888 · SUCCESS
#301 post-merge aggregate:        #988 · SUCCESS
Codex review:                     NOT RUN — USAGE LIMIT
independent formal approval:      NONE / NOT CLAIMED
Continuity:                       12/12
schema:                           v7
runtime enabled:                  false
Operator GO:                      false
runtime authority:                false
production authority:             false
```

Phase 2A was admitted through #299 after the #297/#298 foundation and public-truth closure.
It is implemented and protected-merged through #300, with the public documentation closure
completed through #301 and tracking issue #299 subsequently closed as `CLOSED_COMPLETED`.
The registry remains deliberately **UNWIRED / NOT ENABLED**. No provider/model/network call
path was activated.

### Implemented bounded owner

`core/capability_registry.py` now provides a process-local metadata contract for:

- stable `ProviderDescriptor` and `CapabilityDescriptor` identity;
- capability-specific declared `data_mode`;
- explicit `ProviderHealth` states: UNKNOWN / HEALTHY / DEGRADED / UNAVAILABLE;
- deterministic candidate selection/no-selection;
- separate health and policy/selection reason codes;
- trace-ready selection metadata without TRACE persistence.

The existing process-wide `PolicyKernel` remains the sole permission owner. Production
`CapabilityRegistry()` has no policy/leaser injection parameter and always resolves the
owner through `get_policy_kernel()`. Every HEALTHY/DEGRADED candidate must receive an
existing PolicyKernel lease; explicit preference and `auto` cannot reinterpret a denial.

### Authority-bypass hardening

Self-review found an early constructor-injection surface that would have allowed a future
caller to substitute an arbitrary leaser. That was treated as a blocking authority defect
and removed before Ready. Tests patch `get_policy_kernel()` only inside the test process;
there is no production alternate-policy extension point.

Additional fail-closed boundaries include malformed typed metadata, remote provider
metadata that hides network requirements, unknown/unavailable health, PolicyKernel
exceptions and mixed policy snapshot/version values during one selection pass.

### Review and governance evidence

A Codex review request on ancestor head `009e5fbc11b03fd4033c939ae04ff0a8835e797b`
returned `NOT RUN — USAGE LIMIT`. This is neither approval nor a finding. The active solo
ruleset requires zero approving reviews, review-thread resolution and the
`Titan aggregate merge evidence` status check; no independent review is claimed.

The first Ready aggregate (#980) failed only because the PR-body Notion lifecycle token did
not use the validator's accepted `SYNCED` value. The existing Notion page had already been
updated and read back. PR metadata was corrected without changing the exact head; fresh
Ready aggregate #981 then succeeded.

### Documentation closure

The implementation merge left review-stage language in public AI context files. Docs-only
PR #301 reconciled those truth surfaces without touching `core/**` or changing Phase 2A
behavior. It protected-merged as
`840b5aa231fe7d8cc0383c072ad953ca9bf4f46a`; its exact-head Full CI #1107 and Ready
aggregate #987 succeeded, followed by post-merge Full CI #1108 and aggregate #988. No
Docker run was spawned for docs-only #301, so no Docker success is claimed for it. The
existing `Velantrim Titan 9.0` page was synchronized/read back, and issue #299 was then
closed with state reason `completed`.

---

## 2026-08-13 — #297 / #298 foundation closure · FINAL

```text
#297 hardening merge:            c96b734b94f30e1d96e8bcb992dec429bda5c8fd
#297 review threads:             13/13 RESOLVED
#297 READY aggregate:            #914 · 31725868065 · SUCCESS
#297 post-merge Full CI:         #1085 · 31725945373 · SUCCESS
#297 post-merge Docker:          #705 · 31725945362 · SUCCESS
#298 truth reconciliation merge: 51058f2d5662edfdb91b037a46dce9297c441a1b
#298 exact-head Full CI:         #1086 · 31729146690 · SUCCESS
#298 READY aggregate:            #920 · 31729778909 · SUCCESS
#298 post-merge Full CI:         #1087 · 31729908579 · SUCCESS
#298 post-merge aggregate:       #921 · 31729908264 · SUCCESS
```

---

## Stable authority boundary

```text
Continuity:             12/12
schema:                 v7
runtime enabled:        false
Operator GO:            false
runtime authority:      false
production authority:   false
Canon:                  local
remote Canon:           forbidden
Phase 3B:               NOT ADMITTED / NOT STARTED
```

Phase 2A and #52 hardening do not authorize embeddings/vector execution, reranker/LLM
execution, ADAO, ARM-04, provider probing/invocation, remote consent implementation,
network activation, runtime route replacement, runtime enablement, Continuity 13/12 or
schema v8.

Phase 3A adds a tested embedding-space identity / dimension-safety contract only. It does
not authorize persistent projection live retrieval, embedding provider execution,
background semantic indexing, semantic-quality claims or Phase 3B.

Phase 2A closure sequence completed:

```text
#301 exact-head CI SUCCESS
→ same-page Notion sync + read-back
→ Ready aggregate #987 SUCCESS
→ protected docs merge 840b5aa231fe7d8cc0383c072ad953ca9bf4f46a
→ post-merge Full CI #1108 SUCCESS
→ post-merge aggregate #988 SUCCESS
→ FINAL Notion read-back
→ #299 CLOSED_COMPLETED
```

CSM Stage C adds a tested structural scanner lifecycle only. It remains unwired,
not enabled and non-canonical. PR #341 hardens only the ownership lifecycle of the existing
multilingual retrieval wrapper. Neither grants runtime or production authority.


## 2026-10-18 — PR #474 local manifest review

Reviewed the unwired local World Skills resolver, fixed-source/hash/span validation, revocation handling and the distinction between reference resolution and unverified review attestation. Added a public technical boundary and component route. Focused resolver/MemoryOps tests: 16 passed locally. Runtime wiring, authenticated owner identity, Canon admission and action authority remain absent. Documentation impact: GITHUB_ONLY; no architecture/owner or runtime authorization change. Exact published-head CI remains the merge gate.

## 2026-10-29 — proposed CoreMemoryBlocks commit-before-publication fix

Base: `f44216656673b2a49e64f8cc7c8bca6d32e44d3f`. Documentation impact: `GITHUB_ONLY`; Notion synchronization: `NOT_REQUIRED` (focused failure-consistency repair, no authority/wiring/roadmap change).

Changed `CoreMemoryBlocks.update()` to publish RAM only after SQLite commit. Regression coverage: rejected existing/custom block writes with successful retry; failed connection; failed commit. Four regressions fail on unmodified base; corrected branch runs 41/41 including the existing sleep-time-worker suite. Command: `python -m pytest tests/test_core_blocks_failed_commit.py tests/test_sleep_time_worker.py -q -o addopts=''` with pytest-asyncio installed. No live LLM calls or CI/full-suite claim. Existing opt-in/disabled runtime and admission boundaries remain as documented.

## 2026-10-30 — independent PR #490 review and default-initialization fix

Incoming head: `ef248811373acaf04afb6b5d157d26a6a6ab73a3`; base: `f44216656673b2a49e64f8cc7c8bca6d32e44d3f`. The four original negative cases independently fail on the base and pass on the incoming head. All 41 focused tests pass in an isolated module run. Direct fault probes additionally cover real `SQLITE_BUSY`, a deferred-constraint failure during actual commit (including rollback of trigger side effects), and connection failure; `get()`, cache, timestamps, context, fresh-instance reads and successful retries agree.

Deterministic concurrency probes found a separate pre-existing data-loss defect: a delayed constructor can seed a default over a goal already committed by another instance. Added `test_concurrent_default_initialization_preserves_committed_value`; it fails on the incoming head. Fixed `_load()` with conditional insert-if-absent default creation and transactional readback, preserving no-write reconstruction when defaults are present. Explicit updates, authority and activation settings are unchanged. The focused suite is now 42 PASS. Local runs used `--noconftest` with Python 3.12.14, pytest 9.1.1 and the unchanged upstream pytest-asyncio 1.4.0 plugin; they do not claim the repository-wide autouse fixtures or full suite were executed locally.

Incoming-head hosted evidence (the merge and head trees are identical):

| Workflow | Run | Verified result and scope |
|---|---|---|
| CI — Velantrim Titan 9.0 | [40965646082](https://github.com/velantrian/Velantrim-ExoCortex-Titan/actions/runs/40965646082) | 4773 passed, 17 skipped, 1 xfailed; all four new and 37 existing focused cases executed. Lint/type/guard jobs succeeded. |
| Docker | [40965646056](https://github.com/velantrian/Velantrim-ExoCortex-Titan/actions/runs/40965646056) | Build and runtime hardening checks succeeded. |
| CodeQL | [40965646214](https://github.com/velantrian/Velantrim-ExoCortex-Titan/actions/runs/40965646214) | Python analysis succeeded; not a transactional/concurrency proof. |
| Stage 9 | [40965646066](https://github.com/velantrian/Velantrim-ExoCortex-Titan/actions/runs/40965646066) | Browser acceptance PASS, with LLM and Sleep Worker disabled. |
| Stage 10 | [40965646010](https://github.com/velantrian/Velantrim-ExoCortex-Titan/actions/runs/40965646010) | Bounded pilot PASS, with LLM and Sleep Worker disabled; no production authorization. |

The above runs precede this follow-up; resolve its hosted checks separately. Remaining reproduced limits are recorded in `KNOWN_RISKS.md`: publication-order races, stale existing instances, concurrent context iteration and retries without CAS. They do not negate the sequential failed-write repair, and no broader coherence guarantee is introduced. Documentation impact: `GITHUB_ONLY`; Notion synchronization: `NOT_REQUIRED` (focused consistency fix and evidence, no deeper architecture or roadmap change). Keep PR #490 Draft; no automatic merge or runtime activation.

Additional fault probes on the changed initialization path also passed: a real SQLite trigger abort on the second default insert, and a deferred foreign-key failure at commit. Both rolled back pending defaults and trigger side effects, left the failed constructor cache unpublished, preserved a pre-existing accepted goal and its timestamp, and allowed a later constructor retry. These probes are separate from the 42-case pytest result.


## 2026-11-08 — FactsPack keeps distinct records; Observer reports unavailable checks

## 2026-11-17 — Observer regression isolation

Use the live Observer module in all availability regressions. The full suite reloads core modules; an early imported observe function can retain stale globals and miss a monkeypatch on the live private check. This is fixed in the lowest owning PR #509 before #521/#522 are synchronized. No production behavior change.

## 2026-11-16 — PR #509 synchronized with merged evidence labels

Merged main `485c4b0906ec35829ff7231c6276bf7d817f096f` into this PR without rewriting its history. Preserved the #515 evidence-label implementation and tests. Resolved documentation conflicts by retaining both records. Focused regression suite: **97 passed** on Python 3.12; no provider calls. Main and deployment remain unchanged. Fresh exact-head CI remains required.

- Base: `main@1a7141c6d3a6363ceda856f855d1e5e92ae1924e`. Branch `ccr-21271488-mmapps`, draft [PR #509](https://github.com/velantrian/Velantrim-ExoCortex-Titan/pull/509), not merged.
- Origin: a cross-repository audit (Titan / Crystal / native-kernel) and its review. The review limited this first change to:
  - provable repeats only;
  - provenance preserved;
  - the full path to the provider prompt;
  - an explicit Observer failure status.

  Claim-level answer support is a separate change.
- **FactsPack** (`core/facts_pack.py`):
  - `_dedup_semantic` (token overlap > 0.7, winner by confidence) is replaced by `_dedup_exact_record_repeats`. It collapses only the same real `fact_id` with an identical record payload (every `PackedFact` field except `retrieval_score`, enrichment fields included) and keeps the strongest `retrieval_score`. External review (same day): the first version left `context_applicability`, `causal_summary` and `living_context` out of the key; fixed, with tests per field, a guard against future fields, and a mutation control of 8 mutants (all killed).
  - Before: records differing by negation, condition, `L1`/`L2`, status, number or argument order were dropped on `/query`, `/chat` and `/chat/stream` before the LLM, with no `excluded_facts` entry.
- **Observer** (`core/observer.py`):
  - Before: a raised check became `res = None`, so the verdict could stay `allow` / `clean`.
  - Now: flag `check_unavailable`, decision at least `warn`, `details["unavailable_checks"]` with check name and exception type, no exception text.
  - Observer is default-off in code, set to `1` in `docker-compose.prod.yml:100`, and passive (only `/query` calls it).
- Reproduced before / passing after:
  - `tests/test_facts_pack_distinct_records_preserved.py`: 10 failing on base.
  - `tests/test_query_prompt_preserves_distinct_facts.py`: `server.query` → `pipeline.run` → FactsPack → `_build_system_prompt` → fake `core.llm_router.chat_complete`. It checks the provider-bound prompt line by line and after `sanitize_remote_system_prompt`. On base only the `*-a` records reached the API response (the prompt side was checked with a standalone script; the committed test stops at the API-response assertion).
  - `tests/test_observer_check_unavailable.py`: 4 failing on base. With `truth_policy.decide` raising, the base verdict was `allow` / `clean`.
- Not changed, deliberately:
  - Prompt serialization still omits `fact_id` / `epistemic_state`. PR #453 pins that in `tests/test_prompt_epistemic_boundary.py`; changing it is an open policy decision.
  - `OutputFaithfulnessChecker`, `ResponseGuardian` and the LLM answer path are unchanged.
  - Residual risks recorded in `KNOWN_RISKS.md`: claim-level support, and prepared embedding batches after erasure.
- Second-pass verification (2026-11-09; independent verifiers, some with a devil's-advocate second pass) corrected this entry and `KNOWN_RISKS.md`:
  - The faithfulness checker is not pipeline-only: Observer runs it on the `/query` LLM answer when `ENABLE_OBSERVER=1`, which `docker-compose.prod.yml` sets. It reports a contradicting answer clean.
  - The embedding-writer risk is latent: no non-test caller exists and the contract is marked `UNWIRED`.
  - Tests were strengthened after a mutation check: key fields, empty-string id, max-score order, all four Observer checks, audit-chain path.
  - Full-suite count: 4880 tests collected on the branch (4864 on main); the 4881 / 4865 in the first PR text counted one module skipped at collection.
  - Separate issue: [#510](https://github.com/velantrian/Velantrim-ExoCortex-Titan/issues/510), the BM25 `s > 0` filter. Its blast radius is the NGram candidate set (at most 50), not store size.
- Documentation impact: `GITHUB_ONLY` (focused bug fixes plus narrowed / recorded risks). Notion: not updated by this change.


## 2026-11-09 — Safe LLM failure reporting; unsafe API keys rejected before the request

## 2026-11-16 — PR #514 synchronized with merged evidence labels

Merged main `485c4b0906ec35829ff7231c6276bf7d817f096f` into this PR without rewriting its history. Preserved the #515 evidence-label implementation and tests. Resolved documentation conflicts by retaining both records. Focused regression suite: **113 passed** on Python 3.12; no provider calls. Main and deployment remain unchanged. Fresh exact-head CI remains required.

- Base: `main@1a7141c6d3a6363ceda856f855d1e5e92ae1924e`. Branch `fix/llm-error-safe-codes-20261109`, draft PR, not merged. Independent of PR #509; both add an entry at the top of this file and of `KNOWN_RISKS.md`, so the second to merge needs a trivial merge of those two headers. Issue: #511.
- Change: new `core/llm_errors.py` (fixed codes by exception type, event id, header-safe key check). Handlers in `server.py`, `api/llm_routes.py`, `core/llm_stream.py`, `core/llm_router.py`, `core/tts_router.py`, `core/gemini_models.py`, `core/sleep_time_worker.py`, `core/cross_domain.py` return or log only a code, a static hint, an event id and the exception type. Keys outside visible ASCII are rejected before a request is built. Provider failures keep their type through STT/TTS/streaming. Reader adapter: key and not-configured errors are permanent.
- Evidence: on `main` a synthetic marker in the exception text was present in `llm_answer`, `llm_meta`, logs, the trace kwargs and the event kwargs (probe with the real `server.query`). `tests/test_llm_error_redaction.py` (41 tests): 15 of the first 28 failed on `main` plus the new module, all pass on the branch; later tests cover the surfaces the leak audit found. Full suite on the branch: 4884 passed, 5 failed, 17 skipped, 1 xfailed, 4906 collected; the 5 failures are the same as on `main` (see #510).
- Process notes: the first full run exposed four tests that were order-dependent (other tests reload `core.*`, so exception classes captured at collection or import no longer matched); fixed by resolving classes from the live modules. One existing test (`test_remote_egress_policy`) asserted the policy reason code in the stream message; the reason code is now carried in a strict-shape `detail_code`.
- Second review (same day), after the merge with `main` (#516): `LlmErrorInfo` enforces the shape of its fields; the log line names the cause chain by type and the raising code location; `llm_empty_response` separates an empty provider answer from an invalid request; environment keys are stripped of surrounding whitespace like request keys. `tests/test_llm_error_redaction.py` now has 48 tests; a targeted mutation control of 17 mutants (the earlier ten plus seven for these changes) was re-run on the merged tree and every mutant fails at least one test.
- External review (same day), verified against the code: (1) regression fixed: OpenAI `/tts/stream` no longer ends a failed stream as if it were complete (pre-start failure: HTTP error with code; mid-stream failure: aborted transfer with a code-only error; empty audio: `llm_empty_response`); there was no test for the OpenAI branch, only for Gemini. (2) Gemini TTS without audio in the answer: `llm_empty_response` instead of a plain `ValueError`. (3) Not changed: the `(пустой ответ Gemini)` placeholder (pre-existing; recorded in `KNOWN_RISKS.md`). Tests: 53; targeted mutation control: 22 mutants, all killed.
- Not covered: see the remaining limits in `KNOWN_RISKS.md` (generic exception handler, other event sinks, coarse codes).
