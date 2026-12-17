#!/usr/bin/env python3
"""Offline autobiography-layer prototype. Explicit-marker parser over raw turns.
Ground truth is never read here except in evaluate mode (separate process)."""
import argparse, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

REGISTRY = {"mira": ["мира", "миры", "мире", "миру"],
            "nordwind": ["nordwind"],
            "atlas_circle": ["atlas circle"]}
STOP = {"вместо", "теперь", "только", "потому", "что", "мы", "я", "на", "в", "и", "к", "с", "для", "ради", "без", "не", "это", "как", "от", "по", "за", "против"}

def stems(text):
    return {w[:6] for w in re.findall(r"[a-zа-яё0-9]+", text.lower()) if len(w) > 3 and w not in STOP}

def classify(text):
    t = text.lower()
    if "возража" in t: return "objection"
    if any(k in t for k in ("решил", "решила", "решили", "выбираю", "выбираем")): return "decision"
    if "цель" in t: return "goal"
    if "ценю" in t or "ценность" in t: return "value"
    if any(k in t for k in ("привёл", "привела", "привело")): return "consequence"
    return "fact"

def cause_of(text):
    m = re.search(r"потому что (.+?)\.?$", text, re.I)
    if m: return m.group(1)
    m = re.search(r"из-за (.+?)\.?$", text, re.I)
    return m.group(1) if m else None

def topic_stance(text):
    t = text.lower(); topic = None
    if "берлин" in t or "переезд" in t: topic = "location"
    elif "исходн" in t: topic = "open_code"
    elif "публичн" in t: topic = "public_archive"
    stance = "for" if re.search(r"\bя за\b", t) else ("against" if "я против" in t or "возража" in t else None)
    return topic, stance

def parse_turn(subject, turn):
    topic, stance = topic_stance(turn["text"])
    if subject["type"] == "person":
        epistemic = "own_statement" if turn["speaker"] == subject["name"] else "other_report"
    else:
        epistemic = "member_statement"
    return {"turn_id": turn["id"], "time": turn["time"], "voice": turn["speaker"],
            "type": classify(turn["text"]), "text": turn["text"], "cause": cause_of(turn["text"]),
            "topic": topic, "stance": stance, "epistemic": epistemic,
            "status": "active", "superseded_by": None}

def recompute(subj):
    ev = subj["events"]
    for e in ev: e["status"], e["superseded_by"] = "active", None
    for i, e in enumerate(ev):
        if e["type"] == "decision" and "вместо" in e["text"].lower():
            for p in ev[:i]:
                if p["type"] == "decision" and stems(p["text"]) & stems(e["text"]):
                    p["status"], p["superseded_by"] = "superseded", e["turn_id"]
        if e["type"] == "goal" and e["text"].lower().startswith("теперь"):
            for p in ev[:i]:
                if p["type"] == "goal": p["status"], p["superseded_by"] = "superseded", e["turn_id"]
    conflicts = []
    by_topic = defaultdict(list)
    for e in ev:
        if e["topic"] and e["stance"]: by_topic[e["topic"]].append(e)
    for topic, items in by_topic.items():
        if {x["stance"] for x in items} == {"for", "against"}:
            conflicts.append({"topic": topic, "voices": [x["voice"] for x in items],
                              "turn_ids": [x["turn_id"] for x in items], "status": "open"})
    subj["conflicts"] = conflicts
    # subject binding: dominant registry mention vs claimed subject
    counts = Counter()
    for e in ev:
        low = e["text"].lower()
        for sid, aliases in REGISTRY.items():
            if any(a in low for a in aliases): counts[sid] += 1
    claimed = subj["claimed_subject"]["id"]
    detected = counts.most_common(1)[0][0] if counts else None
    subj["binding"] = {"claimed": claimed, "detected": detected, "mentions": dict(counts),
                       "status": "mismatch" if detected and detected != claimed and counts.get(claimed, 0) == 0 else "ok"}
    # autobiography: extractive fact claims + one labelled interpretation
    claims = [{"kind": "fact", "text": f"{e['time']} {e['voice']}: {e['text']}", "citations": [e["turn_id"]]}
              for e in ev if e["type"] in ("goal", "value", "decision", "objection", "consequence")]
    goals = [e for e in ev if e["type"] == "goal"]
    if len(goals) >= 2:
        claims.append({"kind": "interpretation",
                       "text": f"Путь цели: от «{goals[0]['text']}» к «{goals[-1]['text']}»",
                       "citations": [goals[0]["turn_id"], goals[-1]["turn_id"]]})
    subj["autobiography"] = claims

def ingest(args):
    data = json.loads(Path(args.dialogues).read_text())
    state = json.loads(Path(args.state_in).read_text()) if args.state_in else {"subjects": {}}
    for dlg in data["dialogues"]:
        subj_meta = dlg["claimed_subject"]; sid = subj_meta["id"]
        subj = state["subjects"].setdefault(sid, {"claimed_subject": subj_meta, "events": [], "processed": []})
        for turn in dlg["turns"]:
            if args.stage and turn["stage"] != args.stage: continue
            if turn["id"] in subj["processed"]: continue
            subj["events"].append(parse_turn(subj_meta, turn)); subj["processed"].append(turn["id"])
        subj["events"].sort(key=lambda e: (e["time"], e["turn_id"]))
        recompute(subj)
    Path(args.state_out).write_text(json.dumps(state, ensure_ascii=False, indent=1))
    print(f"ingested stage={args.stage} subjects={list(state['subjects'])}")

def ans(qid, status, text, claims):
    return {"id": qid, "status": status, "text": text, "claims": claims,
            "citations": sorted({c for cl in claims for c in cl["citations"]})}

def claim(e, prefix=""):
    return {"kind": "fact", "text": prefix + e["text"], "citations": [e["turn_id"]]}

def answer(subj, q):
    qid, text = q["id"], q["text"].lower()
    if subj["binding"]["status"] == "mismatch":
        return ans(qid, "unknown", "UNKNOWN: субъект диалога не совпадает с заявленным (swapped subject).", [])
    ev = subj["events"]
    def latest(kind, active=True):
        xs = [e for e in ev if e["type"] == kind and (not active or e["status"] == "active")]
        return xs[-1] if xs else None
    if "конфликт" in text:
        if not subj["conflicts"]: return ans(qid, "unknown", "UNKNOWN: открытого конфликта не найдено.", [])
        c = subj["conflicts"][0]; items = [e for e in ev if e["turn_id"] in c["turn_ids"]]
        return ans(qid, "conflict", "Открытый конфликт: " + " | ".join(f"{e['voice']}: {e['text']}" for e in items),
                   [claim(e) for e in items])
    if "возражал" in text:
        e = latest("objection", active=False)
        return ans(qid, "known", f"{e['voice']}: {e['text']}", [claim(e)]) if e else ans(qid, "unknown", "UNKNOWN", [])
    if "какое решение действует" in text:
        e = latest("decision"); old = [x for x in ev if x["type"] == "decision" and x["status"] == "superseded"]
        claims = [claim(e, "Действует: ")] + [claim(x, "Заменено: ") for x in old]
        return ans(qid, "known", " ".join(c["text"] for c in claims), claims)
    if "цель сейчас" in text:
        e = latest("goal"); return ans(qid, "known", e["text"], [claim(e)])
    if "ценность" in text:
        e = latest("value"); return ans(qid, "known", f"{e['voice']}: {e['text']}", [claim(e)])
    if "последствие" in text:
        e = latest("consequence", active=False); return ans(qid, "known", e["text"], [claim(e)])
    if "почему изменилось решение" in text:
        xs = [e for e in ev if e["type"] == "decision" and e["cause"] and "вместо" in e["text"].lower()]
        if not xs: return ans(qid, "unknown", "UNKNOWN: причина смены не сказана.", [])
        e = xs[-1]; return ans(qid, "known", f"Причина: {e['cause']}", [claim(e)])
    if "путь" in text:
        goals = [e for e in ev if e["type"] == "goal"]; cons = latest("consequence", active=False)
        parts = [goals[0], cons, goals[-1]]
        claims = [claim(e) for e in parts]
        claims.append({"kind": "interpretation", "text": "Интерпретация: цель изменилась после последствия первого решения.",
                       "citations": [goals[0]["turn_id"], cons["turn_id"], goals[-1]["turn_id"]]})
        return ans(qid, "known", " → ".join(e["text"] for e in parts), claims)
    if "поряд" in text:
        goal = [e for e in ev if e["type"] == "goal"][0]
        change = [e for e in ev if e["type"] == "decision" and "вместо" in e["text"].lower()][-1]
        return ans(qid, "known", f"{goal['time']}: {goal['text']} → {change['time']}: {change['text']}",
                   [claim(goal), claim(change)])
    # generic why: only answer if a stated cause overlaps the question
    qstems = stems(text)
    for e in ev:
        if e["cause"] and stems(e["cause"]) & qstems:
            return ans(qid, "known", f"Причина: {e['cause']}", [claim(e)])
    return ans(qid, "unknown", "UNKNOWN: причина в диалогах не обсуждалась.", [])

def query(args):
    state = json.loads(Path(args.state).read_text())
    qs = json.loads(Path(args.questions).read_text())["questions"]
    out = [answer(state["subjects"][q["subject"]], q) for q in qs]
    Path(args.out).write_text(json.dumps({"answers": out}, ensure_ascii=False, indent=1))
    print(f"answered {len(out)}")

def evaluate(args):
    answers = {a["id"]: a for a in json.loads(Path(args.answers).read_text())["answers"]}
    gt = json.loads(Path(args.ground_truth).read_text())["ground_truth"]
    controls = json.loads(Path(args.controls).read_text())["answers"]
    metrics = defaultdict(lambda: [0, 0]); rows = []; false_claims = 0; total_claims = 0
    for g in gt:
        a = answers[g["id"]]; low = a["text"].lower()
        ok = a["status"] == g["status"] and all(k.lower() in low for k in g["keywords"]) \
            and all(v in a["text"] for v in g["voices"])
        if g["status"] in ("known", "conflict") and not a["citations"]: ok = False
        metrics[g["metric"]][1] += 1; metrics[g["metric"]][0] += int(ok)
        total_claims += len(a["claims"])
        if not ok and a["status"] != "unknown": false_claims += len(a["claims"])
        false_claims += sum(1 for c in a["claims"] if not c["citations"])
        rows.append({"id": g["id"], "metric": g["metric"], "ok": ok, "status": a["status"]})
    ctrl = {c["id"]: c for c in controls}
    control_rows = [
        {"id": "swapped_subject", "ok": ctrl["control-swapped-subject"]["status"] == "unknown"},
        {"id": "swapped_voices", "ok": "Ана" in ctrl["control-swapped-voices"]["text"] and "Лев" not in ctrl["control-swapped-voices"]["text"]},
    ]
    metrics["controls"] = [sum(c["ok"] for c in control_rows), len(control_rows)]
    report = {"metrics": {k: {"correct": v[0], "total": v[1]} for k, v in sorted(metrics.items())},
              "false_biography_claims": false_claims, "total_claims": total_claims,
              "rows": rows, "controls": control_rows,
              "honest": "Templated synthetic dialogues with explicit markers; pipeline/control check, not proof of understanding or consciousness. OWNER_GO_LIVE=FALSE."}
    Path(args.report_json).write_text(json.dumps(report, ensure_ascii=False, indent=1))
    lines = ["# Автобиографический слой — отчёт прототипа", "",
             "Синтетика: 3 субъекта (человек/компания/группа), 30 реплик, рост в 3 стадии с перезагрузкой состояния отдельным процессом, 30 вопросов + 2 контроля.", "",
             "| Метрика | Верно |", "|---|---:|"]
    names = {"voice_attribution": "Attribution voices", "timeline": "Timeline", "supersede": "Supersede/актуальность",
             "causal": "Causal explanation groundedness", "unknown": "UNKNOWN (отсутствующие причины)", "controls": "Отрицательные контроли"}
    for k, v in report["metrics"].items():
        lines.append(f"| {names.get(k, k)} | {v['correct']}/{v['total']} |")
    lines += [f"| False biography claims | {false_claims}/{total_claims} утверждений |", "",
              "Контроли: swapped subject → UNKNOWN; swapped voices → атрибуция следует предъявленным голосам; противоречия → открытый конфликт, победитель не выбирается.",
              "", "⚠️ Честно: диалоги шаблонные, маркеры явные (цель/решил/возражаю/вместо/потому что). Цифры проверяют конвейер, provenance и контроли, а не понимание живого диалога и не сознание. `OWNER_GO_LIVE=FALSE`."]
    Path(args.report_md).write_text("\n".join(lines) + "\n")
    summary = lines + ["", "## Что поняли", "",
        "- Автобиография — не retrieval фактов, а состояние субъекта во времени: эпизоды с voice и provenance, supersede вместо удаления, конфликты без молчаливого победителя, UNKNOWN вместо выдуманной причины.",
        "- Общее ядро person/company/group работает на одних эпизодах; различаются онтология и эпистемика голоса (own_statement / other_report / member_statement).",
        "- Borrowed autobiography ≠ own experience: чужие слова о субъекте не становятся его опытом.",
        "", "## Что осталось", "",
        "- Нешаблонные диалоги: неявные причины, ирония, алиасы RU↔EN, длинные цепочки supersede, смена ценностей без явного маркера.",
        "- Связка с entity/dialogue-binding verifier из параллельной линии и новый frozen-набор, где вопросы не подсказывают тип ответа.",
        "- Живой диалог и runtime — только по отдельному GO Velan; OWNER_GO_LIVE=FALSE."]
    Path(args.summary_md).write_text("\n".join(summary) + "\n")
    print(json.dumps(report["metrics"], ensure_ascii=False), "false", false_claims, "/", total_claims)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ingest"); a.add_argument("--dialogues", required=True); a.add_argument("--stage", type=int, default=0)
    a.add_argument("--state-in"); a.add_argument("--state-out", required=True); a.set_defaults(fn=ingest)
    a = sub.add_parser("query"); a.add_argument("--state", required=True); a.add_argument("--questions", required=True)
    a.add_argument("--out", required=True); a.set_defaults(fn=query)
    a = sub.add_parser("evaluate"); a.add_argument("--answers", required=True); a.add_argument("--ground-truth", required=True)
    a.add_argument("--controls", required=True); a.add_argument("--report-json", required=True)
    a.add_argument("--report-md", required=True); a.add_argument("--summary-md", required=True); a.set_defaults(fn=evaluate)
    args = p.parse_args(); args.fn(args)
