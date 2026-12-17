# 🔍 Observer retrieval experiment — 2026-12-17

**English** · [Русский](OBSERVER_RETRIEVAL_2026_12_17.ru.md)

> Status: offline synthetic experiment. **No Titan runtime change.**
> `OWNER_GO_LIVE=FALSE`. Similarity is a candidate signal, never evidence.

## What was tested

Whether adding a local multilingual semantic signal
(`intfloat/multilingual-e5-small`, pinned revision, ONNX fp32, CPU) to
keyword retrieval improves paraphrase and RU↔EN recall **without** increasing
false accepts. Thresholds were frozen before the test split was run, including
the owner's strict rule: **zero growth of false accepts in every category**.

Base code states, kept separate: the early v1–v3 experiment was recorded
against Titan `main` at
`d4007f8573479287ffd97b996ccb1dd01622ddcb`
(`fix(query): honor the configured retrieval budget`); the v4 / v4-blind
sections below were added by PR #558 on top of Titan `main` at
`88b80a9a29fac71bec956e052529a80d7e5c2039` (merge of PR #557). That
retrieval-budget behaviour is already in `main`; this note does not add or
enable any retriever, and the offline synthetic runs did not execute or
modify Titan runtime code at either base.

## Result: FAIL (honest negative)

Test split, 122 synthetic queries, keyword-only (A) vs the frozen runner (B):

| Metric | A | B | Verdict |
|---|---:|---:|---|
| Paraphrase + cross-lingual recall@3 | 0/64 | 52/64 | PASS |
| Exact recall@3 | 32/32 | 32/32 | PASS |
| Hard-negative false accepts | 0/16 | 16/16 | **FAIL (+16)** |
| No-match false accepts | 0/6 | 1/6 | **FAIL (+1)** |
| All unknown-expected false accepts | 0/22 | 17/22 | **FAIL (+17)** |
| Conflict both-in-top3 | 4/4 | 4/4 | PASS |

## Why it failed

Dev-set selection chose `alpha=1.0`, i.e. effectively semantic-only, and the
dev objective traded safety for recall (already 8/10 false accepts on dev).
The FAIL is valid for that frozen runner; it does **not** prove that a
safety-first keyword+semantic design cannot work.

## Safety-first follow-ups: v2 INCONCLUSIVE_DEV, v3 FAIL (recall)

A second design (v2) used a new frozen split, lexicographic dev selection
(false accepts = 0 first, recall second), `alpha` restricted below 1, and a
dual cosine/margin abstain gate. After the owner lowered its RAM gate, v2 ran
and was **INCONCLUSIVE_DEV**: 0/168 dev grid points were admissible because
its keyword path (`keyword hit >= 1`) bypassed keyword-only abstention
(`min_kw=3`); the test split was not opened.

A third design (v3) fixed that gate: a candidate passes only via
`kw_count >= a_min_kw`, or as the single semantic top-1 with
`cosine >= tau` and `margin >= delta`; otherwise the answer is honest
`unknown`. New frozen split (dev 108 / test 216 synthetic queries),
thresholds frozen before the run, zero false-accept growth per category.
Dev selection found 56/168 admissible points and froze
`alpha=0.2, tau=0.92, delta=0.06` (A `min_kw=3`). Test result: **FAIL**.

| Metric (v3 test) | A | B | Verdict |
|---|---:|---:|---|
| Paraphrase + cross-lingual recall@3 | 0/96 | 0/96 | **FAIL (gain 0 pp, need +15 pp and >=70%)** |
| Exact recall@3 | 48/48 | 48/48 | PASS |
| Hard-negative false accepts | 0/48 | 0/48 | PASS (growth 0) |
| No-match false / correct unknown | 0/16, 16/16 | 0/16, 16/16 | PASS |
| All unknown-expected false accepts | 0/64 | 0/64 | PASS (growth 0) |
| Conflict both-in-top3 | 8/8 | 8/8 | PASS |
| Context max chars | 365 | 251 | PASS (<=1200) |

Safety held exactly, but the admissible semantic-rescue point rescued
nothing: every dev point with zero false accepts also had zero
paraphrase/cross-lingual recall. That is the honest safety/recall frontier
for this synthetic setup and encoder, not proof that no design can cross it.
No runtime retriever was changed or enabled.

## v4 diagnostic: proposer + oracle verifier (not a verifier PASS)

A fourth design separated a semantic proposer (top-10 candidates) from an
attribute verifier. A pre-run audit found the verifier received
`query_attributes` including the true entity: an oracle hint. The run
(owner GO, 2026-12-17) is therefore recorded only as a **proposer
diagnostic**; a blind verifier was not tested and no verifier PASS is
claimed. New frozen split dev 108 / test 216.

| Metric (v4 test) | Result |
|---|---:|
| Proposer paraphrase+cross-lingual recall@10 | 33/96 |
| Proposer paraphrase+cross-lingual recall@3 | 18/96 |
| Semantic-only top-3 unknown false accepts | 64/64 |
| Oracle-verifier B paraphrase+cross recall@3 | 33/96 (below 70% threshold) |
| Oracle-verifier B unknown false accepts | 0/64 (oracle, not evidence) |
| Exact / conflict | 48/48, 8/8 |

Even with the oracle, recall stayed below threshold because the relevant
record often was not in the proposer's top-10 (paraphrase 22/48,
cross-lingual 11/48 at recall@10). Next step, if pursued: blind verifier
(attributes extracted from query text only) on a new frozen split.

## v4-blind: blind verifier, FAIL (recall), safety held

The oracle was removed: fixtures carry no `query_attributes`/`attributes`,
and `verify(query_text, candidate_text)` sees only the two texts
(intent/season/status parsed from text, RU/EN stems). Semantic proposer
top-10, cosine gate, then blind verifier; semantic-only ablation at the
same gate. New fixtures (216 records, 324 queries, dev 108 / test 216
frozen), thresholds frozen before the run, zero false-accept growth per
category. Dev selection (safety-first) froze A `min_kw=3`, B `tau=0.88`
(2/6 admissible points). Test result: **FAIL**.

| Metric (v4-blind test) | A | B | Verdict |
|---|---:|---:|---|
| Paraphrase + cross-lingual recall@3 | 5/96 | 0/96 | **FAIL (-5.2 pp, need +15 pp and >=70%)** |
| Exact recall@3 | 48/48 | 48/48 | PASS |
| Hard-negative false accepts | 48/48 | 0/48 | PASS (growth 0) |
| No-match false / correct unknown | 8/16, 8/16 | 0/16, 16/16 | PASS |
| All unknown-expected false accepts | 56/64 | 0/64 | PASS (growth 0) |
| Conflict both-in-top3 | 8/8 | 6/8 | **FAIL (need >=7/8)** |
| Context max chars | 378 | 252 | PASS (<=1200) |

Ablation (not the A/B columns above): **semantic-only without verifier**
gave 48/64 unknown-expected false accepts; **with the blind verifier** it
was 0/64 — the verifier does reduce false accepts.

Honest reading: the blind verifier works as a safety gate on this
synthetic set (false accepts 48/64 semantic-only → 0/64), but at the
safety-admissible cosine gate it rescues no paraphrase/cross-lingual
recall. The bottleneck remains the proposer/gate frontier, not verifier
oracle leakage. This is a dictionary attribute parser, not NLI or
understanding; no runtime retriever was changed or enabled.

## Primary artifacts and reproducibility

Experiment IDs: `OBSERVER-RETRIEVAL-04-VERIFIER` (v4 oracle diagnostic)
and `OBSERVER-RETRIEVAL-04-BLIND-VERIFIER` (v4-blind). Runners, fixture
generators, frozen fixtures with manifest SHAs, frozen thresholds,
encoder lock, raw reports (`REPORT.md`/`REPORT.json`), frozen parameters
and per-query test rows are in
[`observer_retrieval_2026_12_17_artifacts/`](observer_retrieval_2026_12_17_artifacts/README.md),
with the exact commands. The pinned encoder files themselves are not
vendored; download them at the pinned revision and verify SHA-256
against the lock before running — any mismatch is a STOP. A model-free
structural check is
`python3 observer_retrieval_04_blind_verifier/run_v4_blind.py --check-only`
inside that directory.

## Consequence for Titan

- Do not wire semantic similarity into Titan retrieval on the basis of
  recall alone; honest `unknown` / abstain behaviour is a hard gate.
- Any future confirmatory run needs a new frozen split, pre-declared
  safety-first objective, and zero false-accept growth per category.
- DEF-08/DEF-11 status is unchanged by this experiment: owner decision 1A
  stands, P-105 is not accepted, and the overall HOLD was not lifted here.
