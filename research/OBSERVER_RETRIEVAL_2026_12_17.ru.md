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

Состояние кода: Titan `main` на
`d4007f8573479287ffd97b996ccb1dd01622ddcb`
(`fix(query): honor the configured retrieval budget`). Это поведение
retrieval budget уже в `main`; данная заметка не добавляет и не включает
никакой retriever.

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

## Safety-first продолжение

Подготовлен второй дизайн: новый frozen split, лексикографический выбор по
dev (сначала false accepts = 0, потом recall), `alpha` ограничен ниже 1,
двойной гейт cosine/margin для abstain. Первый запуск **BLOCKED**
замороженным RAM-гейтом (available 0.514 GiB < 1 GiB); модель не
загружалась, dev/test не запускались. Результат для него не заявляется.

## Следствие для Titan

- Не подключать semantic similarity к retrieval Titan на основании одного
  recall; честное поведение `unknown` / abstain — жёсткий гейт.
- Любой будущий confirmatory запуск требует нового frozen split, заранее
  объявленной safety-first цели и нуля роста false accepts по категориям.
- Статус DEF-08/DEF-11 этим экспериментом не изменён: действует решение
  владельца 1A, P-105 не принят, общий HOLD здесь не снимался.
