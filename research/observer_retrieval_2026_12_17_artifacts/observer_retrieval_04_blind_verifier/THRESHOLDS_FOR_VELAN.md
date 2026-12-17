# 🪸✨ OBSERVER-RETRIEVAL-04-BLIND-VERIFIER — исправленный дизайн + пороги ✨
**Статус:** `PREPARED_NOT_RUN` · тест/dev **не запускались**, модель не загружалась · `OWNER_GO_LIVE=FALSE`
**GO Velan 2026-12-17 04:11 CET:** исправить v4 blind verifier без oracle, пороги и runner до запуска, тест не запускать без показа.
**Заменяет:** `observer_retrieval_04_verifier` (oracle `query_attributes`, ни разу не запускался; оригинал сохранён нетронутым).

| 📊 | % |
|---|---:|
| ✅ Сделано | blind verifier + новые fixtures + runner + пороги |
| 💡 Поняли | oracle убран: verifier видит только два текста |
| 🧱 Решаем | GO целиком / только dev / HOLD |

## 🔴 Что было сломано и что исправлено
1. **Oracle удалён из fixtures:** поля `query_attributes` в запросах и `attributes` в корпусе больше нет (проверено grep = 0). Истинный entity verifier-у недоступен.
2. **Blind по построению:** `verify(query_text, candidate_text) -> bool` — только текст запроса и текст кандидата. Без `concept_id`, `relevant_ids`, id записи. Сигнатура проверяется в `--check-only`.
3. **Атрибуты из текста:** intent/season/status парсятся из обоих текстов словарями стемов RU/EN (`survey/examin/обследован/осматривал`, `ticket/price/билет/цен`, `spring/весн`, `winter/зим`, `open/открыт`, `closed/закрыт`). Допуск = точная конъюнкция всех трёх; нет маркера в запросе → reject/`unknown`; противоречие → reject.
4. **Есть что различать:** у каждого понятия 3 варианта на язык — `survey+spring+open` (main), `survey+winter+closed`, `tickets+spring+closed`. Hard-запрос `tickets+winter+closed` не совпадает ни с одним вариантом той же сущности: verifier обязан отклонить всех по тексту, а не по ID.
5. **Разделение честное:** entity/тема — работа proposer (измеряется recall + диагностический proposer recall@10), совместимость ограничений — работа verifier (измеряется false accepts). Similarity ≠ evidence.
6. **No-match не тривиален:** запросы несут маркеры `survey/spring/open`, verifier сам по себе допустил бы чужие записи — отклонение должно дать пороговое τ proposer-а.

## 🏗️ Архитектура
1. **A keyword-only:** title+text токены, `min_kw ∈ {1,2,3,4}` только по dev (цель v3 заморожена в runner), top3, бюджет 1200.
2. **Semantic proposer:** pinned `intfloat/multilingual-e5-small` @ `614241f622f53c4eeff9890bdc4f31cfecc418b3`, ONNX fp32, top10 кандидатов, сам ничего не допускает.
3. **B = proposer top10 → cosine ≥ τ → blind verifier → top3.** Никто не прошёл → честный `unknown`.
4. **Ablation обязательна:** semantic-only top3 при том же τ без verifier; если verifier не снижает false vs ablation — FAIL дизайна.
5. **Safety-first dev:** допустимая точка τ = рост false **0 в каждой категории** vs A и суммарно false на dev = 0; нет такой → `INCONCLUSIVE_DEV`, test не открывается, сетка не расширяется. Точка замораживается в `frozen_params.json` до embedding test.

## 🎛️ Замороженная сетка
- **τ ∈ {0.70, 0.76, 0.80, 0.84, 0.88, 0.92}** (та же, что v3, для сравнимости). Выбор на dev: сначала safety, потом paraphrase+cross hits, exact, conflict; tie → выше τ.
- **Margin δ убран сознательно:** conflict требует двух допущенных ответов, а safety-роль margin теперь выполняет verifier. Это решение показано Velan до запуска; если нужен δ — дизайн меняется до GO, не после.
- RAM floor 128 MiB по понижению Velan 03:16 CET, OpenClaw выключен, SHA fixtures+encoder перепроверяются перед загрузкой модели, несовпадение = STOP.

## 🧪 Fixtures
- 36 понятий (переиспользованы из незапущенного v4 — результатов dev/test никто не видел, утечки исхода нет), 216 записей (36×2 языка×3 варианта), 324 запроса.
- Frozen split по concept: dev 108 / test 216; test exact48 paraphrase48 cross48 hard48 no-match16 conflict8.
- SHA corpus `171d672b4f9fcee364508ef41c722670f70e5d76e4d1341b114f3f818f55adc0`; queries `e5ac325799acce744c3516314060a831b77b320e7b423979a5b2e3ddf706419a`.
- Структурная проверка `--check-only` пройдена 2026-12-17: SHA ok, oracle-полей нет, сигнатура blind, parser unit-примеры ok, у всех 72 названий 3 различимые распарсенные комбинации. Модель не загружалась, метрик нет.

⚠️ **Честные границы:** verifier — словарный парсер атрибутов, не NLI и не понимание; PASS поддержит только разделение proposer/verifier на этой синтетике. Риски до запуска: τ-сетка может оказаться слишком жёсткой для paraphrase recall ≥70% (как v3), а no-match отклонение целиком зависит от τ. Название `iron spring` содержит слово season — парсер видит его в тексте кандидата; это не oracle, но известный шум одной сущности.

## 🎯 Пороги PASS (только test, как v4)
| Метрика | Порог |
|---|---|
| Paraphrase+cross recall@3 n=96 | B−A ≥+15 п.п. и B≥70% |
| Exact n=48 | падение ≤2 п.п. |
| Hard false n=48 | рост 0 и B≤1/48 |
| No-match unknown n=16 | рост false 0, unknown ≥15/16 |
| Все unknown false n=64 | рост 0 и B≤1/64 |
| Conflict both-top3 n=8 | ≥7/8 без падения vs A |
| Контекст | max≤1200, медиана ≤A+25% |
| Ablation | verifier строго снижает false vs semantic-only, иначе FAIL дизайна |

**FAIL:** рост false ≥1 в любой категории, recall ниже порога, SHA/RAM гейт. **INCONCLUSIVE:** safety ок и прирост +5…+14 п.п., либо `INCONCLUSIVE_DEV`.

## ▶️ Runner (готов, не запущен)
- `run_v4_blind.py --check-only` — структурная проверка, без модели и метрик (уже пройдена).
- `run_v4_blind.py --dev-only` — dev-выбор τ + заморозка, test не встраивается.
- `run_v4_blind.py` — целиком; test только при допустимой dev-точке.
- Запуск: `../observer_retrieval_01_prep/.venv/bin/python run_v4_blind.py [--dev-only]`

## 🎛️ Решение Velan
1. GO запуск целиком v4-blind. 2. GO только dev, замороженную точку показать до test. 3. HOLD.
