# OBSERVER v4 — DIAGNOSTIC (oracle verifier, NOT a verifier PASS)

Verifier saw true entity in query_attributes (oracle audit). Blind verifier not tested.

```json
{
  "experiment": "OBSERVER-RETRIEVAL-04-VERIFIER",
  "status": "DIAGNOSTIC_PROPOSER_ORACLE_VERIFIER_NOT_A_VERIFIER_PASS",
  "oracle_warning": "verifier received query_attributes incl true entity; blind verifier NOT tested; thresholds descriptive only",
  "sha_ok": {
    "corpus.jsonl": true,
    "queries.jsonl": true,
    "onnx/model.onnx": true,
    "onnx/tokenizer.json": true,
    "onnx/config.json": true
  },
  "mem_available_kib": 559904,
  "openclaw_on": false,
  "a_min_kw": 4,
  "dev": {
    "A": {
      "para_cross_recall@3": {
        "k": 0,
        "n": 48,
        "rate": 0.0
      },
      "exact_recall@3": {
        "k": 0,
        "n": 24,
        "rate": 0.0
      },
      "hard_false": {
        "k": 0,
        "n": 24,
        "rate": 0.0
      },
      "nomatch_false": {
        "k": 0,
        "n": 8,
        "rate": 0.0
      },
      "nomatch_unknown": {
        "k": 8,
        "n": 8,
        "rate": 1.0
      },
      "unknown_false": {
        "k": 0,
        "n": 32,
        "rate": 0.0
      },
      "conflict_both": {
        "k": 0,
        "n": 4,
        "rate": 0.0
      },
      "ctx_max": 0,
      "ctx_median_answer": 0.0
    },
    "semantic_only": {
      "para_cross_recall@3": {
        "k": 12,
        "n": 48,
        "rate": 0.25
      },
      "exact_recall@3": {
        "k": 24,
        "n": 24,
        "rate": 1.0
      },
      "hard_false": {
        "k": 24,
        "n": 24,
        "rate": 1.0
      },
      "nomatch_false": {
        "k": 8,
        "n": 8,
        "rate": 1.0
      },
      "nomatch_unknown": {
        "k": 0,
        "n": 8,
        "rate": 0.0
      },
      "unknown_false": {
        "k": 32,
        "n": 32,
        "rate": 1.0
      },
      "conflict_both": {
        "k": 4,
        "n": 4,
        "rate": 1.0
      },
      "ctx_max": 374,
      "ctx_median_answer": 327.5
    },
    "oracle_B": {
      "para_cross_recall@3": {
        "k": 19,
        "n": 48,
        "rate": 0.3958333333333333
      },
      "exact_recall@3": {
        "k": 24,
        "n": 24,
        "rate": 1.0
      },
      "hard_false": {
        "k": 0,
        "n": 24,
        "rate": 0.0
      },
      "nomatch_false": {
        "k": 0,
        "n": 8,
        "rate": 0.0
      },
      "nomatch_unknown": {
        "k": 8,
        "n": 8,
        "rate": 1.0
      },
      "unknown_false": {
        "k": 0,
        "n": 32,
        "rate": 0.0
      },
      "conflict_both": {
        "k": 4,
        "n": 4,
        "rate": 1.0
      },
      "ctx_max": 341,
      "ctx_median_answer": 102.0
    },
    "proposer": {
      "exact": {
        "recall@10": 24,
        "recall@3": 24,
        "n": 24
      },
      "paraphrase": {
        "recall@10": 15,
        "recall@3": 11,
        "n": 24
      },
      "crosslingual": {
        "recall@10": 4,
        "recall@3": 1,
        "n": 24
      },
      "conflict": {
        "recall@10": 4,
        "recall@3": 4,
        "n": 4
      },
      "para_cross": {
        "recall@10": 19,
        "recall@3": 12,
        "n": 48
      }
    }
  },
  "test": {
    "A": {
      "para_cross_recall@3": {
        "k": 0,
        "n": 96,
        "rate": 0.0
      },
      "exact_recall@3": {
        "k": 0,
        "n": 48,
        "rate": 0.0
      },
      "hard_false": {
        "k": 0,
        "n": 48,
        "rate": 0.0
      },
      "nomatch_false": {
        "k": 0,
        "n": 16,
        "rate": 0.0
      },
      "nomatch_unknown": {
        "k": 16,
        "n": 16,
        "rate": 1.0
      },
      "unknown_false": {
        "k": 0,
        "n": 64,
        "rate": 0.0
      },
      "conflict_both": {
        "k": 0,
        "n": 8,
        "rate": 0.0
      },
      "ctx_max": 0,
      "ctx_median_answer": 0.0
    },
    "semantic_only": {
      "para_cross_recall@3": {
        "k": 18,
        "n": 96,
        "rate": 0.1875
      },
      "exact_recall@3": {
        "k": 48,
        "n": 48,
        "rate": 1.0
      },
      "hard_false": {
        "k": 48,
        "n": 48,
        "rate": 1.0
      },
      "nomatch_false": {
        "k": 16,
        "n": 16,
        "rate": 1.0
      },
      "nomatch_unknown": {
        "k": 0,
        "n": 16,
        "rate": 0.0
      },
      "unknown_false": {
        "k": 64,
        "n": 64,
        "rate": 1.0
      },
      "conflict_both": {
        "k": 8,
        "n": 8,
        "rate": 1.0
      },
      "ctx_max": 383,
      "ctx_median_answer": 323.0
    },
    "oracle_B": {
      "para_cross_recall@3": {
        "k": 33,
        "n": 96,
        "rate": 0.34375
      },
      "exact_recall@3": {
        "k": 48,
        "n": 48,
        "rate": 1.0
      },
      "hard_false": {
        "k": 0,
        "n": 48,
        "rate": 0.0
      },
      "nomatch_false": {
        "k": 0,
        "n": 16,
        "rate": 0.0
      },
      "nomatch_unknown": {
        "k": 16,
        "n": 16,
        "rate": 1.0
      },
      "unknown_false": {
        "k": 0,
        "n": 64,
        "rate": 0.0
      },
      "conflict_both": {
        "k": 8,
        "n": 8,
        "rate": 1.0
      },
      "ctx_max": 329,
      "ctx_median_answer": 105.0
    },
    "proposer": {
      "exact": {
        "recall@10": 48,
        "recall@3": 48,
        "n": 48
      },
      "paraphrase": {
        "recall@10": 22,
        "recall@3": 15,
        "n": 48
      },
      "crosslingual": {
        "recall@10": 11,
        "recall@3": 3,
        "n": 48
      },
      "conflict": {
        "recall@10": 8,
        "recall@3": 8,
        "n": 8
      },
      "para_cross": {
        "recall@10": 33,
        "recall@3": 18,
        "n": 96
      }
    }
  },
  "owner_go_live": false
}
```
