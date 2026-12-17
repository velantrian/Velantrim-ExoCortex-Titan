# 🔍 Эксперимент Observer retrieval — 2026-12-17

[English](OBSERVER_RETRIEVAL_2026_12_17.en.md) · **Русский**

> Статус: офлайн-эксперимент на синтетике. **Runtime Titan не изменён.**
> `OWNER_GO_LIVE=FALSE`. Similarity — только сигнал-кандидат, не evidence.

## Что проверялось

Улучшает ли локальный multilingual semantic signal
(`intfloat/multilingual-e5-small`, зафиксированная ревизия, ONNX fp32, CPU)
поверх keyword retrieval recall на парафразах и RU↔EN **без** роста
false accepts. Пороги заморожены до запуска test split, включая строгое
правило владельца: **ноль роста false accepts в каждой категории**.

Состояния кода, раздельно: ранний эксперимент v1–v3 записан относительно
Titan `main` на
`d4007f8573479287ffd97b996ccb1dd01622ddcb`
(`fix(query): honor the configured retrieval budget`); разделы v4 /
v4-blind ниже добавлены PR #558 поверх Titan `main` на
`88b80a9a29fac71bec956e052529a80d7e5c2039` (merge PR #557). Это поведение
retrieval budget уже в `main`; данная заметка не добавляет и не включает
никакой retriever, а офлайн-запуски на синтетике не исполняли и не
меняли runtime-код Titan ни на одном из этих base.

## Результат: FAIL (честный отрицательный)

Test split, 122 синтетических запроса, keyword-only (A) против
замороженного runner (B):

| Метрика | A | B | Вердикт |
|---|---:|---:|---|
| Paraphrase + cross-lingual recall@3 | 0/64 | 52/64 | PASS |
| Exact recall@3 | 32/32 | 32/32 | PASS |
| Hard-negative false accepts | 0/16 | 16/16 | **FAIL (+16)** |
| No-match false accepts | 0/6 | 1/6 | **FAIL (+1)** |
| Все unknown-expected false accepts | 0/22 | 17/22 | **FAIL (+17)** |
| Conflict both-in-top3 | 4/4 | 4/4 | PASS |

## Почему FAIL

Выбор по dev дал `alpha=1.0`, то есть фактически semantic-only, а dev-цель
обменяла safety на recall (уже 8/10 false accepts на dev). FAIL валиден для
этого замороженного runner; он **не** доказывает невозможность safety-first
дизайна keyword+semantic.

## Safety-first продолжения: v2 INCONCLUSIVE_DEV, v3 FAIL (recall)

Второй дизайн (v2): новый frozen split, лексикографический выбор по dev
(сначала false accepts = 0, потом recall), `alpha` ограничен ниже 1,
двойной гейт cosine/margin для abstain. После понижения владельцем
RAM-гейта v2 запустился и дал **INCONCLUSIVE_DEV**: допустимых точек на dev
0/168, потому что keyword-путь (`keyword hit >= 1`) обходил abstention
keyword-only (`min_kw=3`); test split не открывался.

Третий дизайн (v3) исправил гейт: кандидат проходит только по
`kw_count >= a_min_kw` либо как единственный semantic top-1 при
`cosine >= tau` и `margin >= delta`; иначе ответ — честный `unknown`.
Новый frozen split (dev 108 / test 216 синтетических запросов), пороги
заморожены до запуска, ноль роста false accepts по категориям. Выбор по dev:
56/168 допустимых точек, заморожено `alpha=0.2, tau=0.92, delta=0.06`
(A `min_kw=3`). Результат на test: **FAIL**.

| Метрика (v3 test) | A | B | Вердикт |
|---|---:|---:|---|
| Paraphrase + cross-lingual recall@3 | 0/96 | 0/96 | **FAIL (прирост 0 п.п., нужно +15 п.п. и >=70%)** |
| Exact recall@3 | 48/48 | 48/48 | PASS |
| Hard-negative false accepts | 0/48 | 0/48 | PASS (рост 0) |
| No-match false / correct unknown | 0/16, 16/16 | 0/16, 16/16 | PASS |
| Все unknown-expected false accepts | 0/64 | 0/64 | PASS (рост 0) |
| Conflict both-in-top3 | 8/8 | 8/8 | PASS |
| Контекст max, символов | 365 | 251 | PASS (<=1200) |

Safety соблюдена точно, но допустимая semantic-rescue точка ничего не
спасла: каждая dev-точка с нулём false accepts имела и нулевой
paraphrase/cross-lingual recall. Это честная граница safety/recall для
этой синтетики и этого encoder, а не доказательство, что никакой дизайн
её не перейдёт. Runtime retriever не изменялся и не включался.

## v4 диагностика: proposer + oracle verifier (не PASS verifier)

Четвёртый дизайн разделил semantic proposer (top-10 кандидатов) и
атрибутный verifier. Аудит до запуска нашёл: verifier получал
`query_attributes` с истинным entity — oracle-подсказку. Запуск (GO
владельца, 2026-12-17) записан только как **диагностика proposer**;
blind verifier не тестировался, PASS verifier не заявляется. Новый
frozen split dev 108 / test 216.

| Метрика (v4 test) | Результат |
|---|---:|
| Proposer paraphrase+cross-lingual recall@10 | 33/96 |
| Proposer paraphrase+cross-lingual recall@3 | 18/96 |
| Semantic-only top-3 unknown false accepts | 64/64 |
| Oracle-verifier B paraphrase+cross recall@3 | 33/96 (ниже порога 70%) |
| Oracle-verifier B unknown false accepts | 0/64 (oracle, не доказательство) |
| Exact / conflict | 48/48, 8/8 |

Даже с oracle recall ниже порога: relevant запись часто не попадала в
top-10 proposer (paraphrase 22/48, cross-lingual 11/48 recall@10).
Следующий шаг, если продолжать: blind verifier (атрибуты только из
текста запроса) на новом frozen split.

## v4-blind: blind verifier, FAIL (recall), safety удержана

Oracle убран: в fixtures нет `query_attributes`/`attributes`, а
`verify(query_text, candidate_text)` видит только два текста
(intent/season/status парсятся из текста, стемы RU/EN). Semantic proposer
top-10, cosine-гейт, затем blind verifier; semantic-only ablation при том
же гейте. Новые fixtures (216 записей, 324 запроса, dev 108 / test 216
frozen), пороги заморожены до запуска, ноль роста false accepts по
категориям. Выбор по dev (safety-first) заморозил A `min_kw=3`, B
`tau=0.88` (допустимых точек 2/6). Результат на test: **FAIL**.

| Метрика (v4-blind test) | A | B | Вердикт |
|---|---:|---:|---|
| Paraphrase + cross-lingual recall@3 | 5/96 | 0/96 | **FAIL (-5,2 п.п., нужно +15 п.п. и >=70%)** |
| Exact recall@3 | 48/48 | 48/48 | PASS |
| Hard-negative false accepts | 48/48 | 0/48 | PASS (рост 0) |
| No-match false / correct unknown | 8/16, 8/16 | 0/16, 16/16 | PASS |
| Все unknown-expected false accepts | 56/64 | 0/64 | PASS (рост 0) |
| Conflict both-in-top3 | 8/8 | 6/8 | **FAIL (нужно >=7/8)** |
| Контекст max, символов | 378 | 252 | PASS (<=1200) |

Абляция (не колонки A/B выше): **semantic-only без verifier** дал 48/64
unknown-expected false accepts; **с blind verifier** — 0/64, то есть
verifier false accepts действительно снижает.

Честное чтение: blind verifier работает как safety-гейт на этой
синтетике (false accepts 48/64 semantic-only → 0/64), но на
safety-допустимом cosine-гейте не спасает paraphrase/cross-lingual recall.
Узкое место — граница proposer/гейт, а не oracle-утечка verifier. Это
словарный парсер атрибутов, не NLI и не понимание; runtime retriever не
изменялся и не включался.

## Первичные артефакты и воспроизводимость

ID экспериментов: `OBSERVER-RETRIEVAL-04-VERIFIER` (v4 oracle
диагностика) и `OBSERVER-RETRIEVAL-04-BLIND-VERIFIER` (v4-blind).
Runner, генераторы fixtures, замороженные fixtures с SHA манифестов,
замороженные пороги, encoder lock, сырые отчёты
(`REPORT.md`/`REPORT.json`), замороженные параметры и построчные
результаты test лежат в
[`observer_retrieval_2026_12_17_artifacts/`](observer_retrieval_2026_12_17_artifacts/README.md)
с точными командами запуска. Сами зафиксированные файлы encoder не
вендорятся: скачать их на зафиксированной ревизии и сверить SHA-256 с
lock до запуска — любое несовпадение это STOP. Структурная проверка без
модели: `python3 observer_retrieval_04_blind_verifier/run_v4_blind.py
--check-only` внутри того каталога.

## Следствие для Titan

- Не подключать semantic similarity к retrieval Titan на основании одного
  recall; честное поведение `unknown` / abstain — жёсткий гейт.
- Любой будущий confirmatory запуск требует нового frozen split, заранее
  объявленной safety-first цели и нуля роста false accepts по категориям.
- Статус DEF-08/DEF-11 этим экспериментом не изменён: действует решение
  владельца 1A, P-105 не принят, общий HOLD здесь не снимался.
