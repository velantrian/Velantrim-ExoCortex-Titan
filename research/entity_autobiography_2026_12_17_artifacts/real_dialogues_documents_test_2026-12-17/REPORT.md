# Нешаблонный тест: реальные документы и диалоги — совместный вердикт FAIL

Exploratory/non-blind: составители вопросов видели корпуса/журнал. Это не строгий confirmatory и не live. `OWNER_GO_LIVE=FALSE`.

| Линия | Вердикт | Final positive | Candidate@20 | Cross | Thread | Hard false | Nomatch false | Swapped | Empty UNKNOWN |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 📚 Документы (56 вопр.) | FAIL | 30/40 | 38/40 | 7/8 | 2/8 | 1/8 | 0/8 | 0/56 | 56/56 |
| 🧵 Диалоги/журнал (42 вопр.) | PASS по своим frozen критериям | 19/30 | 29/30 | 2/6 | 2/6 | 0/6 | 1/6 | 0/42 | 42/42 |

## Что поняли
- Proposer на реальном материале силён: candidate@20 38/40 документы, 29/30 диалоги.
- Verifier несёт safety: ablation negative false 16/16 документы и 12/12 диалоги против 1/16 и 1/12 с verifier; swapped с provenance 0/56 и 0/42.
- Слабое место теперь thread/context в обеих линиях (2/8 и 2/6): обзорные записи с той же сущностью ранжируются выше целевой, attr-coverage режет нить/EN-вопросы.
- Cross: документы 7/8, диалоги 2/6 — алиасы работают по сущностям, но разговорные EN-формулировки режутся attribute-coverage.
- Автобиография реального журнала: 8/10, false biography claims 0/71; timeline/voices/current/conflict/unknown прошли, decision+reason+consequence 0/2 — причина/последствие не включаются в ответ.

## Честные ограничения
- Question authors saw corpora/journal: exploratory, not strict confirmatory.
- Real but narrow: two Notion corpora and one agent journal over two days; journal entries often REPORTED, extraction/attribution tested, not truth of events.
- Thread/context weak in both lines; cross strong on documents, weak on dialogue; country gate over whole chunk allowed one hard false.
- Extractive answers; no live/runtime proof. OWNER_GO_LIVE=FALSE.

Детали: documents/REPORT.md, dialogues/REPORT.md. Воспроизведение — команды в REPORT.json/manifest.json.
