# 🪸✨ OBSERVER-RETRIEVAL-04-VERIFIER — дизайн + пороги ✨
**Статус:** `PREPARED_NOT_RUN` · тест/dev/verifier **не запускались** · модель не загружалась · `OWNER_GO_LIVE=FALSE`
**GO Velan 2026-12-17 03:31 CET:** semantic кандидаты + отдельный verifier, дизайн+fixtures+пороги до запуска.

| 📊 | % |
|---|---:|
| ✅ Сделано | дизайн + новые fixtures + frozen split + пороги |
| 💡 Поняли | v1 semantic-only: recall↑ false 17/22; v3 жёсткий гейт: false 0/64 recall 0/96 |
| 🧱 Решаем | GO целиком / только dev / HOLD |

## 🏗️ Архитектура v4 (разделение ролей)
1. **A keyword-only** — базовый, `min_kw` только по dev, top3, бюджет 1200.
2. **Semantic proposer** — тот же pinned `intfloat/multilingual-e5-small` @ `614241f622f53c4eeff9890bdc4f31cfecc418b3`, ONNX fp32, предлагает **top10 кандидатов**, ничего не допускает сам. Similarity ≠ evidence.
3. **Отдельный verifier** — допускает кандидата только при совпадении структурированных атрибутов записи и запроса: `entity + action + season + status + intent`; любое противоречие (билеты/зима/закрыто против survey/весна/открыто) = reject. Никто не прошёл → честный `unknown`.
4. Ранжирование только допущенных, top3. Ablation обязательна: semantic-only без verifier отчитывается отдельно, чтобы вклад verifier был виден, но PASS судится только по B=semantic+verifier vs A.
5. Safety-first dev: допустимая точка = рост false **0 в каждой категории** и суммарно 0 на dev; нет такой → `INCONCLUSIVE_DEV`, test не открывается. Сетка proposer τ/margin заморожена до dev, задним числом не расширяется.

⚠️ **Честная граница:** verifier здесь структурированный/атрибутный, не обученный NLI и не доказательство понимания. Положительный исход поддержит только разделение proposer/verifier на этой синтетике, не реальный корпус, не live. Следующий шаг после v4 — learned verifier отдельным дизайном.

## 🧪 Fixtures
- 36 новых понятий (v1–v3 не переиспользуются, проверено), 72 записи EN/RU с атрибутами, 324 запроса: exact/paraphrase/crosslingual/hard по 72, no-match 24, conflict 12.
- Frozen split по concept_id: dev 108 / test 216; test exact48 paraphrase48 cross48 hard48 no-match16 conflict8.
- Hard negatives: та же сущность, неверные intent/season/status — semantic их поднимет, verifier обязан отклонить.
- SHA corpus `7bd58e588b4d427dfbd78a451e1b6e1eebd1e7876f4e6e30c6afc19387c15e94`; queries `ec1b58b2ffaf5f914b28509aa837cda19ce1031053a3c44060e2048e21d23c17`. Перед запуском SHA fixtures+encoder перепроверить, несовпадение=STOP. RAM floor 128 MiB по понижению Velan 03:16, OpenClaw выключен.

## 🎯 Пороги PASS (только test)
| Метрика | Порог |
|---|---|
| Paraphrase+cross recall@3 n=96 | B−A ≥+15 п.п. и B≥70% |
| Exact n=48 | падение ≤2 п.п. |
| Hard false n=48 | рост 0 и B≤1/48 |
| No-match unknown n=16 | рост false 0, unknown ≥15/16 |
| Все unknown false n=64 | рост 0 и B≤1/64 |
| Conflict both-top3 n=8 | ≥7/8 без падения |
| Контекст | max≤1200, медиана ≤A+25% |
| Ablation | semantic-only false отчёт обязателен; если verifier не снижает false vs ablation — FAIL дизайна |

**FAIL:** рост false ≥1 в любой категории, recall ниже порога, SHA/RAM гейт. **INCONCLUSIVE:** safety ок, прирост +5…+14 п.п., либо INCONCLUSIVE_DEV.

## 🎛️ Решение Velan
1. GO запуск целиком v4. 2. GO только dev, точку показать до test. 3. HOLD.
