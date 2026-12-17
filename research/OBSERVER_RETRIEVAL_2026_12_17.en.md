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

Base code state: Titan `main` at
`d4007f8573479287ffd97b996ccb1dd01622ddcb`
(`fix(query): honor the configured retrieval budget`). That retrieval-budget
behaviour is already in `main`; this note does not add or enable any retriever.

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

## Safety-first follow-up

A second design was prepared with a new frozen split, lexicographic
dev selection (false accepts = 0 first, recall second), `alpha` restricted
below 1, and a dual cosine/margin abstain gate. Its first run was
**BLOCKED** by the frozen RAM gate (0.514 GiB available < 1 GiB); the model
was not loaded and dev/test were not run. No result is claimed for it.

## Consequence for Titan

- Do not wire semantic similarity into Titan retrieval on the basis of
  recall alone; honest `unknown` / abstain behaviour is a hard gate.
- Any future confirmatory run needs a new frozen split, pre-declared
  safety-first objective, and zero false-accept growth per category.
- DEF-08/DEF-11 status is unchanged by this experiment: owner decision 1A
  stands, P-105 is not accepted, and the overall HOLD was not lifted here.
