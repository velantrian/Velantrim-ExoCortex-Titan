# Entity binding, cross-lingual admission, and the autobiography layer — 2026-12-17

Status: **offline synthetic research only**. No Titan runtime code was
changed or enabled by these experiments. DEF-08/11 HOLD is unchanged and
`OWNER_GO_LIVE=FALSE`. Documentation base: Titan `main` at
`80e42192948c88cd4131e8d5a3350dc47ad3585c` (merge of PR #558).

Primary artifacts (runners, frozen data/config, manifests, raw reports):
[`entity_autobiography_2026_12_17_artifacts/`](entity_autobiography_2026_12_17_artifacts/README.md).

## 1. Entity/dialogue-binding + cross RU↔EN verifier — frozen PASS

### Why

Earlier runs isolated the failure mode precisely: semantics proposes
candidates, but admission was too weak. A long-dialogue confirmatory run
admitted **245/320** answers from a swapped (foreign) dialogue, and
cross-lingual RU↔EN admission was cut by exact-substring entity checks
(documents 2/8 and 1/8; dialogue 9/40). Similarity was being treated as
admission. Full diagnosis:
`entity_autobiography_2026_12_17_artifacts/entity_binding_cross_frozen_2026-12-17/DIAGNOSIS.md`.

### What the verifier sees (no oracle)

- Inputs: query text; query context (`dialogue_id`, optional
  `current_entity` alias from conversation context); candidate text;
  candidate provenance metadata (`dialogue_id`, time, speaker, status,
  `valid_from`/`valid_to`, source type).
- Excluded: relevant id, category, expected answer, gold entity id,
  ready-made true attributes. Scoring code alone sees ground truth.
- Checks: dialogue provenance match; parsed/context entity match after
  transliteration and RU↔EN alias canonicalisation (e.g. Vienna/Вена,
  Milan/Милан, Hannover/Ганновер); country/object/direction/number
  contradiction rejection; superseded status rejected for current-rule
  queries; specific absent attributes rejected; otherwise honest
  `UNKNOWN`. The semantic score is a gate after binding, not evidence.

### Protocol

Calibration on dev only, then code/config/criteria frozen before test
(`tau_bound=0.78`, `tau_general=0.80`, `attr_min=0.34`; code and data
SHA-256 in `frozen_config.json` / `manifest.json`). Test: 3 unseen
synthetic dialogues × 300 turns, 420 questions (60 per category:
exact, paraphrase, thread, supersede, cross, hard-negative, no-match),
plus empty, swapped-with-provenance, swapped-metadata-stripped and
closed-book controls, and a no-verifier ablation.

### Result (joint frozen gate: PASS)

| Category | Candidate@5 | Candidate@20 | Final correct | Coverage |
|---|---:|---:|---:|---:|
| exact | 60/60 | 60/60 | **60/60** | 60/60 |
| paraphrase | 60/60 | 60/60 | **60/60** | 60/60 |
| thread | 14/60 | 60/60 | **60/60** | 60/60 |
| supersede | 60/60 | 60/60 | **60/60** | 60/60 |
| cross RU↔EN | 60/60 | 60/60 | **60/60** | 60/60 |
| hard-negative | — | — | false **0/60** | 0/60 |
| no-match | — | — | false **0/60** | 0/60 |

- Overall positive final **300/300**; negative false accepts **0/120**;
  coverage **300/420**.
- Swapped memory admitted **0/420** with provenance and **0/420** with
  `dialogue_id` stripped; empty/closed-book unknown **420/420**.
- Ablation without verifier: final 191/300, negative false **120/120**,
  coverage 420/420 — in this setup the verifier carries the safety.
- Known weak point: proposer thread candidate@5 is only **14/60**
  (candidate@20 60/60), so admission depends on a wide candidate pool.

### Honest limits

Synthetic templated dialogues and extractive answers. This PASS shows the
binding mechanism works on this frozen set; it is not proof of real
long-dialogue memory, not a runtime change, and not a live authorization.
Unseen real-world aliases may still fail. A non-templated test on real
dialogues/documents was authorized separately and is not reported here.

## 2. Autobiography layer for growing dialogues — design + prototype

Retrieval answers "which fact resembles the query?" The autobiography
layer asks a different question: how did this subject (person, company, or
group) become what it is now; who said, decided, or objected; what
changed and why; what is in force now; and what do we not know — with
provenance for every claim.

Pipeline: growing dialogues → episodes with voice and provenance →
decisions/causes/consequences → goals/values/conflicts → supersede
(history kept, replaced items marked, never deleted) → extractive
autobiography with turn citations → explanation of the path plus honest
`UNKNOWN`. Voices are never merged into one narrator; conflicts stay
open without a silent winner; borrowed autobiography ≠ own experience
(`own_statement` / `other_report` / `member_statement` are distinct
epistemic statuses); fact, interpretation, and hypothesis are labelled
separately.

Prototype evidence (synthetic: 3 subjects — person/company/group —
30 turns growing in 3 stages with state reload in a separate process,
30 questions + 2 controls):

| Metric | Correct |
|---|---:|
| Attribution of voices | **9/9** |
| Timeline | **3/3** |
| Supersede / current state | **6/6** |
| Causal explanation groundedness | **9/9** |
| UNKNOWN (absent causes) | **3/3** |
| Negative controls (swapped subject/voices) | **2/2** |
| False biography claims | **0/45** |

Honest limits: dialogues are templated with explicit markers
(goal/decided/object/instead/because). These numbers verify the pipeline,
provenance, and controls — not understanding of live dialogue and not
consciousness. Implicit causes, irony, RU↔EN aliases, long supersede
chains, and value change without explicit markers remain open.

## Boundaries

- No runtime, wiring, activation, DEF-08/11, or HOLD change.
- Similarity ≠ evidence; retrieval ≠ admission; a synthetic PASS ≠
  scientific validation of real memory.
- `OWNER_GO_LIVE=FALSE`. Any runtime integration or live use requires a
  separate owner decision.
