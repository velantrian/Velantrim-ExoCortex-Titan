# Entity binding + autobiography layer 2026-12-17 — primary artifacts

Primary materials for independent recomputation of the two offline
experiments recorded in
[`../ENTITY_BINDING_AUTOBIOGRAPHY_2026_12_17.en.md`](../ENTITY_BINDING_AUTOBIOGRAPHY_2026_12_17.en.md)
([русская версия](../ENTITY_BINDING_AUTOBIOGRAPHY_2026_12_17.ru.md)).
Synthetic offline experiments only: no Titan runtime code is changed or
enabled by these files, similarity is a candidate signal, never evidence,
and `OWNER_GO_LIVE=FALSE`. Documentation base: Titan `main` at
`80e42192948c88cd4131e8d5a3350dc47ad3585c`.

## Layout (mirrors the original sandbox paths)

```text
entity_binding_cross_frozen_2026-12-17/
  run_entity_binding.py     runner + deterministic dev/test generators
  dev_data.json             frozen dev dialogues/questions (calibration)
  test_data.json            frozen test dialogues/questions
  dev_calibration.json      full dev grid
  frozen_config.json        config/criteria frozen before test + SHAs
  manifest.json             SHA-256 of code/data/reports
  DIAGNOSIS.md              why swapped/cross failed before the fix
  REPORT.md  SUMMARY.md     raw result reports
  REPORT.json.gz            full raw report incl. rows (gzip of REPORT.json;
                            decompressed SHA-256 in manifest.json)
autobiography_layer_2026-12-17/
  DESIGN.md  README.md  SUMMARY.md  REPORT.md  REPORT.json  MANIFEST.json
  prototype.py  run_all.py
  data/{dialogues,questions,ground_truth}.json
  results/*.json            stage states, answers, swapped controls
real_dialogues_documents_test_2026-12-17/
  SUMMARY.md  REPORT.md  REPORT.json  manifest.json
  documents/{SUMMARY.md,frozen_config.json,manifest.json}
  dialogues/{SUMMARY.md,frozen_config.json,manifest.json}
  (aggregate only: real corpora/journal/questions/row excerpts not
  vendored for privacy; SHA manifests retained for owner-side checks)
observer_retrieval_01_prep/
  ENCODER_LOCK.json         pinned encoder + file SHAs (encoder not vendored)
```

The entity-binding runner resolves encoder files as
`../observer_retrieval_01_prep/model/onnx/{model.onnx,tokenizer.json}`,
exactly as in the original sandbox; the layout above preserves that
relative path. Ground truth (`rel`/`expect`, autobiography
`ground_truth.json`) is read only by scoring/evaluate code, never by the
verifier or the autobiography prototype ingest/query path.

## Encoder (not vendored)

`intfloat/multilingual-e5-small` at revision
`614241f622f53c4eeff9890bdc4f31cfecc418b3`, official ONNX fp32, MIT.
Download only the three pinned files into
`observer_retrieval_01_prep/model/onnx/` and verify SHA-256/size against
`ENCODER_LOCK.json` before any run; any mismatch is a STOP, not a run:

- `onnx/model.onnx` — 470268510 bytes,
  `ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665`
- `onnx/tokenizer.json` — 17082730 bytes,
  `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39`
- `onnx/config.json` — 653 bytes,
  `bbb7c1333fc4b3e27fbc9cd5d2070aabcc1d4dfb99917c3633e772f97545a6b6`

Runtime used for the recorded entity-binding run: Python 3.12,
onnxruntime 1.32.0, tokenizers 0.23.3, numpy, CPU only, no torch, no
external API after the pinned download. Prefixes `query:` / `passage:`,
mean pooling over the attention mask, then L2 normalization. The
autobiography prototype is pure standard-library Python.

## Commands

Entity binding (encoder files in place as above; `dev` recalibrates and
rewrites `frozen_config.json`, `test` refuses to run if the code SHA
differs from the frozen one — to reproduce the recorded result, run
`test` against the committed frozen config, or run `dev` then `test` in a
scratch copy):

```bash
cd entity_binding_cross_frozen_2026-12-17
python3 run_entity_binding.py dev
python3 run_entity_binding.py test
gzip -dc REPORT.json.gz | sha256sum   # compare manifest.json report_json_sha256
```

Autobiography layer (no encoder needed; overwrites its own `results/`
and reports):

```bash
cd autobiography_layer_2026-12-17
python3 run_all.py
```

## Recorded results (see REPORT.md files for full tables)

- Entity binding frozen test: final **300/300**, cross RU↔EN **60/60**,
  negative false **0/120**, swapped admitted **0/420** (also **0/420**
  metadata-stripped), empty/closed-book unknown **420/420**; ablation
  without verifier final 191/300, false **120/120**. Joint gate PASS on
  templated synthetic dialogues only.
- Autobiography prototype: voices **9/9**, timeline **3/3**, supersede
  **6/6**, causal groundedness **9/9**, UNKNOWN **3/3**, controls **2/2**,
  false biography claims **0/45**. Templated synthetic dialogues with
  explicit markers only.

- Non-templated real documents/dialogues (exploratory/non-blind): joint
  **FAIL**. Documents final 30/40, candidate@20 38/40, cross 7/8, thread
  2/8, negative false 1/16, swapped 0/56, ablation false 16/16.
  Dialogue/journal final 19/30, candidate@20 29/30, cross 2/6, thread
  2/6, negative false 1/12, swapped 0/42, ablation false 12/12 (PASS by
  its frozen criteria). Real-journal autobiography 8/10, false biography
  claims 0/71, decision+reason+consequence 0/2.
