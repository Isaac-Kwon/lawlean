# Civil: minors' acts and the right of rescission (민법)

A Lean model for a self-check by a lay reader: a few plain questions about one legal act of a minor, then the
result with the articles behind it. It encodes one stated reading of the text. It is not legal advice, and where
a court or a scholar reads the text differently the result may differ.

Source: 민법 at the corpus pin (공포 2026-03-17): 제4조, 제5조, 제6조, 제7조, 제8조, 제17조, 제140조, 제141조,
제143조 ~ 제146조, 제826조의2.

Files:
- `Minor.lean`: facts, parameters, the decision function `decideWith` (and `decide` under the default
  parameters), the trace, the theorems.
- `MinorFacts.lean`: the questions (wording, article, answers) and the condition under which each is relevant.
- `MinorTable.lean`: enumerates the whole finite fact space and writes the decision table. Run it with
  the command `lean civil-minor-table` of lawlean-cli and the TUI (script `scripts/civil_minor_table.py`).

## How the rules are ordered (defeasible reasoning, written out)

The default (제5조제2항): an act of a minor that violates 제5조제1항 can be rescinded. Named exceptions, in priority:

1. The act stands: 제4조 (adult), 제826조의2 (marriage), 제5조제1항 단서 (only a benefit), 제5조제1항 (consent not
   revoked before the act, 제7조), 제6조 (처분허락 within its scope), 제8조 (영업허락 for that business; a revocation
   does not bind a good-faith third party), 제17조 (deception). They do not conflict, so the order only decides
   which reason is reported first.
2. The right ends: 추인 by the legal representative (제143조제1항, 제144조제2항), 추인 by the person after the
   cause ended (제144조제1항), 법정추인 (제145조), the periods of 제146조.
3. What is left is voidable (제140조 says who may rescind); if a rescission was declared, 제141조 gives the effect.

A contrary reading (반대해석) is not used silently. It appears only as an explicit `ContraReading` hypothesis:
`contra7` (제7조), `contra6` (제6조), `contra8` (제8조제1항), each tied to a parameter below.

## Interpretive choices

Named parameters (`Params`, defaults in brackets). Each can be changed and the table regenerated.

1. `lateRevocationEffective` [false]: 제7조 lets the legal representative revoke consent or permission before the
   minor acts. Does a revocation after the act reach back? Default: no (contrary reading `contra7`).
2. `outsideScopeIsNotCovered` [true]: 제6조 and 제8조제1항 say what the minor may do within the permitted property or
   business. Is an act outside that scope covered? Default: no (contrary readings `contra6`, `contra8`).
3. `eitherPeriodExtinguishes` [true]: 제146조 names two periods (three years from the day ratification is
   possible, ten years from the act). Does either one end the right? Default: yes. `false` needs both.

Modelling choices that are not parameters (the text does not settle them, or a fact has to be fixed):
4. Each element of 제17조 (속임수, and the other party's belief) is one answer: "the minor used deceit and thereby
   made the other party believe it". Which conduct counts as 속임수 is left to the reader.
5. 제145조 is asked as "one of the listed acts took place after ratification was possible, and no objection was
   reserved". Who performed the act (the person or someone else) is not asked; the question assumes the person
   who may rescind.
6. 제8조제2항: "revoked or limited" is one answer; an act outside a limited business counts as outside the business.
7. Dates are never read. Every elapsed-time or order-of-dates fact is a Boolean "derived from dates by the caller":
   age at the act (제4조), marriage at the act (제826조의2), when a grant was revoked (제7조), ratification after the
   cause ended (제144조제1항), a listed act after ratification became possible (제145조), the two periods (제146조).
   The caller decides, for instance, that the cause ended on turning 19 or on a later marriage, and from which day
   the three years run for a legal representative.
8. The Booleans for 추인, 법정추인 and the periods refer to the time of the rescission if one was declared, else
   to today.
9. A marriage that ended is not modelled (whether 성년의제 survives it is left open); "married at the act" is a
   plain answer.
10. A rescission by the minor alone is not questioned: the list of persons in 제140조 is returned as written
    (the person lacking capacity, a representative, a successor).
11. Rescission grounds other than minority (mistake, fraud, duress; 제140조) are outside this model.
12. The result "valid" means that these rules give no right of rescission on the ground of minority.
    Other grounds of invalidity or rescission are not examined.

## Date derivations (facts.json)

Each date-based question has a `derivation` in `facts.json`: kind (`ageAtDate`, `dateOrder`, `yearsSinceEvent`), the
threshold in years, the events compared, when the answer is yes, which day counts, and the articles. The numbers are
the constants `ageOfMajority` (제4조), `ratifiablePeriodYears` and `actPeriodYears` (제146조) of `Minor.lean`;
`MinorTable.lean` checks that each exported number flips the answer exactly at the boundary. The counting rules
(제158조 age, 제157조, 제159조, 제160조 periods) are cited, and are not part of the Lean decision.
