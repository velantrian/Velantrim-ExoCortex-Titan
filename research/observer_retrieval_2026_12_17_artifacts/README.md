# Observer retrieval 2026-12-17 — primary artifacts (v4 / v4-blind)

Primary materials for independent recomputation of the v4 oracle diagnostic
and the v4-blind run recorded in
[`../OBSERVER_RETRIEVAL_2026_12_17.en.md`](../OBSERVER_RETRIEVAL_2026_12_17.en.md)
([русская версия](../OBSERVER_RETRIEVAL_2026_12_17.ru.md)).
Offline synthetic experiment only: no Titan runtime code is changed or
enabled by these files, similarity is a candidate signal, never evidence,
and `OWNER_GO_LIVE=FALSE`.

## Experiment IDs and bases

- `OBSERVER-RETRIEVAL-04-VERIFIER` — v4 semantic proposer + **oracle**
  attribute verifier (verifier received `query_attributes` including the
  true entity). Diagnostic only; **not** a verifier PASS.
- `OBSERVER-RETRIEVAL-04-BLIND-VERIFIER` — v4-blind: fixtures carry no
  `query_attributes`/`attributes`; `verify(query_text, candidate_text)`
  sees only the two texts. Result: FAIL on recall, safety held.
- Early v1–v3 experiment base: Titan `main` at
  `d4007f8573479287ffd97b996ccb1dd01622ddcb`.
- v4 / v4-blind documentation PR #558 base: Titan `main` at
  `88b80a9a29fac71bec956e052529a80d7e5c2039` (merge of PR #557).
  The experiment itself ran offline on synthetic fixtures; it did not run
  against, or modify, Titan runtime code at either base.

## Layout (mirrors the original sandbox paths)

```text
observer_retrieval_01_prep/ENCODER_LOCK.json        pinned encoder + file SHAs
observer_retrieval_04_verifier/                     v4 oracle diagnostic
  THRESHOLDS_FOR_VELAN.md                           frozen thresholds/design
  generate_fixtures.py  run_v4.py
  fixtures/{manifest.json,corpus.jsonl,queries.jsonl}
  results/{REPORT.md,REPORT.json}
observer_retrieval_04_blind_verifier/               v4-blind
  THRESHOLDS_FOR_VELAN.md                           frozen thresholds/design
  generate_fixtures.py  run_v4_blind.py
  fixtures/{manifest.json,corpus.jsonl,queries.jsonl}
  results/{REPORT.md,REPORT.json,frozen_params.json,test_rows.jsonl}
```

The runners resolve the encoder lock as
`../observer_retrieval_01_prep/ENCODER_LOCK.json` and encoder files under
`../observer_retrieval_01_prep/model/…`, exactly as in the original
sandbox; the layout above preserves those relative paths unchanged.

Historical-status note: `fixtures/manifest.json` files and
`ENCODER_LOCK.json` are the pre-run frozen artifacts, so their `status`
fields still read `PREPARED_NOT_RUN…`, and the v4-blind manifest still
calls the v4 oracle design "never run". Those fields describe the state
when the fixtures were frozen, before the owner later authorized running
v4 as a diagnostic and v4-blind in full. They are kept verbatim for
provenance; the run outcomes are in `results/REPORT.*`.

## Encoder (not vendored)

`intfloat/multilingual-e5-small` at revision
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, official ONNX fp32, MIT.
Download only the three pinned files into
`observer_retrieval_01_prep/model/` and verify SHA-256/size against
`ENCODER_LOCK.json` before any run; any mismatch is a STOP, not a run:

- `onnx/model.onnx` — 470268510 bytes,
  `ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665`
- `onnx/tokenizer.json` — 17082730 bytes,
  `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39`
- `onnx/config.json` — 653 bytes,
  `bbb7c1333fc4b3e27fbc9cd5d2070aabcc1d4dfb99917c3633e772f97545a6b6`

Runtime used for the recorded runs: Python 3.12.3, onnxruntime 1.32.0,
tokenizers 0.23.3, numpy 1.26.4, CPU only, no torch, no external API
after the pinned download. Prefixes `query:` / `passage:`, mean pooling
over the attention mask, then L2 normalization.

## Commands

Structural check of the blind fixtures (no model load, no metrics):

```bash
python3 observer_retrieval_04_blind_verifier/run_v4_blind.py --check-only
# structural: entries=216 queries=324 {...} sha_ok=True
# CHECK_ONLY_OK: no model loaded, no dev/test evaluation, no metrics
```

Full runs (encoder files in place as above; each runner re-verifies
fixture and encoder SHAs and its RAM gate before loading the model, and
overwrites its own `results/`):

```bash
python3 observer_retrieval_04_verifier/run_v4.py
python3 observer_retrieval_04_blind_verifier/run_v4_blind.py
```

Fixture SHAs (also in each `fixtures/manifest.json`):

- v4 `corpus.jsonl`
  `7bd58e588b4d427dfbd78a451e1b6e1eebd1e7876f4e6e30c6afc19387c15e94`
- v4 `queries.jsonl`
  `ec1b58b2ffaf5f914b28509aa837cda19ce1031053a3c44060e2048e21d23c17`
- v4-blind `corpus.jsonl`
  `171d672b4f9fcee364508ef41c722670f70e5d76e4d1341b114f3f818f55adc0`
- v4-blind `queries.jsonl`
  `e5ac325799acce744c3516314060a831b77b320e7b423979a5b2e3ddf706419a`

Ablation labels, stated explicitly: on the v4-blind test split,
**semantic-only without verifier** gave 48/64 unknown-expected false
accepts; **with the blind verifier** it was 0/64. These are not the
keyword-only A / gated B columns of the main table.
