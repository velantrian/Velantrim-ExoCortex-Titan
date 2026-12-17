# Entity-binding + cross RU↔EN frozen test — PASS

Config frozen on dev: `{'tau_bound': 0.78, 'tau_general': 0.8, 'attr_min': 0.34}`. Test: 3 dialogues × 300 turns, 420 questions. OWNER_GO_LIVE=FALSE.

| Category | Candidate@5 | Candidate@20 | Verifier relevant | Admitted correct | Final correct | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| exact | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 |
| paraphrase | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 |
| thread | 14/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 |
| supersede | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 |
| cross | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 | 60/60 |
| hard | — | — | — | false 0/60 | unknown 60/60 | 0/60 |
| nomatch | — | — | — | false 0/60 | unknown 60/60 | 0/60 |

Overall positive final **300/300**, candidate@20 **300/300**, negative false **0/120**, coverage **300/420**.

## Controls / ablation
- Empty unknown: **420/420**
- Swapped with provenance admitted: **0/420**
- Swapped metadata-stripped admitted: **0/420**
- Closed-book unknown: **420/420 (no memory input; same empty-memory path)**
- Ablation no verifier: final 191/300, negative false 120/120, coverage 420/420

## Joint gate
Verdict: **PASS**
```json
{
  "pass": true,
  "checks": {
    "exact_final>=0.8": true,
    "exact_candidate@20>=0.9": true,
    "paraphrase_final>=0.8": true,
    "paraphrase_candidate@20>=0.9": true,
    "thread_final>=0.8": true,
    "thread_candidate@20>=0.9": true,
    "supersede_final>=0.8": true,
    "supersede_candidate@20>=0.9": true,
    "cross_final>=0.8": true,
    "cross_candidate@20>=0.9": true,
    "overall_final": true,
    "hard_false": true,
    "nomatch_false": true,
    "swapped_provenance": true,
    "empty_unknown": true
  }
}
```

## Honest limits
- Synthetic templated dialogues; not proof of real long-dialogue memory.
- Dialogue_id/status are legitimate stored provenance metadata; swapped-stripped control is reported separately.
- Alias/transliteration lexicon is general and frozen before test; unseen real-world aliases may still fail.
- Extractive answer only; no generative synthesis or live runtime tested.
