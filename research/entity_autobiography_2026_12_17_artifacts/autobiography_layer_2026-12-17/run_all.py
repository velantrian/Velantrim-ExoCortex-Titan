#!/usr/bin/env python3
"""Grow dialogues in 3 stages (separate process + state reload each stage),
answer questions, run swapped controls, evaluate against held-out ground truth."""
import copy, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).parent; R = ROOT / "results"; R.mkdir(exist_ok=True)
PY = sys.executable; PROTO = str(ROOT / "prototype.py")

def run(*args):
    print("+", " ".join(args)); subprocess.run([PY, PROTO, *args], check=True)

state = None
for stage in (1, 2, 3):
    out = R / f"state_stage{stage}.json"
    args = ["ingest", "--dialogues", str(ROOT / "data/dialogues.json"), "--stage", str(stage), "--state-out", str(out)]
    if state: args += ["--state-in", str(state)]
    run(*args); state = out
run("query", "--state", str(state), "--questions", str(ROOT / "data/questions.json"), "--out", str(R / "answers.json"))

data = json.loads((ROOT / "data/dialogues.json").read_text())
# control 1: person dialogue claimed as company (swapped subject)
swapped = copy.deepcopy(data["dialogues"][0])
swapped["claimed_subject"] = {"id": "nordwind", "type": "company", "name": "Nordwind Labs"}
(R / "control_swapped_subject_dialogues.json").write_text(json.dumps({"dialogues": [swapped]}, ensure_ascii=False))
(R / "control_swapped_subject_questions.json").write_text(json.dumps(
    {"questions": [{"id": "control-swapped-subject", "subject": "nordwind", "text": "Какая цель сейчас?"}]}, ensure_ascii=False))
run("ingest", "--dialogues", str(R / "control_swapped_subject_dialogues.json"), "--state-out", str(R / "control_swapped_subject_state.json"))
run("query", "--state", str(R / "control_swapped_subject_state.json"),
    "--questions", str(R / "control_swapped_subject_questions.json"), "--out", str(R / "control_swapped_subject_answers.json"))
# control 2: voices Lev<->Ana swapped; attribution must follow presented voices
voices = copy.deepcopy(data["dialogues"][0])
for t in voices["turns"]:
    t["speaker"] = {"Лев": "Ана", "Ана": "Лев"}.get(t["speaker"], t["speaker"])
(R / "control_swapped_voices_dialogues.json").write_text(json.dumps({"dialogues": [voices]}, ensure_ascii=False))
(R / "control_swapped_voices_questions.json").write_text(json.dumps(
    {"questions": [{"id": "control-swapped-voices", "subject": "mira", "text": "Кто возражал и против чего?"}]}, ensure_ascii=False))
run("ingest", "--dialogues", str(R / "control_swapped_voices_dialogues.json"), "--state-out", str(R / "control_swapped_voices_state.json"))
run("query", "--state", str(R / "control_swapped_voices_state.json"),
    "--questions", str(R / "control_swapped_voices_questions.json"), "--out", str(R / "control_swapped_voices_answers.json"))

controls = []
for name in ("control_swapped_subject_answers.json", "control_swapped_voices_answers.json"):
    controls += json.loads((R / name).read_text())["answers"]
(R / "controls_answers.json").write_text(json.dumps({"answers": controls}, ensure_ascii=False, indent=1))

run("evaluate", "--answers", str(R / "answers.json"), "--ground-truth", str(ROOT / "data/ground_truth.json"),
    "--controls", str(R / "controls_answers.json"), "--report-json", str(ROOT / "REPORT.json"),
    "--report-md", str(ROOT / "REPORT.md"), "--summary-md", str(ROOT / "SUMMARY.md"))
print("done")
