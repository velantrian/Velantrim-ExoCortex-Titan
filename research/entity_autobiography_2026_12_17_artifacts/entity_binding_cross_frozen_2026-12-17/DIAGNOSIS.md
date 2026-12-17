# Diagnosis of previous failures (dev/old data only)

## Swapped dialogue admitted 245/320
The long-dialogue confirmatory verifier was only `cos >= tau` plus lexical stem
coverage `>=0.15` (or a time pattern). It received no dialogue provenance and did
not require the queried entity to occur in the candidate. Dev/test dialogues used
the same templates and generic words, so a foreign dialogue produced high semantic
similarity and enough generic stem overlap. Similarity was treated as admission.

## Cross RU<->EN cut (documents 2/8 and 1/8; dialogue T7 9/40)
Document verifier required exact lower-case entity substrings. It had no general
transliteration/alias normalisation for Vienna/Вена, Milan/Милан, Hannover/Ганновер,
Azerbaijan/Азербайджан, Hastings/Хастингс, Lutke/Лютке, Ohno/Оно. Dialogue verifier
used Russian/English stem overlap plus tau=0.85; English object/question words did
not match Russian candidate stems, so found candidates were not admitted.

## Two investment hard false accepts
`fullscale` was lower-case, so the capitalised-entity extractor did not bind it.
For Sovereign Tech Fund, frequent entity tokens were filtered by document-frequency,
leaving country/topic checks that a Saudi chunk could pass. Entity presence was
therefore waived exactly where entity-country binding was needed.

## Fix in this runner
Dialogue provenance must match; a parsed/context entity must match after
transliteration/alias canonicalisation; country/object/direction/number
contradictions reject; superseded status rejects current-rule queries; specific
absent attributes reject; otherwise honest UNKNOWN. Semantic score is a gate after
binding, not evidence by itself.
