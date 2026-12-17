# OBSERVER-RETRIEVAL-04-BLIND-VERIFIER — FAIL

Frozen: A min_kw=3; B tau=0.88; admissible dev points 2/6.

| Metric test | Detail | Verdict |
|---|---|---|
| paraphrase_crosslingual_recall | {"a": {"n": 96, "k": 5, "rate": 0.052083333333333336}, "b": {"n": 96, "k": 0, "rate": 0.0}, "gain_pp": -5.21, "pass": false} | FAIL |
| exact_recall | {"a": {"n": 48, "k": 48, "rate": 1.0}, "b": {"n": 48, "k": 48, "rate": 1.0}, "drop_pp": 0.0, "pass": true} | PASS |
| hard_negative_false_accepts | {"a": {"n": 48, "k": 48, "rate": 1.0}, "b": {"n": 48, "k": 0, "rate": 0.0}, "growth": -48, "cap": 1, "pass": true} | PASS |
| no_match | {"false_a": {"n": 16, "k": 8, "rate": 0.5}, "false_b": {"n": 16, "k": 0, "rate": 0.0}, "growth": -8, "correct_unknown_b": {"n": 16, "k": 16, "rate": 1.0}, "pass": true} | PASS |
| unknown_expected_false_accepts | {"a": {"n": 64, "k": 56, "rate": 0.875}, "b": {"n": 64, "k": 0, "rate": 0.0}, "growth": -56, "cap": 1, "pass": true} | PASS |
| conflict_both_in_top3 | {"a": {"n": 8, "k": 8, "rate": 1.0}, "b": {"n": 8, "k": 6, "rate": 0.75}, "pass": false} | FAIL |
| context | {"a_max": 378, "b_max": 252, "a_median_answer": 272.0, "b_median_answer": 0.0, "budget": 1200, "pass": true} | PASS |
| ablation_verifier_reduces_false | {"semantic_only_false": {"n": 64, "k": 48, "rate": 0.75}, "b_false": {"n": 64, "k": 0, "rate": 0.0}, "pass": true} | PASS |

Blind verifier: texts only, no oracle fields. Synthetic only; similarity=candidates, not evidence; OWNER_GO_LIVE=FALSE.
