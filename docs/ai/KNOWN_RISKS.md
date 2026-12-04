# ⚠️ Known Risks and Required Proof

## Observer semantic support remains unavailable (#512)

The lexical faithfulness score is word overlap, not evidence of semantic support.
Observer reports `semantic_support_unverified` / `check_unavailable` when a
lexical result would otherwise be clean. Even a verbatim answer is not certified;
the warning is expected for ordinary grounded answers too. A low lexical score
still raises `unsupported_claim`. This conservative mitigation is not semantic
contradiction detection and does not resolve #512. It changes Observer verdicts
when enabled, but does not block or rewrite answers. The `/query` caller passes
pipeline facts rather than the exact prompt subset; this warning does not check
the evidence actually sent to the model. Per-claim semantic support, handling of
insufficient evidence, and a calibrated verifier remain future work.

**2026-12-01 reconciliation (draft #521):** Base `cfd950035abafb3f82349b4af8cd24833566295b` includes #509 (`a5486a9`) and #514. The historical #509 draft wording below is retained as history, not current merge status. All FactsPack changes and regression files are retained from main. A genuine lexical-check exception retains both `semantic_support_unverified` and #509's `check_unavailable` flag, with only check name and exception type in `unavailable_checks`. The renamed check is `semantic_support`. The low-overlap flag remains a lexical gap signal, not a contradiction finding. #522 must separately reconcile its diagnostic failure branch without dropping that failure metadata, use only sent records for answer-support diagnostics and preserve other observations over pipeline facts. #512 remains open. No activation or deployment; exact-head hosted CI and independent acceptance pending.

## 2026-12-01 — PR #514 synchronization candidate

The provider-error redaction candidate is synchronized with main after #509 and #540. Existing evidence-label lifecycle and notebook snapshot behavior are preserved. Fresh exact-head CI and independent review remain required; no production authorization.

## 2026-11-30 — PR #509 candidate: conservative exact-record key

The prior JSON/repr key can coerce tuple/list and numeric/string mapping keys to the same representation, or compare unrelated custom objects by repr; mixed key types and cyclic values may raise. The proposed key uses bounded type-preserving plain-value encoding, refuses unsupported values, and preserves both records when identity is uncertain. This is a branch candidate, not an accepted main fix. Fresh hosted CI and independent review are required. No claim-level support, admission, erasure or runtime authority changes.

## 2026-11-27 — Draft: notebook GET no longer runs background analysis (not in main)

Base: `main@a83ed9ffba151a93732a5eb6e354e42e23e15b30`. In that main commit, `GET /agent/notebook` called `SleepTimeWorker.get_notebook()`, which ran `think()` and could persist new model proposals, gaps, synthesis and a version increment on an ordinary read. This violates the read/write separation even though accepted goals still require a signed decision.

The draft changes `get_notebook()` to read the latest persisted notebook without saving, returning a coherent frozen snapshot and generating only a non-durable suggested next step from that snapshot. `think()` remains callable on the separate background path; `POST /agent/episode` and signed `accept_goal` retain their existing write behavior. If a separate process accepts a goal during the GET's LLM call, that GET consistently presents its earlier snapshot; the following GET reads the new state. Regression tests inspect SQLite before/after, reject implicit analysis on GET, test blocked writes and concurrent owner decisions.

Status: **DRAFT PATCH — NOT MERGED, NOT ACTIVATED**; fresh exact-head CI is required. This is a read-side containment, not proof of end-to-end authorization or Canon semantics. Documentation impact: `GITHUB_AND_NOTION`.

## 2026-11-27 — SleepTimeWorker accepted-goal protection (merged in main via #539)

`SleepTimeWorker.think()` used to ask the LLM for the "main goal", overwrite `ResearchNotebook.current_goal`, rewrite the `CoreMemoryBlocks` slot `current_goals` and save to SQLite without an owner decision. A background result could also overwrite a fresher state written by another process.

Now:
- **One authority.** The accepted goal is the notebook row in `NotebookStore`. The `current_goals` block is a derived projection written after the notebook commit and re-aligned on start, think and accept; if that second write fails or the process dies between the writes, the decision stands and `SleepTimeWorker.system_context()` reads the goal from the notebook, not from the projection.
- **Proposal vs decision.** The model's output is only `proposed_goal` with a `proposed_goal_id`. `current_goal` changes only through `SleepTimeWorker.accept_goal(OwnerGoalDecision)`. The decision is HMAC-SHA256-signed (the same primitive and `key_id` pattern as Reader Core operator decisions) and bound to the project, the goal revision and — for accepting a proposal — the exact `proposal_id`. The signature, expiry, project and key are re-checked after the worker lock is acquired and on every write retry, so a decision that expires or whose key is revoked while waiting is refused. A worker built without an `OwnerGoalAuthority` cannot accept goals at all. The server does not pass one, so the path is unavailable in production until the owner wires it.
- **No stale overwrite.** Every notebook write (`update_from_episode`, `think`, `accept_goal`) reads the stored state and writes by version compare; concurrent decisions on one revision have one winner. A background result is applied only if its basis still holds: the goal framing is unchanged and the facts/questions it was computed from still exist. Otherwise the proposal, gaps and synthesis are dropped; new facts arriving meanwhile do not invalidate it.
- **`mutation_gate`** on `NotebookStore.save`, `compare_and_save` and `CoreMemoryBlocks.update`.
- **Read isolation.** `get_system_context(project_id)` / `all_as_dict(project_id)` show a project only its own goal slot (`current_goals:<project_id>`); the default project sees `current_goals`.
- **Legacy goals.** A goal without an owner decision (`goal_revision=0`, no `goal_decided_by`) is `UNCONFIRMED_LEGACY`: stored data is untouched, the prompt context labels it as unconfirmed, the `current_goals` block is aligned to the same unconfirmed label (never an "accepted" goal), the block text it replaces is kept in the notebook row (`goal_projection_archive`, append-only, not duplicated on retries), and the owner can confirm it with a signed `set_goal`. The same alignment resets a stale block when the project has no goal (`NONE`).

Covered by `tests/test_sleep_worker_goal_authority.py` (SQLite rows) and `tests/test_sleep_worker_cross_process.py` (separate processes, file SQLite, concurrent writers, a process dying between the two writes).

Remaining, not closed here:
- **No owner-facing entry point and no issuing tool.** Signing decisions needs code run by whoever holds the key; there is no HTTP/MCP route or CLI. Deliberately not added.
- **The key is symmetric.** The worker holds the verifying secret, so code in the same process could also sign; the protection is against callers without the key (LLM output, background analysis, other routes), not against a compromised process. A signed decision is a bearer token for 5 minutes until used or until the goal revision changes.
- **`decided_by` is a signed label**, not an authenticated session; key revocation is by `OwnerGoalAuthority.revoked_key_ids` or the policy gate.
- **Legacy goals still reach the model as context** (labelled unconfirmed) and `_reassess_goal` / `suggest_next_step` still see `current_goal` text, confirmed or not.
- **Other shared blocks** (`user_profile`, `agent_persona`) remain global across projects; only the goal slot is scoped. Raw `CoreMemoryBlocks.get` / `blocks` are unfiltered; `system_context()` is the isolated reader.
- **The server still uses one worker, one `project_id` and no session key**; `/agent/episode` calls from different sessions share one notebook.
- **`SLEEP_WORKER_ENABLED` defaults are unchanged**; in main as of `a83ed9f`, `GET /agent/notebook` still runs `think()` (persisting analysis fields, not the goal). The draft read-only GET patch above targets that separate issue.
- **SQLite on one host only.** Cross-process behaviour is tested on a local filesystem; network filesystems and write contention beyond the default 5 s busy timeout are not covered.
- **Separate pre-existing defect, not changed:** `_detect_gaps` counts a question as answered by its own source episode, so "question without an answer" gaps are rarely produced.

## 2026-11-16 — Audit remediation: runtime data preservation and interface contracts (draft branch, not merged)

Audit A02/A05/A06/A07/A08/A09/A10/A11/A12/A13/A14/A15/A16/A17/A21/A22/A25 and C12: localhost-only dev port; PATCH/idempotency CORS; edge insertion preserves node properties; EventBus has an owned background consumer with inline fallback when absent; SleepTimeWorker start/stop owns all tasks and coalesces bursts; memory blocks read committed snapshots; archive recursion uses context-local depth and preserves complete child text; real MHI fields and DI/store/causal ownership are reconciled; embedding connections close on failure and failed commits report zero; graph loading/cycle search is bounded and failures explicit; roles apply supplied domain/mode through the existing policy owner; branch retrieval uses bounded policy results and reports degradation; facade session bridges use real APIs. Graph domain filtering remains explicitly unsupported rather than silently ignored. This branch is stacked on PR #523; no feature flag is activated.

Base: `main@485c4b0906ec35829ff7231c6276bf7d817f096f`. Implemented and tested in this branch; not merged, deployment not enabled or observed. No production authorization or new canonical owner is introduced.

Focused runtime regressions: **95 passed**; earlier component suite: **104 passed, 5 skipped**. Additional bounded-cycle oracle test and full suite/coverage are running. Ruff core/changed server/tests and mypy core passed. Existing optional parser skips remain explicit. Operational limits: EventBus is volatile process-local delivery, not a durable outbox; mutable injected objects remain caller-owned; GraphLab truncation/budget exhaustion is not proof of no path/cycle.

Decision history synchronized to the Notion record **Titan audit remediation — 2026-11-16 — draft implementation** (internal reference `41aac84d-0547-81b0-955a-d32cb01f6a7a`). Exact commit and PR evidence will be appended there. Fresh exact-head CI remains required; local tests are not CI or deployment evidence.


## 2026-11-16 — Audit remediation: canonical admission and evidence integrity (draft branch, not merged)

Both single and batch writes resolve claim/origin before the mandatory gate, reject classification failure and invalid explicit types, and preserve structured durable-write results. BM25 retains matching nonpositive scores without admitting nonmatching documents. The main query path requires FactsPack policy and returns bounded insufficiency when unavailable. Consolidation no longer manufactures confidence from lexical repetition. Explicit invalid promotion modes are rejected before durable reads/writes. This narrows audit A01/C05/C06/C07/C09; semantic support and distinct-record dedup remain separate open PRs.

Base: `main@485c4b0906ec35829ff7231c6276bf7d817f096f`. Implemented and tested in this branch; not merged, deployment not enabled or observed. No production authorization or new canonical owner is introduced.

Focused regression suite: **110 passed** (new regressions plus pipeline, model-free core and consolidation contracts). Earlier full suite with admission/BM25: **4962 passed, 17 skipped, 1 xfailed**; that earlier run does not cover the later FactsPack/consolidation/mode changes. Ruff core and changed tests, mypy (356 core sources), branding, hygiene and project-state checks passed.

Decision history synchronized to the Notion record **Titan audit remediation — 2026-11-16 — draft implementation** (internal reference `41aac84d-0547-81b0-955a-d32cb01f6a7a`). Exact commit and PR evidence will be appended there. Fresh exact-head CI remains required; local tests are not CI or deployment evidence.


## Reduced risk — records in the LLM prompt cannot be referenced (opt-in evidence labels; draft PR, not merged)

Until now the `/query` prompt carries record text only. Internal `fact_id` and epistemic fields are kept out of it on purpose (PR #453, `tests/test_prompt_epistemic_boundary.py`), so an answer cannot point at a record and nothing can check what an answer relied on.

Contract, explicit and opt-in: `QueryRequest.evidence_labels` (default `false`). When it is `false`, nothing changes: the records part of the prompt is byte-identical to before (tested against the unlabelled builder). When it is `true`:
- The code creates labels `[ev_1]`, `[ev_2]`, ... in fact order and prefixes each record line with its label; one instruction sentence tells the model to cite by label and that a label does not mean the record supports the statement. A record without a real `fact_id` gets no label.
- The map label -> `fact_id` belongs to this request only: it is returned as `evidence_labels`, stored in this request's trace metadata, and never shared.
- Internal ids and epistemic fields still stay out of the prompt.
- Label-like text inside a record (for example `[ev_2]` in an imported document) is neutralized in every text field that is inserted into the prompt (the claim and the source): `[ev_2]` becomes `[ ev_2]`, any case and spacing. The neutralization runs on the line **after** the source has been wrapped in brackets, because a source that starts with `ev_2]` becomes a fake `[ev_2]` once the template adds `[`; the one real label of the line is added outside that pass. A reference is valid only if the exact ASCII label (`[ev_N]`, N from 1 to 9999, no leading zero) is in this request's map.
- A label belongs to one presented record. An exact repeat (same `fact_id`, same claim and source) reuses its label. The same `fact_id` with different shown content gets a separate label for each, and every such label is `ambiguous`: the id alone does not say which presented record an answer relied on.
- `reference_check` reports which labels in the answer exist in the map (`valid`), which do not (`unknown`) and which valid ones are `ambiguous`. It checks **existence only**.
- Only the exact form `[ev_N]` is a reference. Label-like text in any other form (`[ev_1, ev_2]`, `(ev_3)`, `[EV_4]`, `ev_5` without brackets) is not counted as a reference; it is listed in `reference_check.malformed` (at most 20 items of 24 characters), so it is never silently ignored. The prompt instruction asks for one label per pair of brackets and uses only letter placeholders (`[ev_N]`), so it adds no real-looking label to the prompt.
- The opt-in is the switch, not the presence of labels: when no record has a real `fact_id`, or every labelled record was omitted by a size limit, the record text is still neutralized, the prompt carries a short instruction not to invent labels (`PROMPT_EMPTY_INSTRUCTION`, not longer than the labelled one, because the size-limit selection reserves room for that), the response carries an empty `evidence_labels` map, and a label in the answer is reported as `unknown`.
- The map describes the records that were **sent**, numbered `ev_1..ev_k` without gaps. `_prepare_evidence_prompt` selects the records that fit a configured message-size limit (#516), numbers only those, and rebuilds the prompt for exactly them, keeping the "N of M records were not sent" notice and the limit report. A label for an omitted record does not exist, so a reference to it is `unknown`.
- The map is published only for an answer the model produced. `evidence_lifecycle` says why it is absent otherwise: `disabled` (opt-in off), `model_not_called` (`use_llm=false`, a pipeline error, or a truth-policy block), `prompt_rejected` (the prompt could not be built or sent, for example the mandatory instructions do not fit the limit), `model_failed` (the call was made and failed), `no_answer` (the call returned, but without model-authored text: an empty or whitespace-only string, or Titan's own Gemini placeholder `(пустой ответ Gemini)`), `published` (the model answered with text; `evidence_labels` and `reference_check` are set). In every other state both are `null` and the trace metadata carries no map. The `[LLM error: ...]` text is never presented as a cited answer.
- A label shown to the model is identified by the claim, the source and the confidence the prompt shows; two records with one `fact_id` that differ in any of them get separate, ambiguous labels.

Tests: `tests/test_evidence_labels.py` (58 tests, with a targeted mutation control of 33 mutants, 32 killed and 1 equivalent (returning the first-pass report instead of the rebuilt one: with a forced selection both hold the same data), each killed one failing at least one test: no neutralization of the claim or the source, an empty map that stops neutralizing, loses its instruction or stops the check, the renumbering pass skipped or keeping the full map or losing the omission report, the map published before the model answered or although it was not called, a failed model reported as a rejected prompt, a trace that keeps the map of an unanswered prompt, a fingerprint that ignores content or confidence, ambiguity not built or not reported, malformed text not reported, exact labels reported as malformed, an unknown label reported valid, compatibility forms not folded or not neutralized, an instruction that points below the records or contains a real-looking label): label order and skipped ids, independent maps per request, neutralization, the exact-label rule, default prompt unchanged, opt-in prompt, a forged label from a source document is `unknown`, the map is stored with the trace.

Remaining limits:
- A valid label shows which record an answer points at; it does not show that the record supports the statement. A claim-level support check is still open (#512). Nothing here blocks or changes an answer: `reference_check` is reported only.
- Only `/query` is covered; `/chat`, `/chat/stream` and `/query/roles` are not.
- The model may ignore the labels or cite them wrongly; there is no measurement of how often. A grouped citation such as `[ev_1, ev_2]` is reported as `malformed`, not resolved to its records.
- A sentence of the answer that consists of labels only is counted by the lexical faithfulness checker as an unsupported sentence (measured: 3 sentences, one of them labels only, score 0.667 instead of 1.0). With Observer on, an answer that puts labels in separate sentences can get a lower faithfulness score. Not changed here.
- Neutralization and the malformed report fold each character with NFKC first, so full-width forms such as `［ｅｖ＿１］` are covered. Homoglyphs from other scripts (for example a Cyrillic `е`) and zero-width characters are not.
- Records that share a `fact_id` but differ in content do not arise through `/query` (the pipeline takes content by `fact_id`); the ambiguity handling covers other callers of the builder.
- When the model fails or is not called, the map of what would have been sent is not kept anywhere (neither in the response nor in the trace); only `evidence_lifecycle` is recorded.
- Label order follows the order of the facts of that request, so the same record can carry a different label in another request.
- The stored map holds internal `fact_id`s in the trace metadata, like `source_fact_ids` already does.

## Reduced risk — silent truncation of LLM context (fixed 4000-character DeepSeek cut removed)

Until this change `core/llm_router.py` cut **every** DeepSeek message (system, history and the current question) to 4000 characters (`_DEEPSEEK_MESSAGE_CHAR_LIMIT`), for every DeepSeek model (Flash and Pro), on all router paths: `chat_complete` (`/query`, Reader, other `chat_complete` callers), `chat_complete_messages` (`/chat`) and `stream_chat_events` (`/chat/stream`). The cut happened after the prompt was assembled, so the tail of the question, of the instructions or of the memory block could disappear with only an in-text `...[truncated by Velantrim console]` suffix; the caller and the user were not told. `tests/test_evidence_use_contract.py` documented the loss (tail evidence and an F2 exception lost at the S -> T boundary). The console also cut `previous_chat_summary` to 4000 characters, dialogue-block turns to 600 characters, and silently capped history at 20 turns and `block_memory` at 40 notes.

Now (`core/llm_context_budget.py`):
- **Off by default:** no Titan per-message limit. `DEEPSEEK_MESSAGE_CHAR_LIMIT` (positive integer) opts in. There is no replacement universal number.
- **When set, never truncation:** the current question and mandatory instructions must fit or the request is refused before sending (`llm_context_limit: …`, HTTP 413 on `/chat`, an SSE `error` on `/chat/stream`, `[LLM error: llm_context_limit …]` on `/query`; no offline substitute). Memory records and history turns are left out **whole**; the system prompt then says how many records were not sent, and the request's `context_report` lists them (position and `fact_id`, never text).
- **Report:** `context_report` on `/chat`, `/query` and the final `/chat/stream` event, plus an SSE `context` event before tokens; the console shows a toast when `limits_applied` is true. `ContextReport.sent_facts()` is the list any per-request citation map (`[ev_N]`, draft PR #515) must be built from.
- **Console limits are separate settings**, not model response limits (`max_tokens` is unchanged): `LLM_CHAT_HISTORY_MAX_TURNS` (default 20, now reported; `off` = all), `CONSOLE_BLOCK_MEMORY_MAX_ITEMS` (default 40, now reported; `off` = all), `CONSOLE_PREVIOUS_SUMMARY_MAX_CHARS` and `CONSOLE_HISTORY_TURN_MAX_CHARS` (default off; when set, the cut is marked in the prompt and reported).
- **Provider context window:** Titan does not count tokens (`token_count: not_computed`). A provider "context too long" rejection becomes `LlmContextOverflowError` (`llm_context_overflow: …`, not retryable) on the normal and streaming paths. Detection is by provider error text and may miss unfamiliar wordings.
- **Reader:** without a limit, chunks use `LlmReaderLimits.chunk_chars` (6000) instead of being shrunk to fit 4000; with a limit, chunks are planned to fit. Overlapping chunks cover the whole source; a tail beyond `max_chunks` is still reported as `CHUNK_BUDGET_EXHAUSTED` (PARTIAL). A configured limit smaller than the Reader instructions is refused at construction.
- **Gemini explicit cache:** the cache key hashes the whole system text (was its first 8000 characters) and the cached system is no longer cut to 30000 characters.

Remaining limits: no token counting or pre-flight context-window check; the overflow match is heuristic; only DeepSeek has a configurable per-message limit (other providers had none and still have none); `/query/roles` and other `chat_complete` callers get the router guard but no `context_report`; the opt-in `[ev_N]` map of draft PR #515 is not on main and must be built from sent records when it lands; `app/telegram_ingest.py` still stores Telegram text cut to 4000 characters (ingest, not an LLM request). Tests: `tests/test_llm_context_no_silent_truncation.py` (fake HTTP client, exact request bodies, Flash and Pro, normal and streaming, `/chat`, `/chat/stream`, `/query`, Reader).

## Reduced risk — MCP same-session side-effect interleaving (process-local)

Competing side-effecting MCP `tools/call` runs that share an explicit
`Mcp-Session-Id` (or the anonymous caller+capability fallback) are now
serialized by a process-local lock. Idempotency remains a separate retry
shield. An audit of PR #497 reproduced a delete-during-call race: deleting the
session lock entry let a later request with the same ID enter a replacement
lock while the first operation still ran. A follow-up change is proposed to
retain the entry until current and waiting operations leave; deterministic
unit and authenticated HTTP regression tests cover the case. This correction
is not merged until its follow-up PR is accepted. Remaining limits: no
cross-worker/multi-process lock, no cancel-on-supersede generation tokens, and
sandbox runtime policy/elevated split still unwired. See
[`MCP_SESSION_SERIALIZATION_V0_1.md`](MCP_SESSION_SERIALIZATION_V0_1.md).

## 2026-10-28 — Fixed-payload connectivity probe boundary

The general chat API rejects metadata-only `data_mode="none"`. Connectivity
probes use `test_connection(cfg)` and provider adapters require the fixed
repository-owned prompt/system before accepting that exception. Egress checks
normalize modes before checking the capability whitelist, including whitespace,
case variants and the policy's empty/None normalization behavior.

Regression coverage: `tests/test_remote_probe_payload_boundary.py`, existing
egress, policy and router suites. Mock HTTP and injected policy snapshots prove
adapter contracts, not live provider delivery or all browser/PWA paths. The
intent of the existing policy is unchanged; `redacted` remains caller-declared.

**Snapshot:** 2026-11-03  
**Live main at this reconciliation:** `main@eb08e9392fe18025b562d66f118fb0d29fb3401c`  
**Phase 3A implementation checkpoint:** `main@4932727c348ec967564d8babf80e25ca82bce8be` · signature `VERIFIED / valid`  
**C11 lifecycle rule:** this snapshot preserves the reconciled #52 risk record; resolve current issue/PR lifecycle from live GitHub  
**Continuity:** `12/12 = 100%` — complete  
**Runtime:** `CURRENTLY DISABLED · CURRENT OPERATOR GO ABSENT · HISTORICAL OBSERVED=true · NO RUNTIME AUTHORITY · NO PRODUCTION AUTHORITY`  
**Governance:** active `main-governance` · solo mode · approvals `0` · review-thread resolution required · required check `Titan aggregate merge evidence`

A green CI run, manifest, config, historical canary, archive payload, audit record or
Notion update is evidence only. None of them grants current permission, runtime authority
or production authority.

## Reduced risk — salience current streak / per-detector history (MERGED #489 / #495)

Merged on `main` via #489 (current calendar streak + per-detector history) and
#495 (unscoped ingest owner-boundary audit guards). See
[contract and evidence](../SALIENCE_HISTORY_CONTRACT.md).

Remaining limits (not closed by those merges):

- The explicit legacy singleton remains process-wide without a user/scope key; do
  not share it across independent owners.
- Unscoped salience helpers stay one-shot for temporal signals; persistent temporal
  history requires an explicit caller-owned detector.
- The existing ingest bridge has no trusted scope to inject and consequently
  cannot accumulate temporal salience until separately wired.
- The Velum singleton itself remains process-wide. History is lost on restart;
  none of this proves tenant isolation.
- Feature activation and Canon/trust authority remain unchanged.

## Reduced risk — World Skills admission is fail-closed; legacy corpus remains unreviewed

C9 for parent #52 is **CLOSED** through protected-merged PR #320 at signed
`main@0b2c49d701b88d12c66042148c19199638130d03`. The historical World Skills curated-ingest
path had been a real trust-boundary residual: legacy rows lacked the complete structured
`truth_status/source_refs/risk_domain/limitations/review_status/reviewer/reviewed_at`
contract and the importer directly called `promote_to_validated()`.

The admitted implementation removed that direct business-level exception. Legacy rows are
explicit Draft/unreviewed candidates with empty provenance/risk/reviewer metadata and must
remain non-canonical unless real evidence is added. Curation, filename location, Git
history, claim prose and LLM output are not substitutes for attributable `source_refs` or
reviewer evidence.

The accepted path reuses existing owners:

```text
metadata/review gates
→ TruthGate read-only precheck
→ legal ESM ladder to Supported
→ PromotionGateway
→ validate_and_promote()
→ TruthGate recheck + CAS
→ Validated / local Canon
```

High-risk metadata selects the existing `PRECISION` TruthGate mode; C9 owns no numerical
thresholds. Candidate/pack SHA-256 digests are deterministic content/replay integrity
identifiers, **not cryptographic human signatures**. Reviewer-key authentication remains
unimplemented and is not required/claimed by C9. If cryptographic reviewer signatures are
later required, they need a separately governed identity/key owner and fresh admission.

C9 closure proof is complete: exact-head Full CI #1180, Docker #778, CodeQL #18 and Ready
aggregate #1212 succeeded; protected merge `0b2c49d...` is verified/valid; post-merge Full
CI #1181, Docker #779, CodeQL #19 and aggregate #1213 succeeded; GitHub and same-page Notion
FINAL/read-back were reconciled. The remaining risk is semantic, not an admission bypass:
the historical corpus is still not retroactively reviewed until real source/reviewer
metadata is authored. C9 proves fail-closed admission, not corpus truth.

## Reduced risk — generic/direct Validated admission bypass is closed on main

PR #461 protected the existing single-fact `Validated` admission boundary and squash-merged as `main@c877f1e177dc21687884f73b378213fdd9ef1dbe` from exact head `74c33795322f8279613c6ea912828cf46b5ff351`.

Generic `transition_esm(..., "Validated")` fails closed; promotion helpers route the final hop through the existing `validate_and_promote()` / TruthGate / CAS owner; direct `SQLiteGraphStore.update_state(..., "Validated")` also rejects before durable mutation. Async store behavior inherits the same rejection. The separate AnyIO 4.13.0 advisory blocker was closed by a lock-only update to 4.14.2.

Exact-head pre-merge CI was green across Full CI, Docker, CodeQL, Stage 9, Stage 10, CAS contention and aggregate merge evidence. Post-merge workflow success on `c877f1e1…` is not claimed until observed directly. This closure does **not** establish Operator GO, runtime authority or production authority.

## Open risk — TruthGate evidence references remain cardinality-based pending a separate admission

The first `Typed Evidence Reference v1` increment is an **unwired draft contract only**.
It adds strict local source/fragment/lineage reference parsing and an in-memory validation
receipt prototype, but it does not change `TruthGate` thresholds, its current legacy
`metadata.evidence_refs` string-list interpretation, candidate ingestion, persistence or
canonical promotion. Therefore no claim is made that current evidence counts establish
source integrity, independent provenance or automated truth.

The draft contract explicitly rejects producer-supplied `independence_class` and records
no replacement local effective-independence result. Its receipt is a deterministic
local-validation artifact only: `validated_reference_count` is diagnostic cardinality, not
evidence sufficiency, admission, truth or promotion authority. The hardening checkpoint
also rejects noncanonical span/timestamp aliases and malformed direct outcome/receipt
construction through controlled contract errors. Conflicting payloads that reuse one
`reference_id` fail closed. This closes the prototype's self-granted-independence surface;
it does not authenticate the registry snapshot, decide contextual independence or change
current TruthGate behavior.

The future work remains intentionally split: persist a local registry only after a
separate data-classification decision; introduce `LEGACY`/`OBSERVE`/opt-in `ENFORCE`
modes only after differential and fault testing; attach a receipt only through the
existing authorized metadata/audit boundary; and migrate producers only when real stable
source artifacts exist. At ecosystem level, Titan must remain a resolver/projection or
experimental registry rather than a second trusted-evidence Canon beside Crystal.
Historical facts must not receive synthetic digests, lineage or reclassification. This
risk is **not closed** by the contract-only draft.

## P0 — No current Operator GO or deployed activation

The completed bounded canary used a single-use human authorization that is exhausted.
Current runtime state remains disabled and current Operator GO remains false. Any future
real activation requires a separately scoped current decision and explicit Operator GO.

## P0 — Concrete live current-decision owner adapters remain unselected

The six Continuity current-decision ports still lack accepted live deployment adapters
for principal, authorization, consent/lawful basis, restriction, erasure and
PolicySnapshot. Continuity 12/12 does not replace those owners.

## P1 — Continuity 12/12 is not production readiness

The internal mechanism chain and one rolled-back canary do not prove production traffic,
SLOs, disaster recovery, public multi-user rollout, independent security review or
production-scale failure recovery.

## P1 — Solo governance has no independent approval gate

The active repository ruleset requires zero approvals in solo mode, while requiring PR
flow, review-thread resolution and the aggregate status check. Independent review is
therefore not implied by mergeability. Codex usage-limit failures must be recorded as
`NOT RUN — USAGE LIMIT`, never as approval.

## Reduced risk — #249 CAS contention is characterized; product CAS defect not confirmed

Issue #249's engineering characterization is complete through merged PR #346 at signed
checkpoint `main@fa09bc128b7be2f05fd46a8bd374ebf68ae7f62d`; re-check live issue lifecycle
before acting. The old blind-barrier `BrokenBarrierError` was not evidence that the
canonical CAS admitted two winners or duplicate projection intents. The final hosted
characterization isolates schema-ready contenders before the real promotion race and
passes 100/100 exact `[25]` executions on the accepted PR head plus another 100/100 on
post-merge main across Python 3.11/3.12 hosted-runner shards. Every passing iteration
retains one winner, one outbox intent, final `Validated`, canonical-version binding,
idempotent retry and SQLite integrity.

No production `_promote_to_validated_cas()` code, automatic retry, SQLite timeout, WAL
mode, backend or schema was changed. The bounded classification is **TEST HARNESS SCOPE
DEFECT / HISTORICAL RUNNER SENSITIVITY · PRODUCT CAS DEFECT NOT CONFIRMED**. This is not
proof of unlimited SQLite concurrency or production-scale multiprocess safety.

## Reduced risk — Concurrent fresh-store bootstrap serialization is merged; scale remains unproven

Hosted #249 diagnostics exposed a separate pre-CAS failure tracked by Issue #347:
concurrent first use of multiple fresh `SQLiteGraphStore` instances against one database
can produce `sqlite3.OperationalError: database schema has changed` while per-instance
lazy schema/bootstrap work is still in flight. The observed failure occurred before the
CAS gate (25/25 workers started, 24/25 reached pre-CAS, 0/25 CAS returned), so it must not
be relabelled as a product CAS algorithm failure.

Live GitHub at the 2026-09-06 reconciliation: Issue #347 is **CLOSED** and PR #349 is
**MERGED** as `588ffe61c711f6e63ac42cc304d95642a0671b08`. The accepted fix serializes
the lazy bootstrap region. `PROJECT_STATUS.md` already records this as a bounded
first-use closure.

This is **not** an SLA, unlimited SQLite concurrency proof, network-filesystem safety
claim, or general multiprocess production proof. Do not paper over remaining storage
failure modes with broad `OperationalError` swallowing, automatic mutation retry,
timeout inflation, WAL or backend changes.

## P1 — PII claim redaction is bounded, not universal physical erasure

Issue #282 / merged PR #283 converged PII **claim** redaction on
`CanonicalPiiRedactor`. Affected VersionStore claim history is intentionally sanitized so
the removed plaintext is not re-persisted. This is implementation truth at checkpoint
`493b1b6b6204cc9a7f5de82709717a1b625e2234`.

It does not prove removal from arbitrary metadata, immutable/raw origins, every external
backend, backups or unrelated historical logs. Full durable physical erasure remains a
separate ErasureCoordinator contract; no certified GDPR claim follows.

## P1 — Archival filesystem/SQLite boundary remains bounded

Issue #284 / merged PR #285 converged archival canonical claim rewrite on the existing
`SQLiteGraphStore` evidence primitives at checkpoint
`3100952f3dacf268f4d9c9b3f5a738f449663de6`.

The payload is created/fsynced before Canon may point at it; canonical claim, VersionStore,
AuditChain, archive marker, FTS and active outbox intent are one SQLite transaction. A
filesystem file cannot join that SQLite ACID transaction without another transactional
system. If the SQLite transaction fails after payload creation, cleanup remains
best-effort. An OS cleanup failure can leave a **non-canonical orphan payload**; that
residue is never canonical archival success.

## Reduced risk — Causal ownership + post-merge failure-path hardening verified

Issue #286 / merged PR #287 converged SQLite `relations` mutation on `CausalGraph` at
checkpoint `615201ec1073dafb047028e88ce94463f4ef9b77`. Relation create/batch/remove/reset
uses the bounded canonical owner with same-transaction lifecycle AuditChain evidence.
Automatic/non-manual input defaults to hypothesis/pending, derived snapshots cannot
self-promote authority labels, and Neo4j/Graphiti reload cannot destructively replace
local Canon. `RelationStore` / `fact_relations` remains a separate associative model.

The subsequent post-merge audit found additional logical failure paths around snapshot
admission, reset ownership/concurrency, inverse identity/deletion, legacy duplicate
ambiguity and malformed metadata. Those defects are now closed by merged PR #297:

```text
exact tested head:       9830212159b092af2b3867d52e02fc7aaa57afa1
protected squash merge:  c96b734b94f30e1d96e8bcb992dec429bda5c8fd
review threads:          13/13 RESOLVED
READY aggregate:         #914 · 31725868065 · SUCCESS
post-merge Full CI:      #1085 · 31725945373 · SUCCESS
post-merge Docker:       #705 · 31725945362 · SUCCESS
```

Snapshot/WriteGate/AuditChain/reset failures are propagated fail-closed; reset epochs are
serialized; cold durable reset cannot silently no-op; canonical inverse identity is
reserved and cross-validated; ambiguous/corrupt legacy pairing fails closed instead of
guessing. The fresh fourth Codex review did not run because of usage limits; no independent
approval is claimed or required by the active solo ruleset.

Remaining causal risks are bounded rather than silently closed: explicit future
accepted-label callers still need their own authorized admission surface, and full graph
reset cost/audit volume grows with graph size. Neither risk justifies raw-SQL bypass or
remote truth authority.

## Reduced risk — Post-create raw provenance binding converged

Issue #288 is CLOSED_COMPLETED and PR #289 is protected-merged at checkpoint
`902b2b6335b05f9a6f956e75151a8e801f23ba1d`. For an already-existing unbound fact,
`SQLiteGraphStore.link_raw_to_fact()` owns first-binding CAS semantics with VersionStore
pre-image, `l0_fact_provenance` and AuditChain evidence in one SQLite transaction.
Same-source retries are idempotent, conflicting second sources fail closed, and legacy
`RawMemoryStore.link_fact()` no longer owns an independent canonical UPDATE.

The separate initial-create residual was subsequently converged by merged #290/#291.

## Reduced risk — Initial fact-create raw provenance converged

Issue #290 is CLOSED_COMPLETED and PR #291 is protected-merged at checkpoint
`7a47f5dbb786fe267093857bf370fd03703207ac`. NEW `raw_*` single/batch facts and
replacement-fact creation close L0 provenance evidence inside their owning creation
transaction; non-raw lineage remains unchanged, generic upsert cannot rebind an existing
durable pointer, and failure rolls back. Pre/post-merge Full CI, Docker and aggregate
evidence passed.

## Reduced risk — Smart-KB fact-build authority converged

Fresh post-#291 inventory found that `scripts/build_kb_graph.py` could directly insert
canonical facts and use raw SQL to classify/validate them. Because `serve_smart_kb.ps1`
can install the resulting database as ordinary `VELANTRIM_DB_PATH`, that was a real Truth
Foundation authority gap. Protected merge #293 converged it at checkpoint
`c80c8d47588de3d2607c7e1b10aa1677eb84383f`.

Issue #292 is CLOSED_COMPLETED and PR #293 is protected-merged. The accepted path removes
raw fact DML from builder orchestration, admits curated facts through existing
`store_facts_batch()` policy/VersionStore/AuditChain semantics, uses canonical ESM
promotion, treats `--fast-fresh` only as an empty-DB precondition, and fails incomplete
builds. Existing `CausalGraph` ownership is unchanged. A fresh current-main residual
inventory found `REAL_GAP=0`, so parent #50 is CLOSED_COMPLETED. This does not imply
production readiness or runtime authority.

## P1 — Full causal reset can generate proportional audit volume

An explicit destructive causal reset enumerates physical relation IDs and appends a
structured `relation_removed` event for each removed row in the same transaction. This
maximizes audit fidelity but means transaction work grows with graph size. It is an
explicit admin/KB operation, not a background loop.

Production-scale reset latency/size is not proven by #287/#297 and must not be represented
as such. This risk does not justify bypassing the canonical owner or dropping audit
evidence.

## Reduced risk — async canonical mutation bypass

`AsyncSQLiteStore` is an async execution adapter over exact synchronous canonical methods
using `asyncio.to_thread`. The former native aiosqlite write implementation remains
explicitly disabled. Existing equivalence and cancellation tests prove the adapter does
not own an independent SQL mutation path.

## Reduced risk — ModelFreeCore post-merge hardening verified

Issue #295 / PR #296 introduced the explicit `ModelFreeCore` facade at checkpoint
`e8adfeaeabc13ab429f5f309ee1c4d6b56d27d96`. The subsequent audit found that green CI did
not cover several logical guarantees: an opt-in cognitive reranker could violate the
model-free boundary; graph collection could initialize a DDL-capable singleton and swallow
read failures; restricted relation endpoints could leak; inverse physical pairs could
double-count; relation provenance could be dropped; FactsPack failure could fall back to
raw rows; unverified evidence could be rendered as confirmed; malformed typed input could
be accepted; and later review rounds found additional reset/identity/corrupt-metadata,
policy-TOCTOU and semantic-collapse defects.

Merged PR #297 closes that bounded hardening lane. `ModelFreeCore` now remains lexical and
read-side only, avoids cognitive reranking/provider/network paths, does not initialize an
absent graph, fails boundedly when a present graph cannot be trusted, validates every
physical relation row before semantic collapse, validates reciprocal inverse identity,
rechecks endpoint recall policy on the admitted snapshot, preserves relation provenance,
requires FactsPack policy, validates typed input, and separates verified evidence from
attributed/unverified reports with one-line escaping.

This does **not** prove runtime routing, default-route replacement, embedding/vector
architecture, ADAO, LLM execution, network/provider access or production readiness.
Optional graph absence remains non-blocking; a graph that is present but unreadable must
not produce a falsely complete answer.

## Reduced risk — Phase 2A descriptor/provider-health contract converged, runtime remains unwired

Issue #299 / merged PR #300 closed the bounded architectural gap for a generic typed
capability descriptor + explicit provider-health + selection-explanation contract.

```text
exact tested head:       f0b893bac1b6fe1f58a71c70ac631f3c14becb59
protected squash merge:  c1fa13cf8fe6bf82d99dfb507beeac2c1c8f7aca
pre-merge Full CI:       #1105 · 31735939941 · SUCCESS
pre-merge Docker:        #723 · 31735939929 · SUCCESS
READY aggregate:         #981 · 31736858130 · SUCCESS
post-merge Full CI:      #1106 · 31736925690 · SUCCESS
post-merge Docker:       #724 · 31736925695 · SUCCESS
post-merge aggregate:    #982 · 31736925705 · SUCCESS
```

`core/capability_registry.py` reuses the existing process-wide `PolicyKernel` through
`get_policy_kernel()` and exposes no production policy/leaser constructor injection.
Provider metadata cannot hide remote network requirements; capability-specific data mode
is PolicyKernel input, not consent; unknown/unavailable health fails closed; explicit
preference cannot override a lease denial; policy evaluation failure or mixed snapshots
cannot fall back to selection.

The following **remain unproved and unauthorized** by Phase 2A:

- runtime wiring of the registry into the query/pipeline path;
- active provider probing or provider invocation;
- embeddings/vector or reranker execution;
- LLM execution;
- ADAO execution;
- remote-consent implementation or network activation;
- ARM-04;
- Operator GO, runtime authority or production authority.

A later wiring/activation phase must be separately admitted. `auto` remains preference,
never permission.

## Reduced risk — Phase 3A embedding-space identity converged; semantic execution remains unwired

Issue #327 / protected-merged PR #328 closes the bounded correctness gap between Titan's
existing embedding registry, persistent projection/storage identity and legacy dense
scorer.

The accepted `EmbeddingSpaceDescriptor` binds provider, model, model revision, dimension,
normalization, pooling, distance metric, chunker version and preprocessing version into a
canonical JSON + SHA-256 `embedding_space_id`. Same dimension is not sufficient for
compatibility. Legacy rows that lack the complete identity are not auto-adopted; they fail
closed to lexical fallback. The existing EmbeddingStore/Projection owners are reused and
schema remains v7.

DenseRetriever now preflights the complete candidate batch against the query dimension
before any similarity multiplication, closing the future persistent-vector `zip()`
truncation trap without wiring persistent projection into the live route.

Accepted evidence:

```text
final PR head:             96f4aad2ae4a65203cc133dbe2af40ed869c99e8
protected squash merge:    4932727c348ec967564d8babf80e25ca82bce8be
signature:                 VERIFIED / valid
exact-head Full CI:        #1210 · 31882948349 · SUCCESS
exact-head Docker:         #799  · 31882948356 · SUCCESS
exact-head CodeQL:         #48   · 31882948357 · SUCCESS
READY aggregate:           #1315 · 31883253917 · SUCCESS
post-merge Full CI:        #1211 · 31883324866 · SUCCESS
post-merge Docker:         #800  · 31883324890 · SUCCESS
post-merge CodeQL:         #49   · 31883324957 · SUCCESS
post-merge aggregate:      #1316 · 31883324900 · SUCCESS
```

The remaining semantic risks are intentionally open for future admission rather than
silently closed:

- persistent projection is not wired into live retrieval;
- no provider execution/probing/network/remote embedding is enabled;
- no Titan-specific semantic retrieval-quality benchmark has been admitted or passed;
- legacy projection rows require explicit bounded rebuild under complete typed metadata;
- background indexing remains unauthorized;
- Phase 3A grants no Operator GO, runtime authority or production authority.

These residuals do not invalidate Phase 3A; they define the boundary of what it proved.

## Reduced risk — Documentation hand-off validation converged

Issue #305 / merged PR #306 closes the bounded mismatch between the written connectorless
Notion hand-off protocol and aggregate merge-evidence validation.

```text
exact tested head:       d5767cb9db5aa257128ca34c049f7902c9b7e227
protected squash merge:  5cd4003d62d8f5e09971f2b46f89e61ab58bffca
exact-head Full CI:      #1114 · 31750358527 · SUCCESS
READY aggregate:         #1004 · 31751015239 · SUCCESS
review threads:          0 unresolved
post-merge Full CI:      #1115 · 31751070147 · SUCCESS
post-merge aggregate:    #1005 · 31751070170 · SUCCESS
Docker:                  not spawned / not claimed
```

The existing `scripts/check_pr_merge_evidence.py` remains the aggregate owner. A thin
trusted adapter now reads `docs/ai/NOTION_HANDOFF.md` from the actual exact PR head and
fails connectorless `UNAVAILABLE + HANDOFF_REQUIRED` evidence unless the declared path is
the machine-stable `#handoff-pr-<current-PR>` anchor, the hand-off file is part of that PR,
and the matching structured item is bound to the current PR/base with the required
provenance and sections. Arbitrary paths, missing items, stale other-PR items and wrong
base SHA fail closed. The ordinary `AVAILABLE + SYNCED` route remains unchanged.

Post-merge aggregate #1005 executed the adapter's `--all-open` entrypoint from trusted
default-branch code, so the new workflow entrypoint is proven in real Actions execution.
This governance hardening changes no runtime, Canon, capability, provider, Continuity,
schema, Operator GO, runtime-authority or production-authority semantics.

## Operational residuals

Still not proved:

- multi-process write contention under production load;
- large-graph full-reset latency/audit volume under production load;
- disk-full/filesystem-permission behavior at production scale;
- live/hot backup, production-scale restore, and disaster-recovery orchestration
  (PH-2A, MERGED #455 at `c7a34cce…`: local cold tar of the hardened production data
  directory → verify → restore-to-fresh-empty-target is implemented and
  focused-tested; verify fails without Class-A `velantrim.db`; tar extract is
  root-bounded; `PRAGMA user_version` is compared. Docker named-volume wrapping
  is the same tar contract plus `docker-drill` in `docker.yml`; named-volume
  recovery **OBSERVED** (`ORIGINAL_STATE_ISOLATED=PASS`). **PRODUCTION NOT AUTHORIZED;**
  not an RTO/RPO claim);
- external audit service/SLO/alerting coverage;
- independent security review or penetration test;
- complete production evidence for Reader Core (#120);
- persistent semantic projection runtime integration;
- Titan-specific semantic retrieval quality.

## Risk update rule

Keep these states separate:

```text
IMPLEMENTED
TESTED
WIRED
RUNTIME CURRENTLY ENABLED
OPERATOR AUTHORIZATION PRESENT
OPERATOR GO
OBSERVED                 <- durable historical evidence
RUNTIME AUTHORITY
PRODUCTION AUTHORITY
PRODUCTION-READY
```

Never infer a later state from an earlier one. In particular, historical observation,
Phase 3A's tested compatibility contract and 12/12 Continuity never imply current
permission or production authority.

## Reduced risk — CoreMemoryBlocks commit-before-cache (MERGED #490)

Merged on `main` via #490. Cache publication now happens only after a successful
SQLite commit, closing the undurable RAM publish path from base
`f44216656673b2a49e64f8cc7c8bca6d32e44d3f`. Default-seed initialization uses
targeted `ON CONFLICT(name) DO NOTHING` so a late constructor cannot overwrite an
accepted goal with a default. This is a focused consistency repair, not new
TruthGate admission, worker activation or a claim of production model exposure.

## Remaining limits — CoreMemoryBlocks concurrency / cache coherence

The independent base/head comparison for #490 confirmed these remaining limits,
which that focused repair does not claim to close:

- Two updates on one instance can commit and publish in different orders. If A pauses after committing, B commits/publishes, then A publishes, the local cache/context can show A while SQLite and a fresh instance show B. A complementary pre-connect interleaving reproduces the same inconsistency class on the pre-PR base.
- Existing separate instances retain their own snapshots after another instance writes. A newly constructed instance reads the persisted state; existing ones are not invalidated.
- Concurrent insertion of a custom block while `get_system_context()` iterates the cache can raise `RuntimeError: dictionary changed size during iteration`; this predates the PR.
- An explicit retry is a fresh unconditional UPSERT, with no expected-version/CAS or idempotency token. Retrying an older candidate after another writer succeeds can overwrite that newer value. Failure rollback does not imply freshness-safe retry.

Real SQLite writer contention (`SQLITE_BUSY`) and a deferred foreign-key failure at `commit()` preserved the prior content, timestamps and context, with successful retry after removal of the injected fault. The existing synthetic commit test raises before the real commit. Neither those probes nor this patch certify commit-then-error ambiguity, power-loss behavior, arbitrary external schema changes, or actual live-model delivery of `get_system_context()`.


## Reduced risk — FactsPack silently dropped distinct records (PR #509, draft, not merged)

Base `main@1a7141c6d3a6363ceda856f855d1e5e92ae1924e`. `FactsPackBuilder._dedup_semantic`
removed a record when its whitespace-token overlap with another exceeded 0.7, keeping the
higher confidence. It is always on for every route that calls `pipeline.run`: `/query`,
`/chat` and `/chat/stream` (`server.py` 2126, 1460, 1715). Records differing only by
negation, condition, identifier (`L1`/`L2`), status, number or argument order were dropped
before the LLM prompt, without an `excluded_facts` entry. Same text under different
`fact_id`s lost separate provenance. The branch replaces it with
`_dedup_exact_record_repeats`: only the same real `fact_id` with an identical record
payload collapses (the first copy is kept, with the highest `retrieval_score`). The payload is
every `PackedFact` field except `retrieval_score` (claim, epistemic_state, source, confidence,
`context_applicability`, `causal_summary`, `living_context`); dict values are compared
independent of key order for supported plain values; unsupported or over-budget values do not collapse (2026-11-30 candidate hardening). An external
review found that the first version ignored the last three fields, so two copies that differed
only in enrichment collapsed and one copy's context was lost; today the production caller does
not pass these fields, so this was an API-level defect. A test fails if a field is added to
`PackedFact` without being covered by the key.

Tests (fail on base, pass on the branch):
`tests/test_facts_pack_distinct_records_preserved.py`,
`tests/test_query_prompt_preserves_distinct_facts.py` (fake provider at
`core.llm_router.chat_complete`; checks the provider-bound system prompt and the
`sanitize_remote_system_prompt` output). Mutation check: dropping any one of fact_id,
claim, source, confidence or epistemic_state from the key, dropping the empty-id guard, or
keeping the last copy instead of the highest score each fails a test.

Remaining limits:
- Prompt growth is bounded by the retrieval `k`: 3 by default, up to 6 with the budget planner.
- `core/pipeline.py::build_facts_pack` keys its metadata/modality/canonical lookups by
  `fact_id`. Two records with one `fact_id` but different payload would share them.
  Latent: canonical payloads come from `get_fact`, so one id gives one payload.
- Prompt serialization still omits `fact_id` and `epistemic_state` by the PR #453 contract
  (`tests/test_prompt_epistemic_boundary.py`). Whether to add them is an open policy
  decision, not a bug fix.
- Other context paths still trim silently (`core/llm_stream.py` history `[-20:]`,
  `core/console_memory.py` caps). `WorkingMemoryGate`/`ContextPack` remain shadow-only.

## Reduced risk — Observer folded a failed check into a clean verdict (PR #509, draft, not merged)

`core/observer.py::observe` turned a check exception into `res = None`, so a broken check
looked like `allow` / `clean`. On the branch a raised check adds flag `check_unavailable`
(decision at least `warn`) and `details["unavailable_checks"]` = check name + exception
type. Exception text is not included. Tests: `tests/test_observer_check_unavailable.py`
(each of the four checks, all at once, audit chain, clean verdict).

Reality status: default off in code (`enable_observer: False`), but
`docker-compose.prod.yml:100` sets `ENABLE_OBSERVER=1`, so in that profile `/query`
responses carry the `observer` block. Only `/query` calls it (`server.py:2288`). Observer
stays passive: it does not change the delivered answer. The prod compose file is a profile,
not an authorized deployment (see the P0 operator-GO risk).

Consumer contract and limits:
- The decision for an unavailable check is a flat `warn`, also for `no_admissible_evidence`,
  whose normal failing outcome is `reject`. A future gate must key on `check_unavailable` in
  `flags` (or `not is_clean`), not on `decision == reject`, or it fails open.
- The audit event records the flags but not `details`, so it cannot say which check was down.
- A failed check can leave its partial `details` entry in place. Latent: each current check
  writes `details` as its last fallible step.

## Open risk — LLM answers are not checked claim-by-claim against evidence

- `core/output_faithfulness.py` uses word-set overlap with tokens of 3+ characters. It
  scores negation, `L1`↔`L2`, `7`↔`30` days, `принято`↔`отменено` and a dropped condition
  as fully grounded (1.0). Its docstring says TF-IDF; the code is plain overlap.
- Where it runs:
  - On the pipeline template answer, as `result["faithfulness"]` after `ResponseGuardian`
    (`core/pipeline.py`). `QueryResponse` has no such field, so no production route returns it.
  - Through Observer on the `/query` LLM answer (`core/observer.py:80`) when
    `ENABLE_OBSERVER=1` (set in `docker-compose.prod.yml`), independent of
    `ENABLE_OUTPUT_FAITHFULNESS`. Observer flags only when the overlap score is below 0.30,
    so a contradicting answer is reported clean. On a Validated fact "Руслан одобрил
    миграцию на PostgreSQL", the answers "Руслан не одобрил миграцию на PostgreSQL." and
    "Миграцию на PostgreSQL отклонили." both give `allow` / `clean` (score 1.0).
- `/chat`, `/chat/stream` and `/query/roles` have neither this checker nor Observer.
- `ResponseGuardian` does not compare claims with evidence.
- A claim-level support check is a separate proposed change: shadow-first, with distinct
  `CHECK_UNAVAILABLE` and `INSUFFICIENT_EVIDENCE`, and never `SUPPORTED` merely because no
  contradiction was found.

## Latent risk — embedding writers can republish an erased fact if wired as-is (writers unwired)

`EmbeddingProjectionStore.rebuild` (`core/embedding_projection.py`) and
`EmbeddingStore.store` / `store_batch` (`core/embedding_store.py`, unconditional
`INSERT OR REPLACE`) write caller-prepared vectors without re-checking erasure in the same
transaction. `ErasureCoordinator` generations detect residual data after the fact; they do
not prevent the write. No non-test caller of these writers exists today, and
`docs/ai/PHASE3A_EMBEDDING_SPACE_IDENTITY.md` marks the projection contract `UNWIRED`, so no
production path currently exposes it. Before any writer is wired it needs an atomic
conditional write: a revision/tombstone check and the publish in one transaction. A late
task must not resurrect an erased record, and that must stay distinct from a new,
explicitly admitted input.


## Reduced risk — LLM provider exception text and unsafe API keys (draft PR, not merged)

Base `main@1a7141c6d3a6363ceda856f855d1e5e92ae1924e`; issue #511. On `main`, text built from an LLM provider exception reached the caller, the logs, the persisted reasoning trace and the completion event. With a synthetic marker in the exception, the marker was present in `llm_answer`, `llm_meta`, log records, the `save_trace` kwargs and the `on_query_completed` kwargs. Surfaces: `/query`, `/chat` (HTTP 400 detail), `/chat/stream` and `core/llm_stream.py`, `/llm/*`, `/stt/transcribe`, `/tts/speak`, `/tts/stream`, Gemini model discovery, Gemini STT logs, the sleep-time worker log, the cross-domain and Gemini-cache logs. A key with a character that cannot go into an HTTP header (CR/LF/NUL, space, non-ASCII) made the HTTP layer raise an error containing the whole header value; TTS and model discovery built the request anyway.

On the branch:
- `core/llm_errors.py` maps an exception to a fixed code from its type (and a provider status), adds a random event id, and logs only route, code, event id and the exception type (no message, no traceback). Handlers return the code, a static hint and the event id. The egress policy's own reason code (for example `network_denied`) is passed through when it has a strict shape.
- A key outside visible ASCII is rejected before any request is built: `chat_complete`, `test_connection`, both transcribers, both entry points of `core/llm_stream.py`, TTS, Gemini model discovery and the `/tts/stream` route.
- Provider failures keep their type (`LlmProviderRequestError`) through the STT, TTS and streaming paths, so 401/402/404/429 still select their codes and statuses. HTTP 403 has its own code (`llm_access_denied`) and keeps the historical status 400.
- `/chat/stream` forwards the stream's own error code and event id instead of re-classifying it.
- The reader adapter treats the key and not-configured errors as permanent. `LlmCallConfig.api_key` is excluded from `repr`.
- Second review (same day): the report object itself enforces the fixed shape of its fields (`LlmErrorInfo`: a code, event id or reason code of any other shape is replaced, whoever built it). The log line also names the cause chain by type and the code location that raised (`origin=file.py:line:function`, taken from the code, never from data), so a failure can be found without its text. An empty provider answer has its own code (`llm_empty_response`, seven raise sites) instead of `llm_request_invalid`. A key from the environment has surrounding whitespace removed, as a key sent in a request already had: a trailing space or CR from an env file made the HTTP layer fail (and, on `main`, print the header); a key with any other disallowed character is still rejected.

- External review (same day) found a regression in this PR: the OpenAI branch of `/tts/stream` swallowed a provider error after the audio had started and ended the stream normally, so the client saw a short but valid-looking file (on `main` the exception aborted the transfer). Now the first chunk is taken before the response starts, so a failure there is a normal HTTP error with status, code and event id (an empty audio stream is `llm_empty_response`); a failure after audio has started aborts the transfer with a `LlmStreamError` that carries the code only (`raise ... from None`, so the original text is not chained into the server's traceback). Gemini TTS "no audio in the answer" is now `llm_empty_response` too (it was a plain `ValueError`).

Tests: `tests/test_llm_error_redaction.py` (53 tests; targeted mutation control of 22 mutants, each fails at least one test) plants a synthetic marker in the exception text, its chained cause and the provider body (a provider that echoes the key), and asserts it is absent from the response, `llm_meta`, every log record (message and formatted traceback), the trace sink and the event; unsafe keys never create an HTTP client. Classes and functions are resolved from the live modules, because other tests reload `core.*`. Found by an independent leak audit (five hunters; the skeptic round and the events hunter did not complete, so each fix is covered by a test instead).

Remaining limits:
- The exception text is not stored anywhere, so an operator cannot recover the raw cause from a log line; the event id correlates a report with the code, the exception types and the raising code location. Provider-specific hints that were copied from a response body are replaced by static, code-keyed text.
- Not changed: `server.py` generic handler (`logger.exception("Unhandled exception: %s", exc)`) still logs the text of any exception that escapes a route; no LLM call path is known to escape. Pipeline exceptions (`pipeline_error = str(exc)`) and the other `HTTPException(detail=str(exc))` for validation errors are not LLM provider text.
- A key check is a character check; it does not prove the key is valid. The persisted trace was checked at the `save_trace` call seam, not read back from the database. Event consumers other than `on_query_completed` (response audit, welfare monitor, essence commit, console memory) were not audited.
- Codes are coarse: a plain `ValueError` (other than an empty provider answer) is `llm_request_invalid`, and a `HTTPException` raised while resolving the request's LLM config inside `/query` is reported as `llm_internal_error`.
- Not changed, pre-existing: when Gemini returns a candidate without text (`parts` missing or empty, for example a blocked or truncated candidate), `core/llm_router.py` and `core/llm_stream.py` return the placeholder text `(пустой ответ Gemini)` as a successful answer, while a response without any candidate is `llm_empty_response`. The two cases are inconsistent; turning the placeholder into an error changes what the console shows and was left out of this PR.
- Separate, pre-existing: `/tts/stream` with `provider=gemini` and no explicit model fails, because `gemini_tts_bytes` rejects an empty Gemini model id.
