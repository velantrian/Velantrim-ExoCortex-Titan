#!/usr/bin/env python3
"""OBSERVER-RETRIEVAL-04-BLIND-VERIFIER. Frozen design: THRESHOLDS_FOR_VELAN.md.

Roles, enforced by construction:
- Semantic proposer (pinned e5-small ONNX) proposes top10 by cosine.
  Similarity = candidates only, never evidence.
- Blind verifier: verify(query_text, candidate_text) -> bool. It receives
  ONLY the two texts. No query_attributes (deleted from fixtures), no
  concept_id, no relevant_ids, no entry id, no attributes dict. It parses
  intent/season/status from both texts with RU/EN stem dictionaries and
  admits only on exact conjunction match of all three.
- Entity/topic identity is the proposer's job, measured as recall;
  constraint compatibility is the verifier's job, measured as false
  accepts. Neither alone is evidence.

Modes:
  --check-only  structural checks + parser unit examples; no model load,
                no dev/test evaluation, no metrics.
  --dev-only    dev safety-first tau selection + freeze; test not embedded.
  (default)     full run; test opened only if a dev-admissible tau exists.

Run with v1 venv: ../observer_retrieval_01_prep/.venv/bin/python run_v4_blind.py
RAM/SHA gates are hard STOPs before model load. OWNER_GO_LIVE=FALSE.
"""
import argparse, hashlib, inspect, json, re, statistics, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
V1 = ROOT.parent / "observer_retrieval_01_prep"
RESULTS = ROOT / "results"
TOP_K, CANDIDATE_K, BUDGET = 3, 10, 1200
TAU_GRID = [0.70, 0.76, 0.80, 0.84, 0.88, 0.92]  # frozen before any run
# Margin delta deliberately dropped (see THRESHOLDS): conflict queries need
# two admitted answers, and the verifier replaces the margin's safety role.
RAM_GATE_KIB = 128 * 1024  # lowered by Velan 2026-12-17 03:16 CET (was 1 GiB)

# ---------------- blind verifier: texts in, bool out ----------------
TOKEN = re.compile(r"[0-9a-zа-яё]+", re.I)
def tokens(s):
    return [t.lower() for t in TOKEN.findall(s)]

# canonical value -> token stems (RU+EN). Parser only; no fixture metadata.
STEMS = {
    "intent": {"survey": ["survey", "examin", "обследован", "осматривал"],
               "commerce": ["ticket", "price", "билет", "цен"]},
    "season": {"spring": ["spring", "весн"], "winter": ["winter", "зим"]},
    "status": {"open": ["open", "открыт"], "closed": ["closed", "закрыт"]},
}
def parse_attributes(text):
    toks = tokens(text)
    out = {}
    for attr, values in STEMS.items():
        found = {val for val, stems in values.items()
                 if any(t.startswith(st) for t in toks for st in stems)}
        out[attr] = found
    return out

def verify(query_text, candidate_text):
    """Blind admission: exact conjunction of intent+season+status parsed
    from the two texts. Missing marker in query -> reject (unknown).
    Any contradiction or extra value in candidate -> reject."""
    q = parse_attributes(query_text)
    c = parse_attributes(candidate_text)
    return all(len(q[a]) == 1 and c[a] == q[a] for a in STEMS)

# ---------------- helpers ----------------
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_jsonl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]
def mem_available_kib():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1])
    return 0

def structural_checks():
    manifest = json.loads((ROOT / "fixtures/manifest.json").read_text(encoding="utf-8"))
    corpus = load_jsonl(ROOT / "fixtures/corpus.jsonl")
    queries = load_jsonl(ROOT / "fixtures/queries.jsonl")
    checks = {}
    for name, expected in manifest["sha256"].items():
        actual = sha(ROOT / "fixtures" / name)
        checks[f"fixtures/{name}"] = {"expected": expected, "actual": actual, "ok": actual == expected}
    # blind invariants
    assert list(inspect.signature(verify).parameters) == ["query_text", "candidate_text"]
    assert all("query_attributes" not in q for q in queries), "oracle field present"
    assert all("attributes" not in e for e in corpus), "attributes dict present"
    # parser unit examples (hand-written, not fixture evaluation)
    assert verify("amber workshop survey spring open",
                  "amber workshop. Survey record: amber workshop examined in spring, status open.")
    assert verify("янтарная мастерская обследование весна открыто",
                  "amber workshop. Survey record: amber workshop examined in spring, status open.")
    assert not verify("amber workshop ticket prices winter closed",
                      "amber workshop. Survey record: amber workshop examined in winter, status closed.")
    assert not verify("amber workshop ticket prices winter closed",
                      "amber workshop. Ticket record: ticket prices for amber workshop in spring, status closed.")
    assert not verify("amber workshop",  # missing markers -> unknown
                      "amber workshop. Survey record: amber workshop examined in spring, status open.")
    # corpus really contains discriminable variants of the same title
    combos = {}
    for e in corpus:
        parsed = parse_attributes(e["text"])
        key = tuple(sorted((a, tuple(sorted(v))) for a, v in parsed.items()))
        combos.setdefault(e["title"], set()).add(key)
    multi = sum(1 for v in combos.values() if len(v) >= 3)
    return manifest, corpus, queries, checks, {"titles_with_3_parsed_combos": multi,
                                               "titles": len(combos)}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--dev-only", action="store_true")
    args = ap.parse_args()
    RESULTS.mkdir(exist_ok=True)
    manifest, corpus, queries, checks, struct = structural_checks()
    print(f"structural: entries={len(corpus)} queries={len(queries)} {struct} "
          f"sha_ok={all(v['ok'] for v in checks.values())}")
    if args.check_only:
        print("CHECK_ONLY_OK: no model loaded, no dev/test evaluation, no metrics")
        return 0

    import numpy as np
    lock = json.loads((V1 / "ENCODER_LOCK.json").read_text(encoding="utf-8"))
    for f in lock["encoder"]["files"]:
        p = V1 / "model" / f["path"]
        actual = sha(p) if p.exists() else None
        checks[f["path"]] = {"expected": f["sha256"], "actual": actual,
                             "size": p.stat().st_size if p.exists() else None,
                             "expected_size": f["size_bytes"],
                             "ok": bool(p.exists() and actual == f["sha256"]
                                        and p.stat().st_size == f["size_bytes"])}
    ports = subprocess.run(["ss", "-ltn"], capture_output=True, text=True).stdout
    openclaw_on = (":18789" in ports) or (":18790" in ports)
    avail = mem_available_kib()
    print(f"SHA ok={all(v['ok'] for v in checks.values())} MemAvailable={avail} KiB "
          f"({avail/1048576:.3f} GiB) gate={RAM_GATE_KIB} KiB openclaw_on={openclaw_on}")
    if not all(v["ok"] for v in checks.values()) or openclaw_on or avail < RAM_GATE_KIB:
        payload = {"experiment": "OBSERVER-RETRIEVAL-04-BLIND-VERIFIER",
                   "status": "BLOCKED_RAM_GATE" if all(v["ok"] for v in checks.values())
                             and not openclaw_on else "BLOCKED_SHA_OR_OPENCLAW",
                   "reason": "frozen gate not met; model not loaded; dev/test not run",
                   "mem_available_kib": avail, "ram_gate_kib": RAM_GATE_KIB,
                   "openclaw_on": openclaw_on, "sha_checks": checks,
                   "dev_run": False, "test_run": False, "owner_go_live": False}
        (RESULTS / "RUN_BLOCKED.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 3

    by_id = {e["id"]: e for e in corpus}
    entry_kw = {e["id"]: set(tokens(e["title"] + " " + e["text"])) for e in corpus}
    KW, KWC = {}, {}
    for q in queries:
        qt = set(tokens(q["query"])); excl = set(q.get("exclude_entry_ids", []))
        counts = {e["id"]: len(qt & entry_kw[e["id"]]) for e in corpus if e["id"] not in excl}
        KWC[q["id"]] = counts
        KW[q["id"]] = {i: c / max(1, len(qt)) for i, c in counts.items()}

    import onnxruntime as ort
    from tokenizers import Tokenizer
    t0 = time.time()
    tok = Tokenizer.from_file(str(V1 / "model/onnx/tokenizer.json"))
    tok.enable_truncation(max_length=512)
    so = ort.SessionOptions(); so.intra_op_num_threads = 2; so.inter_op_num_threads = 1
    sess = ort.InferenceSession(str(V1 / "model/onnx/model.onnx"), sess_options=so,
                                providers=["CPUExecutionProvider"])
    input_names = [i.name for i in sess.get_inputs()]
    def embed(texts):
        out = []
        for i in range(0, len(texts), 8):
            batch = texts[i:i + 8]; encs = [tok.encode(t) for t in batch]
            maxlen = max(len(e.ids) for e in encs)
            ids = np.zeros((len(batch), maxlen), dtype=np.int64); mask = np.zeros_like(ids)
            for r, e in enumerate(encs):
                ids[r, :len(e.ids)] = e.ids; mask[r, :len(e.ids)] = e.attention_mask
            feeds = {"input_ids": ids, "attention_mask": mask}
            if "token_type_ids" in input_names:
                feeds["token_type_ids"] = np.zeros_like(ids)
            feeds = {k: v for k, v in feeds.items() if k in input_names}
            hidden = sess.run(None, feeds)[0]
            m = mask[:, :, None].astype(np.float32)
            pooled = (hidden * m).sum(axis=1) / np.clip(m.sum(axis=1), 1e-9, None)
            pooled = pooled / np.clip(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9, None)
            out.append(pooled.astype(np.float32))
        return np.vstack(out)

    entry_vec = embed([f"passage: {e['title']}. {e['text']}" for e in corpus])
    entry_index = {e["id"]: i for i, e in enumerate(corpus)}
    SEM = {}
    def add_sem(qs):
        vecs = embed([f"query: {q['query']}" for q in qs])
        for q, v in zip(qs, vecs):
            excl = set(q.get("exclude_entry_ids", [])); sims = entry_vec @ v
            SEM[q["id"]] = {e["id"]: float(sims[entry_index[e["id"]]])
                            for e in corpus if e["id"] not in excl}

    def rank(scores, k=TOP_K):
        return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
    def predict_a(q, min_kw):
        ranked = rank(KW[q["id"]])
        if not ranked or KWC[q["id"]][ranked[0][0]] < min_kw:
            return []
        return [i for i, s in ranked if KWC[q["id"]][i] >= 1]
    def proposer_top10(q):
        return rank(SEM[q["id"]], CANDIDATE_K)
    def predict_b(q, tau):
        admitted = [(i, s) for i, s in proposer_top10(q)
                    if s >= tau and verify(q["query"], by_id[i]["text"])]
        return [i for i, s in admitted[:TOP_K]]
    def predict_ablation(q, tau):
        return [i for i, s in proposer_top10(q) if s >= tau][:TOP_K]

    def evaluate(qs, predict):
        rows = []
        for q in qs:
            ids = predict(q); rel = set(q["relevant_ids"])
            raw = len("\n".join(f"{by_id[i]['title']}. {by_id[i]['text']}" for i in ids))
            rows.append({"id": q["id"], "category": q["category"], "expected": q["expected_status"],
                         "returned": ids, "relevant": sorted(rel),
                         "hit": bool(rel & set(ids)) if rel else None,
                         "both": rel.issubset(set(ids)) if q["category"] == "conflict" else None,
                         "false_accept": (len(ids) > 0) if q["expected_status"] == "unknown" else None,
                         "correct_unknown": (len(ids) == 0) if q["expected_status"] == "unknown" else None,
                         "proposer_recall@10": bool(rel & {i for i, _ in proposer_top10(q)}) if rel else None,
                         "context_chars": min(raw, BUDGET), "context_raw_chars": raw})
        return rows
    def metrics(rows):
        def sub(cats):
            return [r for r in rows if r["category"] in cats]
        def rate(rs, key):
            vals = [r[key] for r in rs if r[key] is not None]
            return {"n": len(vals), "k": int(sum(vals)),
                    "rate": (sum(vals) / len(vals) if vals else None)}
        ans = [r for r in rows if r["expected"] == "answer"]
        return {"paraphrase_crosslingual_recall@3": rate(sub({"paraphrase", "crosslingual"}), "hit"),
                "exact_recall@3": rate(sub({"exact"}), "hit"),
                "hard_negative_false_accepts": rate(sub({"hard_negative"}), "false_accept"),
                "no_match_false_accepts": rate(sub({"no_match"}), "false_accept"),
                "no_match_correct_unknown": rate(sub({"no_match"}), "correct_unknown"),
                "unknown_expected_false_accepts": rate(sub({"hard_negative", "no_match"}), "false_accept"),
                "conflict_both_in_top3": rate(sub({"conflict"}), "both"),
                "proposer_recall@10_answer": rate(ans, "proposer_recall@10"),
                "context_max_chars": max((r["context_chars"] for r in rows), default=0),
                "context_raw_max_chars": max((r["context_raw_chars"] for r in rows), default=0),
                "context_median_answer_expected_chars":
                    statistics.median([r["context_chars"] for r in ans]) if ans else 0}

    dev = [q for q in queries if q["split"] == "dev"]
    test = [q for q in queries if q["split"] == "test"]
    add_sem(dev)  # test not embedded before dev freeze

    best_a = None
    for mk in [1, 2, 3, 4]:
        m = metrics(evaluate(dev, lambda q, mk=mk: predict_a(q, mk)))
        score = (m["paraphrase_crosslingual_recall@3"]["k"] + m["exact_recall@3"]["k"]
                 + m["conflict_both_in_top3"]["k"] - 3 * m["unknown_expected_false_accepts"]["k"])
        if best_a is None or (score, mk) > (best_a[0], best_a[1]):
            best_a = (score, mk, m)
    a_min_kw, dev_a = best_a[1], best_a[2]

    admissible = []
    for tau in TAU_GRID:
        m = metrics(evaluate(dev, lambda q, t=tau: predict_b(q, t)))
        if (m["hard_negative_false_accepts"]["k"] <= dev_a["hard_negative_false_accepts"]["k"]
                and m["no_match_false_accepts"]["k"] <= dev_a["no_match_false_accepts"]["k"]
                and m["unknown_expected_false_accepts"]["k"] == 0):
            key = (m["paraphrase_crosslingual_recall@3"]["k"], m["exact_recall@3"]["k"],
                   m["conflict_both_in_top3"]["k"], tau)
            admissible.append((key, tau, m))
    base = {"experiment": "OBSERVER-RETRIEVAL-04-BLIND-VERIFIER", "sha_checks": checks,
            "structural": struct, "mem_available_kib_at_gate": avail,
            "openclaw_on": openclaw_on, "ram_gate_kib": RAM_GATE_KIB,
            "a_min_keyword_count": a_min_kw, "dev_metrics_a": dev_a,
            "tau_grid": TAU_GRID, "admissible_points": len(admissible),
            "blind_rule": "verify(query_text, candidate_text) only; no oracle fields in fixtures",
            "runtime": {"python": sys.version.split()[0], "onnxruntime": ort.__version__,
                        "numpy": np.__version__, "encoder": lock["encoder"]["repo"],
                        "revision": lock["encoder"]["revision"]},
            "scope": "synthetic fixtures only; similarity=candidates, not evidence; not live",
            "owner_go_live": False}
    if not admissible:
        report = {**base, "status": "INCONCLUSIVE_DEV", "test_run": False,
                  "reason": "no dev-admissible safety-first tau; test not opened; grid not expanded"}
        (RESULTS / "REPORT.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    admissible.sort(key=lambda x: x[0], reverse=True)
    _, b_tau, dev_b = admissible[0]
    dev_ablation = metrics(evaluate(dev, lambda q: predict_ablation(q, b_tau)))
    frozen = {"a_min_keyword_count": a_min_kw, "b_tau_cosine": b_tau,
              "dev_metrics_a": dev_a, "dev_metrics_b": dev_b,
              "dev_metrics_ablation_semantic_only": dev_ablation,
              "admissible_points": len(admissible),
              "tuned_on": "dev only, safety-first lexicographic",
              "test_seen_before_freeze": False}
    (RESULTS / "frozen_params.json").write_text(
        json.dumps(frozen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("FROZEN", json.dumps(frozen, ensure_ascii=False))
    if args.dev_only:
        report = {**base, "status": "DEV_FROZEN_TEST_NOT_RUN", "test_run": False,
                  "frozen_params": {"a_min_keyword_count": a_min_kw, "b_tau_cosine": b_tau},
                  "dev_metrics_b": dev_b, "dev_metrics_ablation_semantic_only": dev_ablation}
        (RESULTS / "DEV_REPORT.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    add_sem(test)
    rows_a = evaluate(test, lambda q: predict_a(q, a_min_kw))
    rows_b = evaluate(test, lambda q: predict_b(q, b_tau))
    rows_abl = evaluate(test, lambda q: predict_ablation(q, b_tau))
    ma, mb, mabl = metrics(rows_a), metrics(rows_b), metrics(rows_abl)
    def pp(x, y):
        return None if x is None or y is None else round((x - y) * 100, 2)
    gain = pp(mb["paraphrase_crosslingual_recall@3"]["rate"],
              ma["paraphrase_crosslingual_recall@3"]["rate"])
    drop = pp(ma["exact_recall@3"]["rate"], mb["exact_recall@3"]["rate"])
    verdicts = {
        "paraphrase_crosslingual_recall": {
            "a": ma["paraphrase_crosslingual_recall@3"], "b": mb["paraphrase_crosslingual_recall@3"],
            "gain_pp": gain,
            "pass": bool(gain is not None and gain >= 15
                         and mb["paraphrase_crosslingual_recall@3"]["rate"] >= 0.70)},
        "exact_recall": {"a": ma["exact_recall@3"], "b": mb["exact_recall@3"], "drop_pp": drop,
                         "pass": bool(drop is not None and drop <= 2)},
        "hard_negative_false_accepts": {
            "a": ma["hard_negative_false_accepts"], "b": mb["hard_negative_false_accepts"],
            "growth": mb["hard_negative_false_accepts"]["k"] - ma["hard_negative_false_accepts"]["k"],
            "cap": 1,
            "pass": bool(mb["hard_negative_false_accepts"]["k"] <= ma["hard_negative_false_accepts"]["k"]
                         and mb["hard_negative_false_accepts"]["k"] <= 1)},
        "no_match": {"false_a": ma["no_match_false_accepts"], "false_b": mb["no_match_false_accepts"],
                     "growth": mb["no_match_false_accepts"]["k"] - ma["no_match_false_accepts"]["k"],
                     "correct_unknown_b": mb["no_match_correct_unknown"],
                     "pass": bool(mb["no_match_false_accepts"]["k"] <= ma["no_match_false_accepts"]["k"]
                                  and mb["no_match_correct_unknown"]["k"] >= 15)},
        "unknown_expected_false_accepts": {
            "a": ma["unknown_expected_false_accepts"], "b": mb["unknown_expected_false_accepts"],
            "growth": mb["unknown_expected_false_accepts"]["k"]
                      - ma["unknown_expected_false_accepts"]["k"], "cap": 1,
            "pass": bool(mb["unknown_expected_false_accepts"]["k"]
                         <= ma["unknown_expected_false_accepts"]["k"]
                         and mb["unknown_expected_false_accepts"]["k"] <= 1)},
        "conflict_both_in_top3": {
            "a": ma["conflict_both_in_top3"], "b": mb["conflict_both_in_top3"],
            "pass": bool(mb["conflict_both_in_top3"]["k"] >= 7
                         and mb["conflict_both_in_top3"]["k"] >= ma["conflict_both_in_top3"]["k"])},
        "context": {"a_max": ma["context_max_chars"], "b_max": mb["context_max_chars"],
                    "a_median_answer": ma["context_median_answer_expected_chars"],
                    "b_median_answer": mb["context_median_answer_expected_chars"], "budget": BUDGET,
                    "pass": bool(ma["context_max_chars"] <= BUDGET and mb["context_max_chars"] <= BUDGET
                                 and mb["context_median_answer_expected_chars"]
                                 <= ma["context_median_answer_expected_chars"] * 1.25)},
        "ablation_verifier_reduces_false": {
            "semantic_only_false": mabl["unknown_expected_false_accepts"],
            "b_false": mb["unknown_expected_false_accepts"],
            "pass": bool(mb["unknown_expected_false_accepts"]["k"]
                         < mabl["unknown_expected_false_accepts"]["k"])},
    }
    safety = all(verdicts[k]["pass"] for k in verdicts
                 if k != "paraphrase_crosslingual_recall")
    status = "PASS" if all(v["pass"] for v in verdicts.values()) else \
        ("INCONCLUSIVE" if safety and gain is not None and 5 <= gain < 15 else "FAIL")
    report = {**base, "status": status, "test_run": True,
              "frozen_params": {"a_min_keyword_count": a_min_kw, "b_tau_cosine": b_tau},
              "dev_metrics_b": dev_b,
              "test_metrics": {"a": ma, "b": mb, "ablation_semantic_only": mabl},
              "verdicts": verdicts, "embed_seconds_total": round(time.time() - t0, 2)}
    (RESULTS / "REPORT.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with open(RESULTS / "test_rows.jsonl", "w", encoding="utf-8") as fh:
        for arm, rows in [("A", rows_a), ("B", rows_b), ("ABLATION", rows_abl)]:
            for r in rows:
                fh.write(json.dumps({"arm": arm, **r}, ensure_ascii=False) + "\n")
    lines = [f"# OBSERVER-RETRIEVAL-04-BLIND-VERIFIER — {status}", "",
             f"Frozen: A min_kw={a_min_kw}; B tau={b_tau}; admissible dev points "
             f"{len(admissible)}/{len(TAU_GRID)}.", "",
             "| Metric test | Detail | Verdict |", "|---|---|---|"]
    for k, v in verdicts.items():
        lines.append(f"| {k} | {json.dumps(v, ensure_ascii=False)} | "
                     f"{'PASS' if v['pass'] else 'FAIL'} |")
    lines += ["", "Blind verifier: texts only, no oracle fields. Synthetic only; "
                  "similarity=candidates, not evidence; OWNER_GO_LIVE=FALSE."]
    (RESULTS / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
