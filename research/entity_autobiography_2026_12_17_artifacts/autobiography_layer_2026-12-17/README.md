# Автобиографический слой растущих диалогов (песочница)

По GO Velan 2026-12-17, параллельно entity-binding/cross линии.
`OWNER_GO_LIVE=FALSE`, без платных API и личных данных.

- `DESIGN.md` — дизайн слоя: диалоги→эпизоды→voices→решения/причины/
  последствия→цели/ценности/конфликты→supersede→автобиография→объяснение
  с provenance и UNKNOWN; person/company/group; borrowed ≠ own experience.
- `data/dialogues.json` — синтетические растущие диалоги (человек Мира,
  компания Nordwind Labs, группа Atlas Circle), 3 стадии.
- `data/questions.json` — 30 вопросов; `data/ground_truth.json` — только
  для оценщика, прототип его не читает.
- `prototype.py` — ingest/query/evaluate отдельными процессами.
- `run_all.py` — рост по стадиям с перезагрузкой состояния, swapped
  subject/voices контроли, оценка.
- `SUMMARY.md` / `REPORT.md` / `REPORT.json` — результаты.

Воспроизведение:

```bash
cd ~/workspace/sandbox/autobiography_layer_2026-12-17
python3 run_all.py
```
