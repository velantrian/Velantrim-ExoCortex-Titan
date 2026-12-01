"""
🤖 core/facts_pack.py — FactsPack для LLM (G1)
================================================
Структурированный контейнер фактов который идёт к LLM вместо сырого текста.

Закрывает класс багов: "LLM использовал Contradicted факт и ответил на нём".

Принцип: LLM должен видеть явно:
  - какие факты Validated (можно использовать)
  - какие Contradicted/Collapsed (нельзя использовать)
  - какие Hypothesized (использовать с маркировкой)
  - почему что-то исключено (чтобы не "угадывал")

Sprint 1a — Этап G1
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, fields, replace
from datetime import UTC, datetime

# ── Политики ответа по CognitiveMode ─────────────────────────────────────────

COGNITIVE_MODE_POLICIES: dict[str, dict] = {
    "PRECISION": {
        "allowed_states": ["Validated", "ImmutableCore"],
        "require_min_confidence": 0.75,
        "allow_hypotheses": False,
        "mark_uncertainty": True,
        "description": "Only verified facts. No hypotheses.",
    },
    "BALANCED": {
        "allowed_states": ["Validated", "ImmutableCore", "Supported"],
        "require_min_confidence": 0.55,
        "allow_hypotheses": False,
        "mark_uncertainty": True,
        "description": "Verified + supported facts with confidence markers.",
    },
    "EXPLORATION": {
        "allowed_states": ["Validated", "ImmutableCore", "Supported", "Hypothesized"],
        "require_min_confidence": 0.35,
        "allow_hypotheses": True,
        "mark_uncertainty": True,
        "description": "Can include hypotheses — must be clearly marked.",
    },
    "CREATIVE": {
        "allowed_states": ["Validated", "ImmutableCore", "Supported",
                           "Hypothesized", "Observed"],
        "require_min_confidence": 0.20,
        "allow_hypotheses": True,
        "mark_uncertainty": True,
        "description": "Maximum flexibility. All facts must be marked by status.",
    },
}

# Состояния которые НИКОГДА не попадают к LLM независимо от режима
ALWAYS_EXCLUDED_STATES = frozenset({"Contradicted", "Collapsed", "Deprecated"})

# Допуск в pack ≠ верификация. Только эти состояния могут называться verified.
_VERIFICATION_ELIGIBLE_STATES = frozenset({"Validated", "ImmutableCore"})


def _epistemic_prompt_note(state: str) -> str | None:
    """Пояснение к статусу: Supported/Hypothesized/Observed не называть verified."""
    if state in _VERIFICATION_ELIGIBLE_STATES:
        return "may be described as verified"
    if state == "Supported":
        return "supported — not verified"
    if state == "Hypothesized":
        return "⚠️ UNVERIFIED HYPOTHESIS — mark as such in answer"
    if state == "Observed":
        return "observation — not verified"
    return None

# A first-ranked RRF contribution is 1 / (60 + 1). With Titan's two-list
# hybrid retriever, an unrelated candidate can receive one contribution from
# dense ranking plus another from BM25 matching only stopwords. The pipeline
# serializes both shapes to four decimals. These exact rank-only shapes are
# ranking evidence, not sufficient relevance authority by themselves.
_WEAKEST_RRF_RANK_SCORES = frozenset({
    round(1.0 / 61.0, 4),
    round(2.0 / 61.0, 4),
})
_RRF_SCORE_EPSILON = 1e-6
_RELEVANCE_TOKEN_RE = re.compile(r"\w+", re.UNICODE)
_RELEVANCE_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "in", "is", "it", "of", "on", "or", "the", "this", "to",
    "what", "when", "where", "which", "who", "why", "with", "me", "tell",
    "called", "а", "в", "во", "для", "и", "из", "к", "как", "на", "не",
    "о", "об", "от", "по", "с", "со", "что", "это", "этот", "эта", "эти",
    "мне", "скажи",
})


def _relevance_tokens(text: str) -> frozenset[str]:
    return frozenset(
        token
        for token in _RELEVANCE_TOKEN_RE.findall(text.lower())
        if len(token) >= 3 and token not in _RELEVANCE_STOPWORDS
    )


def _has_lexical_anchor(query: str, claim: str) -> bool:
    query_tokens = _relevance_tokens(query)
    return bool(query_tokens and query_tokens & _relevance_tokens(claim))


def _is_weakest_rrf_rank_shape(score: float) -> bool:
    return any(
        abs(score - weak_score) <= _RRF_SCORE_EPSILON
        for weak_score in _WEAKEST_RRF_RANK_SCORES
    )


# ── PackedFact ────────────────────────────────────────────────────────────────

# The only PackedFact field that may differ between two copies of one record.
_RECORD_KEY_IGNORED_FIELDS = frozenset({"retrieval_score"})
# A budget miss only disables dedup for this record; it never drops evidence.
_RECORD_KEY_MAX_DEPTH = 64
_RECORD_KEY_MAX_NODES = 4096

@dataclass
class PackedFact:
    """Один факт внутри FactsPack — с полным контекстом для LLM."""
    fact_id:              str
    claim:                str
    epistemic_state:      str
    confidence:           float
    source:               str
    retrieval_score:      float = 0.0
    context_applicability: float = 1.0   # насколько применим к текущему запросу
    causal_summary:       dict | None = None   # связи из Causal Graph
    living_context:       dict | None = None   # Living Context если есть

    def to_llm_dict(self, include_metadata: bool = True) -> dict:
        """Формат для подачи в LLM."""
        d: dict = {
            "fact_id":         self.fact_id,
            "claim":           self.claim,
            "status":          self.epistemic_state,
            "confidence":      self.confidence,
        }
        if include_metadata:
            d["source"] = self.source
            d["retrieval_score"] = self.retrieval_score
            d["context_applicability"] = self.context_applicability
            if self.causal_summary:
                d["causal_context"] = self.causal_summary
            if self.living_context:
                d["living_context"] = self.living_context
        return d


@dataclass
class ExcludedFact:
    """Факт исключённый из ответа — LLM видит почему."""
    fact_id:   str
    claim:     str                # краткое превью для объяснения
    reason:    str                # "Contradicted", "Below confidence threshold", etc.
    state:     str

    def to_dict(self) -> dict:
        return {
            "fact_id": self.fact_id,
            "claim_preview": self.claim[:80] + "..." if len(self.claim) > 80 else self.claim,
            "reason": self.reason,
            "state": self.state,
        }


# ── FactsPack ─────────────────────────────────────────────────────────────────

@dataclass
class FactsPack:
    """
    Структурированный пакет фактов для LLM.

    Вместо сырого текста — явная структура с метаданными.
    LLM видит: что включено, что исключено, почему, в каком режиме.

    FactsPack гарантирует:
    1. Contradicted/Collapsed факты никогда не попадают к LLM
    2. Hypothesized факты помечены как "не верифицировано"
    3. Каждый claim связан с fact_id для цитирования
    4. retrieval_score явно отделён от confidence
    5. Заголовок коллекции — admitted memory context, не VERIFIED FACTS;
       admission ≠ verification
    """
    query:          str
    mode:           str
    facts:          list[PackedFact] = field(default_factory=list)
    excluded_facts: list[ExcludedFact] = field(default_factory=list)
    created_at:     str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    policy:         dict = field(default_factory=dict)

    # Флаг: нашли ли мы вообще что-то полезное
    has_useful_facts: bool = False
    warning:          str | None = None

    def to_dict(self) -> dict:
        """Полная сериализация для LLM."""
        return {
            "query":       self.query,
            "mode":        self.mode,
            "policy":      self.policy,
            "facts":       [f.to_llm_dict() for f in self.facts],
            "excluded_facts": [e.to_dict() for e in self.excluded_facts],
            "meta": {
                "total_facts_found":    len(self.facts) + len(self.excluded_facts),
                "facts_included":       len(self.facts),
                "facts_excluded":       len(self.excluded_facts),
                "has_useful_facts":     self.has_useful_facts,
                "created_at":           self.created_at,
            },
            "warning": self.warning,
        }

    def to_llm_prompt_section(self) -> str:
        """
        Формирует текстовую секцию для промпта LLM.
        Явно разделяет допущенный (admitted) контекст памяти и исключённые факты.
        Допуск по CognitiveMode не равен верификации: коллекция не называется
        «VERIFIED FACTS». Только Validated и ImmutableCore могут описываться
        как verified.
        """
        lines = [
            f"=== VELANTRIM FACTS PACK (mode: {self.mode}) ===",
            "",
        ]

        if not self.facts:
            lines.append("⚠️ No admissible memory context found for this query.")
        else:
            lines.append(
                "📋 ADMITTED MEMORY CONTEXT "
                "(preserve each item's epistemic status):"
            )
            for i, fact in enumerate(self.facts, 1):
                state_marker = {
                    "ImmutableCore": "🔒",
                    "Validated":     "✅",
                    "Supported":     "🟡",
                    "Hypothesized":  "❓",
                    "Observed":      "👁️",
                }.get(fact.epistemic_state, "")
                lines.append(
                    f"  [{i}] {state_marker} [{fact.fact_id}] {fact.claim}"
                )
                lines.append(
                    f"       confidence={fact.confidence:.3f} | "
                    f"status={fact.epistemic_state} | "
                    f"source={fact.source}"
                )
                status_note = _epistemic_prompt_note(fact.epistemic_state)
                if status_note:
                    lines.append(f"       {status_note}")

        if self.excluded_facts:
            lines.append("")
            lines.append("🚫 EXCLUDED FACTS (do NOT use these):")
            for exc in self.excluded_facts:
                lines.append(
                    f"  - [{exc.fact_id}] {exc.reason}: "
                    f'"{exc.claim[:60]}..."'
                )

        lines.append("")
        lines.append(
            "INSTRUCTION: Use only the admitted memory context above. "
            "Preserve each item's epistemic status. "
            "Only Validated and ImmutableCore items may be described as verified. "
            "Do not use excluded facts. "
            "Cite facts by their fact_id in brackets, e.g., [f_quantum_001]."
        )
        lines.append("=== END OF FACTS PACK ===")

        return "\n".join(lines)

    def citation_map(self) -> dict[str, str]:
        """Карта fact_id → claim для проверки цитат в ответе."""
        return {f.fact_id: f.claim for f in self.facts}


# ── FactsPackBuilder ──────────────────────────────────────────────────────────

def _record_key_part(value: object, *, depth: int, remaining: list[int]) -> tuple:
    """Encode supported plain values without lossy coercion or custom repr."""
    # Exact ``type(...)`` checks are deliberate (not ``isinstance``): ``True`` must not equal ``1``
    # and a subclass must not be treated as its base, or two different records could collapse.
    if depth >= _RECORD_KEY_MAX_DEPTH or remaining[0] <= 0:
        raise ValueError("record key budget exceeded")
    remaining[0] -= 1
    if value is None or type(value) in (str, int, bool):  # noqa: E721 - exact type on purpose
        return (type(value), value)
    if type(value) is float:  # noqa: E721 - exact type on purpose
        if not math.isfinite(value):
            raise ValueError("non-finite record value")
        return (float, value.hex())
    if type(value) is list:  # noqa: E721 - exact type on purpose
        if len(value) > remaining[0]:
            raise ValueError("record key budget exceeded")
        return (
            list,
            tuple(_record_key_part(v, depth=depth + 1, remaining=remaining) for v in value),
        )
    if type(value) is dict:  # noqa: E721 - exact type on purpose
        if len(value) > remaining[0] or any(type(k) is not str for k in value):  # noqa: E721
            raise ValueError("unsupported record mapping")
        return (
            dict,
            tuple(
                (k, _record_key_part(v, depth=depth + 1, remaining=remaining))
                for k, v in sorted(value.items())
            ),
        )
    raise ValueError("unsupported record value")


def _record_key(fact: PackedFact) -> tuple | None:
    """Exact key, or None when equality cannot be safely established."""
    remaining = [_RECORD_KEY_MAX_NODES]
    try:
        return tuple(
            _record_key_part(getattr(fact, f.name), depth=0, remaining=remaining)
            for f in fields(fact)
            if f.name not in _RECORD_KEY_IGNORED_FIELDS
        )
    except (ValueError, RecursionError):
        return None


class FactsPackBuilder:
    """
    Строит FactsPack из сырых фактов из памяти.

    Применяет политики CognitiveMode:
    - фильтрует по allowed_states
    - фильтрует по min_confidence
    - всегда исключает Contradicted/Collapsed/Deprecated
    """

    def __init__(self, mode: str = "BALANCED") -> None:
        if mode not in COGNITIVE_MODE_POLICIES:
            raise ValueError(
                f"Unknown mode: {mode!r}. "
                f"Available: {list(COGNITIVE_MODE_POLICIES.keys())}"
            )
        self.mode = mode
        self.policy = COGNITIVE_MODE_POLICIES[mode]
        self._candidates: list[dict] = []

    def add_facts(self, facts: list[dict]) -> FactsPackBuilder:
        """Добавить кандидаты-факты из retrieval."""
        self._candidates.extend(facts)
        return self

    @staticmethod
    def _dedup_exact_record_repeats(facts: list[PackedFact]) -> list[PackedFact]:
        """
        Collapse only provable repeats of the same memory record.

        Two packed facts count as one record only when they carry the same real
        ``fact_id`` and an identical record payload: every field of
        ``PackedFact`` except ``retrieval_score`` (claim, epistemic_state, source,
        confidence and the enrichment fields). Copies that differ in enrichment
        are kept apart, because collapsing them would silently lose one copy's
        context. The surviving copy keeps the strongest ``retrieval_score`` seen
        for that record.

        Wording similarity never authorizes removal. The former token-overlap
        dedup (> 0.7, winner by confidence) silently dropped records that
        differed only by a negation, a condition, an identifier, a status, a
        number or argument order, and merged distinct records that share text,
        losing their separate provenance.
        """
        positions: dict[tuple, int] = {}
        out: list[PackedFact] = []
        for f in facts:
            if type(f.fact_id) is not str or f.fact_id.strip() in {"", "unknown"}:  # noqa: E721
                out.append(f)
                continue
            key = _record_key(f)
            if key is None:
                # Unknown equality is not a license to remove a record.
                out.append(f)
                continue
            pos = positions.get(key)
            if pos is None:
                positions[key] = len(out)
                out.append(f)
            elif f.retrieval_score > out[pos].retrieval_score:
                out[pos] = replace(out[pos], retrieval_score=f.retrieval_score)
        return out

    def build(self, query: str) -> FactsPack:
        """
        Применить политики и построить FactsPack.

        Args:
            query: оригинальный запрос пользователя

        Returns:
            FactsPack готовый к подаче в LLM
        """
        allowed_states = set(self.policy["allowed_states"])
        min_conf = self.policy["require_min_confidence"]

        included: list[PackedFact] = []
        excluded: list[ExcludedFact] = []

        for fact in self._candidates:
            state = fact.get("epistemic_state", "Observed")
            conf = float(fact.get("confidence", 0.0))
            fact_id = fact.get("fact_id", "unknown")
            claim = fact.get("claim", "")
            source = fact.get("source", "unknown")
            retrieval_score = float(fact.get("retrieval_score", 0.0))
            canonical_record = fact.get("canonical_record") is True

            # Проверка 1: всегда исключаемые состояния
            if state in ALWAYS_EXCLUDED_STATES:
                excluded.append(ExcludedFact(
                    fact_id=fact_id,
                    claim=claim,
                    reason=f"State is {state} — permanently excluded",
                    state=state,
                ))
                continue

            # Проверка 2: разрешено ли состояние в текущем режиме
            if state not in allowed_states:
                excluded.append(ExcludedFact(
                    fact_id=fact_id,
                    claim=claim,
                    reason=f"State '{state}' not allowed in {self.mode} mode",
                    state=state,
                ))
                continue

            # Проверка 3: минимальный confidence
            if conf < min_conf:
                excluded.append(ExcludedFact(
                    fact_id=fact_id,
                    claim=claim,
                    reason=f"Confidence {conf:.3f} < {min_conf} (mode threshold)",
                    state=state,
                ))
                continue

            # Проверка 4: rank-only RRF or a persisted canonical record with
            # zero retrieval evidence is not relevance authority by itself.
            # Preserve legacy/non-canonical zero-score behavior: the zero-score
            # fail-closed branch applies only to canonical records returned by
            # Titan's real read path.
            zero_canonical_relevance = (
                canonical_record and abs(retrieval_score) <= _RRF_SCORE_EPSILON
            )
            if (
                _is_weakest_rrf_rank_shape(retrieval_score)
                or zero_canonical_relevance
            ) and not _has_lexical_anchor(query, claim):
                excluded.append(ExcludedFact(
                    fact_id=fact_id,
                    claim=claim,
                    reason="Weak retrieval without a lexical relevance anchor",
                    state=state,
                ))
                continue

            # Прошло все фильтры
            included.append(PackedFact(
                fact_id=fact_id,
                claim=claim,
                epistemic_state=state,
                confidence=conf,
                source=source,
                retrieval_score=retrieval_score,
                context_applicability=float(fact.get("context_applicability", 1.0)),
                causal_summary=fact.get("causal_summary"),
                living_context=fact.get("living_context"),
            ))

        # Only provable repeats of the same record are collapsed. Distinct
        # records with overlapping wording all reach the LLM context.
        included = self._dedup_exact_record_repeats(included)

        # Сортируем по confidence × retrieval_score DESC
        included.sort(key=lambda f: -(f.confidence * max(f.retrieval_score, 0.01)))

        # Предупреждение если нашли что-то плохое
        warning = None
        if not included and excluded:
            warning = (
                f"⚠️ All {len(excluded)} found facts were excluded "
                f"by {self.mode} policy. Consider using EXPLORATION mode."
            )
        elif any(f.epistemic_state == "Hypothesized" for f in included):
            warning = "⚠️ Some facts are unverified hypotheses — mark clearly in answer."

        return FactsPack(
            query=query,
            mode=self.mode,
            facts=included,
            excluded_facts=excluded,
            policy=self.policy,
            has_useful_facts=bool(included),
            warning=warning,
        )


# ── CitationVerifier ──────────────────────────────────────────────────────────

class CitationVerifier:
    """
    Проверяет что LLM-ответ цитирует только факты из FactsPack.

    G3 — Citation Discipline:
    Каждый claim → fact_id → source → trace
    """

    def __init__(self, pack: FactsPack) -> None:
        self._pack = pack
        self._valid_ids = {f.fact_id for f in pack.facts}
        self._excluded_ids = {e.fact_id for e in pack.excluded_facts}

    def verify_answer(self, llm_answer: str) -> dict:
        """
        Проверяет ответ LLM на корректность цитирования.

        Ищет [fact_id] паттерны в тексте ответа.
        """
        import re
        cited_ids = set(re.findall(r'\[([a-zA-Z0-9_\-]+)\]', llm_answer))

        invalid_citations = []
        excluded_citations = []
        valid_citations = []

        for fid in cited_ids:
            if fid in self._valid_ids:
                valid_citations.append(fid)
            elif fid in self._excluded_ids:
                excluded_citations.append(fid)
                # Это серьёзная проблема — LLM использовал исключённый факт!
            else:
                invalid_citations.append(fid)

        is_valid = not excluded_citations and not invalid_citations

        return {
            "is_valid":           is_valid,
            "valid_citations":    valid_citations,
            "invalid_citations":  invalid_citations,
            "excluded_citations": excluded_citations,
            "warning": (
                f"🚨 LLM cited EXCLUDED facts: {excluded_citations}"
                if excluded_citations else None
            ),
        }
