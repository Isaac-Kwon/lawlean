# Lawlean.PIPA — conflict candidates closed in Lean

This page lists the conflict candidates of 개인정보 보호법 (L011357) and how each one was closed in Lean
(task L6.1). The modules are `Conflicts.lean` (the proofs, written by hand) and `CreditInfo.lean` (the units of
the 신용정보의 이용 및 보호에 관한 법률 that the candidates cite). `conflicts.json` is the copy of the table that
the export reads. `tests/pipa/test_conflicts.py` keeps the three in step. For the formalization of the Act itself,
see `pipa/README.md`.

The outcomes are review candidates, not legal verdicts. A proof shows what follows from the formalization and
from the readings it names. It does not show that those readings are the right ones.

## Sources of candidates

- **Detector.** The candidates come from the newest output of `scripts/06_conflicts.py`, run
  `20261212-184757-d4-analyses-d4a1` (225 candidates). The later analysis runs did not re-run stage 06. Two
  candidates touch the Act. None lies inside the Act and its Enforcement Decree (L011468).
- **Inside the Act.** The detector finds no candidate inside the Act, so the "…에도 불구하고" relations of the PIPA
  IR were checked as well. Only the relations where one provision permits what another forbids or requires were
  taken; these are the pairs that `Core.Conflict` can express.

## Outcomes

| candidate | units | outcome | counterexample | resolution proved | theorems (`Lawlean.PIPA.Conflicts.…`) |
|---|---|---|---|---|---|
| `C000021` | 제2조제2호 "처리" ↔ 신용정보법 제2조제13호 | separate definitions | — | none needed; detector's lex posterior not confirmed | `Processing.definitions_separate`, `listed_is_credit_processing`, `differ_on_inquiry_or_combining`, `differ_on_open_tail` |
| `C000023` | 제2조제1호의2 "가명처리" ↔ 신용정보법 제2조제15호 | separate definitions | — | none needed; detector's lex posterior not confirmed | `Pseudonymisation.definitions_separate`, `pipa_is_credit`, `differ_on_method` |
| `IR:A18.P2.use->A18.P1.use` | 제18조제2항 ↔ 제1항 (use) | resolved | proved (제1항 read without the clause) | explicit, 제18조제2항 | `BeyondPurposeUse.conflict_without_override`, `counterexample_witness`, `resolves`, `no_conflict` |
| `IR:A18.P2.provide->A18.P1.provide` | 제18조제2항 ↔ 제1항 (provision) | resolved | proved (제1항 read without the clause) | explicit, 제18조제2항 | `BeyondPurposeProvision.conflict_without_override`, `counterexample_witness`, `resolves`, `no_conflict` |
| `IR:A22_2.P2->A22_2.P1.consent` | 제22조의2제2항 ↔ 제1항 | resolved | proved (제1항 read without the clause) | explicit, 제22조의2제2항 | `ChildConsent.conflict_without_override`, `resolves`, `no_conflict` |
| `IR:A28_3.P1->A28_2.P1` | 제28조의3제1항 ↔ 제28조의2제1항 | resolved | proved (provisions as formalized) | explicit, 제28조의3제1항 | `PseudonymisedCombination.conflict_as_formalized`, `resolves`, `no_conflict` |

Counts: 2 detector candidates, both closed as separate definitions. 4 candidates inside the Act, all resolved,
each with a proved counterexample. 0 open.

### C000021 and C000023: two definitions, two Acts

Both Acts define their words for themselves ("이 법에서 사용하는 용어의 뜻은 다음과 같다"). A definition is not a
norm, so it cannot conflict with another norm. It only gives the meaning of a word in the provisions of its own
Act. `DefinitionsSeparate` states this, and it holds because the two definitions belong to different laws. The
detector chose lex posterior, with 개인정보 보호법 winning as the later Act. That choice is not confirmed. No rule
of precedence is needed. Where both Acts reach the same matter (personal credit information), 개인정보 보호법
제6조제1항 and 신용정보법 제3조의2제2항 make 신용정보법 the special Act, which is the opposite winner.

The definitions do differ in content, so the detector found a real difference:

- **"처리".** 신용정보법 also names inquiry ("수집(조사를 포함한다)") and combining ("결합"). Every kind that
  개인정보 보호법 names is also named by 신용정보법 (`listed_is_credit_processing`). Combining is 처리 under
  개인정보 보호법 only through 연계·연동 or the open tail "그 밖에 이와 유사한 행위"
  (`differ_on_inquiry_or_combining`). The two open tails are separate judgments (`differ_on_open_tail`).
- **"가명처리".** 개인정보 보호법 names a method ("삭제하거나 … 대체하는 등의 방법"); 신용정보법 names none. A
  pseudonymisation under 개인정보 보호법 of personal credit information is one under 신용정보법 as well
  (`pipa_is_credit`). The converse fails for a method that is neither deletion nor replacement and is not judged
  alike under "등" (`differ_on_method`). Under the reading in `CreditInfo.lean`, the bracket of 제15호 ("…처리한 경우를
  포함한다") adds no case (`CreditInfo.included_is_main`).

### Inside the Act: counterexample, then resolution

Each pair is checked in three steps:

1. **Counterexample.** `Conflict` is proved on a named fact pattern (`Facts`). For 제18조 and 제22조의2, the IR
   already folds the second paragraph into the exemption of the first. The counterexample therefore reads the
   first paragraph without the clause "제1항에도 불구하고" (`firstParagraphAlone`). For 제18조,
   `first_paragraph_applies_override` shows that the IR's exemption is exactly that clause. For 제28조의2 and
   제28조의3, the provisions conflict as formalized, because the permission of 제28조의2제1항 keeps no exemption.
2. **Resolution.** `Resolves … (.explicit w)` holds for the provision that states "…에도 불구하고".
3. **No conflict after the resolution.** Once the clause is applied, the two provisions never conflict.

A fact pattern is a premise. Lean proves the conflict for every situation of that shape. That such a situation
can occur is a factual claim, given in the `description` of each `Counterexample`.

## Readings and assumptions used

- `CreditInfo.processing`: "결합" is the same act word as `«결합함»` in 개인정보 보호법 제28조의3.
  "수집(조사를 포함한다)" means collection or inquiry. The object (신용정보) is attached at each use, as for "처리"
  in 개인정보 보호법.
- `CreditInfo.pseudonymisation.main`: "특정 개인인 신용정보주체를 알아볼 수 없도록" is read as "the result alone
  identifies no individual the information is about". This mirrors `A2.I1_2.method` of 개인정보 보호법.
- `CreditInfo.pseudonymisation.included`: the bracket still requires that the result identifies nobody.
  "제40조의2제1항 및 제2항에 따라" is not formalized.
- Shared words: `CreditInfo.sharedWords` lists the PIPA words reused with the same sense in 신용정보법.
- `PseudonymisedCombination.Facts.processing`: combining counts as 처리 under 제2조제2호 (see C000021).
- `pipa_is_credit` takes as a hypothesis that the personal information processed is personal credit information.
  The module does not formalize 신용정보법 제2조제1호·제2호.

## Dates

- 개인정보 보호법: the pinned text (MST 289415) is the version in force from 2027-03-09. The units used here
  (제2조제1호의2·제2호, 제18조, 제22조의2, 제28조의2, 제28조의3) carry no amendment mark of 2026-09-08 (법률
  제21910호). Their wording is therefore read as the same on the reference date 2026-12-09. `pinned` gives each norm
  the validity of the pinned version.
- 신용정보법: the pinned text is MST 285955 (시행 2026-08-13). The in-force list for 2026-12-09 (run
  `20261213-022255-inforce-list-ee85`) names MST 283841 (시행 2026-09-11) as in force on that date. That text is
  not in the pinned corpus. The units used here carry no amendment mark later than 2020. **Open question:**
  whether MST 283841 reads the same.

## Not done

- The Enforcement Decree (L011468) is not formalized, and the detector reports no candidate for it.
- The other 16 "…에도 불구하고" relations of the IR were not taken. They concern two duties, the relief from a
  duty, rights and claims, sanction caps, or provisions of other statutes. `Core.Conflict` (a duty or prohibition
  against a permission) does not express these.
- The vocabulary links cover only the words these proofs use. The PIPA vocabulary as a whole is not yet linked to
  the base terms.
