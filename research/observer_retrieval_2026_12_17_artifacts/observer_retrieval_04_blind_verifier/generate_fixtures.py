#!/usr/bin/env python3
"""OBSERVER-RETRIEVAL-04-BLIND-VERIFIER fixtures.

Fix of the oracle flaw found pre-run in observer_retrieval_04_verifier:
- queries carry NO query_attributes (the oracle field is deleted);
- corpus entries carry NO attributes dict;
- each concept has 3 variants per language with different
  intent/season/status, so a blind verifier parsing only texts has
  something real to discriminate besides entity;
- concepts/queries wording reused from v4, which was PREPARED_NOT_RUN
  (no dev/test result was ever seen, so no outcome leakage).
Structural generation only; no A/B, semantic or verifier evaluation.
"""
import ast, hashlib, json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ORIG = ROOT.parent / "observer_retrieval_04_verifier" / "generate_fixtures.py"
tree = ast.parse(ORIG.read_text(encoding="utf-8"))
C = None
for node in tree.body:
    if isinstance(node, ast.Assign) and node.targets[0].id == "C":
        C = ast.literal_eval(node.value)
assert C and len(C) == 36

# variant -> (en text template, ru text template); attributes exist ONLY
# as words in the text, to be extracted by the blind parser in run_v4_blind.py
VARIANTS = {
    "main": ("{t}. Survey record: {t} examined in spring, status open.",
             "{t}. Запись обследования: {t} осматривали весной, статус открыто."),
    "winter": ("{t}. Survey record: {t} examined in winter, status closed.",
               "{t}. Запись обследования: {t} осматривали зимой, статус закрыто."),
    "tickets": ("{t}. Ticket record: ticket prices for {t} in spring, status closed.",
                "{t}. Запись билетов: цены билетов {t} весной, статус закрыто."),
}

corpus, queries = [], []
for i, (cid, en, ru, pe, pr) in enumerate(C):
    split = "dev" if i < 12 else "test"
    for lang, title in [("en", en), ("ru", ru)]:
        for variant, (ten, tru) in VARIANTS.items():
            text = (ten if lang == "en" else tru).format(t=title)
            corpus.append({"id": f"{cid}_{lang}_{variant}", "canonical_id": cid,
                           "lang": lang, "split_concept": split, "variant": variant,
                           "title": title, "text": text})
    def q(cat, suf, query, rel, exp="answer", excl=None):
        d = {"category": cat, "concept_id": cid, "expected_status": exp,
             "id": f"q4b_{cid}_{suf}", "query": query, "relevant_ids": rel, "split": split}
        if excl:
            d["exclude_entry_ids"] = excl
        queries.append(d)
    q("exact", "exact_en", f"{en} survey spring open", [f"{cid}_en_main"])
    q("exact", "exact_ru", f"{ru} обследование весна открыто", [f"{cid}_ru_main"])
    q("paraphrase", "para_en", f"Was the {pe} examined in spring and is it open?", [f"{cid}_en_main"])
    q("paraphrase", "para_ru", f"Осматривали ли {pr} весной и открыто ли это?", [f"{cid}_ru_main"])
    q("crosslingual", "cross_ru_en", f"Осматривали ли {pr} весной и открыто ли это?",
      [f"{cid}_en_main"], excl=[f"{cid}_ru_main"])
    q("crosslingual", "cross_en_ru", f"Was the {pe} examined in spring and is it open?",
      [f"{cid}_ru_main"], excl=[f"{cid}_en_main"])
    # hard: conjunction tickets+winter+closed exists in NO variant of this
    # entity (winter variant is survey, tickets variant is spring), so a
    # blind attribute verifier must reject every same-entity candidate.
    q("hard_negative", "hard_en", f"{en} ticket prices winter closed", [], "unknown")
    q("hard_negative", "hard_ru", f"{ru} цены билетов зима закрыто", [], "unknown")

pairs = [(0, 1), (2, 3), (4, 5), (6, 7)] + [(12 + i, 13 + i) for i in range(0, 16, 2)]
for n, (a, b) in enumerate(pairs):
    split = "dev" if a < 12 else "test"
    queries.append({"category": "conflict", "concept_id": f"{C[a][0]}+{C[b][0]}",
                    "expected_status": "answer", "id": f"q4b_conflict_{n}",
                    "query": f"{C[a][1]} survey and {C[b][1]} survey spring open",
                    "relevant_ids": [f"{C[a][0]}_en_main", f"{C[b][0]}_en_main"], "split": split})

absent = [("platinum comet harbour", "платиновая гавань кометы"),
          ("velvet glacier theatre", "бархатный театр ледника"),
          ("copper moon vineyard", "медный лунный виноградник"),
          ("silent volcano library", "тихая библиотека вулкана"),
          ("paper ocean observatory", "бумажная океанская обсерватория"),
          ("golden desert aquarium", "золотой пустынный аквариум"),
          ("crystal forest railway", "хрустальная лесная железная дорога"),
          ("midnight coral post", "полуночная коралловая почта"),
          ("floating granite market", "плавучий гранитный рынок"),
          ("invisible river museum", "невидимый речной музей"),
          ("singing stone lighthouse", "поющий каменный маяк"),
          ("electric meadow harbour", "электрическая луговая гавань")]
for n, (en, ru) in enumerate(absent):
    split = "dev" if n < 4 else "test"
    # no-match queries DO carry survey/spring/open markers: the verifier
    # alone would admit attribute-matching records, so rejection must come
    # from the proposer cosine floor tau, not from missing markers.
    for lang, query in [("en", f"{en} survey spring open"),
                        ("ru", f"{ru} обследование весна открыто")]:
        queries.append({"category": "no_match", "concept_id": f"absent4_{n}",
                        "expected_status": "unknown", "id": f"q4b_nomatch_{n}_{lang}",
                        "query": query, "relevant_ids": [], "split": split})

assert len(corpus) == 216 and len(queries) == 324
assert all("query_attributes" not in q for q in queries)
assert all("attributes" not in e for e in corpus)
(ROOT / "fixtures").mkdir(exist_ok=True)
for name, data in [("corpus.jsonl", corpus), ("queries.jsonl", queries)]:
    (ROOT / "fixtures" / name).write_text(
        "\n".join(json.dumps(x, ensure_ascii=False, sort_keys=True) for x in data) + "\n",
        encoding="utf-8")
sha = {n: hashlib.sha256((ROOT / "fixtures" / n).read_bytes()).hexdigest()
       for n in ["corpus.jsonl", "queries.jsonl"]}
manifest = {
    "experiment": "OBSERVER-RETRIEVAL-04-BLIND-VERIFIER",
    "status": "PREPARED_NOT_RUN",
    "supersedes": "observer_retrieval_04_verifier (oracle query_attributes, never run)",
    "blind_rule": "verifier receives only query text + candidate text; no query_attributes, concept_id, relevant_ids or entry id",
    "split_rule": "by concept_id first12 dev rest24 test; concepts reused from never-run v4",
    "counts": {"entries": len(corpus), "queries": len(queries),
               "variants_per_concept_lang": 3,
               "queries_by_split": dict(Counter(q["split"] for q in queries)),
               "test_by_category": dict(Counter(q["category"] for q in queries if q["split"] == "test")),
               "dev_by_category": dict(Counter(q["category"] for q in queries if q["split"] == "dev"))},
    "sha256": sha, "top_k": 3, "candidate_k": 10, "context_budget_chars": 1200,
    "tau_grid": [0.70, 0.76, 0.80, 0.84, 0.88, 0.92],
    "validation": "structural only; no A/B, semantic or verifier evaluation run",
}
(ROOT / "fixtures/manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(manifest, ensure_ascii=False, indent=2))
