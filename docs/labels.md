# What the labels mean

[한국어](labels.ko.md)

<!-- Generated from `vocab/label_guide.json` by `python scripts/annot_readings.py --guide`. Do not edit. -->

## How to read an entry

Every label has four parts. "Meaning" says what the label claims about a clause. "Applies" shows real sentences that carry it and why. "Does not apply" shows sentences that look alike, why they fall outside, and which label they get instead. "Resulting classification" says what follows: which reading, which formal kind, whether it can be breached and by whom.

A finer label says what job a phrase does in the sentence. A reading is one of ten broader answers (duty, prohibition and so on) that the finer labels are grouped into. The formal version, written in a language called Lean in which a computer can check reasoning, has nine kinds of rule.

"Can it be violated" asks whether the formal version lets us say that somebody broke this rule. A duty or a prohibition can be violated. A rule that only says what counts, what exists or what has no effect cannot: there is nothing to disobey.

Where a result says "no reading", the label by itself does not decide whether the sentence is a duty, a prohibition or the like. Such a sentence is left out of the comparison.

## First, second and third label

A labeller (a language model) may give up to three labels for one phrase, best first, each with a probability. A probability of 0.7 means: of 100 phrases like this one, this label would be right in about 70. The figures do not add up to more than 1; what is left means "some other label".

The first label is the one the record carries. When the first and second are close, the clause is a toss-up and is worth a person's look. These numbers are the model's own statement, not measured accuracy.

## Silver, consensus, pending

silver: one labeller has read the line; most lines are silver. consensus: two labellers that are different models agree, or a third pass chose between them. contested: still split after that. owner: checked by the maintainer.

pending: not decided yet. It covers mappings from a label to a reading that are not settled (shown in this guide as provisional) and clauses that wait for a person's decision. Comparisons leave pending items out unless asked to include them.

## A review candidate, not a finding

A label is a reading made for review. It is not legal advice, not a finding that a statute is wrong, and not a court's interpretation. Where a clause can fairly be read two ways, legal discretion may make either way valid.

Quoted sentences come from the statute text at one fixed date of the corpus, which includes some provisions not yet in force. Each quotation is checked against that text.

## Known gaps

"Deemed" and "presumed". The deeming labels have no place for the difference between 간주 (본다: the law fixes it, and proof to the contrary does not undo it) and 추정 (추정한다: it stands until someone proves otherwise). The difference is carried only by which family of labels a line was sent to, according to its wording.

Provisional mappings. Only some mappings from a finer label to a reading are settled. The others are provisional and are marked so.

A private person's power to change a legal relation by their own declaration (cancel, rescind, ratify, set off) is classed as permission. The formal kind permission does not say that using it changes the other side's legal position.

No dedicated formal form yet for "no power", "no right" and "bound". They are written with the existing kinds (a constitutive rule, or a prohibition of going over the value).

Labels that give no reading. Some labels (mixed, other, unclear, a plain act of an office) can be a duty or a power depending on the sentence, so they are left without one. The lines were also picked automatically by sentence ending, so the labelled set is not the whole body of statutes.

## Which reading? Start from the ending

### 할 수 없다

1. Do the words only describe a situation inside a condition (…할 수 없는 경우, …할 수 없는 때)? yes: [Factual (a condition, not a rule) (`factual`)](#factual)
2. Is it a ceiling on a number (초과할 수 없다, 넘을 수 없다)? yes: [Bound (numeric ceiling) (`bound`)](#bound)
3. Does it shut out a claim, lawsuit or defence (청구, 소 제기, 대항, 주장)? yes: [No right (claim or remedy barred) (`no_right`)](#no_right)
4. If someone does it anyway, have they broken a duty and may they be sanctioned? yes: [Prohibition (`prohibition`)](#prohibition)
5. Does the act simply not take effect, or does the body have no competence, or is the person not eligible? yes: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)

### 할 수 있다

1. Does it describe a situation inside a condition (…할 수 있는 경우)? yes: [Factual (a condition, not a rule) (`factual`)](#factual)
2. May a person demand something from another person, or apply, appeal, object or inspect before an authority or court? yes: [Claim (right to apply or seek a remedy) (`claim`)](#claim)
3. Does a public body, court or office-holder use official authority to set rules, order, grant, pay or otherwise change others' position? yes: [Power (`power`)](#power)
4. Is a person or business allowed to do something (including cancelling, rescinding or ratifying by their own declaration), or may another method be used? yes: [Permission (`permission`)](#permission)

### 하여야 한다

1. Do the words only pick out a case inside a condition (…하여야 하는 경우)? yes: [Factual (a condition, not a rule) (`factual`)](#factual)
2. Must somebody act, or must a thing or document have a property, so that failing it is a breach? yes: [Duty (`duty`)](#duty)

### 하지 아니한다

1. Is it inside a condition (…하지 아니한 경우, …하지 아니하고), stating a fact another rule reacts to? yes: [Factual (a condition, not a rule) (`factual`)](#factual)
2. Does it say that something has no effect or does not affect a right (효력이 … 아니한다, 영향을 미치지 아니한다)? yes: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
3. May a step be left out (거치지 아니한다, 아니하여도 된다)? yes: [Permission (`permission`)](#permission)
4. Is a person protected from others' adverse acts (처벌받지 아니한다), or does the sentence say 하여서는 아니 된다? yes: [Prohibition (`prohibition`)](#prohibition)
5. Does a provision not apply, something not count, or a body not pay, grant or charge? yes: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)

### 본다 / 추정한다

1. Is the ending 추정하여 followed by a calculation, so that a figure is merely estimated and then used? yes: [Factual (a condition, not a rule) (`factual`)](#factual)
2. Does the sentence say 본다 or 간주한다 (the law treats A as B and proof to the contrary does not matter)? yes: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
3. Does it say 추정한다 (assumed until someone proves otherwise; the formal kind is presumption)? yes: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)

### 한다 (단순 현재형)

1. Does it state a purpose, definition, structure, fixed value, legal effect, application of another provision or commencement? yes: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
2. Does a named body perform an act (a task it must carry out or a competence it may use)? The ending alone does not settle this, so read the act. yes: no single reading

## The ten readings

<a id="duty"></a>

### Duty (`duty`)

Status: provisional (not yet settled)

#### Meaning

Somebody must do something, or a thing or document must be a certain way. Not doing it is a breach.

Question that decides: If the person does not do it, have they failed what the law demands?

#### Applies

- 특정물의 인도가 채권의 목적인 때에는 채무자는 그 물건을 인도하기까지 선량한 관리자의 주의로 **보존하여야 한다**. (민법 제374조)

  A debtor who must hand over a particular thing has to look after it carefully until then.

- 제3항에 따라 통지를 받은 자는 20일 이내에 해당 시ㆍ도에 과징금을 **납부해야 한다**. (신문 등의 진흥에 관한 법률 시행령 제21조제4항)

  The person who got the notice must pay the surcharge within 20 days; not paying is a breach.

- 다만 제1호ㆍ제2호 또는 제5호에 해당하는 경우에는 허가를 **취소하여야 한다**. (군복 및 군용장구의 단속에 관한 법률 제5조제1항)

  The authority has no choice: it must revoke the permit. A public body can be in breach too.

- 정부는 지식재산의 가치 평가를 활성화하기 위하여 관련 인력을 **양성하여야 한다**. (지식재산 기본법 제27조제3항)

  A standing task for the Government: it must train people. A breach can be named even if no court case follows.

#### Does not apply

- 신청, 그 밖의 진술은 특별한 규정이 없는 한 서면 또는 말로 **할 수 있다**. (민사소송법 제161조제1항)

  It only says a request may be made in writing or orally. Neither form is imposed. gets instead: [Permission (`permission`)](#permission)

- 지방의회의 의장이 부득이한 사유로 직무를 **수행할 수 없을** 때에는 부의장이 그 직무를 대리한다. (지방자치법 제59조)

  The words describe when the vice-chair steps in. Nobody is ordered to be unable to work. gets instead: [Factual (a condition, not a rule) (`factual`)](#factual)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Formal kind: obligation. It can be violated by the person or body named: the conditions hold and the act is not done. Where a sentence only fixes what counts as valid ("a representative must be a member"), the formal version may record it as a constitutive rule instead.

It is classed differently when:

- The body may act or not, as it sees fit. → [Power (`power`)](#power)
- The words only describe a case inside a condition. → [Factual (a condition, not a rule) (`factual`)](#factual)

Often confused with: [Power (`power`)](#power). A duty leaves no choice. A power lets the body decide whether to act.

A contrasting pair:

- 다만 제1호ㆍ제2호 또는 제5호에 해당하는 경우에는 허가를 취소하여야 한다. (군복 및 군용장구의 단속에 관한 법률 제5조제1항)
- 금융위원회는 과징금납무의무자에게 다음 각 호의 어느 하나에 해당하는 사유가 있으면 결손처분을 할 수 있다. (은행법 제65조의11)

<a id="prohibition"></a>

### Prohibition (`prohibition`)

Status: decided

#### Meaning

Somebody must not do something. Doing it breaks a duty and may be punished.

Question that decides: If someone does it anyway, have they breached a duty, or does the act simply have no effect?

#### Applies

- 국민의 모든 자유와 권리는 국가안전보장ㆍ질서유지 또는 공공복리를 위하여 필요한 경우에 한하여 법률로써 제한할 수 있으며, 제한하는 경우에도 자유와 권리의 본질적인 내용을 **침해할 수 없다**. (대한민국헌법 제37조제2항)

  A limit on the State: even a law that restricts rights must not touch their essence. It was decided that going past this limit must count as a breach.

- 사용자는 폭행, 협박, 감금, 그 밖에 정신상 또는 신체상의 자유를 부당하게 구속하는 수단으로써 근로자의 자유의사에 어긋나는 근로를 **강요하지 못한다**. (근로기준법 제7조)

  An employer must not force anyone to work by violence or threats. The wording is 못한다, with the same force here.

- 누구든지 이 법에 의하지 아니하고는 정치자금을 기부하거나 **받을 수 없다**. (정치자금법 제2조제1항)

  Nobody may give or take political funds outside the Act. Doing so is a wrong.

- 인사기록을 열람한 사람은 그 내용을 **누설해서는 안 된다**. (해양경찰청 소속 경찰공무원 임용에 관한 규정 시행규칙 제20조제4항)

  A person who has seen personnel records must not leak them.

- 사업주는 기계ㆍ기구 또는 설비에 설치한 방호장치를 해체하거나 사용을 **정지해서는 아니 된다**. (산업안전보건기준에 관한 규칙 제93조제1항)

  An employer must not remove or switch off a safety device.

#### Does not apply

- 다음 각 호의 어느 하나에 해당하는 사람은 평생교육사가 **될 수 없다**. (평생교육법 제24조제3항)

  A listed person cannot become a lifelong-education instructor: the status does not arise. The sentence does not say that trying is a wrong. gets instead: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)

- 이 경우 상호합의절차의 종료일은 개시일의 다음 날부터 8년을 **초과할 수 없다**. (국제조세조정에 관한 법률 제46조제2항)

  The point is a limit on a length of time. gets instead: [Bound (numeric ceiling) (`bound`)](#bound)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Formal kind: prohibition. It can be violated by whoever it is addressed to (a person, a business or a public body): the rule applies and the act is done.

It is classed differently when:

- Doing it anyway has no legal effect, or the body or person lacks the competence or eligibility. → [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- Only a claim, lawsuit or defence is shut out. → [No right (claim or remedy barred) (`no_right`)](#no_right)
- The point is a number that must not be passed. → [Bound (numeric ceiling) (`bound`)](#bound)
- The words describe an inability inside a condition. → [Factual (a condition, not a rule) (`factual`)](#factual)

Often confused with: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power). With a prohibition the act can be done and is wrong. With no power the act cannot legally happen at all.

A contrasting pair:

- 누구든지 이 법에 의하지 아니하고는 정치자금을 기부하거나 받을 수 없다. (정치자금법 제2조제1항)
- 대통령은 법률안의 일부에 대하여 또는 법률안을 수정하여 재의를 요구할 수 없다. (대한민국헌법 제53조제3항)

<a id="permission"></a>

### Permission (`permission`)

Status: provisional (not yet settled)

#### Meaning

A person is allowed to do something, including changing a legal relation by their own declaration (cancel, rescind, ratify, set off), or may do a required thing in another way. They may also leave it.

Question that decides: Is nothing wrong either way, and is no official authority being exercised? It stays a permission even when a private person's own act changes the other side's legal position.

#### Applies

- 전항의 규정에 위반한 행위는 **취소할 수 있다**. (민법 제5조제2항)

  The person entitled may cancel by their own declaration. This changes the other side's position, yet no official authority is involved, so it is classed as permission.

- 법정대리인이 범위를 정하여 처분을 허락한 재산은 미성년자가 임의로 **처분할 수 있다**. (민법 제6조)

  A minor may freely dispose of property the guardian has released for a stated scope.

- 해외이주자는 「외국환거래법」 등 관련 법률에서 정하는 바에 따라 그 재산을 **반출(搬出)할 수 있다**. (해외이주법 제8조)

  An emigrant may take their property abroad.

- 영업자는 자주적인 활동과 공동이익을 보장하고 국민보건향상에 기여하기 위하여 단체를 **설립할 수 있다**. (화장품법 제17조)

  Businesses may set up an association; none has to.

- 신청, 그 밖의 진술은 특별한 규정이 없는 한 서면 또는 말로 **할 수 있다**. (민사소송법 제161조제1항)

  A request may be made in writing or orally: a choice of method.

#### Does not apply

- 수익자나 위탁자는 수탁자를 대위하여 등록회복신청을 **할 수 있다**. (어업ㆍ양식업등록령 제129조)

  A beneficiary may apply to restore a registration: this opens a procedure before an authority. gets instead: [Claim (right to apply or seek a remedy) (`claim`)](#claim)

- 금융위원회는 과징금납무의무자에게 다음 각 호의 어느 하나에 해당하는 사유가 있으면 결손처분을 **할 수 있다**. (은행법 제65조의11)

  The commission may write off a debt: an official decision that affects someone. gets instead: [Power (`power`)](#power)

#### Resulting classification

- Reading: [Permission (`permission`)](#permission)
- Formal kind: `permission`
- Can be violated: no

Formal kind: permission. Using it or not using it violates nothing. Someone who blocks it may break a different rule. Where it changes a legal relation (cancelling a contract), the formal kind does not say so; the effect is written by other rules.

It is classed differently when:

- It opens a procedure before an authority or court, or a demand on the other side. → [Claim (right to apply or seek a remedy) (`claim`)](#claim)
- An official body acts so as to change someone else's position, or sets rules. → [Power (`power`)](#power)
- Not doing it is a breach. → [Duty (`duty`)](#duty)

Often confused with: [Claim (right to apply or seek a remedy) (`claim`)](#claim). A permission lets you act yourself. A claim lets you demand that an authority or the other side respond.

A contrasting pair:

- 해외이주자는 「외국환거래법」 등 관련 법률에서 정하는 바에 따라 그 재산을 반출(搬出)할 수 있다. (해외이주법 제8조)
- 수익자나 위탁자는 수탁자를 대위하여 등록회복신청을 할 수 있다. (어업ㆍ양식업등록령 제129조)

<a id="claim"></a>

### Claim (right to apply or seek a remedy) (`claim`)

Status: provisional (not yet settled)

#### Meaning

A person may demand something from another person, or start or use a procedure: claim, apply, appeal, object, inspect a file, be heard.

Question that decides: Does the clause let somebody demand a response from an authority, a court or the other party?

#### Applies

- 수익자나 위탁자는 수탁자를 대위하여 등록회복신청을 **할 수 있다**. (어업ㆍ양식업등록령 제129조)

  They may apply for restoration of a registration.

- 소유자는 소유권을 방해하는 자에 대하여 방해의 제거를 **청구할 수 있고** 소유권을 방해할 염려있는 행위를 하는 자에 대하여 그 예방이나 손해배상의 담보를 청구할 수 있다. (민법 제214조)

  An owner may demand that whoever interferes with the ownership stop doing so.

- 채무자가 채무의 내용에 좇은 이행을 하지 아니한 때에는 채권자는 손해배상을 **청구할 수 있다**. (민법 제390조)

  A creditor may claim damages from a debtor who has not performed.

- 분배관리인은 권리확인을 위하여 필요한 경우 법원에 보관된 소송기록을 열람 및 **복사할 수 있다**. (증권관련집단소송규칙 제40조)

  The distribution administrator may inspect and copy court records.

#### Does not apply

- 영업자는 자주적인 활동과 공동이익을 보장하고 국민보건향상에 기여하기 위하여 단체를 **설립할 수 있다**. (화장품법 제17조)

  Setting up an association asks no one to respond. gets instead: [Permission (`permission`)](#permission)

- 급여에 관한 결정, 그 밖에 이 법에 따른 급여에 관하여는 「행정심판법」에 따른 행정심판을 **청구할 수 없다**. (군인 재해보상법 제47조제3항)

  An appeal is shut out. gets instead: [No right (claim or remedy barred) (`no_right`)](#no_right)

#### Resulting classification

- Reading: [Claim (right to apply or seek a remedy) (`claim`)](#claim)
- Formal kind: `right`, `permission`
- Can be violated: no

Formal kind: right (or a permission). The holder violates nothing by not using it. What happens when the other side ignores it is set by other rules. The instructions for translating into the formal version keep right for "has a right to" wording and write many "may claim" clauses as permission; both are accepted.

It is classed differently when:

- The person may simply do something themselves, with nobody who must respond. → [Permission (`permission`)](#permission)
- The procedure is shut out. → [No right (claim or remedy barred) (`no_right`)](#no_right)

Often confused with: [Permission (`permission`)](#permission). A claim has an addressee who must deal with it. A permission has none.

A contrasting pair:

- 소유자는 소유권을 방해하는 자에 대하여 방해의 제거를 청구할 수 있고 소유권을 방해할 염려있는 행위를 하는 자에 대하여 그 예방이나 손해배상의 담보를 청구할 수 있다. (민법 제214조)
- 해외이주자는 「외국환거래법」 등 관련 법률에서 정하는 바에 따라 그 재산을 반출(搬出)할 수 있다. (해외이주법 제8조)

<a id="power"></a>

### Power (`power`)

Status: provisional (not yet settled)

#### Meaning

A public body, a court, an office-holder, or a body given a public function by law may use that authority to change what others may or must do or get, or to set rules. A private person's own power to change a legal relation (cancel, rescind, ratify, set off) is not counted here but under permission.

Question that decides: Is it an official authority, and would using it change what others may or must do or get, or create a rule?

#### Applies

- 대통령은 법률이 정하는 바에 의하여 사면ㆍ감형 또는 복권을 **명할 수 있다**. (대한민국헌법 제79조제1항)

  The President may grant pardons and reductions of sentence.

- 해양수산부장관은 다음 각 호의 어느 하나에 해당하는 때에는 대통령령으로 정하는 바에 따라 해양심층수개발업자에 대하여 취수중단명령을 **내릴 수 있다**. (해양심층수의 개발 및 관리에 관한 법률 제22조)

  The minister may order water intake to stop.

- 국가 및 지방자치단체는 제19조 각 호의 어느 하나에 해당하여 도시가스를 공급하기 어려운 경우 가스공급시설 설치비용의 전부 또는 일부를 **지원할 수 있다**. (도시가스사업법 제19조의3)

  The State and local governments may pay for gas facilities.

- 금융위원회는 과징금납무의무자에게 다음 각 호의 어느 하나에 해당하는 사유가 있으면 결손처분을 **할 수 있다**. (은행법 제65조의11)

  The commission may write off a surcharge.

#### Does not apply

- 전항의 규정에 위반한 행위는 **취소할 수 있다**. (민법 제5조제2항)

  A private person's cancellation changes the legal position, but it is not an exercise of official authority. gets instead: [Permission (`permission`)](#permission)

- 해외이주자는 「외국환거래법」 등 관련 법률에서 정하는 바에 따라 그 재산을 **반출(搬出)할 수 있다**. (해외이주법 제8조)

  An emigrant taking property abroad exercises no official authority over anyone. gets instead: [Permission (`permission`)](#permission)

- 다만 제1호ㆍ제2호 또는 제5호에 해당하는 경우에는 허가를 **취소하여야 한다**. (군복 및 군용장구의 단속에 관한 법률 제5조제1항)

  The word is "must", so there is no choice. gets instead: [Duty (`duty`)](#duty)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Formal kind: power. Using it or not using it is no violation. Acting outside its conditions is handled by rules on validity or by a separate prohibition.

It is classed differently when:

- The body must act once the conditions hold. → [Duty (`duty`)](#duty)
- It is a private person's own act, even one that changes the other side's position. → [Permission (`permission`)](#permission)

Often confused with: [Permission (`permission`)](#permission). A power affects others by official authority. A permission is about your own conduct.

A contrasting pair:

- 해양수산부장관은 다음 각 호의 어느 하나에 해당하는 때에는 대통령령으로 정하는 바에 따라 해양심층수개발업자에 대하여 취수중단명령을 내릴 수 있다. (해양심층수의 개발 및 관리에 관한 법률 제22조)
- 영업자는 자주적인 활동과 공동이익을 보장하고 국민보건향상에 기여하기 위하여 단체를 설립할 수 있다. (화장품법 제17조)

<a id="no_power"></a>

### No power (no effect, no competence, not eligible) (`no_power`)

Status: decided

#### Meaning

The act cannot take legal effect, the body has no competence to do it, or the person cannot acquire the status. No duty is laid on anyone.

Question that decides: If someone does it anyway, does it simply fail to count?

#### Applies

- 대통령의 임기는 5년으로 하며, **중임할 수 없다**. (대한민국헌법 제70조)

  The President cannot serve a second term: a second term cannot legally come about.

- 다음 각 호의 어느 하나에 해당하는 사람은 평생교육사가 **될 수 없다**. (평생교육법 제24조제3항)

  The listed persons cannot become lifelong-education instructors.

- 개발부담금은 부과 고지할 수 있는 날부터 5년이 지난 후에는 **부과할 수 없다**. (개발이익 환수에 관한 법률 제15조제2항)

  After five years the development charge can no longer be imposed.

- 다만, 무효인 처분은 처음부터 그 효력이 **발생하지 아니한다**. (행정기본법 제15조)

  A void disposition has no effect from the start.

#### Does not apply

- 누구든지 이 법에 의하지 아니하고는 정치자금을 기부하거나 **받을 수 없다**. (정치자금법 제2조제1항)

  Giving political funds outside the Act is a wrong, not merely without effect. gets instead: [Prohibition (`prohibition`)](#prohibition)

- 지방심판원의 재결에 대하여는 소송을 **제기할 수 없다**. (해양사고의 조사 및 심판에 관한 법률 제74조제4항)

  It bars a lawsuit, which is a way to seek a remedy. gets instead: [No right (claim or remedy barred) (`no_right`)](#no_right)

#### Resulting classification

- Reading: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- Formal kind: `constitutive`
- Can be violated: no

Formal kind: constitutive (no dedicated form yet). It cannot be violated. Some provisions, however, limit a public body so that going past the limit must count as a breach. Those are on a review list, and where that is the decision they are written as a prohibition instead.

It is classed differently when:

- Doing it is a wrong that may be sanctioned, or a public body's limit must be breachable. → [Prohibition (`prohibition`)](#prohibition)
- What is blocked is a claim, lawsuit or defence. → [No right (claim or remedy barred) (`no_right`)](#no_right)

Often confused with: [Prohibition (`prohibition`)](#prohibition). Ask whether doing it anyway is a wrong or simply nothing.

A contrasting pair:

- 다음 각 호의 어느 하나에 해당하는 사람은 평생교육사가 될 수 없다. (평생교육법 제24조제3항)
- 재판관은 다음 각호의 1에 해당하는 직을 겸하거나 영리를 목적으로 하는 사업을 영위할 수 없다. (헌법재판소법 제14조)

<a id="no_right"></a>

### No right (claim or remedy barred) (`no_right`)

Status: decided

#### Meaning

A claim, lawsuit, appeal or defence is shut out, against someone or in some situation.

Question that decides: Is what is taken away a way to get something from another person, a body or a court?

#### Applies

- 불법의 원인으로 인하여 재산을 급여하거나 노무를 제공한 때에는 그 이익의 반환을 **청구하지 못한다**. (민법 제746조)

  What was given for an unlawful cause cannot be claimed back. The wording is 청구하지 못한다.

- 급여에 관한 결정, 그 밖에 이 법에 따른 급여에 관하여는 「행정심판법」에 따른 행정심판을 **청구할 수 없다**. (군인 재해보상법 제47조제3항)

  No administrative appeal may be filed against these benefit decisions.

- 지방심판원의 재결에 대하여는 소송을 **제기할 수 없다**. (해양사고의 조사 및 심판에 관한 법률 제74조제4항)

  No lawsuit may be brought against this ruling.

- 제3항제2호에 따라 우리사주를 담보로 제공받은 권리자는 제2항에 정한 예탁기간 중에는 권리를 **행사할 수 없다**. (근로복지기본법 제43조제4항)

  The holder of the security cannot exercise the right during the deposit period.

#### Does not apply

- 다음 각 호의 어느 하나에 해당하는 사람은 교육원의 임원이 **될 수 없다**. (국방전직교육원법 제8조제1항)

  It is about who may hold an office, not about claiming from someone. gets instead: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)

- 소유자는 소유권을 방해하는 자에 대하여 방해의 제거를 **청구할 수 있고** 소유권을 방해할 염려있는 행위를 하는 자에 대하여 그 예방이나 손해배상의 담보를 청구할 수 있다. (민법 제214조)

  It gives a claim against another person. gets instead: [Claim (right to apply or seek a remedy) (`claim`)](#claim)

#### Resulting classification

- Reading: [No right (claim or remedy barred) (`no_right`)](#no_right)
- Formal kind: `constitutive`
- Can be violated: no

Formal kind: constitutive (no dedicated form yet). It cannot be violated: a barred claim is simply not accepted.

It is classed differently when:

- An act or status itself fails, not a remedy. → [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- Filing it would itself be a wrong. → [Prohibition (`prohibition`)](#prohibition)

Often confused with: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power). No right blocks a demand. No power blocks an act or a status itself.

A contrasting pair:

- 다만, 「행정심판법」에 따른 행정심판청구는 제기할 수 없다. (지방자치법 제24조제3항)
- 대통령은 법률안의 일부에 대하여 또는 법률안을 수정하여 재의를 요구할 수 없다. (대한민국헌법 제53조제3항)

<a id="constitutive"></a>

### Constitutive (says what counts as what in law) (`constitutive`)

Status: provisional (not yet settled)

#### Meaning

The sentence fixes what something is, counts as or consists of, or what follows in law: definitions, organs, fixed values, effects, deemings, presumptions.

Question that decides: Is there anything a person could disobey? If not, and something is being set up or counted, it is constitutive.

#### Applies

- 사람은 19세로 성년에 **이르게 된다**. (민법 제4조)

  A person becomes an adult at nineteen: the law fixes a status.

- 연구원은 주된 사무소의 소재지에서 설립등기를 함으로써 **성립한다**. (한국국방연구원법 제2조제2항)

  The institute comes into being by registration.

- 제1항에 따른 국제운전면허증의 유효기간은 발급받은 날부터 1년으로 **한다**. (도로교통법 제98조제2항)

  An international driving licence is valid for one year.

- 정보본부에 본부장 1명을 두고, 장성급(將星級) 장교로 **보한다**. (국방정보본부령 제2조)

  The headquarters has one chief.

- 실종선고를 받은 자는 전조의 기간이 만료한 때에 **사망한 것으로 본다**. (민법 제28조)

  Deeming (본다): a person declared missing is treated as dead. Proving they are alive does not by itself undo it; the declaration has to be revoked. IR kind: deeming.

- 2인 이상이 동일한 위난으로 사망한 경우에는 동시에 **사망한 것으로 추정한다**. (민법 제30조)

  Presumption (추정한다): victims of one accident are presumed to have died at the same time. Evidence that one died first overturns it. IR kind: presumption.

#### Does not apply

- 이 경우 상호합의절차의 종료일은 개시일의 다음 날부터 8년을 **초과할 수 없다**. (국제조세조정에 관한 법률 제46조제2항)

  The point is a number that must not be passed. gets instead: [Bound (numeric ceiling) (`bound`)](#bound)

- 제3항에 따라 통지를 받은 자는 20일 이내에 해당 시ㆍ도에 과징금을 **납부해야 한다**. (신문 등의 진흥에 관한 법률 시행령 제21조제4항)

  The person must pay: that can be disobeyed. gets instead: [Duty (`duty`)](#duty)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`, `deeming`, `presumption`, `declaration`
- Can be violated: no

Formal kind: constitutive; deeming for "is deemed" (본다), which counter-evidence does not undo; presumption for "is presumed" (추정한다), a presumption that counter-evidence overturns; declaration for a statement of purpose. None of them can be violated.

It is classed differently when:

- Somebody is told to act and can fail to. → [Duty (`duty`)](#duty)
- A number is a ceiling that must not be passed. → [Bound (numeric ceiling) (`bound`)](#bound)
- The effect is that an act or status fails. → [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)

Often confused with: [Bound (numeric ceiling) (`bound`)](#bound). A fixed value says what the value is. A bound forbids going over it.

A contrasting pair:

- 제1항에 따른 국제운전면허증의 유효기간은 발급받은 날부터 1년으로 한다. (도로교통법 제98조제2항)
- 이 경우 상호합의절차의 종료일은 개시일의 다음 날부터 8년을 초과할 수 없다. (국제조세조정에 관한 법률 제46조제2항)

<a id="bound"></a>

### Bound (numeric ceiling) (`bound`)

Status: decided

#### Meaning

An amount, period, ratio or count must not exceed a limit. Only upper limits are covered: a lower limit or minimum ("… or more") is not a bound but a duty or prohibition that carries the number.

Question that decides: Is the point of the sentence the number that must not be passed?

#### Applies

- 1주 간의 근로시간은 휴게시간을 제외하고 40시간을 **초과할 수 없다**. (근로기준법 제50조제1항)

  Working time may not exceed forty hours a week.

- 이 경우 상호합의절차의 종료일은 개시일의 다음 날부터 8년을 **초과할 수 없다**. (국제조세조정에 관한 법률 제46조제2항)

  The mutual agreement procedure cannot end later than eight years after it began.

- 공원시설로서 설치하는 건축물의 높이는 4층을 **초과하여서는 아니된다**. (도시공원 및 녹지 등에 관한 법률 시행규칙 제11조제8항)

  A building set up as a park facility may not exceed four storeys.

- 이 경우 기준소득월액은 공무원 전체의 기준소득월액 평균액의 160퍼센트를 **초과할 수 없다**. (공무원연금법 제67조제2항)

  The standard monthly income cannot exceed 160 percent of the average.

#### Does not apply

- 사용자는 근로시간이 4시간인 경우에는 30분 이상, 8시간인 경우에는 1시간 이상의 휴게시간을 근로시간 도중에 **주어야 한다**. (근로기준법 제54조제1항)

  A minimum ("30 minutes or more") is not a bound here. The employer must give at least that much, so it is read as a duty that keeps the number. gets instead: [Duty (`duty`)](#duty)

- 제1항에 따른 국제운전면허증의 유효기간은 발급받은 날부터 1년으로 **한다**. (도로교통법 제98조제2항)

  The period is fixed at one year. It is not a ceiling. gets instead: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)

- 누구든지 이 법에 의하지 아니하고는 정치자금을 기부하거나 **받을 수 없다**. (정치자금법 제2조제1항)

  No number is involved. gets instead: [Prohibition (`prohibition`)](#prohibition)

#### Resulting classification

- Reading: [Bound (numeric ceiling) (`bound`)](#bound)
- Formal kind: `prohibition`
- Can be violated: yes

Formal kind: prohibition of exceeding the value, with the number stored inside the rule (no dedicated form yet). It can be violated by whoever goes over it.

It is classed differently when:

- The number is a minimum that must be met. → [Duty (`duty`)](#duty)
- The number only says what something is, not a ceiling. → [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- No number is at stake. → [Prohibition (`prohibition`)](#prohibition)

Often confused with: [Prohibition (`prohibition`)](#prohibition). A bound is a prohibition about a quantity, and the number has to be kept.

A contrasting pair:

- 공원시설로서 설치하는 건축물의 높이는 4층을 초과하여서는 아니된다. (도시공원 및 녹지 등에 관한 법률 시행규칙 제11조제8항)
- 누구든지 전사자의 유해 또는 유품을 훼손하거나 임의로 처리하여서는 아니 된다. (6ㆍ25 전사자유해의 발굴 등에 관한 법률 제8조제1항)

<a id="factual"></a>

### Factual (a condition, not a rule) (`factual`)

Status: provisional (not yet settled)

#### Meaning

The words describe something that happens or cannot happen. Another rule reacts to it. By itself it commands nothing.

Question that decides: Could you read it as "when this happens" without losing anything?

#### Applies

- 대통령이 궐위되거나 사고로 인하여 **직무를 수행할 수 없을** 때에는 국무총리, 법률이 정한 국무위원의 순서로 그 권한을 대행한다. (대한민국헌법 제71조)

  When the President cannot perform the duties, others act in their place: the words only describe when the substitution applies.

- 지방의회의 의장이 부득이한 사유로 직무를 **수행할 수 없을** 때에는 부의장이 그 직무를 대리한다. (지방자치법 제59조)

  When the chair of the council cannot do the job, the vice-chair steps in.

- 다만, 그 해당하는 사람을 **알 수 없는** 경우에는 그 사실을 공고하여야 한다. (장사 등에 관한 법률 제26조제3항)

  When the person cannot be identified, a public notice follows.

- 다만, 피의자가 도주하는 등의 사유로 **심문할 수 없는** 경우에는 그러하지 아니하다. (군사법원법 제238조의2제2항)

  When the suspect cannot be examined, the exception applies.

#### Does not apply

- 대통령은 법률안의 일부에 대하여 또는 법률안을 수정하여 재의를 **요구할 수 없다**. (대한민국헌법 제53조제3항)

  The President is told what cannot be done: that is a rule. gets instead: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)

- 신청, 그 밖의 진술은 특별한 규정이 없는 한 서면 또는 말로 **할 수 있다**. (민사소송법 제161조제1항)

  It grants a choice of method: a rule. gets instead: [Permission (`permission`)](#permission)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

No rule of its own: it appears only as a fact (an atom) in another rule's condition. It cannot be violated.

It is classed differently when:

- The words are the main predicate and say that something cannot legally be done. → [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- The words are the main predicate and say that something must not be done. → [Prohibition (`prohibition`)](#prohibition)

Often confused with: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power). Inside a condition the words report a situation. As the main predicate they state what the law allows.

A contrasting pair:

- 지방의회의 의장이 부득이한 사유로 직무를 수행할 수 없을 때에는 부의장이 그 직무를 대리한다. (지방자치법 제59조)
- 대통령은 법률안의 일부에 대하여 또는 법률안을 수정하여 재의를 요구할 수 없다. (대한민국헌법 제53조제3항)

## The finer labels

- ["할 수 없다" phrases (`hs2-cannot`)](#hs2-cannot)
- [Kinds of other "할 수 없다" (`hs2c-other`)](#hs2c-other)
- [Plain present statements (…한다) (`hs5-declarative`)](#hs5-declarative)
- [Deeming (…본다) (`hs5-deeming`)](#hs5-deeming)
- ["May" clauses (…할 수 있다) (`hs5-may`)](#hs5-may)
- [Negated sentences (…아니한다) (`hs5-negation`)](#hs5-negation)
- [Obligations (…하여야 한다) (`hs5-obligation`)](#hs5-obligation)
- [Presumptions (…추정한다) (`hs5-presumption`)](#hs5-presumption)
- [Prohibitions (…해서는 아니 된다) (`hs5-prohibition`)](#hs5-prohibition)

<a id="hs2-cannot"></a>

## "할 수 없다" phrases (`hs2-cannot`)

Sentences with "cannot" (…할 수 없다). The label says what the phrase does: forbid, deny power, deny a claim, or something that is not a rule about the act.

<a id="hs2-cannot-prohibition"></a>

### Prohibition (`hs2-cannot/prohibition`)

Status: decided

#### Meaning

The phrase forbids an act: doing it breaks a duty.

Question that decides: Would doing it anyway be a wrong?

#### Applies

- 장기요양기관의 장은 후원자가 지정한 사용용도 외의 용도로 후원금을 **사용할 수 없다**. (장기요양기관 재무ㆍ회계 규칙 제17조제6항)

  The head of the care institution must not spend donations on another purpose.

#### Does not apply

- 다음 각 호의 어느 하나에 해당하는 사람은 평생교육사가 **될 수 없다**. (평생교육법 제24조제3항)

  The listed person simply cannot become an instructor. gets instead: [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Violated by the person the sentence names (here the head of the institution). If the act would merely be void, it is no power; if a remedy is shut out, no right.

It is classed differently when:

- The act cannot legally happen: no effect, no competence or no eligibility. → [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

Often confused with: [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

<a id="hs2-cannot-no_power"></a>

### No power (`hs2-cannot/no_power`)

Status: decided

#### Meaning

The act cannot legally happen: no effect, no competence or no eligibility.

Question that decides: Does the act simply fail to count?

#### Applies

- 대통령은 법률안의 일부에 대하여 또는 법률안을 수정하여 재의를 **요구할 수 없다**. (대한민국헌법 제53조제3항)

  The President has no power to ask for reconsideration of part of a bill.

#### Does not apply

- 누구든지 이 법에 의하지 아니하고는 정치자금을 기부하거나 **받을 수 없다**. (정치자금법 제2조제1항)

  Doing it is a wrong. gets instead: [Prohibition (`hs2-cannot/prohibition`)](#hs2-cannot-prohibition)

#### Resulting classification

- Reading: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- Formal kind: `constitutive`
- Can be violated: no

Nobody can violate it. Where a limit on a public body must be breachable, the review list decides and writes it as a prohibition.

It is classed differently when:

- The phrase forbids an act: doing it breaks a duty. → [Prohibition (`hs2-cannot/prohibition`)](#hs2-cannot-prohibition)

Often confused with: [Prohibition (`hs2-cannot/prohibition`)](#hs2-cannot-prohibition)

<a id="hs2-cannot-no_right"></a>

### No right (`hs2-cannot/no_right`)

Status: decided

#### Meaning

A claim, right or defence is barred.

Question that decides: Is what is blocked a way to get something from someone?

#### Applies

- 다만, 「행정심판법」에 따른 행정심판청구는 **제기할 수 없다**. (지방자치법 제24조제3항)

  An administrative appeal cannot be filed.

#### Does not apply

- 다음 각 호의 어느 하나에 해당하는 사람은 교육원의 임원이 **될 수 없다**. (국방전직교육원법 제8조제1항)

  Holding an office is a status, not a claim. gets instead: [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

#### Resulting classification

- Reading: [No right (claim or remedy barred) (`no_right`)](#no_right)
- Formal kind: `constitutive`
- Can be violated: no

Nobody violates it; a barred claim is not accepted.

It is classed differently when:

- The act cannot legally happen: no effect, no competence or no eligibility. → [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

Often confused with: [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

<a id="hs2-cannot-mixed"></a>

### Two readings (`hs2-cannot/mixed`)

Status: provisional (not yet settled)

#### Meaning

Two readings are both plausible, or one phrase joins a ban with a question of effect.

Question that decides: Can you defend both "it is forbidden" and "it has no effect"?

#### Applies

- 정당은 교육감선거에 후보자를 **추천할 수 없다**. (지방교육자치에 관한 법률 제46조제1항)

  A party may not put up a candidate: a ban on parties, or a nomination that has no effect.

#### Does not apply

- 급여에 관한 결정, 그 밖에 이 법에 따른 급여에 관하여는 「행정심판법」에 따른 행정심판을 **청구할 수 없다**. (군인 재해보상법 제47조제3항)

  Only a remedy is barred. gets instead: [No right (`hs2-cannot/no_right`)](#hs2-cannot-no_right)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No single reading, so the table gives none and nothing is compared.

It is classed differently when:

- A claim, right or defence is barred. → [No right (`hs2-cannot/no_right`)](#hs2-cannot-no_right)

Often confused with: [No right (`hs2-cannot/no_right`)](#hs2-cannot-no_right)

<a id="hs2-cannot-other"></a>

### Not a rule about the act (`hs2-cannot/other`)

Status: provisional (not yet settled)

#### Meaning

The phrase is not a rule about the act: an impossibility inside a condition, a description, a limit of a thing.

Question that decides: Is nobody told that they may not do something?

#### Applies

- 다만, 부득이한 사유로 피보호자에게 **보낼 수 없는** 경우에는 그렇지 않다. (출입국관리법 시행령 제79조의2제5항)

  "When it cannot be sent" is the condition of an exception.

#### Does not apply

- 재판관은 다음 각호의 1에 해당하는 직을 겸하거나 영리를 목적으로 하는 사업을 **영위할 수 없다**. (헌법재판소법 제14조)

  A judge must not hold the other office: a rule about an act. gets instead: [Prohibition (`hs2-cannot/prohibition`)](#hs2-cannot-prohibition)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading here. The labels of the next group, which sort these further, decide it; many of them are factual.

It is classed differently when:

- The phrase forbids an act: doing it breaks a duty. → [Prohibition (`hs2-cannot/prohibition`)](#hs2-cannot-prohibition)
- The act cannot legally happen: no effect, no competence or no eligibility. → [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

Often confused with: [Prohibition (`hs2-cannot/prohibition`)](#hs2-cannot-prohibition), [No power (`hs2-cannot/no_power`)](#hs2-cannot-no_power)

<a id="hs2c-other"></a>

## Kinds of other "할 수 없다" (`hs2c-other`)

The "cannot" phrases that are not a plain ban or denial, sorted by what they do: trigger another rule, set a ceiling, describe a class, quote text.

<a id="hs2c-other-fallback_inability"></a>

### Substitute when the normal way fails (`hs2c-other/fallback_inability`)

Status: provisional (not yet settled)

#### Meaning

The normal route is impossible, so a substitute applies.

Question that decides: Does something else happen instead?

#### Applies

- 다만, 그 재산의 전부 또는 일부를 **몰수할 수 없는** 때에는 그 가액을 추징한다. (방위산업기술 보호법 제21조제5항)

  If property cannot be confiscated, its value is collected instead.

#### Does not apply

- 다만, 피의자가 도주하는 등의 사유로 **심문할 수 없는** 경우에는 그러하지 아니하다. (군사법원법 제238조의2제2항)

  Here the duty simply drops and nothing replaces it. gets instead: [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A fact in another rule's condition; no rule of its own.

It is classed differently when:

- Inability removes a duty, sanction or time bar, and nothing is put in its place. → [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)
- A fact, person, address or value cannot be found out or computed. → [Cannot be known (`hs2c-other/unknown_or_unascertainable`)](#hs2c-other-unknown_or_unascertainable)

Often confused with: [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability), [Cannot be known (`hs2c-other/unknown_or_unascertainable`)](#hs2c-other-unknown_or_unascertainable)

<a id="hs2c-other-officeholder_incapacity"></a>

### Office-holder cannot act (`hs2c-other/officeholder_incapacity`)

Status: provisional (not yet settled)

#### Meaning

A person holding an office cannot do the job, so a deputy acts or the person is replaced.

Question that decides: Is it an office's duties that cannot be done?

#### Applies

- 심의회 위원장이 부득이한 사유로 직무를 **수행할 수 없을** 때에는 부위원장이 그 직무를 대행한다. (농업기계화 촉진법 시행령 제3조의3제5항)

  The vice-chair acts when the chair cannot.

#### Does not apply

- 제1항의 경우 본인이나 배우자가 심신장애로 의사표시를 **할 수 없을** 때에는 그 친권자나 후견인의 동의로, 친권자나 후견인이 없을 때에는 부양의무자의 동의로 각각 그 동의를 갈음할 수 있다. (모자보건법 제14조제3항)

  A private person cannot express intent; no office is involved. gets instead: [Cause in the person (`hs2c-other/personal_incapacity`)](#hs2c-other-personal_incapacity)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition, not a rule; that the deputy acts is a separate clause.

It is classed differently when:

- A person cannot act because of something in the person: illness, disability, death, age. → [Cause in the person (`hs2c-other/personal_incapacity`)](#hs2c-other-personal_incapacity)

Often confused with: [Cause in the person (`hs2c-other/personal_incapacity`)](#hs2c-other-personal_incapacity)

<a id="hs2c-other-personal_incapacity"></a>

### Cause in the person (`hs2c-other/personal_incapacity`)

Status: provisional (not yet settled)

#### Meaning

A person cannot act because of something in the person: illness, disability, death, age.

Question that decides: Is the reason something about the person?

#### Applies

- 제1항의 경우 본인이나 배우자가 심신장애로 의사표시를 **할 수 없을** 때에는 그 친권자나 후견인의 동의로, 친권자나 후견인이 없을 때에는 부양의무자의 동의로 각각 그 동의를 갈음할 수 있다. (모자보건법 제14조제3항)

  A mental or physical disability prevents giving consent.

#### Does not apply

- 위원장이 부득이한 사유로 직무를 **수행할 수 없을** 때에는 사무처장이 지정한 위원이 직무를 대행한다. (헌법재판소 정보화심의위원회 규칙 제4조제2항)

  What cannot be done is the work of an office. gets instead: [Office-holder cannot act (`hs2c-other/officeholder_incapacity`)](#hs2c-other-officeholder_incapacity)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition; the rule is that someone else may consent in their place.

It is classed differently when:

- A person holding an office cannot do the job, so a deputy acts or the person is replaced. → [Office-holder cannot act (`hs2c-other/officeholder_incapacity`)](#hs2c-other-officeholder_incapacity)

Often confused with: [Office-holder cannot act (`hs2c-other/officeholder_incapacity`)](#hs2c-other-officeholder_incapacity)

<a id="hs2c-other-unknown_or_unascertainable"></a>

### Cannot be known (`hs2c-other/unknown_or_unascertainable`)

Status: provisional (not yet settled)

#### Meaning

A fact, person, address or value cannot be found out or computed.

Question that decides: Is the trouble that something is not known?

#### Applies

- 이 경우 저작재산권자나 그의 거소를 **알 수 없는** 경우에는 권리자 찾기 정보시스템에 공고하여야 한다. (저작권법 시행령 제21조제1항)

  The owner or address is unknown, so a notice is posted.

#### Does not apply

- 다만, 문서로 **할 수 없는** 특별한 사정이 있는 경우에는 구술로 할 수 있다. (진실ㆍ화해를 위한 과거사정리 기본법 제23조제1항)

  Nothing is unknown; the act cannot be done in writing. gets instead: [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition, often followed by a default value or a notice.

It is classed differently when:

- The normal route is impossible, so a substitute applies. → [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

Often confused with: [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

<a id="hs2c-other-time_bound_inability"></a>

### Cannot be done in time (`hs2c-other/time_bound_inability`)

Status: provisional (not yet settled)

#### Meaning

Something cannot be done within a period, so the period is extended or moved.

Question that decides: Is a period or deadline what is at stake?

#### Applies

- 다만, 부득이한 사유로 그 기간 내에 **상정할 수 없는** 때에는 1회에 한정하여 30일을 넘지 않는 범위에서 그 기간을 연장할 수 있다. (행정규제기본법 시행령 제13조의4제3항)

  If an item cannot be tabled in time, the period may be extended by 30 days.

#### Does not apply

- 다만, 민원인의 귀책사유 또는 불가항력이나 그 밖의 정당한 사유로 이를 **이행할 수 없는** 경우에는 그러하지 아니하다. (민원 처리에 관한 법률 제30조제3항)

  The provision simply drops for a justified reason; no period is extended. gets instead: [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition; the extension itself is a power or permission in the same sentence.

It is classed differently when:

- Inability removes a duty, sanction or time bar, and nothing is put in its place. → [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)
- The normal route is impossible, so a substitute applies. → [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

Often confused with: [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability), [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

<a id="hs2c-other-payment_or_performance_default"></a>

### Cannot pay or collect (`hs2c-other/payment_or_performance_default`)

Status: provisional (not yet settled)

#### Meaning

Someone cannot pay, perform or collect, which leads to write-off, deferral or a guarantee.

Question that decides: Is money or performance what fails?

#### Applies

- 공사 및 기금재수탁자 등은 채무자의 무자력 등으로 인하여 기금의 대출금을 **회수할 수 없는** 경우에는 국토교통부령으로 정하는 바에 따라 대출채권을 상각할 수 있다. (주택도시기금법 제15조제1항)

  A loan that cannot be recovered may be written off.

#### Does not apply

- 다만, 부득이한 사유로 그 기간 내에 **상정할 수 없는** 때에는 1회에 한정하여 30일을 넘지 않는 범위에서 그 기간을 연장할 수 있다. (행정규제기본법 시행령 제13조의4제3항)

  It is about a deadline, not money. gets instead: [Cannot be done in time (`hs2c-other/time_bound_inability`)](#hs2c-other-time_bound_inability)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition; the write-off or deferral is a separate power.

It is classed differently when:

- Something cannot be done within a period, so the period is extended or moved. → [Cannot be done in time (`hs2c-other/time_bound_inability`)](#hs2c-other-time_bound_inability)
- The normal route is impossible, so a substitute applies. → [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

Often confused with: [Cannot be done in time (`hs2c-other/time_bound_inability`)](#hs2c-other-time_bound_inability), [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

<a id="hs2c-other-undertaking_failure"></a>

### A business cannot go on (`hs2c-other/undertaking_failure`)

Status: provisional (not yet settled)

#### Meaning

A business, facility operation or designation cannot continue or reach its purpose; often a ground for cancellation.

Question that decides: Is it an activity or designation that cannot go on?

#### Applies

- 지식재산처장은 발명교육개발원이 거짓이나 그 밖의 부정한 방법으로 지정을 받았거나 지정목적을 **달성할 수 없다고** 인정되는 경우에는 대통령령으로 정하는 바에 따라 발명교육개발원 지정을 취소할 수 있다. (발명교육의 활성화 및 지원에 관한 법률 제11조제3항)

  If the institute can no longer achieve its purpose, the designation may be cancelled.

#### Does not apply

- 동일한 피징발자의 소유에 속하는 토지의 일부를 매수하므로 인하여 그 잔여지가 종전의 목적에 **사용할 수 없게** 되거나 그 가치가 현저하게 저하된 때에는 피징발자는 그 전부의 매수를 청구할 수 있다. (징발재산 정리에 관한 특별조치법 제17조제1항)

  What fails is a piece of land, not a business. gets instead: [A thing cannot be used (`hs2c-other/object_or_system_failure`)](#hs2c-other-object_or_system_failure)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition for a power to cancel; no rule of its own.

It is classed differently when:

- A thing, facility, network or land is unusable or broken. → [A thing cannot be used (`hs2c-other/object_or_system_failure`)](#hs2c-other-object_or_system_failure)

Often confused with: [A thing cannot be used (`hs2c-other/object_or_system_failure`)](#hs2c-other-object_or_system_failure)

<a id="hs2c-other-object_or_system_failure"></a>

### A thing cannot be used (`hs2c-other/object_or_system_failure`)

Status: provisional (not yet settled)

#### Meaning

A thing, facility, network or land is unusable or broken.

Question that decides: Is the subject a thing rather than a person?

#### Applies

- 특별사법경찰관은 제1항의 영상녹화물이 손상 또는 분실 등으로 인하여 **사용될 수 없게** 된 경우에는 데이터베이스 서버에 저장되어 있는 영상녹화파일을 이용하여 다시 영상녹화물을 제작할 수 있다. (검사와 특별사법경찰관의 상호협력에 관한 규칙 제30조제3항)

  A damaged video recording triggers making a new copy.

#### Does not apply

- 제40조ㆍ제43조 또는 제48조에 따라 해당 어업의 허가를 받은 자나 신고를 한 자가 그 어업을 폐업하거나 어업을 **할 수 없게** 된 경우에는 해당 행정관청에 신고하여야 한다. (수산업법 제49조제3항)

  The fishing business itself cannot go on. gets instead: [A business cannot go on (`hs2c-other/undertaking_failure`)](#hs2c-other-undertaking_failure)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition; the report or re-making that follows is another rule.

It is classed differently when:

- A business, facility operation or designation cannot continue or reach its purpose; often a ground for cancellation. → [A business cannot go on (`hs2c-other/undertaking_failure`)](#hs2c-other-undertaking_failure)
- The normal route is impossible, so a substitute applies. → [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

Often confused with: [A business cannot go on (`hs2c-other/undertaking_failure`)](#hs2c-other-undertaking_failure), [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

<a id="hs2c-other-necessity_or_futility_test"></a>

### Test of necessity (`hs2c-other/necessity_or_futility_test`)

Status: provisional (not yet settled)

#### Meaning

A test of the form "without X, the purpose cannot be reached".

Question that decides: Is it a "what if" used to decide whether an exception applies?

#### Applies

- 다만, 미리 알리면 증거인멸 등의 우려가 있어 조사 목적을 **달성할 수 없는** 경우에는 그러하지 아니하다. (산림조합의 구조개선에 관한 법률 시행령 제7조제2항)

  Advance notice would defeat the inspection.

#### Does not apply

- 지식재산처장은 발명교육개발원이 거짓이나 그 밖의 부정한 방법으로 지정을 받았거나 지정목적을 **달성할 수 없다고** 인정되는 경우에는 대통령령으로 정하는 바에 따라 발명교육개발원 지정을 취소할 수 있다. (발명교육의 활성화 및 지원에 관한 법률 제11조제3항)

  It reports the institute's real state, not a "what if". gets instead: [A business cannot go on (`hs2c-other/undertaking_failure`)](#hs2c-other-undertaking_failure)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition that decides whether an exception applies.

It is classed differently when:

- A business, facility operation or designation cannot continue or reach its purpose; often a ground for cancellation. → [A business cannot go on (`hs2c-other/undertaking_failure`)](#hs2c-other-undertaking_failure)
- It describes a class of persons, things or amounts, often inside a definition. → [Describes a class (`hs2c-other/class_or_definition_descriptor`)](#hs2c-other-class_or_definition_descriptor)

Often confused with: [A business cannot go on (`hs2c-other/undertaking_failure`)](#hs2c-other-undertaking_failure), [Describes a class (`hs2c-other/class_or_definition_descriptor`)](#hs2c-other-class_or_definition_descriptor)

<a id="hs2c-other-excuse_for_inability"></a>

### Inability as an excuse (`hs2c-other/excuse_for_inability`)

Status: provisional (not yet settled)

#### Meaning

Inability removes a duty, sanction or time bar, and nothing is put in its place.

Question that decides: Does the obligation just fall away?

#### Applies

- 다만, 당사자가 책임질 수 없는 사유로 **접속할 수 없었던** 때에는 그러하지 아니하다. (민사소송규칙 제73조의3제5항)

  A party who could not connect for reasons beyond their control is excused.

#### Does not apply

- 제1항의 임산물을 **몰수할 수 없는** 경우에는 그 가액을 추징(追徵)한다. (산림자원의 조성 및 관리에 관한 법률 제75조제2항)

  Collecting the value replaces the confiscation. gets instead: [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A condition of an exception; no rule of its own.

It is classed differently when:

- The normal route is impossible, so a substitute applies. → [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

Often confused with: [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

<a id="hs2c-other-numeric_ceiling"></a>

### Numeric ceiling (`hs2c-other/numeric_ceiling`)

Status: decided

#### Meaning

An upper limit on an amount, period, ratio or count.

Question that decides: Is there a figure that must not be passed?

#### Applies

- 법 제16조제1항에 따라 지급받는 포상금은 한 사람이 1년간 1천만원을 **넘을 수 없다**. (부정경쟁방지 및 영업비밀보호에 관한 법률 시행령 제3조의8제1항)

  A reward may not exceed ten million won a year.

#### Does not apply

- **채혈할 수 없는** 자의 범위는 별표 2와 같다. (군혈액관리규칙 제10조)

  It points at people who may not give blood; no number. gets instead: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

#### Resulting classification

- Reading: [Bound (numeric ceiling) (`bound`)](#bound)
- Formal kind: `prohibition`
- Can be violated: yes

Written as a prohibition of going over the value; violated by whoever exceeds it, public or private.

It is classed differently when:

- It was first filed as not a rule about the act, but the sentence does state a prohibition. → [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

Often confused with: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

<a id="hs2c-other-engineered_impossibility"></a>

### Make something impossible (`hs2c-other/engineered_impossibility`)

Status: provisional (not yet settled)

#### Meaning

A measure or term must make something impossible (…할 수 없도록).

Question that decides: Is someone to arrange that a thing cannot happen?

#### Applies

- 대피구역 안의 주민 및 체류자는 물자와 장비를 적이 침투ㆍ도발 행위에 **이용할 수 없도록** 조치한 후 작전지휘관의 지시에 따라 신속히 대피하여야 한다. (통합방위법 시행령 제29조제4항)

  Residents must act so that the enemy cannot use goods.

#### Does not apply

- 법 제14조제10항에 따라 신고를 **할 수 없는** 같은 종류의 교습소란 폐지처분을 받은 때에 교습하던 교습과목을 교습하는 교습소를 말한다. (학원의 설립ㆍ운영 및 과외교습에 관한 법률 시행규칙 제11조제4항)

  It points to people already barred by another rule. gets instead: [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

The inability is the goal of another duty; here it is recorded only as a fact.

It is classed differently when:

- It refers to a bar set by another provision, to pick out a class or case. → [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

Often confused with: [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

<a id="hs2c-other-class_or_definition_descriptor"></a>

### Describes a class (`hs2c-other/class_or_definition_descriptor`)

Status: provisional (not yet settled)

#### Meaning

It describes a class of persons, things or amounts, often inside a definition.

Question that decides: Does it only say which things are meant?

#### Applies

- 다만, 그 멸실 또는 훼손이 즉시 **발견할 수 없는** 것일 경우에는 수령일부터 14일 이내에 그 통지를 발송하여야 한다. (상법 제916조제1항)

  Damage that cannot be noticed at once has a longer deadline.

#### Does not apply

- 법 제70조의3제3항에 따라 사무직원으로 **임용될 수 없는** 사람은 제1항에 따른 공개전형에 응시할 수 없다. (사립학교법 시행령 제27조의2제3항)

  The attribute exists only because a law forbids it. gets instead: [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A property used in a condition; no rule.

It is classed differently when:

- It refers to a bar set by another provision, to pick out a class or case. → [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)
- The normal route is impossible, so a substitute applies. → [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

Often confused with: [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference), [Substitute when the normal way fails (`hs2c-other/fallback_inability`)](#hs2c-other-fallback_inability)

<a id="hs2c-other-legal_bar_reference"></a>

### Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)

Status: provisional (not yet settled)

#### Meaning

It refers to a bar set by another provision, to pick out a class or case.

Question that decides: Is the ban made somewhere else?

#### Applies

- 법 제70조의3제3항에 따라 사무직원으로 **임용될 수 없는** 사람은 제1항에 따른 공개전형에 응시할 수 없다. (사립학교법 시행령 제27조의2제3항)

  It picks out those who cannot be appointed under another article.

#### Does not apply

- 제3항의 **수임할 수 없는** 경우는 다음 각 호를 포함한다. (변호사법 제31조제4항)

  The sentence itself sets the scope of the ban. gets instead: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

The ban lives in the other provision; here it is a condition.

It is classed differently when:

- It was first filed as not a rule about the act, but the sentence does state a prohibition. → [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)
- It describes a class of persons, things or amounts, often inside a definition. → [Describes a class (`hs2c-other/class_or_definition_descriptor`)](#hs2c-other-class_or_definition_descriptor)

Often confused with: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition), [Describes a class (`hs2c-other/class_or_definition_descriptor`)](#hs2c-other-class_or_definition_descriptor)

<a id="hs2c-other-quoted_or_record_content"></a>

### Quoted or recorded wording (`hs2c-other/quoted_or_record_content`)

Status: provisional (not yet settled)

#### Meaning

The words are quoted wording or the content of a notice or record, not a rule of this unit.

Question that decides: Is the sentence reporting what some text says?

#### Applies

- 부득이한 사유로 갱신된 기간에 공소를 **제기할 수 없다는** 취지의 통지가 있는 경우에도 또한 같다. (마약류 불법거래 방지에 관한 특례법 제73조제2항)

  It reports what a notice says.

#### Does not apply

- 다만, 당사자가 책임질 수 없는 사유로 **접속할 수 없었던** 때에는 그러하지 아니하다. (민사소송규칙 제73조의3제5항)

  It is a real exception, not a quotation. gets instead: [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

No rule is stated here.

It is classed differently when:

- Inability removes a duty, sanction or time bar, and nothing is put in its place. → [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)

Often confused with: [Inability as an excuse (`hs2c-other/excuse_for_inability`)](#hs2c-other-excuse_for_inability)

<a id="hs2c-other-not_other-prohibition"></a>

### In fact a prohibition (`hs2c-other/not_other:prohibition`)

Status: decided

#### Meaning

It was first filed as not a rule about the act, but the sentence does state a prohibition.

Question that decides: Does the sentence itself fix what is forbidden?

#### Applies

- 제1항의 **수임할 수 없는** 경우에는 다음 각 호의 경우를 포함한다. (세무사법 제14조의3제2항)

  It settles which cases a tax agent must not take on.

#### Does not apply

- 법 제16조제1항에 따라 지급받는 포상금은 한 사람이 1년간 1천만원을 **넘을 수 없다**. (부정경쟁방지 및 영업비밀보호에 관한 법률 시행령 제3조의8제1항)

  It is a number limit. gets instead: [Numeric ceiling (`hs2c-other/numeric_ceiling`)](#hs2c-other-numeric_ceiling)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Read as a prohibition: violated by the addressee who does the act.

It is classed differently when:

- An upper limit on an amount, period, ratio or count. → [Numeric ceiling (`hs2c-other/numeric_ceiling`)](#hs2c-other-numeric_ceiling)

Often confused with: [Numeric ceiling (`hs2c-other/numeric_ceiling`)](#hs2c-other-numeric_ceiling)

<a id="hs2c-other-not_other-no_power"></a>

### In fact a lack of power (`hs2c-other/not_other:no_power`)

Status: decided

#### Meaning

The sentence does state a lack of power or effect.

Question that decides: Does it fix that an act has no legal basis?

#### Applies

- 법 제10조에 따라 **압류할 수 없는** 향교재단 소유의 향교건물 및 대지는 다음과 같다. (향교재산법 시행령 제3조)

  It lists the church-school property that cannot be seized.

#### Does not apply

- 다만, 가목 및 나목 산정액의 일부 또는 전체금액을 합산하여 **산정할 수 없다**. (민주화운동관련자 명예회복 및 보상 등에 관한 법률 시행령 제12조제4호가목)

  It forbids adding the amounts up. gets instead: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

#### Resulting classification

- Reading: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive: nobody violates it; the seizure simply has no basis.

It is classed differently when:

- It was first filed as not a rule about the act, but the sentence does state a prohibition. → [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

Often confused with: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

<a id="hs2c-other-not_other-no_right"></a>

### In fact a lack of right (`hs2c-other/not_other:no_right`)

Status: decided

#### Meaning

The sentence does state that a right or claim is lacking.

Question that decides: Does it fix who lacks a right?

#### Applies

- 제1항에 따른 자가 법 제43조제1항에 따라 발행인에게 권리를 **주장할 수 없는** 수량 또는 금액은 다음 각 호의 구분에 따라 산정된 수량 또는 금액으로 한다. (주식ㆍ사채 등의 전자등록에 관한 법률 시행령 제36조제2항)

  It fixes the portion for which rights cannot be asserted against the issuer. What is barred is the claim against the issuer.

#### Does not apply

- 누구든지 선거에 관하여 「정치자금법」 제31조(기부의 제한)의 규정에 따라 정치자금을 **기부할 수 없는** 자에게 기부를 요구하거나 그로부터 기부를 받을 수 없다. (공직선거법 제117조)

  It points to a ban set elsewhere. gets instead: [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

#### Resulting classification

- Reading: [No right (claim or remedy barred) (`no_right`)](#no_right)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive: the right simply does not exist.

It is classed differently when:

- It refers to a bar set by another provision, to pick out a class or case. → [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

Often confused with: [Points to a bar elsewhere (`hs2c-other/legal_bar_reference`)](#hs2c-other-legal_bar_reference)

<a id="hs2c-other-unreadable"></a>

### Cannot be read (`hs2c-other/unreadable`)

Status: provisional (not yet settled)

#### Meaning

A fragment or table cell that cannot be read.

Question that decides: Is part of the sentence missing?

#### Applies

- 이하 이 항에서 같다)을 **받을 수 없다**. (축산법 제42조의3제4항)

  The sentence starts in the middle and what cannot be received is missing.

#### Does not apply

- **채혈할 수 없는** 자의 범위는 별표 2와 같다. (군혈액관리규칙 제10조)

  A whole, readable sentence. gets instead: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading; the full text is needed.

It is classed differently when:

- It was first filed as not a rule about the act, but the sentence does state a prohibition. → [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

Often confused with: [In fact a prohibition (`hs2c-other/not_other:prohibition`)](#hs2c-other-not_other-prohibition)

<a id="hs5-declarative"></a>

## Plain present statements (…한다) (`hs5-declarative`)

Sentences that end in the plain present. The label says what the statement does: state a purpose, define, set up an organ, fix a value, delegate, give a task.

<a id="hs5-declarative-purpose_clause"></a>

### Purpose clause (`hs5-declarative/purpose_clause`)

Status: provisional (not yet settled)

#### Meaning

The opening sentence saying what the enactment is for.

Question that decides: Does it state the aim of the whole enactment?

#### Applies

- 이 영은 「자연공원법」에서 위임된 사항과 그 시행에 관하여 필요한 사항을 규정함을 목적으로 **한다**. (자연공원법 시행령 제1조)

  The decree says it exists to carry out the Act.

#### Does not apply

- 정책위원회는 다음 각 호의 사항을 **심의ㆍ의결한다**. (외국인근로자의 고용 등에 관한 법률 제4조제2항)

  It gives a committee its work. gets instead: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `declaration`
- Can be violated: no

Declared, not commanded: there is nothing to violate. The formal kind is declaration.

It is classed differently when:

- A body or person does an act in the plain present; the sentence gives a task or competence. → [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

Often confused with: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

<a id="hs5-declarative-amending_text"></a>

### Amending instruction (`hs5-declarative/amending_text`)

Status: provisional (not yet settled)

#### Meaning

Text of an amending law that edits wording.

Question that decides: Does it change the words of another text?

#### Applies

- 제30조의4제3호중 "「기금관리기본법」"을 "「국가재정법」"으로 **한다**. (국가재정법 시행령 부칙(공포번호 19806))

  It replaces one quoted phrase with another.

#### Does not apply

- 이 경우 "관할청"은 각각 "교육부장관"으로 **한다**. (재외국민의 교육지원 등에 관한 법률 시행령 제19조)

  A term is read differently for one use; no text changes. gets instead: [Which rules apply (`hs5-declarative/reference_application`)](#hs5-declarative-reference_application)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading: it edits text and rules nobody's conduct.

It is classed differently when:

- Says which provision governs a matter. → [Which rules apply (`hs5-declarative/reference_application`)](#hs5-declarative-reference_application)

Often confused with: [Which rules apply (`hs5-declarative/reference_application`)](#hs5-declarative-reference_application)

<a id="hs5-declarative-actor_act_rule"></a>

### Someone does an act (`hs5-declarative/actor_act_rule`)

Status: provisional (not yet settled)

#### Meaning

A body or person does an act in the plain present; the sentence gives a task or competence.

Question that decides: Is the sentence about what a particular actor does?

#### Applies

- 외국인보호위원회는 제66조의5 각 호의 사항에 대하여 **심의ㆍ의결한다**. (출입국관리법 제66조의12제1항)

  The committee deliberates and decides the listed matters.

#### Does not apply

- 이 경우 소수점 둘째 자리에서 **반올림한다**. (해양심층수의 개발 및 관리에 관한 법률 시행령 제34조제2항)

  It fixes how to round, not who acts. gets instead: [Calculation or method (`hs5-declarative/computation_or_method_rule`)](#hs5-declarative-computation_or_method_rule)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading: the same form can be a duty (the body must do it) or a power (it may), so the act has to be read.

It is classed differently when:

- Fixes how something is calculated or how a given act is carried out. → [Calculation or method (`hs5-declarative/computation_or_method_rule`)](#hs5-declarative-computation_or_method_rule)

Often confused with: [Calculation or method (`hs5-declarative/computation_or_method_rule`)](#hs5-declarative-computation_or_method_rule)

<a id="hs5-declarative-legal_effect_or_status"></a>

### Legal effect or status (`hs5-declarative/legal_effect_or_status`)

Status: provisional (not yet settled)

#### Meaning

Something begins, ends, passes, or a status arises, with nobody acting.

Question that decides: Does the law itself make the change?

#### Applies

- 시효는 피치료감호자를 체포함으로써 **중단된다**. (치료감호 등에 관한 법률 제46조제3항)

  Arrest interrupts the limitation period.

#### Does not apply

- 사무총장은 회장의 지시를 받아 각 국가유공자등단체의 업무를 **처리한다**. (국가유공자 등 단체 설립에 관한 법률 제6조제8항)

  A person carries out work. gets instead: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive: the effect happens by law and nobody can violate it.

It is classed differently when:

- A body or person does an act in the plain present; the sentence gives a task or competence. → [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)
- Fixes how much, how long, when or which. → [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

Often confused with: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule), [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

<a id="hs5-declarative-content_by_list_or_annex"></a>

### Content in a list or annex (`hs5-declarative/content_by_list_or_annex`)

Status: provisional (not yet settled)

#### Meaning

The content is given by the list that follows, an annex or a form.

Question that decides: Do you have to look elsewhere for the content?

#### Applies

- 다만, 공무원 재임용에 필요한 경력증명서는 별지 제28호서식의 경력증명서로 **발급한다**. (교육감 소속 지방공무원 인사기록ㆍ통계 및 인사사무 처리 규칙 제21조제2항)

  A certificate is issued on form No. 28.

#### Does not apply

- 법 제13조제1항 단서에 따라 건강기능식품판매업의 영업자가 매년 받아야 하는 교육시간은 2시간으로 **한다**. (건강기능식품에 관한 법률 시행규칙 제19조제1항)

  The value is in the sentence itself. gets instead: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive; the sentence by itself creates no breach. Any duty to use a form is separate.

It is classed differently when:

- Fixes how much, how long, when or which. → [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

Often confused with: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

<a id="hs5-declarative-fixed_value_or_attribute"></a>

### Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)

Status: provisional (not yet settled)

#### Meaning

Fixes how much, how long, when or which.

Question that decides: Does it just say what a value is?

#### Applies

- 법 제13조제1항 단서에 따라 건강기능식품판매업의 영업자가 매년 받아야 하는 교육시간은 2시간으로 **한다**. (건강기능식품에 관한 법률 시행규칙 제19조제1항)

  Training is two hours a year.

#### Does not apply

- 회의는 재적구성원 3분의 2 이상의 출석으로 **개의한다**. (전국법원장회의 규칙 제6조제4항)

  It sets how a meeting opens, not just a value. gets instead: [Calculation or method (`hs5-declarative/computation_or_method_rule`)](#hs5-declarative-computation_or_method_rule)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive. A limit that must not be exceeded is a bound instead.

It is classed differently when:

- Fixes how something is calculated or how a given act is carried out. → [Calculation or method (`hs5-declarative/computation_or_method_rule`)](#hs5-declarative-computation_or_method_rule)

Often confused with: [Calculation or method (`hs5-declarative/computation_or_method_rule`)](#hs5-declarative-computation_or_method_rule)

<a id="hs5-declarative-computation_or_method_rule"></a>

### Calculation or method (`hs5-declarative/computation_or_method_rule`)

Status: provisional (not yet settled)

#### Meaning

Fixes how something is calculated or how a given act is carried out.

Question that decides: Is the news in the sentence "how"?

#### Applies

- 회의는 재적구성원 3분의 2 이상의 출석으로 **개의한다**. (전국법원장회의 규칙 제6조제4항)

  A meeting opens when two thirds are present.

#### Does not apply

- 경력평정점의 총점은 30점을 만점으로 **한다**. (공무원 성과평가 등에 관한 규정 제26조제1항)

  A plain number is fixed. gets instead: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive: it defines the method. What follows when the method is not used is set by other rules.

It is classed differently when:

- Fixes how much, how long, when or which. → [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)
- A body or person does an act in the plain present; the sentence gives a task or competence. → [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

Often confused with: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute), [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

<a id="hs5-declarative-organ_establishment_and_composition"></a>

### Organ and its members (`hs5-declarative/organ_establishment_and_composition`)

Status: provisional (not yet settled)

#### Meaning

Sets up an organ or post and says who sits in it.

Question that decides: Is something being set up or staffed?

#### Applies

- 위원장은 위원 중에서 기획예산처장관이 **지명한다**. (중장기전략위원회 규정 제3조제3항)

  The minister names the chair from among the members.

#### Does not apply

- 질의나 토론이 끝났을 때에는 의장은 질의나 토론의 종결을 **선포한다**. (국회법 제108조제1항)

  The chair performs a step in a meeting. gets instead: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive.

It is classed differently when:

- A body or person does an act in the plain present; the sentence gives a task or competence. → [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

Often confused with: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

<a id="hs5-declarative-penalty_clause"></a>

### Penalty clause (`hs5-declarative/penalty_clause`)

Status: provisional (not yet settled)

#### Meaning

A sentence that sets a punishment.

Question that decides: Does it say what punishment follows?

#### Applies

- 다음 각 호의 어느 하나에 해당하는 자는 3천만원 이하의 벌금에 **처한다**. (전자상거래 등에서의 소비자보호에 관한 법률 제42조)

  Those listed are punished by a fine.

#### Does not apply

- 상인이 그 영업에 관하여 수여한 대리권은 본인의 사망으로 인하여 **소멸하지 아니한다**. (상법 제50조)

  It says an agency survives a death; it punishes nobody. gets instead: [No effect (`hs5-negation/no_legal_effect`)](#hs5-negation-no_legal_effect)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading of its own: the sanction is recorded separately, and the forbidden conduct is in the conditions or in another article.

It is classed differently when:

- An effect or right does not arise, lapse or get touched. → [No effect (`hs5-negation/no_legal_effect`)](#hs5-negation-no_legal_effect)

Often confused with: [No effect (`hs5-negation/no_legal_effect`)](#hs5-negation-no_legal_effect)

<a id="hs5-declarative-delegation_to_lower_rule"></a>

### Delegation to a lower rule (`hs5-declarative/delegation_to_lower_rule`)

Status: provisional (not yet settled)

#### Meaning

Leaves details to a decree, rule or named authority.

Question that decides: Is the content still to be written by someone else?

#### Applies

- 지원센터의 설치기준, 평가 방법 등에 필요한 사항은 대통령령으로 **정한다**. (녹색제품 구매촉진에 관한 법률 제17조의3제5항)

  The standards are to be set by Presidential Decree.

#### Does not apply

- 법 제13조제1항 단서에 따라 건강기능식품판매업의 영업자가 매년 받아야 하는 교육시간은 2시간으로 **한다**. (건강기능식품에 관한 법률 시행규칙 제19조제1항)

  The value is already fixed here. gets instead: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: none
- Can be violated: no

It reads as constitutive. The formal version only marks it as a delegation and makes no rule of it.

It is classed differently when:

- Fixes how much, how long, when or which. → [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

Often confused with: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

<a id="hs5-declarative-term_definition_or_scope"></a>

### Definition or scope (`hs5-declarative/term_definition_or_scope`)

Status: provisional (not yet settled)

#### Meaning

Defines a term or draws the boundary of one.

Question that decides: Is it telling what a word covers?

#### Applies

- 법 제22조제3항에서 "업무 추진사항 등 대통령령으로 정하는 사항"이란 다음 각 호의 사항을 **말한다**. (생물자원관의 설립 및 운영에 관한 법률 시행령 제14조)

  It says what a phrase in the Act means.

#### Does not apply

- 다만, 공무원 재임용에 필요한 경력증명서는 별지 제28호서식의 경력증명서로 **발급한다**. (교육감 소속 지방공무원 인사기록ㆍ통계 및 인사사무 처리 규칙 제21조제2항)

  It names a form to use and defines no word. gets instead: [Content in a list or annex (`hs5-declarative/content_by_list_or_annex`)](#hs5-declarative-content_by_list_or_annex)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

It reads as constitutive. The formal version records it as a definition, not as a rule (a constitutive rule is accepted too).

It is classed differently when:

- The content is given by the list that follows, an annex or a form. → [Content in a list or annex (`hs5-declarative/content_by_list_or_annex`)](#hs5-declarative-content_by_list_or_annex)

Often confused with: [Content in a list or annex (`hs5-declarative/content_by_list_or_annex`)](#hs5-declarative-content_by_list_or_annex)

<a id="hs5-declarative-reference_application"></a>

### Which rules apply (`hs5-declarative/reference_application`)

Status: provisional (not yet settled)

#### Meaning

Says which provision governs a matter.

Question that decides: Does it send you to another rule?

#### Applies

- 근로자가 취업한 후 3개월 미만인 경우도 이에 **준한다**. (근로기준법 제2조제1항제6호)

  The same applies to a worker employed for less than three months.

#### Does not apply

- 제30조의4제3호중 "「기금관리기본법」"을 "「국가재정법」"으로 **한다**. (국가재정법 시행령 부칙(공포번호 19806))

  Words are rewritten. gets instead: [Amending instruction (`hs5-declarative/amending_text`)](#hs5-declarative-amending_text)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

It reads as constitutive, and the content is in the provision it points to. The formal version records it as a reference, not as a rule (a constitutive rule is accepted too).

It is classed differently when:

- Text of an amending law that edits wording. → [Amending instruction (`hs5-declarative/amending_text`)](#hs5-declarative-amending_text)

Often confused with: [Amending instruction (`hs5-declarative/amending_text`)](#hs5-declarative-amending_text)

<a id="hs5-declarative-commencement_or_transitional"></a>

### Start date or transition (`hs5-declarative/commencement_or_transitional`)

Status: provisional (not yet settled)

#### Meaning

Says when the law starts or which cases old and new rules cover.

Question that decides: Is it about time between old and new law?

#### Applies

- 이 영은 2020년 8월 28일부터 **시행한다**. (가축전염병 예방법 시행령 부칙(공포번호 30975) 제1조)

  The decree starts on 28 August 2020.

#### Does not apply

- 제1항에 따른 국제운전면허증의 유효기간은 발급받은 날부터 1년으로 **한다**. (도로교통법 제98조제2항)

  It is a licence's validity, not the law's own start. gets instead: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`
- Can be violated: no

Constitutive.

It is classed differently when:

- Fixes how much, how long, when or which. → [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

Often confused with: [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

<a id="hs5-declarative-other"></a>

### Other plain statement (`hs5-declarative/other`)

Status: provisional (not yet settled)

#### Meaning

A readable plain sentence that fits none of the others.

Question that decides: Does no other label fit?

#### Applies

- 다만, 법률에 특별한 규정이 있는 경우에는 예외로 **한다**. (형법 제13조)

  It only says that a special provision is an exception.

#### Does not apply

- 해당 여행지에 대한 안전정보가 변경된 경우에도 또한 **같다**. (관광진흥법 제14조제1항)

  It applies the same rule again. gets instead: [Which rules apply (`hs5-declarative/reference_application`)](#hs5-declarative-reference_application)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- Says which provision governs a matter. → [Which rules apply (`hs5-declarative/reference_application`)](#hs5-declarative-reference_application)

Often confused with: [Which rules apply (`hs5-declarative/reference_application`)](#hs5-declarative-reference_application)

<a id="hs5-declarative-not_this_modality"></a>

### Not a plain statement (`hs5-declarative/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The automatic pre-sorting by sentence ending put it in the wrong group: it is not a plain statement.

Question that decides: Is the ending really something else?

#### Applies

- 제2항에도 불구하고 다음 각 호의 어느 하나에 해당하는 면허를 받은 자가 제36조제1항제3호에 따른 식품접객업을 하려는 경우에는 식품위생교육을 받지 아니하여도 **된다**. (식품위생법 제41조제4항)

  "Need not take the training" is a release from a duty.

#### Does not apply

- 질의나 토론이 끝났을 때에는 의장은 질의나 토론의 종결을 **선포한다**. (국회법 제108조제1항)

  A real plain present. gets instead: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading here; the line belongs to another family of labels.

It is classed differently when:

- A body or person does an act in the plain present; the sentence gives a task or competence. → [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

Often confused with: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

<a id="hs5-declarative-unclear"></a>

### Cannot be read (`hs5-declarative/unclear`)

Status: provisional (not yet settled)

#### Meaning

A table fragment, heading or cut sentence.

Question that decides: Is there no readable rule?

#### Applies

- 가. 노동자 단체 나. 사용자 단체 **다**. (외국인근로자의 고용 등에 관한 법률 시행규칙 제15조의2제1항)

  A fragment of a list with no predicate.

#### Does not apply

- 외국인보호위원회는 제66조의5 각 호의 사항에 대하여 **심의ㆍ의결한다**. (출입국관리법 제66조의12제1항)

  A full sentence. gets instead: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A body or person does an act in the plain present; the sentence gives a task or competence. → [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule)
- Fixes how much, how long, when or which. → [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

Often confused with: [Someone does an act (`hs5-declarative/actor_act_rule`)](#hs5-declarative-actor_act_rule), [Fixed value or attribute (`hs5-declarative/fixed_value_or_attribute`)](#hs5-declarative-fixed_value_or_attribute)

<a id="hs5-deeming"></a>

## Deeming (…본다) (`hs5-deeming`)

"A is deemed B": the law treats one thing as another. The label says what is being treated as what, and why. Every label here reads as constitutive and is formalised as a deeming (writing it as a constitutive rule is accepted too). Proof to the contrary does not overturn it.

<a id="hs5-deeming-term_substitution"></a>

### Read one term as another (`hs5-deeming/term_substitution`)

Status: provisional (not yet settled)

#### Meaning

In applying another provision, read one term as another.

Question that decides: Are two quoted terms swapped?

#### Applies

- 이 경우 "법원"은 **"심판장"으로 본다**. (특허법 제154조의2제5항)

  Read "court" as "presiding examiner".

#### Does not apply

- 다만, 개별 금융상품이 다음 각 호의 상품유형 중 둘 이상에 해당하는 속성이 있는 경우에는 해당 상품유형에 각각 속하는 **것으로 본다**. (금융소비자 보호에 관한 법률 제3조)

  A product is placed in a type; no word is swapped. gets instead: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). Recording it as a mutatis mutandis reference is accepted too. No violation. It changes how another rule is read.

It is classed differently when:

- A person or thing is placed in a class it is not in, so that the class's rules apply. → [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

Often confused with: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

<a id="hs5-deeming-cross_reference_update"></a>

### Old citations point to the new law (`hs5-deeming/cross_reference_update`)

Status: provisional (not yet settled)

#### Meaning

Citations of the old law elsewhere count as citations of the new one.

Question that decides: Is it about how other laws cite this one?

#### Applies

- ②이 법 시행당시 다른 법령에서 종전의 낙농진흥법의 규정을 인용한 경우에 이 법중 그에 해당하는 규정이 있는 때에는 종전의 규정에 갈음하여 이 법 또는 이 법의 해당 조항을 인용한 **것으로 본다**. (낙농진흥법 부칙(공포번호 5349))

  Old citations now mean the matching article of the new Act.

#### Does not apply

- ③(동전) 이 법 시행전에 조제한 등기부는 이 법에 의한 **등기부로 본다**. (선박등기법 부칙(공포번호 1331))

  An old register is kept as a register under the new law. gets instead: [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). Recording it as a mutatis mutandis reference is accepted too.

It is classed differently when:

- Something from before commencement is carried over under the new law. → [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

Often confused with: [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

<a id="hs5-deeming-transitional_carryover"></a>

### Carry-over across a change of law (`hs5-deeming/transitional_carryover`)

Status: provisional (not yet settled)

#### Meaning

Something from before commencement is carried over under the new law.

Question that decides: Is something old being fitted into the new law?

#### Applies

- 이 법 시행 당시 아동권리보장원은 이 법에 따른 **국가아동권리보장원으로 본다**. (아동복지법 부칙(공포번호 21108) 제2조)

  The existing agency is treated as the new one.

#### Does not apply

- 제1항에 따라 업무를 계속하는 자는 그 업무를 끝낼 때까지 그 업무에 관하여는 철도시설 **안전진단전문기관으로 본다**. (철도의 건설 및 철도시설 유지관리에 관한 법률 제44조의7제3항)

  A role is given for a task, not as a move from an old law. gets instead: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). The past fact is treated as meeting the new law.

It is classed differently when:

- A person or thing is placed in a class it is not in, so that the class's rules apply. → [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

Often confused with: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

<a id="hs5-deeming-staffing_quota_fiction"></a>

### Staff quota (`hs5-deeming/staffing_quota_fiction`)

Status: provisional (not yet settled)

#### Meaning

A staff quota is treated as existing, gone, or belonging elsewhere.

Question that decides: Is it a number of posts?

#### Applies

- 제7항에 따른 정원은 휴직자가 복직한 후 해당 계급에 최초로 결원이 발생한 때에 소멸된 **것으로 본다**. (군인사법 제48조제8항)

  The quota is treated as gone when a vacancy arises.

#### Does not apply

- ① 이 법 시행 당시의 한국소방동우회는 이 법에 따라 설립된 **것으로 본다**. (대한민국재향소방동우회법 부칙(공포번호 11404) 제3조)

  An association is carried over, not a number of posts. gets instead: [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too).

It is classed differently when:

- Something from before commencement is carried over under the new law. → [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

Often confused with: [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

<a id="hs5-deeming-counting_or_amount_fiction"></a>

### Deemed number or amount (`hs5-deeming/counting_or_amount_fiction`)

Status: provisional (not yet settled)

#### Meaning

A number, period or amount is fixed for a calculation.

Question that decides: Is the result used in a calculation?

#### Applies

- 이 경우 1개월 미만의 기간이 있는 경우에는 이를 **1개월로 본다**. (소득세법 제22조제4항제1호)

  Less than one month counts as one month.

#### Does not apply

- 다만, 개별 금융상품이 다음 각 호의 상품유형 중 둘 이상에 해당하는 속성이 있는 경우에는 해당 상품유형에 각각 속하는 **것으로 본다**. (금융소비자 보호에 관한 법률 제3조)

  A whole thing is put in a type. gets instead: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). It changes the number used, not anyone's duty.

It is classed differently when:

- A person or thing is placed in a class it is not in, so that the class's rules apply. → [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

Often confused with: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

<a id="hs5-deeming-penal_public_official_fiction"></a>

### Treated as public official for penalties (`hs5-deeming/penal_public_official_fiction`)

Status: provisional (not yet settled)

#### Meaning

Staff who are not public officials are treated as officials for penal provisions.

Question that decides: Is it for applying a penal provision?

#### Applies

- 공단의 임원 및 직원은 「형법」 제129조부터 제132조까지의 규정을 적용할 때에는 **공무원으로 본다**. (한국해양교통안전공단법 제19조)

  Staff are treated as officials under the bribery provisions.

#### Does not apply

- 제1항에 따라 업무를 계속하는 자는 그 업무를 끝낼 때까지 그 업무에 관하여는 철도시설 **안전진단전문기관으로 본다**. (철도의 건설 및 철도시설 유지관리에 관한 법률 제44조의7제3항)

  A role is given for work, not for punishment. gets instead: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). The offence itself is in the Criminal Act.

It is classed differently when:

- A person or thing is placed in a class it is not in, so that the class's rules apply. → [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

Often confused with: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

<a id="hs5-deeming-permit_concentration"></a>

### One approval counts as several (`hs5-deeming/permit_concentration`)

Status: provisional (not yet settled)

#### Meaning

One approval counts as the approvals that other laws require.

Question that decides: Does an authority's act stand in for other acts of authorities?

#### Applies

- 제43조에 따라 양식업의 허가를 받은 경우에는 해당 양식업의 영위에 필요한 범위에서 다음 각 호의 승인ㆍ허가 등을 받거나 신고ㆍ협의가 이루어진 **것으로 본다**. (양식산업발전법 제49조)

  A fishery licence also counts as the listed approvals.

#### Does not apply

- 제57조제1항에 따른 연수실시기관에서 공업표준화와 품질관리에 관한 연수를 이수한 중소기업자는 「산업표준화법」 제28조에 따른 교육을 이수한 **것으로 본다**. (중소기업진흥에 관한 법률 제81조제5항)

  The person's own training counts, not an authority's approval. gets instead: [Something else counts as doing it (`hs5-deeming/substitute_compliance`)](#hs5-deeming-substitute_compliance)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). The approvals exist in law.

It is classed differently when:

- A required step counts as done because something else was done. → [Something else counts as doing it (`hs5-deeming/substitute_compliance`)](#hs5-deeming-substitute_compliance)
- An effect or fact is fixed without the real event. → [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)

Often confused with: [Something else counts as doing it (`hs5-deeming/substitute_compliance`)](#hs5-deeming-substitute_compliance), [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)

<a id="hs5-deeming-deemed_by_silence_or_default"></a>

### Silence or lapse of time (`hs5-deeming/deemed_by_silence_or_default`)

Status: provisional (not yet settled)

#### Meaning

Silence or the lapse of a period produces a fixed result.

Question that decides: Does the result come from doing nothing in time?

#### Applies

- 이 경우 15일 이내에 당사자가 수락의 의사를 표시하지 아니한 경우에는 조정을 거부한 **것으로 본다**. (전기통신사업법 제45조의8제2항)

  No acceptance within 15 days counts as refusal.

#### Does not apply

- 다만, 시장ㆍ군수 또는 구청장이 그 현황을 전산정보처리조직에 입력한 때에는 국토교통부장관에게 보고한 **것으로 본다**. (건설기계관리법 시행규칙 제78조제1항)

  Something else was done, and it counts. gets instead: [Something else counts as doing it (`hs5-deeming/substitute_compliance`)](#hs5-deeming-substitute_compliance)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). The silent party cannot undo it by saying they did agree or not.

It is classed differently when:

- A required step counts as done because something else was done. → [Something else counts as doing it (`hs5-deeming/substitute_compliance`)](#hs5-deeming-substitute_compliance)

Often confused with: [Something else counts as doing it (`hs5-deeming/substitute_compliance`)](#hs5-deeming-substitute_compliance)

<a id="hs5-deeming-substitute_compliance"></a>

### Something else counts as doing it (`hs5-deeming/substitute_compliance`)

Status: provisional (not yet settled)

#### Meaning

A required step counts as done because something else was done.

Question that decides: Has the person done something that stands in for the required step?

#### Applies

- 제57조제1항에 따른 연수실시기관에서 공업표준화와 품질관리에 관한 연수를 이수한 중소기업자는 「산업표준화법」 제28조에 따른 교육을 이수한 **것으로 본다**. (중소기업진흥에 관한 법률 제81조제5항)

  Training already completed counts as the required training.

#### Does not apply

- 이 경우 의견제출이 없는 경우에는 의견이 없는 **것으로 본다**. (문화유산과 자연환경자산에 관한 국민신탁법 시행령 제16조제2항)

  Nothing was submitted. gets instead: [Silence or lapse of time (`hs5-deeming/deemed_by_silence_or_default`)](#hs5-deeming-deemed_by_silence_or_default)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). The underlying requirement is satisfied.

It is classed differently when:

- Silence or the lapse of a period produces a fixed result. → [Silence or lapse of time (`hs5-deeming/deemed_by_silence_or_default`)](#hs5-deeming-deemed_by_silence_or_default)
- Something from before commencement is carried over under the new law. → [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

Often confused with: [Silence or lapse of time (`hs5-deeming/deemed_by_silence_or_default`)](#hs5-deeming-deemed_by_silence_or_default), [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

<a id="hs5-deeming-time_point_fixing"></a>

### Fixes the moment (`hs5-deeming/time_point_fixing`)

Status: provisional (not yet settled)

#### Meaning

Names the moment at which something counts as having happened.

Question that decides: Is the point the date or time?

#### Applies

- 다만, 다음 각 호의 어느 하나에 해당하는 경우에는 각각 그 정한 날을 그 자산의 **취득일로 본다**. (소득세법 제104조제2항)

  A stated day counts as the date of acquisition.

#### Does not apply

- 심판청구 또는 참가신청의 취하가 있으면 그 취하된 부분은 처음부터 심판청구 또는 참가신청이 없었던 **것으로 본다**. (헌법재판소사무처 행정심판위원회 규칙 제23조제3항)

  It says the claim never existed, not when. gets instead: [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). Periods run from that moment.

It is classed differently when:

- An effect or fact is fixed without the real event. → [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)

Often confused with: [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)

<a id="hs5-deeming-category_assimilation"></a>

### Placed in a class (`hs5-deeming/category_assimilation`)

Status: provisional (not yet settled)

#### Meaning

A person or thing is placed in a class it is not in, so that the class's rules apply.

Question that decides: Is it put into a named role or class?

#### Applies

- 주소를 알 수 없으면 거소를 **주소로 본다**. (민법 제19조)

  Where the domicile is unknown, the residence counts as domicile.

#### Does not apply

- 제1항에 따라 허가양식업자의 지위를 승계한 자는 해당 허가양식업자에게 부과된 행정처분, 부담이나 조건 등도 함께 승계한 **것으로 본다**. (양식산업발전법 제50조제5항)

  Burdens pass to a successor: that is an effect. gets instead: [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too). It cannot be rebutted (a rule that can be rebutted says 추정한다).

It is classed differently when:

- An effect or fact is fixed without the real event. → [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction)
- Something from before commencement is carried over under the new law. → [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

Often confused with: [Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)](#hs5-deeming-legal_effect_fiction), [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

<a id="hs5-deeming-legal_effect_fiction"></a>

### Deemed effect or fact (`hs5-deeming/legal_effect_fiction`)

Status: provisional (not yet settled)

#### Meaning

An effect or fact is fixed without the real event.

Question that decides: Does the law say something happened (or never happened)?

#### Applies

- 심판청구 또는 참가신청의 취하가 있으면 그 취하된 부분은 처음부터 심판청구 또는 참가신청이 없었던 **것으로 본다**. (헌법재판소사무처 행정심판위원회 규칙 제23조제3항)

  A withdrawn petition is treated as never filed.

#### Does not apply

- ③(동전) 이 법 시행전에 조제한 등기부는 이 법에 의한 **등기부로 본다**. (선박등기법 부칙(공포번호 1331))

  A register from before commencement is carried over. gets instead: [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `deeming`, `constitutive`
- Can be violated: no

It reads as constitutive and is formalised as a deeming (a constitutive rule is accepted too).

It is classed differently when:

- Something from before commencement is carried over under the new law. → [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

Often confused with: [Carry-over across a change of law (`hs5-deeming/transitional_carryover`)](#hs5-deeming-transitional_carryover)

<a id="hs5-deeming-other"></a>

### Other deeming (`hs5-deeming/other`)

Status: provisional (not yet settled)

#### Meaning

A deeming that fits none of the others.

Question that decides: Does no other deeming label fit?

#### Applies

- 부칙 제1조 단서에 따라 제13조제2호가 시행되기 전까지 같은 호는 다음과 같이 규정된 **것으로 본다**. (도시개발법 시행규칙 부칙(공포번호 53) 제3조)

  A provision is treated as reading differently for a while.

#### Does not apply

- 이 경우 "법원"은 **"심판장"으로 본다**. (특허법 제154조의2제5항)

  Only one term is read as another. gets instead: [Read one term as another (`hs5-deeming/term_substitution`)](#hs5-deeming-term_substitution)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- In applying another provision, read one term as another. → [Read one term as another (`hs5-deeming/term_substitution`)](#hs5-deeming-term_substitution)

Often confused with: [Read one term as another (`hs5-deeming/term_substitution`)](#hs5-deeming-term_substitution)

<a id="hs5-deeming-not_this_modality"></a>

### Not a deeming (`hs5-deeming/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The automatic pre-sorting by sentence ending put it in the wrong group: it is not a deeming.

Question that decides: Is it in fact not "is deemed"?

#### Applies

No line in the labelled set was given this label.

#### Does not apply

- 주소를 알 수 없으면 거소를 **주소로 본다**. (민법 제19조)

  A real deeming. gets instead: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading; such a line belongs to another family of labels.

It is classed differently when:

- A person or thing is placed in a class it is not in, so that the class's rules apply. → [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

Often confused with: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

<a id="hs5-deeming-unclear"></a>

### Cannot be read (`hs5-deeming/unclear`)

Status: provisional (not yet settled)

#### Meaning

A fragment or cut sentence.

Question that decides: Is part of the sentence missing?

#### Applies

- 에 각각 무상으로 사용허가된 **것으로 본다**. (서울대학교병원 설치법 시행령 부칙(공포번호 9050))

  The sentence begins with a particle: its subject is missing.

#### Does not apply

- 제1항에 따라 업무를 계속하는 자는 그 업무를 끝낼 때까지 그 업무에 관하여는 철도시설 **안전진단전문기관으로 본다**. (철도의 건설 및 철도시설 유지관리에 관한 법률 제44조의7제3항)

  A full sentence. gets instead: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A person or thing is placed in a class it is not in, so that the class's rules apply. → [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

Often confused with: [Placed in a class (`hs5-deeming/category_assimilation`)](#hs5-deeming-category_assimilation)

<a id="hs5-may"></a>

## "May" clauses (…할 수 있다) (`hs5-may`)

The label says who may do what: an official power, a private permission, a right to apply, or only a choice of method.

<a id="hs5-may-manner_alternative_or_relaxation"></a>

### Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)

Status: provisional (not yet settled)

#### Meaning

The act is required or regulated anyway; this opens another way or lets a step be left out.

Question that decides: Would the act be done anyway, with only the way changing?

#### Applies

- 다만, 공판기일에는 구술로 **할 수 있다**. (불법정치자금 등의 몰수에 관한 특례법 제13조제8항)

  A request may be made orally on the hearing date.

#### Does not apply

- 이 경우 변상액의 결정에 있어서는 그 제복의 사용기간을 참작하여 변상액을 **감액할 수 있다**. (해양수산부 직원 복제규칙 제7조)

  Reducing damages changes what a person pays. gets instead: [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

#### Resulting classification

- Reading: [Permission (`permission`)](#permission)
- Formal kind: `permission`, `power`
- Can be violated: no

Permission or power; keeping to the ordinary way breaks nothing.

It is classed differently when:

- An authority or court may take a non-punitive decision in a particular case. → [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)
- A private person or body is allowed to act, or has a legal capacity or private-law power. → [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

Often confused with: [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition), [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

<a id="hs5-may-rule_setting"></a>

### Setting standards (`hs5-may/rule_setting`)

Status: provisional (not yet settled)

#### Meaning

A body may fix general content: standards, details, exceptions.

Question that decides: Would it create a rule for others to follow?

#### Applies

- 제1항부터 제3항까지에서 규정한 사항 외에 훈증처리 방제의 기록ㆍ관리 및 보고에 필요한 사항은 산림청장이 정하여 **고시할 수 있다**. (소나무재선충병 방제특별법 시행령 제3조의7제4항)

  The chief of the Forest Service may set and publish details.

#### Does not apply

- 금융위원회는 법 제13조제1항에 따른 검사를 효율적이고 체계적으로 수행하기 위하여 검사계획을 **수립ㆍ시행할 수 있다**. (가상자산 이용자 보호 등에 관한 법률 시행령 제19조제1항)

  It plans its own inspections and sets no rule for others. gets instead: [Own programme (`hs5-may/own_task_or_programme_discretion`)](#hs5-may-own_task_or_programme_discretion)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Power: not using it breaks nothing.

It is classed differently when:

- A public body may run its own programme or use a procedural step; nobody's position changes. → [Own programme (`hs5-may/own_task_or_programme_discretion`)](#hs5-may-own_task_or_programme_discretion)

Often confused with: [Own programme (`hs5-may/own_task_or_programme_discretion`)](#hs5-may-own_task_or_programme_discretion)

<a id="hs5-may-delegation_or_assignment"></a>

### Handing a task to another (`hs5-may/delegation_or_assignment`)

Status: provisional (not yet settled)

#### Meaning

A body may hand its task to another.

Question that decides: Does someone else end up doing the body's own task?

#### Applies

- 검사인 조사공무원은 치료감호사안을 조사하는 데에 필요하면 지방공소청 또는 지방공소청 지청의 검사에게 그 조사를 **촉탁할 수 있다**. (치료감호 등에 관한 법률 시행규칙 제29조)

  A prosecutor may commission another office to investigate.

#### Does not apply

- 국방부장관은 법 제8조제1항에 따라 건축등의 승인을 할 때 건축사 등 관련 전문가에게 **자문(諮問)할 수 있다**. (국방ㆍ군사시설 사업에 관한 법률 시행령 제5조제2항)

  It only asks for advice. gets instead: [Asking for help or material (`hs5-may/information_or_cooperation_request`)](#hs5-may-information_or_cooperation_request)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Power.

It is classed differently when:

- A body may ask for material, help or an opinion, or recommend; nothing is forced. → [Asking for help or material (`hs5-may/information_or_cooperation_request`)](#hs5-may-information_or_cooperation_request)

Often confused with: [Asking for help or material (`hs5-may/information_or_cooperation_request`)](#hs5-may-information_or_cooperation_request)

<a id="hs5-may-information_or_cooperation_request"></a>

### Asking for help or material (`hs5-may/information_or_cooperation_request`)

Status: provisional (not yet settled)

#### Meaning

A body may ask for material, help or an opinion, or recommend; nothing is forced.

Question that decides: Can the other side, in principle, decline?

#### Applies

- 신청인이 제1항에 따라 대표자를 선임하지 아니한 경우 협의회의 위원장은 신청인에게 대표자를 선임할 것을 **권고할 수 있다**. (약관의 규제에 관한 법률 시행령 제8조의5제2항)

  The chair may recommend appointing a representative.

#### Does not apply

- 해양수산부장관은 다음 각 호의 어느 하나에 해당하는 때에는 대통령령으로 정하는 바에 따라 해양심층수개발업자에 대하여 취수중단명령을 **내릴 수 있다**. (해양심층수의 개발 및 관리에 관한 법률 제22조)

  An order compels. gets instead: [Power to compel (`hs5-may/supervisory_or_coercive_power`)](#hs5-may-supervisory_or_coercive_power)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`, `permission`
- Can be violated: no

Power. Where compliance is compulsory it is a supervisory or coercive power instead.

It is classed differently when:

- An authority may order, cancel, seize, inspect or otherwise burden. → [Power to compel (`hs5-may/supervisory_or_coercive_power`)](#hs5-may-supervisory_or_coercive_power)

Often confused with: [Power to compel (`hs5-may/supervisory_or_coercive_power`)](#hs5-may-supervisory_or_coercive_power)

<a id="hs5-may-supervisory_or_coercive_power"></a>

### Power to compel (`hs5-may/supervisory_or_coercive_power`)

Status: provisional (not yet settled)

#### Meaning

An authority may order, cancel, seize, inspect or otherwise burden.

Question that decides: Does it take something away or force something?

#### Applies

- 통일부장관은 제2항에 따라 조사 등을 하는 경우에는 필요한 최소한의 범위에서 서류ㆍ물건 등을 **영치할 수 있다**. (남북교류협력에 관한 법률 시행령 제40조제5항)

  Documents and goods may be held during an inquiry.

#### Does not apply

- 학술원은 학문에 관하여 우수한 연구를 함으로써 현저한 공적이 있는 자에게 학술원상을 **수여할 수 있다**. (대한민국학술원법 제14조)

  A prize benefits the recipient. gets instead: [Support or payment (`hs5-may/support_or_payment_grant`)](#hs5-may-support_or_payment_grant)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Power. The duty of the person affected to comply is set by other rules.

It is classed differently when:

- The State or a body may give money or support. → [Support or payment (`hs5-may/support_or_payment_grant`)](#hs5-may-support_or_payment_grant)
- An authority or court may take a non-punitive decision in a particular case. → [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

Often confused with: [Support or payment (`hs5-may/support_or_payment_grant`)](#hs5-may-support_or_payment_grant), [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

<a id="hs5-may-support_or_payment_grant"></a>

### Support or payment (`hs5-may/support_or_payment_grant`)

Status: provisional (not yet settled)

#### Meaning

The State or a body may give money or support.

Question that decides: Does somebody receive a benefit?

#### Applies

- 국가나 지방자치단체는 백두대간의 보호와 관련되는 학술조사ㆍ연구 및 기술개발에 필요한 재정지원을 **할 수 있다**. (백두대간 보호에 관한 법률 제14조제1항)

  Research costs may be supported.

#### Does not apply

- 산업통상부장관은 대책본부의 업무를 효율적으로 수행하기 위해 필요한 경우에는 실무대책반을 **편성ㆍ운영할 수 있다**. (국가자원안보 특별법 시행령 제27조제2항)

  A team is set up for the body's own work. gets instead: [Own programme (`hs5-may/own_task_or_programme_discretion`)](#hs5-may-own_task_or_programme_discretion)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Power; it creates no duty to pay.

It is classed differently when:

- A public body may run its own programme or use a procedural step; nobody's position changes. → [Own programme (`hs5-may/own_task_or_programme_discretion`)](#hs5-may-own_task_or_programme_discretion)
- An authority or court may take a non-punitive decision in a particular case. → [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

Often confused with: [Own programme (`hs5-may/own_task_or_programme_discretion`)](#hs5-may-own_task_or_programme_discretion), [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

<a id="hs5-may-individual_case_disposition"></a>

### Decision in one case (`hs5-may/individual_case_disposition`)

Status: provisional (not yet settled)

#### Meaning

An authority or court may take a non-punitive decision in a particular case.

Question that decides: Does a named person or case get a different position?

#### Applies

- 법무부장관은 대한민국 국적의 취득이나 보유 여부가 분명하지 아니한 자에 대하여 이를 심사한 후 **판정할 수 있다**. (국적법 제20조제1항)

  The minister may determine whether a person holds nationality.

#### Does not apply

- 신청, 그 밖의 진술은 특별한 규정이 없는 한 서면 또는 말로 **할 수 있다**. (민사소송법 제161조제1항)

  It only offers a way of making a request. gets instead: [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Power.

It is classed differently when:

- The act is required or regulated anyway; this opens another way or lets a step be left out. → [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

Often confused with: [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

<a id="hs5-may-own_task_or_programme_discretion"></a>

### Own programme (`hs5-may/own_task_or_programme_discretion`)

Status: provisional (not yet settled)

#### Meaning

A public body may run its own programme or use a procedural step; nobody's position changes.

Question that decides: Is it the body's own work with no one on the receiving end?

#### Applies

- 금융위원회는 법 제13조제1항에 따른 검사를 효율적이고 체계적으로 수행하기 위하여 검사계획을 **수립ㆍ시행할 수 있다**. (가상자산 이용자 보호 등에 관한 법률 시행령 제19조제1항)

  The commission may draw up and run an inspection plan.

#### Does not apply

- 경찰서장은 다음 각 호의 어느 하나에 해당하는 경우에만 법 제39조제1항 단서에 따른 허가를 **할 수 있다**. (도로교통법 시행령 제23조제1항)

  A permit is given in a particular case. gets instead: [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

#### Resulting classification

- Reading: [Power (`power`)](#power)
- Formal kind: `power`
- Can be violated: no

Power.

It is classed differently when:

- An authority or court may take a non-punitive decision in a particular case. → [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

Often confused with: [Decision in one case (`hs5-may/individual_case_disposition`)](#hs5-may-individual_case_disposition)

<a id="hs5-may-application_or_remedy_right"></a>

### Right to apply or challenge (`hs5-may/application_or_remedy_right`)

Status: provisional (not yet settled)

#### Meaning

A party or person concerned may start or use a procedure.

Question that decides: Does it let the person make an authority or court respond?

#### Applies

- 피해자, 행위자 및 보조인은 판사의 허가를 받은 경우에만 심리가 계속 중인 사건의 관계 서류 또는 증거물을 열람 또는 **등사할 수 있다**. (가정보호심판규칙 제87조제1항)

  With leave, the parties may inspect the file.

#### Does not apply

- 사립학교경영자 중 「민법」에 따른 재단법인은 그 조직을 변경하여 학교법인이 **될 수 있다**. (사립학교법 제50조)

  Changing legal form is something one may do, not a procedure against anyone. gets instead: [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

#### Resulting classification

- Reading: [Claim (right to apply or seek a remedy) (`claim`)](#claim)
- Formal kind: `permission`, `right`
- Can be violated: no

Claim (formal kind: right, or permission). Not using it breaks nothing.

It is classed differently when:

- A private person or body is allowed to act, or has a legal capacity or private-law power. → [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

Often confused with: [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

<a id="hs5-may-permission_or_legal_capacity"></a>

### Permission or capacity (`hs5-may/permission_or_legal_capacity`)

Status: provisional (not yet settled)

#### Meaning

A private person or body is allowed to act, or has a legal capacity or private-law power.

Question that decides: Is it a private actor's own act, not a procedure and not official authority?

#### Applies

- 사립학교경영자 중 「민법」에 따른 재단법인은 그 조직을 변경하여 학교법인이 **될 수 있다**. (사립학교법 제50조)

  A foundation may change into a school foundation.

- 전항의 규정에 위반한 행위는 **취소할 수 있다**. (민법 제5조제2항)

  A person entitled to cancel may do so by their own declaration.

#### Does not apply

- 법원은 필요하다고 인정하는 때에는 피고인을 소환할 수 있으며, 피고인은 법원의 소환이 없는 때에도 공판준비기일에 **출석할 수 있다**. (형사소송법 제266조의8제5항)

  Appearing at a hearing is taking part in a procedure. gets instead: [Right to apply or challenge (`hs5-may/application_or_remedy_right`)](#hs5-may-application_or_remedy_right)

#### Resulting classification

- Reading: [Permission (`permission`)](#permission)
- Formal kind: `permission`, `right`
- Can be violated: no

Permission.

It is classed differently when:

- A party or person concerned may start or use a procedure. → [Right to apply or challenge (`hs5-may/application_or_remedy_right`)](#hs5-may-application_or_remedy_right)
- The act is required or regulated anyway; this opens another way or lets a step be left out. → [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

Often confused with: [Right to apply or challenge (`hs5-may/application_or_remedy_right`)](#hs5-may-application_or_remedy_right), [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

<a id="hs5-may-other"></a>

### Other "may" (`hs5-may/other`)

Status: provisional (not yet settled)

#### Meaning

A "may" that fits none of the others, for example that a provision may be applied by analogy.

Question that decides: Does no other label fit?

#### Applies

- 제18조, 제19조, 제21조와 제21조의2의 규정은 전항의 임대료에 **준용할 수 있다**. (귀속재산처리법 제24조제2항)

  The provisions may be applied to rent.

#### Does not apply

- 보증은 불확정한 다수의 채무에 대해서도 **할 수 있다**. (민법 제428조의3제1항)

  A guarantee may be given: a capacity. gets instead: [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A private person or body is allowed to act, or has a legal capacity or private-law power. → [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

Often confused with: [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

<a id="hs5-may-not_this_modality"></a>

### Not a "may" (`hs5-may/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The automatic pre-sorting by sentence ending put it in the wrong group: it is not a grant of "may".

Question that decides: Is it in fact a requirement or a description?

#### Applies

- 기중기는 100분의 25(무한궤도식 기중기는 100분의 30) 기울기의 견고한 건조지면을 **올라갈 수 있고**, 정지상태를 유지할 수 있어야 한다. (건설기계 안전기준에 관한 규칙 제35조)

  A crane must be able to climb a slope: a technical requirement.

#### Does not apply

- 해외이주자는 「외국환거래법」 등 관련 법률에서 정하는 바에 따라 그 재산을 **반출(搬出)할 수 있다**. (해외이주법 제8조)

  A real grant. gets instead: [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A private person or body is allowed to act, or has a legal capacity or private-law power. → [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

Often confused with: [Permission or capacity (`hs5-may/permission_or_legal_capacity`)](#hs5-may-permission_or_legal_capacity)

<a id="hs5-may-unclear"></a>

### Cannot be read (`hs5-may/unclear`)

Status: provisional (not yet settled)

#### Meaning

A fragment that cannot be read.

Question that decides: Is part of the sentence missing?

#### Applies

- 이하 같다]를 **발급받을 수 있다**. (선박법 제13조제5항)

  The sentence starts with a closing bracket: what may be issued is lost.

#### Does not apply

- 사무처장은 제2항의 접수대장을 전자적 방법으로 **기록ㆍ관리할 수 있다**. (공직자윤리법의 시행에 관한 헌법재판소 규칙 제2조제3항)

  A full sentence. gets instead: [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- The act is required or regulated anyway; this opens another way or lets a step be left out. → [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

Often confused with: [Another way, or a step left out (`hs5-may/manner_alternative_or_relaxation`)](#hs5-may-manner_alternative_or_relaxation)

<a id="hs5-negation"></a>

## Negated sentences (…아니한다) (`hs5-negation`)

Sentences with "does not" or "not". The label separates a fact used in a condition from a rule that excludes, exempts, protects or refuses.

<a id="hs5-negation-breach_ground"></a>

### Omission that is a wrong (`hs5-negation/breach_ground`)

Status: provisional (not yet settled)

#### Meaning

Failing to do something that the law treats as wrong: the ground of a penalty or order.

Question that decides: Is the omission itself blamed?

#### Applies

- 제23조의3제1항을 위반하여 통보를 **하지 아니하거나** 거짓으로 통보한 자는 200만원 이하의 벌금에 처한다. (119구조ㆍ구급에 관한 법률 제29조의2)

  A person who fails to report is fined.

#### Does not apply

- 다만, 협의가 **성립하지 아니하거나** 협의를 할 수 없는 경우에는 어느 특허출원인도 그 발명에 대하여 특허를 받을 수 없다. (특허법 제36조제2항)

  No agreement was reached: a fact, not a wrong. gets instead: [Something not so (`hs5-negation/negative_fact_condition`)](#hs5-negation-negative_fact_condition)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

A fact inside the penalty rule; the duty that was breached is in the provision that requires the act.

It is classed differently when:

- Something is not the case, used as a trigger or qualifier; no duty is broken. → [Something not so (`hs5-negation/negative_fact_condition`)](#hs5-negation-negative_fact_condition)

Often confused with: [Something not so (`hs5-negation/negative_fact_condition`)](#hs5-negation-negative_fact_condition)

<a id="hs5-negation-negative_fact_condition"></a>

### Something not so (`hs5-negation/negative_fact_condition`)

Status: provisional (not yet settled)

#### Meaning

Something is not the case, used as a trigger or qualifier; no duty is broken.

Question that decides: Could it simply be the way things are?

#### Applies

- 신고서에 기재하여야 할 사항으로서 **존재하지 아니하거나** 알지 못하는 것이 있을 때에는 그 취지를 기재하여야 한다. (가족관계의 등록 등에 관한 법률 제29조)

  Items that do not exist or are unknown are to be noted as such.

#### Does not apply

- 누구든지 제1항 및 제2항의 규정에 따른 무선설비를 **갖추지 아니하고** 선박을 항해에 사용하여서는 아니 된다. (선박안전법 제29조제3항)

  Using a ship without the radio is forbidden conduct. gets instead: [Omission that is a wrong (`hs5-negation/breach_ground`)](#hs5-negation-breach_ground)

#### Resulting classification

- Reading: [Factual (a condition, not a rule) (`factual`)](#factual)
- Formal kind: none (a fact inside another rule)
- Can be violated: no

Factual: part of another rule's condition.

It is classed differently when:

- Failing to do something that the law treats as wrong: the ground of a penalty or order. → [Omission that is a wrong (`hs5-negation/breach_ground`)](#hs5-negation-breach_ground)

Often confused with: [Omission that is a wrong (`hs5-negation/breach_ground`)](#hs5-negation-breach_ground)

<a id="hs5-negation-non_application"></a>

### Does not apply (`hs5-negation/non_application`)

Status: provisional (not yet settled)

#### Meaning

A provision or limit does not apply to a case.

Question that decides: Is an article or statute switched off?

#### Applies

- 이 경우 제276조는 **적용되지 아니한다**. (관세법 제277조제1항)

  Article 276 does not apply.

#### Does not apply

- 유언은 본법의 정한 방식에 의하지 아니하면 효력이 **생하지 아니한다**. (민법 제1060조)

  A will lacks effect; no provision is switched off. gets instead: [No effect (`hs5-negation/no_legal_effect`)](#hs5-negation-no_legal_effect)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`, `deeming`
- Can be violated: no

Constitutive: it narrows another rule. It is formalised as a constitutive rule; writing it as a deeming is accepted too.

It is classed differently when:

- An effect or right does not arise, lapse or get touched. → [No effect (`hs5-negation/no_legal_effect`)](#hs5-negation-no_legal_effect)

Often confused with: [No effect (`hs5-negation/no_legal_effect`)](#hs5-negation-no_legal_effect)

<a id="hs5-negation-negative_deeming"></a>

### Does not count as (`hs5-negation/negative_deeming`)

Status: provisional (not yet settled)

#### Meaning

Something does not count as belonging to a legal category.

Question that decides: Is something refused a label?

#### Applies

- 제10조의 외부강의등에 관한 사례금 또는 다음 각 호의 어느 하나에 해당하는 금품등의 경우에는 제1항 또는 제2항에서 수수를 금지하는 금품등에 **해당하지 아니한다**. (부정청탁 및 금품등 수수의 금지에 관한 법률 제8조제3항)

  Listed gifts do not count as prohibited ones.

#### Does not apply

- 다만, 제29조의3에 따라 교장ㆍ원장으로 재직하는 횟수는 이에 **포함하지 아니한다**. (교육공무원법 제29조의2제3항)

  A count is left out of a total. gets instead: [Left out of a calculation (`hs5-negation/computation_exclusion`)](#hs5-negation-computation_exclusion)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`, `deeming`
- Can be violated: no

Constitutive. It is formalised as a constitutive rule; writing it as a deeming is accepted too.

It is classed differently when:

- An item is not counted into a period, amount or total. → [Left out of a calculation (`hs5-negation/computation_exclusion`)](#hs5-negation-computation_exclusion)

Often confused with: [Left out of a calculation (`hs5-negation/computation_exclusion`)](#hs5-negation-computation_exclusion)

<a id="hs5-negation-computation_exclusion"></a>

### Left out of a calculation (`hs5-negation/computation_exclusion`)

Status: provisional (not yet settled)

#### Meaning

An item is not counted into a period, amount or total.

Question that decides: Is it about adding up?

#### Applies

- 제1항의 기간에는 휴직기간, 직위해제기간, 징계처분기간과 제34조에 따른 승진임용 제한기간은 **포함시키지 아니한다**. (지방공무원 임용령 제33조제2항)

  Periods of leave are not counted.

#### Does not apply

- 다만, 그 직무의 중요도 및 특수성 등으로 인하여 대통령령으로 정하는 일부 직위는 고위공무원단 직위에 **속하지 아니한다**. (외무공무원법 제2조의2제1항)

  Some posts are not in a category. gets instead: [Does not count as (`hs5-negation/negative_deeming`)](#hs5-negation-negative_deeming)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`, `deeming`
- Can be violated: no

Constitutive: it changes the calculation. It is formalised as a constitutive rule; writing it as a deeming is accepted too.

It is classed differently when:

- Something does not count as belonging to a legal category. → [Does not count as (`hs5-negation/negative_deeming`)](#hs5-negation-negative_deeming)

Often confused with: [Does not count as (`hs5-negation/negative_deeming`)](#hs5-negation-negative_deeming)

<a id="hs5-negation-dispensation"></a>

### Not needed (`hs5-negation/dispensation`)

Status: provisional (not yet settled)

#### Meaning

A step, document or requirement is not needed.

Question that decides: Does the procedure get lighter, with nobody refused anything?

#### Applies

- 그러나 주소 또는 거소를 알지 못하는 여객에 대하여는 최고와 통지를 **요하지 아니한다**. (상법 제149조제2항)

  No notice is needed for passengers whose address is unknown.

#### Does not apply

- 다음 각 호의 어느 하나에 해당하는 사유가 있는 경우에는 전자증명서 발급신청을 **수리하지 아니한다**. (상업등기규칙 제45조제2항)

  Not accepting an application refuses something. gets instead: [No benefit given (`hs5-negation/benefit_withheld`)](#hs5-negation-benefit_withheld)

#### Resulting classification

- Reading: [Permission (`permission`)](#permission)
- Formal kind: `permission`, `constitutive`
- Can be violated: no

Permission or constitutive: skipping the step breaks nothing.

It is classed differently when:

- A body does not pay, grant or accept what would otherwise be given. → [No benefit given (`hs5-negation/benefit_withheld`)](#hs5-negation-benefit_withheld)
- A plain negative rule of conduct or handling, or a description. → [Plain conduct rule or description (`hs5-negation/other`)](#hs5-negation-other)

Often confused with: [No benefit given (`hs5-negation/benefit_withheld`)](#hs5-negation-benefit_withheld), [Plain conduct rule or description (`hs5-negation/other`)](#hs5-negation-other)

<a id="hs5-negation-personal_guarantee"></a>

### Protection of a person (`hs5-negation/personal_guarantee`)

Status: provisional (not yet settled)

#### Meaning

A person is protected from an adverse act by others.

Question that decides: Is the protected person the subject, with "is not (done to)"?

#### Applies

- 계엄 시행 중 국회의원은 현행범인인 경우를 제외하고는 체포 또는 **구금되지 아니한다**. (계엄법 제13조제1항)

  A member of the Assembly is not arrested during martial law.

#### Does not apply

- 공정거래위원회는 선불식 할부거래업자의 이 법 위반행위가 끝난 날부터 5년이 지난 경우 그 위반행위에 대하여는 이 법에 따른 시정조치를 명하지 아니하거나 과징금을 **부과하지 아니한다**. (할부거래에 관한 법률 제35조제5항)

  It is said from the body's side: the commission imposes nothing. gets instead: [No charge or sanction (`hs5-negation/burden_not_imposed`)](#hs5-negation-burden_not_imposed)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`, `right`
- Can be violated: yes

Read as a prohibition (formal kind: prohibition or right): whoever does the adverse act violates it.

It is classed differently when:

- A charge, fine or sanction is not imposed, said from the side of the body. → [No charge or sanction (`hs5-negation/burden_not_imposed`)](#hs5-negation-burden_not_imposed)

Often confused with: [No charge or sanction (`hs5-negation/burden_not_imposed`)](#hs5-negation-burden_not_imposed)

<a id="hs5-negation-no_legal_effect"></a>

### No effect (`hs5-negation/no_legal_effect`)

Status: decided

#### Meaning

An effect or right does not arise, lapse or get touched.

Question that decides: Is it about whether something takes effect or is affected?

#### Applies

- 제1항에 따른 정비구역의 해제는 조합의 존속에 영향을 **주지 아니한다**. (도시 및 주거환경정비법 제84조제2항)

  Lifting a zone does not affect the association's existence.

#### Does not apply

- 위원은 직무를 집행함에 있어 부당한 지시나 간섭을 **받지 아니한다**. (원자력안전위원회의 설치 및 운영에 관한 법률 제8조제2항)

  A member is protected from instructions. gets instead: [Protection of a person (`hs5-negation/personal_guarantee`)](#hs5-negation-personal_guarantee)

#### Resulting classification

- Reading: [No power (no effect, no competence, not eligible) (`no_power`)](#no_power)
- Formal kind: `constitutive`
- Can be violated: no

No power, written as a constitutive rule: nobody violates it.

It is classed differently when:

- A person is protected from an adverse act by others. → [Protection of a person (`hs5-negation/personal_guarantee`)](#hs5-negation-personal_guarantee)

Often confused with: [Protection of a person (`hs5-negation/personal_guarantee`)](#hs5-negation-personal_guarantee)

<a id="hs5-negation-burden_not_imposed"></a>

### No charge or sanction (`hs5-negation/burden_not_imposed`)

Status: provisional (not yet settled)

#### Meaning

A charge, fine or sanction is not imposed, said from the side of the body.

Question that decides: Is the thing left out bad for the person?

#### Applies

- 다만, 천재지변 등 대통령령으로 정하는 부득이한 사유가 있는 경우에는 과태료를 **부과하지 아니한다**. (국제조세조정에 관한 법률 제90조제2항)

  No fine where there is an unavoidable reason.

#### Does not apply

- 물납재산의 수납 이후 발생한 과실(법정과실 및 천연과실을 말한다)은 납세자에게 **환급하지 아니한다**. (지방세기본법 시행령 제42조제3항)

  Something that would be good for the person is kept back. gets instead: [No benefit given (`hs5-negation/benefit_withheld`)](#hs5-negation-benefit_withheld)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`, `deeming`
- Can be violated: no

Constitutive: it limits the charging rule. It is formalised as a constitutive rule; writing it as a deeming is accepted too.

It is classed differently when:

- A body does not pay, grant or accept what would otherwise be given. → [No benefit given (`hs5-negation/benefit_withheld`)](#hs5-negation-benefit_withheld)

Often confused with: [No benefit given (`hs5-negation/benefit_withheld`)](#hs5-negation-benefit_withheld)

<a id="hs5-negation-benefit_withheld"></a>

### No benefit given (`hs5-negation/benefit_withheld`)

Status: provisional (not yet settled)

#### Meaning

A body does not pay, grant or accept what would otherwise be given.

Question that decides: Is the thing left out good for the person?

#### Applies

- 등록관청은 다음 각 호의 어느 하나에 해당하는 경우에는 등록의 신청을 **수리하지 아니한다**. (식물신품종 보호법 제52조에 따른 품종보호 등록에 관한 규칙 제30조제1항)

  The registry does not accept the application.

#### Does not apply

- 다만, 그 혜택을 받은 본인이 「국민기초생활 보장법」에 따른 수급자인 경우에는 그 비용을 **징수하지 아니한다**. (사회복지사업법 시행령 제21조제1항)

  A cost is not collected: relief for the person. gets instead: [No charge or sanction (`hs5-negation/burden_not_imposed`)](#hs5-negation-burden_not_imposed)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `constitutive`, `deeming`
- Can be violated: no

Constitutive: it shuts the case out of the benefit. It is formalised as a constitutive rule; writing it as a deeming is accepted too.

It is classed differently when:

- A charge, fine or sanction is not imposed, said from the side of the body. → [No charge or sanction (`hs5-negation/burden_not_imposed`)](#hs5-negation-burden_not_imposed)

Often confused with: [No charge or sanction (`hs5-negation/burden_not_imposed`)](#hs5-negation-burden_not_imposed)

<a id="hs5-negation-other"></a>

### Plain conduct rule or description (`hs5-negation/other`)

Status: provisional (not yet settled)

#### Meaning

A plain negative rule of conduct or handling, or a description.

Question that decides: Is it just how something is done or made?

#### Applies

- 소속 공무원은 직무와 관련하여 알게 된 사실이나 취득한 자료를 부당한 목적으로 **이용하지 아니한다**. (선거관리위원회 공무원 윤리강령 제6조제2항)

  Staff do not use information for improper purposes.

#### Does not apply

- 제1항의 경우에는 제20조에 따른 수출입금융채권 청약서를 **작성하지 아니한다**. (한국수출입은행법 시행령 제26조제2항)

  A form does not have to be filled in. gets instead: [Not needed (`hs5-negation/dispensation`)](#hs5-negation-dispensation)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading; some of these are prohibitions in substance.

It is classed differently when:

- A step, document or requirement is not needed. → [Not needed (`hs5-negation/dispensation`)](#hs5-negation-dispensation)

Often confused with: [Not needed (`hs5-negation/dispensation`)](#hs5-negation-dispensation)

<a id="hs5-negation-not_this_modality"></a>

### Not a negation of this kind (`hs5-negation/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The line is not a negation of the kind sorted here.

Question that decides: Is the negation only part of something else, such as a permission?

#### Applies

- 다만, 국방상 기밀에 관한 사항은 고시ㆍ**통보하지 아니하거나** 다른 적절한 표현으로 바꾸어 고시ㆍ통보할 수 있다. (국방ㆍ군사시설 사업에 관한 법률 제4조제4항)

  "May choose not to publish" is a permission.

#### Does not apply

- 배상명령의 이유는 특히 필요하다고 인정되는 경우가 아니면 **적지 아니한다**. (소송촉진 등에 관한 특례법 제31조제2항)

  A real negative rule. gets instead: [Not needed (`hs5-negation/dispensation`)](#hs5-negation-dispensation)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A step, document or requirement is not needed. → [Not needed (`hs5-negation/dispensation`)](#hs5-negation-dispensation)

Often confused with: [Not needed (`hs5-negation/dispensation`)](#hs5-negation-dispensation)

<a id="hs5-negation-unclear"></a>

### Cannot be read (`hs5-negation/unclear`)

Status: provisional (not yet settled)

#### Meaning

A table fragment or cut line.

Question that decides: Is there no readable sentence?

#### Applies

The lines given this label are table fragments that cannot usefully be quoted.

#### Does not apply

- 이 경우 제276조는 **적용되지 아니한다**. (관세법 제277조제1항)

  A full sentence. gets instead: [Does not apply (`hs5-negation/non_application`)](#hs5-negation-non_application)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A provision or limit does not apply to a case. → [Does not apply (`hs5-negation/non_application`)](#hs5-negation-non_application)

Often confused with: [Does not apply (`hs5-negation/non_application`)](#hs5-negation-non_application)

<a id="hs5-obligation"></a>

## Obligations (…하여야 한다) (`hs5-obligation`)

The label says who must do what: what a document must contain, what a thing must be like, what a private actor or a public body must do.

<a id="hs5-obligation-required_contents"></a>

### Required contents (`hs5-obligation/required_contents`)

Status: provisional (not yet settled)

#### Meaning

A plan, notice or document must contain the items named.

Question that decides: Is it about what must be written in something?

#### Applies

- 법 제36조제1항에 따른 도선약관은 다음 각 호의 사항을 **포함하여야 한다**. (도선법 시행규칙 제30조)

  The pilotage terms must include the listed items.

#### Does not apply

- 이 경우 제1호부터 제3호까지의 위원은 각각 중재위원 정수의 5분의 1 이상이 **되어야 한다**. (언론중재 및 피해구제 등에 관한 법률 제7조제3항)

  A share of members is required, not the contents of a document. gets instead: [Qualification or standard (`hs5-obligation/status_or_standard_requirement`)](#hs5-obligation-status_or_standard_requirement)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty: whoever draws up the document violates it by leaving an item out.

It is classed differently when:

- A thing or person must have a property. → [Qualification or standard (`hs5-obligation/status_or_standard_requirement`)](#hs5-obligation-status_or_standard_requirement)

Often confused with: [Qualification or standard (`hs5-obligation/status_or_standard_requirement`)](#hs5-obligation-status_or_standard_requirement)

<a id="hs5-obligation-status_or_standard_requirement"></a>

### Qualification or standard (`hs5-obligation/status_or_standard_requirement`)

Status: provisional (not yet settled)

#### Meaning

A thing or person must have a property.

Question that decides: Is it about how something must be, not what someone must do?

#### Applies

- 완충장치는 절단 또는 이완된 곳이 **없어야 하고**, 좌우가 균형을 유지하여야 한다. (건설기계 안전기준에 관한 규칙 제137조)

  The buffer must have no cuts and must stay balanced.

#### Does not apply

- 총리령으로 정하는 영업자 및 종업원은 건강진단을 **받아야 한다**. (축산물 위생관리법 제29조제1항)

  A person is told to do something. gets instead: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`, `constitutive`
- Can be violated: yes

Duty, or a constitutive rule when it only decides validity (a representative must be a member).

It is classed differently when:

- A private person or business must do, or keep doing, something. → [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)
- Fixes the form, time or way of an act required or allowed elsewhere. → [Form, time or method (`hs5-obligation/form_or_manner_of_act`)](#hs5-obligation-form_or_manner_of_act)

Often confused with: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty), [Form, time or method (`hs5-obligation/form_or_manner_of_act`)](#hs5-obligation-form_or_manner_of_act)

<a id="hs5-obligation-form_or_manner_of_act"></a>

### Form, time or method (`hs5-obligation/form_or_manner_of_act`)

Status: provisional (not yet settled)

#### Meaning

Fixes the form, time or way of an act required or allowed elsewhere.

Question that decides: Is the act already given, and only "how" or "when" added?

#### Applies

- 보건복지부장관 또는 시ㆍ도지사는 법 제16조에 따라 시정명령을 할 때에는 법령 위반 사항, 법령 근거 및 이행기간 등을 명시한 서면으로 **해야 한다**. (지역의사의 양성 및 지원 등에 관한 법률 시행규칙 제9조제2항)

  A corrective order has to be written, stating the violation and period.

#### Does not apply

- 이 경우 전담기관은 전담기관 지정서를 질병관리청장에게 **반납해야 한다**. (보건의료기본법 시행령 제13조의15제6항)

  This clause itself creates the duty to return a certificate. gets instead: [Report or filing (`hs5-obligation/report_or_filing_to_authority`)](#hs5-obligation-report_or_filing_to_authority)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty about how: violated by doing the act in the wrong way.

It is classed differently when:

- A private party must report, register or file with an authority. → [Report or filing (`hs5-obligation/report_or_filing_to_authority`)](#hs5-obligation-report_or_filing_to_authority)
- A body or official must handle a matter without fixing its outcome: notify, record, hear, publish. → [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

Often confused with: [Report or filing (`hs5-obligation/report_or_filing_to_authority`)](#hs5-obligation-report_or_filing_to_authority), [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

<a id="hs5-obligation-prerequisite_or_clearance"></a>

### Step needed first (`hs5-obligation/prerequisite_or_clearance`)

Status: provisional (not yet settled)

#### Meaning

Someone who wants something must first apply, obtain approval, or pay.

Question that decides: Does it start with "a person who wants to …"?

#### Applies

- 제1항에 따라 시험기관 지정을 받으려는 법인이나 단체는 해양수산부령으로 정하는 지정기준을 갖추어 해양수산부장관에게 지정신청을 **하여야 한다**. (국제항해선박 및 항만시설의 보안에 관한 법률 제30조의6제2항)

  A body wanting to be designated as a tester must apply to the minister.

#### Does not apply

- 특정해역 또는 조업자제해역에서 이탈할 때 위치통지를 **해야 한다**. (어선안전조업 및 어선원의 안전ㆍ보건 증진 등에 관한 법률 시행령 제12조제2항제1호다목)

  A notice given after an event. gets instead: [Report or filing (`hs5-obligation/report_or_filing_to_authority`)](#hs5-obligation-report_or_filing_to_authority)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty. Without the step the thing is not granted; acting without it breaks the rule.

It is classed differently when:

- A private party must report, register or file with an authority. → [Report or filing (`hs5-obligation/report_or_filing_to_authority`)](#hs5-obligation-report_or_filing_to_authority)
- A private person or business must do, or keep doing, something. → [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

Often confused with: [Report or filing (`hs5-obligation/report_or_filing_to_authority`)](#hs5-obligation-report_or_filing_to_authority), [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

<a id="hs5-obligation-report_or_filing_to_authority"></a>

### Report or filing (`hs5-obligation/report_or_filing_to_authority`)

Status: provisional (not yet settled)

#### Meaning

A private party must report, register or file with an authority.

Question that decides: Does a private party hand information to an authority?

#### Applies

- 제49조제2항의 사항 중에 변경이 있는 때에는 3주간내에 변경등기를 **하여야 한다**. (민법 제52조)

  A change must be registered within three weeks.

#### Does not apply

- 중점관리대상자원의 지정권자는 제1항에 따라 작성한 중점관리대상자원 지정대장의 사본을 관계 기관에 **보내야 한다**. (해양수산부 소관 비상대비에 관한 법률 시행규칙 제6조제2항)

  The one sending is also a public body. gets instead: [Duty between public bodies (`hs5-obligation/inter_agency_duty`)](#hs5-obligation-inter_agency_duty)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty: violated by not filing.

It is classed differently when:

- A public body must report to, consult, or get approval from another public body or the Assembly. → [Duty between public bodies (`hs5-obligation/inter_agency_duty`)](#hs5-obligation-inter_agency_duty)
- A private person or business must do, or keep doing, something. → [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

Often confused with: [Duty between public bodies (`hs5-obligation/inter_agency_duty`)](#hs5-obligation-inter_agency_duty), [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

<a id="hs5-obligation-regulated_party_duty"></a>

### Duty of a private party (`hs5-obligation/regulated_party_duty`)

Status: provisional (not yet settled)

#### Meaning

A private person or business must do, or keep doing, something.

Question that decides: Is a private party told to act in substance?

#### Applies

- 점유물이 점유자의 책임있는 사유로 인하여 멸실 또는 훼손한 때에는 악의의 점유자는 그 손해의 전부를 **배상하여야 하며** 선의의 점유자는 이익이 현존하는 한도에서 배상하여야 한다. (민법 제202조)

  A possessor in bad faith must compensate the whole loss.

#### Does not apply

- 법 제8조의3제1항에 따라 조력 비용을 지급받으려는 변호사는 같은 항 각 호의 조력을 한 사실을 증명하는 자료를 첨부하여 위원회에 비용 지급신청을 **해야 한다**. (공익신고자 보호법 시행령 제6조의2제1항)

  An applicant files in order to get a payment. gets instead: [Step needed first (`hs5-obligation/prerequisite_or_clearance`)](#hs5-obligation-prerequisite_or_clearance)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty: violated by the private party named.

It is classed differently when:

- Someone who wants something must first apply, obtain approval, or pay. → [Step needed first (`hs5-obligation/prerequisite_or_clearance`)](#hs5-obligation-prerequisite_or_clearance)
- Fixes the form, time or way of an act required or allowed elsewhere. → [Form, time or method (`hs5-obligation/form_or_manner_of_act`)](#hs5-obligation-form_or_manner_of_act)

Often confused with: [Step needed first (`hs5-obligation/prerequisite_or_clearance`)](#hs5-obligation-prerequisite_or_clearance), [Form, time or method (`hs5-obligation/form_or_manner_of_act`)](#hs5-obligation-form_or_manner_of_act)

<a id="hs5-obligation-inter_agency_duty"></a>

### Duty between public bodies (`hs5-obligation/inter_agency_duty`)

Status: provisional (not yet settled)

#### Meaning

A public body must report to, consult, or get approval from another public body or the Assembly.

Question that decides: Are both sides public?

#### Applies

- 지방시대위원회는 수립된 지방시대 종합계획을 국회에 **보고하여야 한다**. (지방자치분권 및 균형성장에 관한 특별법 제6조제6항)

  The committee must report its plan to the National Assembly.

#### Does not apply

- 정부는 지식재산의 가치 평가를 활성화하기 위하여 관련 인력을 **양성하여야 한다**. (지식재산 기본법 제27조제3항)

  A task to train people, not a step towards another body. gets instead: [Duty to plan or promote (`hs5-obligation/policy_or_plan_mandate`)](#hs5-obligation-policy_or_plan_mandate)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty of a public body.

It is classed differently when:

- The State or a minister must make or run a plan or policy. → [Duty to plan or promote (`hs5-obligation/policy_or_plan_mandate`)](#hs5-obligation-policy_or_plan_mandate)
- A body or official must handle a matter without fixing its outcome: notify, record, hear, publish. → [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

Often confused with: [Duty to plan or promote (`hs5-obligation/policy_or_plan_mandate`)](#hs5-obligation-policy_or_plan_mandate), [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

<a id="hs5-obligation-policy_or_plan_mandate"></a>

### Duty to plan or promote (`hs5-obligation/policy_or_plan_mandate`)

Status: provisional (not yet settled)

#### Meaning

The State or a minister must make or run a plan or policy.

Question that decides: Is it a standing task with a goal and no particular case?

#### Applies

- 정부는 녹색제품의 품질ㆍ안정성ㆍ환경친화성 및 생산ㆍ유통에 관한 정보관리체계를 **확립하여야 한다**. (녹색제품 구매촉진에 관한 법률 제14조의2제1항)

  The Government must build an information management system.

#### Does not apply

- 다만 제1호ㆍ제2호 또는 제5호에 해당하는 경우에는 허가를 **취소하여야 한다**. (군복 및 군용장구의 단속에 관한 법률 제5조제1항)

  A permit is revoked in a particular case. gets instead: [Decision that must be taken (`hs5-obligation/authority_bound_act`)](#hs5-obligation-authority_bound_act)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty of a public body; a breach can be stated but is hard to judge in practice.

It is classed differently when:

- An authority must take a decision that changes someone's position once the conditions hold. → [Decision that must be taken (`hs5-obligation/authority_bound_act`)](#hs5-obligation-authority_bound_act)
- A body or official must handle a matter without fixing its outcome: notify, record, hear, publish. → [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

Often confused with: [Decision that must be taken (`hs5-obligation/authority_bound_act`)](#hs5-obligation-authority_bound_act), [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

<a id="hs5-obligation-authority_bound_act"></a>

### Decision that must be taken (`hs5-obligation/authority_bound_act`)

Status: provisional (not yet settled)

#### Meaning

An authority must take a decision that changes someone's position once the conditions hold.

Question that decides: Is the outcome fixed, and does it change someone's position?

#### Applies

- 식품의약품안전처장은 제2항에 따른 검사 결과가 적합하면 신고를 **수리하여야 한다**. (위생용품 관리법 제8조제3항)

  A report that passes inspection must be accepted.

#### Does not apply

- 노동위원회는 제28조에 따른 구제신청을 받으면 지체 없이 필요한 조사를 하여야 하며 관계 당사자를 **심문하여야 한다**. (근로기준법 제29조제1항)

  Investigating does not fix the outcome. gets instead: [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty of the authority.

It is classed differently when:

- A body or official must handle a matter without fixing its outcome: notify, record, hear, publish. → [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

Often confused with: [Procedural step (`hs5-obligation/authority_procedure_step`)](#hs5-obligation-authority_procedure_step)

<a id="hs5-obligation-authority_procedure_step"></a>

### Procedural step (`hs5-obligation/authority_procedure_step`)

Status: provisional (not yet settled)

#### Meaning

A body or official must handle a matter without fixing its outcome: notify, record, hear, publish.

Question that decides: Does it move the matter along without deciding it?

#### Applies

- 검사가 제1항의 조회를 하거나 그 회답을 받았을 때에는 재산형등 집행 사무 담당직원은 그 내용을 **전산입력하여야 한다**. (재산형등에 관한 공소청집행사무규칙 제13조제2항)

  The clerk must enter the result into the computer system.

#### Does not apply

- 등기관은 제1항의 규정에 위반한 소유권보존등기신청에 대하여는 이를 **각하하여야 한다**. (수복지역내소유자미복구토지의복구등록과보존등기등에관한특별조치법 제15조제2항)

  Rejecting an application fixes the outcome. gets instead: [Decision that must be taken (`hs5-obligation/authority_bound_act`)](#hs5-obligation-authority_bound_act)

#### Resulting classification

- Reading: [Duty (`duty`)](#duty)
- Formal kind: `obligation`
- Can be violated: yes

Duty of the official or body.

It is classed differently when:

- An authority must take a decision that changes someone's position once the conditions hold. → [Decision that must be taken (`hs5-obligation/authority_bound_act`)](#hs5-obligation-authority_bound_act)
- Fixes the form, time or way of an act required or allowed elsewhere. → [Form, time or method (`hs5-obligation/form_or_manner_of_act`)](#hs5-obligation-form_or_manner_of_act)

Often confused with: [Decision that must be taken (`hs5-obligation/authority_bound_act`)](#hs5-obligation-authority_bound_act), [Form, time or method (`hs5-obligation/form_or_manner_of_act`)](#hs5-obligation-form_or_manner_of_act)

<a id="hs5-obligation-other"></a>

### Other obligation (`hs5-obligation/other`)

Status: provisional (not yet settled)

#### Meaning

An obligation that fits none of the others, such as obeying a superior.

Question that decides: Does no other obligation label fit?

#### Applies

- 군인은 직무를 수행할 때 상관의 직무상 명령에 **복종하여야 한다**. (군인의 지위 및 복무에 관한 기본법 제25조)

  A soldier must obey a superior's official orders.

#### Does not apply

- 궤도운송종사자는 운송의 안전과 이용객의 편익을 **도모하여야 한다**. (궤도운송법 제27조제1항)

  A private actor's duty to promote safety. gets instead: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A private person or business must do, or keep doing, something. → [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

Often confused with: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

<a id="hs5-obligation-not_this_modality"></a>

### Not an obligation (`hs5-obligation/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The line is not really an obligation.

Question that decides: Is the ending really something else?

#### Applies

No line in the labelled set was given this label.

#### Does not apply

- 궤도운송종사자는 운송의 안전과 이용객의 편익을 **도모하여야 한다**. (궤도운송법 제27조제1항)

  A real duty. gets instead: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A private person or business must do, or keep doing, something. → [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

Often confused with: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

<a id="hs5-obligation-unclear"></a>

### Cannot be read (`hs5-obligation/unclear`)

Status: provisional (not yet settled)

#### Meaning

A cut line that cannot be read.

Question that decides: Is part of the sentence missing?

#### Applies

- 범위내에서 **작성되어야 한다**. (공적자금상환기금법 부칙(공포번호 6804))

  The beginning is cut off; only the end of a sentence is left.

#### Does not apply

- 점유물이 점유자의 책임있는 사유로 인하여 멸실 또는 훼손한 때에는 악의의 점유자는 그 손해의 전부를 **배상하여야 하며** 선의의 점유자는 이익이 현존하는 한도에서 배상하여야 한다. (민법 제202조)

  A full sentence. gets instead: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A private person or business must do, or keep doing, something. → [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

Often confused with: [Duty of a private party (`hs5-obligation/regulated_party_duty`)](#hs5-obligation-regulated_party_duty)

<a id="hs5-presumption"></a>

## Presumptions (…추정한다) (`hs5-presumption`)

A presumption holds until someone proves otherwise. The label says what is being presumed. Note that not every "추정" is a legal presumption.

<a id="hs5-presumption-estimate_quantity"></a>

### Estimating a figure (`hs5-presumption/estimate_quantity`)

Status: provisional (not yet settled)

#### Meaning

A figure is estimated and then used; nothing is legally presumed.

Question that decides: Is the estimate then used in a calculation or action?

#### Applies

- 총괄청이나 중앙관서의 장은 제1항에 따라 제출받은 자료를 기초로 다음 연도의 정부배당수입을 **추정하여** 소관 예산안의 세입예산 또는 기금운용계획안의 수입계획에 계상하여야 한다. (국유재산법 제65조의4제2항)

  The office estimates next year's dividend income for the budget.

#### Does not apply

- 제109조에 따른 손해배상을 청구하는 경우 권리를 침해한 자가 그 침해행위에 의하여 이익을 받은 경우에는 그 이익액을 상표권자 또는 전용사용권자가 받은 손해액으로 **추정한다**. (상표법 제110조제3항)

  The law says what the loss is presumed to be. gets instead: [Amount of loss (`hs5-presumption/damages_amount`)](#hs5-presumption-damages_amount)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading. A value is estimated for use in a calculation; what the sentence requires or allows follows from its own ending.

It is classed differently when:

- In a claim for damages the amount of loss is presumed. → [Amount of loss (`hs5-presumption/damages_amount`)](#hs5-presumption-damages_amount)

Often confused with: [Amount of loss (`hs5-presumption/damages_amount`)](#hs5-presumption-damages_amount)

<a id="hs5-presumption-damages_amount"></a>

### Amount of loss (`hs5-presumption/damages_amount`)

Status: provisional (not yet settled)

#### Meaning

In a claim for damages the amount of loss is presumed.

Question that decides: Is what is presumed an amount of damage?

#### Applies

- 제1항에 따라 손해배상을 청구하는 경우 특허권 또는 전용실시권을 침해한 자가 그 침해행위로 인하여 얻은 이익액을 특허권자 또는 전용실시권자가 입은 손해액으로 **추정한다**. (특허법 제128조제4항)

  The infringer's profit is presumed to be the loss.

#### Does not apply

- 물건을 생산하는 방법의 발명에 관하여 특허가 된 경우에 그 물건과 동일한 물건은 그 특허된 방법에 의하여 생산된 것으로 **추정한다**. (특허법 제129조)

  It presumes how goods were made, not an amount. gets instead: [Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)](#hs5-presumption-liability_or_causation_fact)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption: the other side may prove a different amount. Nobody violates it.

It is classed differently when:

- An outward fact that grounds liability is presumed once base facts are shown. → [Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)](#hs5-presumption-liability_or_causation_fact)

Often confused with: [Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)](#hs5-presumption-liability_or_causation_fact)

<a id="hs5-presumption-fiscal_and_forfeiture_attribution"></a>

### Tax or forfeiture attribution (`hs5-presumption/fiscal_and_forfeiture_attribution`)

Status: provisional (not yet settled)

#### Meaning

For tax or forfeiture, property or facts are presumed against the payer or holder.

Question that decides: Is it for collecting tax, a charge or a forfeiture?

#### Applies

- 제1항의 경우 유료도로로 진입한 장소가 분명하지 아니할 때에는 통행료를 낼 장소에서 가장 먼 거리를 통행한 것으로 **추정한다**. (유료도로법 제20조제2항)

  If the entry point is unknown, the longest distance is presumed.

#### Does not apply

- 채무자가 파산선고일에 한 법률행위는 파산선고 후에 한 것으로 **추정한다**. (채무자 회생 및 파산에 관한 법률 제329조제2항)

  A neutral question of timing with no tax or forfeiture. gets instead: [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; it can be rebutted.

It is classed differently when:

- Where a fact cannot be established, the law supplies one. → [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

Often confused with: [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

<a id="hs5-presumption-exculpation_safe_harbor"></a>

### Presumed blameless (`hs5-presumption/exculpation_safe_harbor`)

Status: provisional (not yet settled)

#### Meaning

Someone who followed a set course is presumed free of intent or gross negligence.

Question that decides: Does following a course or meeting conditions protect the person?

#### Applies

- 공무원이 사전컨설팅 의견대로 업무를 처리한 경우에는 제1항에 따른 면책 요건을 충족한 것으로 **추정한다**. (적극행정 운영규정 제16조제2항)

  Following the advance advice is presumed to meet the exemption requirements.

#### Does not apply

- 타인의 특허권 또는 전용실시권을 침해한 자는 그 침해행위에 대하여 과실이 있는 것으로 **추정한다**. (특허법 제130조)

  Fault is presumed against the person. gets instead: [Presumed fault, knowledge or assent (`hs5-presumption/adverse_mental_state_or_participation`)](#hs5-presumption-adverse_mental_state_or_participation)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; proof to the contrary overturns it.

It is classed differently when:

- Fault, knowledge or assent is presumed of a person. → [Presumed fault, knowledge or assent (`hs5-presumption/adverse_mental_state_or_participation`)](#hs5-presumption-adverse_mental_state_or_participation)

Often confused with: [Presumed fault, knowledge or assent (`hs5-presumption/adverse_mental_state_or_participation`)](#hs5-presumption-adverse_mental_state_or_participation)

<a id="hs5-presumption-adverse_mental_state_or_participation"></a>

### Presumed fault, knowledge or assent (`hs5-presumption/adverse_mental_state_or_participation`)

Status: provisional (not yet settled)

#### Meaning

Fault, knowledge or assent is presumed of a person.

Question that decides: Is what is presumed something in the person's mind or their taking part?

#### Applies

- 전항의 결의에 참가한 이사로서 이의를 한 기재가 의사록에 없는 자는 그 결의에 찬성한 것으로 **추정한다**. (상법 제399조제3항)

  A director with no recorded objection is presumed to have agreed.

#### Does not apply

- 다음 각 호의 사실이 모두 증명된 경우에는 독성 화학물질을 함유한 가습기살균제로 인하여 건강피해가 발생한 것으로 **추정한다**. (가습기살균제 피해구제 및 지원을 위한 특별법 제6조)

  It presumes causation, not a state of mind. gets instead: [Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)](#hs5-presumption-liability_or_causation_fact)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; the person may rebut it.

It is classed differently when:

- An outward fact that grounds liability is presumed once base facts are shown. → [Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)](#hs5-presumption-liability_or_causation_fact)

Often confused with: [Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)](#hs5-presumption-liability_or_causation_fact)

<a id="hs5-presumption-liability_or_causation_fact"></a>

### Presumed cause or defect (`hs5-presumption/liability_or_causation_fact`)

Status: provisional (not yet settled)

#### Meaning

An outward fact that grounds liability is presumed once base facts are shown.

Question that decides: Is it an outward fact such as cause or defect?

#### Applies

- 시설이 환경오염피해 발생의 원인을 제공한 것으로 볼 만한 상당한 개연성이 있는 때에는 그 시설로 인하여 환경오염피해가 발생한 것으로 **추정한다**. (환경오염피해 배상책임 및 구제에 관한 법률 제9조제1항)

  Where it is quite probable, the facility is presumed to have caused the harm.

#### Does not apply

- 타인의 명의로 재산의 등기등을 한 경우 및 실제소유자 명의로 명의개서를 하지 아니한 경우에는 조세 회피 목적이 있는 것으로 **추정한다**. (상속세 및 증여세법 제45조의2제3항)

  A tax-avoidance purpose is presumed. gets instead: [Tax or forfeiture attribution (`hs5-presumption/fiscal_and_forfeiture_attribution`)](#hs5-presumption-fiscal_and_forfeiture_attribution)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; it can be rebutted.

It is classed differently when:

- For tax or forfeiture, property or facts are presumed against the payer or holder. → [Tax or forfeiture attribution (`hs5-presumption/fiscal_and_forfeiture_attribution`)](#hs5-presumption-fiscal_and_forfeiture_attribution)

Often confused with: [Tax or forfeiture attribution (`hs5-presumption/fiscal_and_forfeiture_attribution`)](#hs5-presumption-fiscal_and_forfeiture_attribution)

<a id="hs5-presumption-document_and_title_evidence"></a>

### Weight of a document or possession (`hs5-presumption/document_and_title_evidence`)

Status: provisional (not yet settled)

#### Meaning

A paper, an entry or possession is given evidential weight.

Question that decides: Does the presumption rest on a paper, entry or possession?

#### Applies

- 주권의 점유자는 이를 적법한 소지인으로 **추정한다**. (상법 제336조제2항)

  The holder of a share certificate is presumed to be the lawful holder.

#### Does not apply

- 다만, 프로그램의 경우 특약이 없으면 2차적저작물작성권도 함께 양도된 것으로 **추정한다**. (저작권법 제45조제2항)

  It reads an intention into a contract. gets instead: [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; it can be rebutted.

It is classed differently when:

- Where the parties said nothing, the law says what they are taken to have meant. → [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)
- Where a fact cannot be established, the law supplies one. → [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

Often confused with: [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default), [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

<a id="hs5-presumption-party_intent_default"></a>

### Presumed intention (`hs5-presumption/party_intent_default`)

Status: provisional (not yet settled)

#### Meaning

Where the parties said nothing, the law says what they are taken to have meant.

Question that decides: Is it about what someone meant?

#### Applies

- 위약금의 약정은 손해배상액의 예정으로 **추정한다**. (민법 제398조제4항)

  An agreed penalty is presumed to be agreed damages.

#### Does not apply

- 공유자의 지분은 균등한 것으로 **추정한다**. (민법 제262조제2항)

  Equal shares are a default fact, not an intention. gets instead: [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; a contrary agreement overturns it.

It is classed differently when:

- Where a fact cannot be established, the law supplies one. → [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

Often confused with: [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

<a id="hs5-presumption-legal_qualification_threshold"></a>

### Presumed legal status (`hs5-presumption/legal_qualification_threshold`)

Status: provisional (not yet settled)

#### Meaning

A legal status that switches on rules is presumed from an indicator.

Question that decides: Is what is presumed a legal concept rather than a bare fact?

#### Applies

- 채무자가 지급을 정지한 때에는 지급을 할 수 없는 것으로 **추정한다**. (채무자 회생 및 파산에 관한 법률 제305조제2항)

  A debtor who has stopped paying is presumed unable to pay.

#### Does not apply

- 상인의 행위는 영업을 위하여 하는 것으로 **추정한다**. (상법 제47조제2항)

  It presumes what a merchant's act is for. gets instead: [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; it can be rebutted.

It is classed differently when:

- Where the parties said nothing, the law says what they are taken to have meant. → [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)

Often confused with: [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)

<a id="hs5-presumption-default_fact_when_unknown"></a>

### Default when unknown (`hs5-presumption/default_fact_when_unknown`)

Status: provisional (not yet settled)

#### Meaning

Where a fact cannot be established, the law supplies one.

Question that decides: Is it a gap in plain fact: a date, order, share or survival?

#### Applies

- 공유자의 지분은 균등한 것으로 **추정한다**. (민법 제262조제2항)

  Co-owners' shares are presumed equal.

#### Does not apply

- 조합의 업무를 집행하는 조합원은 그 업무집행의 대리권있는 것으로 **추정한다**. (민법 제709조)

  It presumes an agent's authority. gets instead: [Presumed legal status (`hs5-presumption/legal_qualification_threshold`)](#hs5-presumption-legal_qualification_threshold)

#### Resulting classification

- Reading: [Constitutive (says what counts as what in law) (`constitutive`)](#constitutive)
- Formal kind: `presumption`
- Can be violated: no

Presumption; proof of the real fact displaces it.

It is classed differently when:

- A legal status that switches on rules is presumed from an indicator. → [Presumed legal status (`hs5-presumption/legal_qualification_threshold`)](#hs5-presumption-legal_qualification_threshold)
- Where the parties said nothing, the law says what they are taken to have meant. → [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)

Often confused with: [Presumed legal status (`hs5-presumption/legal_qualification_threshold`)](#hs5-presumption-legal_qualification_threshold), [Presumed intention (`hs5-presumption/party_intent_default`)](#hs5-presumption-party_intent_default)

<a id="hs5-presumption-other"></a>

### Other presumption (`hs5-presumption/other`)

Status: provisional (not yet settled)

#### Meaning

A presumption that fits none of the others, such as a precaution.

Question that decides: Does no other presumption label fit?

#### Applies

- 유해성미확인물질을 취급하는 사업자는 그 물질의 유해성이 없다는 사실이 확인될 때까지는 유해성이 있는 것으로 **추정하고** 사람의 건강이나 환경에 피해를 주지 아니하도록 하기 위한 적절한 조치를 하여야 한다. (화학물질의 등록 및 평가 등에 관한 법률 제5조제6항)

  A substance is treated as hazardous until shown otherwise.

#### Does not apply

- 농림축산식품부장관은 해당 연도 미곡의 예상 생산량을 **추정하여** 미곡 공급량을 선제적으로 조절하기 위하여 필요하다고 인정하는 경우에는 다음 각 호의 사업을 지원할 수 있다. (양곡관리법 제16조의4)

  A figure is estimated. gets instead: [Estimating a figure (`hs5-presumption/estimate_quantity`)](#hs5-presumption-estimate_quantity)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A figure is estimated and then used; nothing is legally presumed. → [Estimating a figure (`hs5-presumption/estimate_quantity`)](#hs5-presumption-estimate_quantity)

Often confused with: [Estimating a figure (`hs5-presumption/estimate_quantity`)](#hs5-presumption-estimate_quantity)

<a id="hs5-presumption-not_this_modality"></a>

### Not a presumption (`hs5-presumption/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The clause is not a presumption.

Question that decides: Is the ending really something else?

#### Applies

No line in the labelled set was given this label.

#### Does not apply

- 점유자가 점유물에 대하여 행사하는 권리는 적법하게 보유한 것으로 **추정한다**. (민법 제200조)

  A real presumption. gets instead: [Weight of a document or possession (`hs5-presumption/document_and_title_evidence`)](#hs5-presumption-document_and_title_evidence)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A paper, an entry or possession is given evidential weight. → [Weight of a document or possession (`hs5-presumption/document_and_title_evidence`)](#hs5-presumption-document_and_title_evidence)

Often confused with: [Weight of a document or possession (`hs5-presumption/document_and_title_evidence`)](#hs5-presumption-document_and_title_evidence)

<a id="hs5-presumption-unclear"></a>

### Cannot be read (`hs5-presumption/unclear`)

Status: provisional (not yet settled)

#### Meaning

A clause that cannot be read.

Question that decides: Is part of the sentence missing?

#### Applies

No line in the labelled set was given this label.

#### Does not apply

- 대한민국에서 발견된 기아(棄兒)는 대한민국에서 출생한 것으로 **추정한다**. (국적법 제2조제2항)

  A full sentence. gets instead: [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- Where a fact cannot be established, the law supplies one. → [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

Often confused with: [Default when unknown (`hs5-presumption/default_fact_when_unknown`)](#hs5-presumption-default_fact_when_unknown)

<a id="hs5-prohibition"></a>

## Prohibitions (…해서는 아니 된다) (`hs5-prohibition`)

The label says what is forbidden and to whom: a number, a standard, a kind of conduct, or an official act.

<a id="hs5-prohibition-numeric_cap"></a>

### Cap on a number (`hs5-prohibition/numeric_cap`)

Status: decided

#### Meaning

A quantity must not exceed a limit.

Question that decides: Is the point a number not to be passed?

#### Applies

- 다만, 제1호에 해당하는 위원이 전체위원 수의 3분의 1을 **초과해서는 아니 된다**. (첨단재생의료 및 첨단바이오의약품 안전 및 지원에 관한 법률 제7조제3항)

  Members of one group may not exceed a third of all members.

#### Does not apply

- 신용카드업자는 다음 각 호의 방법으로 신용카드회원을 **모집하여서는 아니 된다**. (여신전문금융업법 제14조제4항)

  It bans ways of recruiting, not a number. gets instead: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

#### Resulting classification

- Reading: [Bound (numeric ceiling) (`bound`)](#bound)
- Formal kind: `prohibition`
- Can be violated: yes

A bound, written as a prohibition of exceeding the value; violated by exceeding it.

It is classed differently when:

- A named person or business must not do an act of its own. → [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

Often confused with: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

<a id="hs5-prohibition-standard_for_thing_or_norm"></a>

### Standard for a thing or a rule (`hs5-prohibition/standard_for_thing_or_norm`)

Status: provisional (not yet settled)

#### Meaning

A thing, contract or rule must not contain or conflict with something.

Question that decides: Is the subject a thing or a document rather than a person?

#### Applies

- 공사와 위탁기관간에 체결하는 자산위탁의 계약은 위탁기관이 공사의 위탁자산에 대한 운용용도 및 운용방식을 제한하는 내용을 **포함하여서는 아니된다**. (한국투자공사법 제30조제1항)

  A trust contract must not contain terms limiting how assets are managed.

#### Does not apply

- 누구든지 선박의 항해 및 정박 중에 다음 각 호의 물질을 선박 안에서 **소각하여서는 아니 된다**. (해양환경관리법 제46조제1항)

  People are told not to burn things. gets instead: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition: whoever makes the thing that does not conform violates it.

It is classed differently when:

- Nobody may do it ("누구든지", or no addressee at all). → [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

Often confused with: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

<a id="hs5-prohibition-confidentiality_and_purpose_limit"></a>

### Secrecy and purpose limit (`hs5-prohibition/confidentiality_and_purpose_limit`)

Status: provisional (not yet settled)

#### Meaning

Information must not be disclosed or used outside its purpose.

Question that decides: Is it information that must be kept or kept to its purpose?

#### Applies

- 공단은 포상금 지급과 관련하여 알게 된 신고 내용과 신고자의 신상정보 등을 타인에게 제공하거나 **누설하여서는 아니 된다**. (산업재해보상보험법 시행규칙 제73조의4제5항)

  The agency must not hand out or leak a reporter's details.

#### Does not apply

- 통합허가대행업자는 제3항에 따른 경비부담을 이유로 통합허가대행기술자에게 불이익을 **주어서는 아니 된다**. (환경오염시설의 통합관리에 관한 법률 제11조의10제4항)

  It is about treating a person worse. gets instead: [No retaliation or discrimination (`hs5-prohibition/anti_retaliation_or_discrimination`)](#hs5-prohibition-anti_retaliation_or_discrimination)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition.

It is classed differently when:

- A protected person must not be disadvantaged or discriminated against. → [No retaliation or discrimination (`hs5-prohibition/anti_retaliation_or_discrimination`)](#hs5-prohibition-anti_retaliation_or_discrimination)
- A named person or business must not do an act of its own. → [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

Often confused with: [No retaliation or discrimination (`hs5-prohibition/anti_retaliation_or_discrimination`)](#hs5-prohibition-anti_retaliation_or_discrimination), [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

<a id="hs5-prohibition-name_or_licence_lending_ban"></a>

### No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)

Status: provisional (not yet settled)

#### Meaning

A licence or name must not be lent, borrowed or brokered.

Question that decides: Is one person using another's licence or name?

#### Applies

- 제22조에 따라 받은 자격증은 다른 사람에게 빌려주거나 빌려서는 아니 되며, 이를 **알선하여서도 아니 된다**. (유아교육법 제22조의4)

  A certificate must not be lent or borrowed, nor the lending arranged.

#### Does not apply

- 보험회사가 아닌 자는 그 상호 또는 명칭 중에 보험회사임을 표시하는 글자를 **포함하여서는 아니 된다**. (보험업법 제8조제2항)

  A non-insurer uses the title itself; nobody lends it. gets instead: [Reserved title or business (`hs5-prohibition/reserved_title_mark_or_activity`)](#hs5-prohibition-reserved_title_mark_or_activity)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition: both the lender and the borrower can violate it.

It is classed differently when:

- Those without the qualification must not use the title or mark, or carry on the reserved business. → [Reserved title or business (`hs5-prohibition/reserved_title_mark_or_activity`)](#hs5-prohibition-reserved_title_mark_or_activity)

Often confused with: [Reserved title or business (`hs5-prohibition/reserved_title_mark_or_activity`)](#hs5-prohibition-reserved_title_mark_or_activity)

<a id="hs5-prohibition-reserved_title_mark_or_activity"></a>

### Reserved title or business (`hs5-prohibition/reserved_title_mark_or_activity`)

Status: provisional (not yet settled)

#### Meaning

Those without the qualification must not use the title or mark, or carry on the reserved business.

Question that decides: Does the ban fall on those who lack a status?

#### Applies

- 등록사업자가 아닌 자는 이 법에 따른 등록사업자임을 표시ㆍ광고하거나 등록사업자로 오인될 우려가 있는 표시ㆍ광고를 **하여서는 아니 된다**. (부동산개발업의 관리 및 육성에 관한 법률 제8조제1항)

  Unregistered operators must not present themselves as registered.

#### Does not apply

- 누구든지 운전면허증을 다른 사람에게 빌려주거나 빌리거나 이를 **알선하여서는 아니 된다**. (철도안전법 제19조의2)

  Lending a licence. gets instead: [No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)](#hs5-prohibition-name_or_licence_lending_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition.

It is classed differently when:

- A licence or name must not be lent, borrowed or brokered. → [No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)](#hs5-prohibition-name_or_licence_lending_ban)
- Nobody may do it ("누구든지", or no addressee at all). → [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

Often confused with: [No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)](#hs5-prohibition-name_or_licence_lending_ban), [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

<a id="hs5-prohibition-anti_retaliation_or_discrimination"></a>

### No retaliation or discrimination (`hs5-prohibition/anti_retaliation_or_discrimination`)

Status: provisional (not yet settled)

#### Meaning

A protected person must not be disadvantaged or discriminated against.

Question that decides: Is someone treated worse because of who they are or what they did?

#### Applies

- 통합허가대행업자는 제3항에 따른 경비부담을 이유로 통합허가대행기술자에게 불이익을 **주어서는 아니 된다**. (환경오염시설의 통합관리에 관한 법률 제11조의10제4항)

  An agency firm must not disadvantage staff over sharing expenses.

#### Does not apply

- 예선업자는 다음 각 호의 경우를 제외하고는 예선의 사용 요청을 **거절하여서는 아니 된다**. (선박의 입항 및 출항 등에 관한 법률 제29조제1항)

  Turning down a tug request is refusing a request. gets instead: [No refusing or obstructing (`hs5-prohibition/must_not_refuse_or_obstruct`)](#hs5-prohibition-must_not_refuse_or_obstruct)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition: violated by the one who causes the disadvantage.

It is classed differently when:

- A duty to accept or cooperate, written as a ban. → [No refusing or obstructing (`hs5-prohibition/must_not_refuse_or_obstruct`)](#hs5-prohibition-must_not_refuse_or_obstruct)
- An authority must not perform an official act. → [Limit on official acts (`hs5-prohibition/limit_on_public_power`)](#hs5-prohibition-limit_on_public_power)

Often confused with: [No refusing or obstructing (`hs5-prohibition/must_not_refuse_or_obstruct`)](#hs5-prohibition-must_not_refuse_or_obstruct), [Limit on official acts (`hs5-prohibition/limit_on_public_power`)](#hs5-prohibition-limit_on_public_power)

<a id="hs5-prohibition-must_not_refuse_or_obstruct"></a>

### No refusing or obstructing (`hs5-prohibition/must_not_refuse_or_obstruct`)

Status: provisional (not yet settled)

#### Meaning

A duty to accept or cooperate, written as a ban.

Question that decides: Is it really a duty to let something happen?

#### Applies

- 이 경우 누구든지 정당한 사유 없이 출입 또는 조사를 거부ㆍ방해 또는 **회피하여서는 아니 된다**. (가축전염병 예방법 제6조의2제3항)

  Nobody may refuse or obstruct entry or inspection without good reason.

#### Does not apply

- 누구든지 선박의 항해 및 정박 중에 다음 각 호의 물질을 선박 안에서 **소각하여서는 아니 된다**. (해양환경관리법 제46조제1항)

  Burning materials is a plain act. gets instead: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition.

It is classed differently when:

- Nobody may do it ("누구든지", or no addressee at all). → [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

Often confused with: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

<a id="hs5-prohibition-ban_on_letting_another_act"></a>

### No making another do it (`hs5-prohibition/ban_on_letting_another_act`)

Status: provisional (not yet settled)

#### Meaning

The addressee must not let or make another person do something.

Question that decides: Is the act another person's, with the duty on the one in charge?

#### Applies

- 영업자는 특별한 사유가 없는 한 식품위생교육을 받지 아니한 자를 그 영업에 종사하게 **하여서는 아니 된다**. (식품위생법 제41조제5항)

  A business must not have an untrained person do its work.

#### Does not apply

- 감리법인은 다른 자에게 자기의 명칭을 사용하여 정보시스템 감리를 하도록 **하여서는 아니 된다**. (전자정부법 제59조제3항)

  It is about letting another use one's name. gets instead: [No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)](#hs5-prohibition-name_or_licence_lending_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition: violated by the one in control, not the person made to act.

It is classed differently when:

- A licence or name must not be lent, borrowed or brokered. → [No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)](#hs5-prohibition-name_or_licence_lending_ban)
- A named person or business must not do an act of its own. → [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

Often confused with: [No lending of licence or name (`hs5-prohibition/name_or_licence_lending_ban`)](#hs5-prohibition-name_or_licence_lending_ban), [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

<a id="hs5-prohibition-limit_on_public_power"></a>

### Limit on official acts (`hs5-prohibition/limit_on_public_power`)

Status: provisional (not yet settled)

#### Meaning

An authority must not perform an official act.

Question that decides: Is it the use of an office's power that is forbidden?

#### Applies

- 청장등은 보호외국인에 대한 촬영을 **허가하여서는 아니 된다**. (외국인보호규칙 제52조제4항)

  The head of the facility must not permit filming of detainees.

#### Does not apply

- 신용카드업자는 다음 각 호의 방법으로 신용카드회원을 **모집하여서는 아니 된다**. (여신전문금융업법 제14조제4항)

  A company's own conduct. gets instead: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

A prohibition addressed to a public body, which can violate it.

It is classed differently when:

- A named person or business must not do an act of its own. → [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

Often confused with: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

<a id="hs5-prohibition-status_holder_conduct_ban"></a>

### Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)

Status: provisional (not yet settled)

#### Meaning

A named person or business must not do an act of its own.

Question that decides: Is a particular kind of person named as the one who must not?

#### Applies

- 제1항에도 불구하고 제조업자는 다음 각 호의 제품을 제조 또는 **수출입해서는 아니 된다**. (생활주변방사선 안전관리법 제15조제2항)

  A manufacturer must not make or trade the listed products.

#### Does not apply

- 누구든지 다음 각 호의 어느 하나에 해당하는 수도용 자재나 제품을 **제조ㆍ수입ㆍ공급ㆍ판매하여서는 아니 된다**. (수도법 제14조제2항)

  It is addressed to anyone. gets instead: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition: violated by the actor named.

It is classed differently when:

- Nobody may do it ("누구든지", or no addressee at all). → [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

Often confused with: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

<a id="hs5-prohibition-universal_conduct_ban"></a>

### Ban on everyone (`hs5-prohibition/universal_conduct_ban`)

Status: provisional (not yet settled)

#### Meaning

Nobody may do it ("누구든지", or no addressee at all).

Question that decides: Is it addressed to anyone at all?

#### Applies

- 누구든지 전사자의 유해 또는 유품을 훼손하거나 임의로 **처리하여서는 아니 된다**. (6ㆍ25 전사자유해의 발굴 등에 관한 법률 제8조제1항)

  No one may damage the remains of the war dead.

#### Does not apply

- 소속군인등은 임무를 수행할 때 다음 각 호의 행위를 **해서는 안 된다**. (국방방첩본부령 제2조제2항)

  Only service members are addressed. gets instead: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

#### Resulting classification

- Reading: [Prohibition (`prohibition`)](#prohibition)
- Formal kind: `prohibition`
- Can be violated: yes

Prohibition: anyone who does it violates it.

It is classed differently when:

- A named person or business must not do an act of its own. → [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

Often confused with: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

<a id="hs5-prohibition-other"></a>

### Other prohibition (`hs5-prohibition/other`)

Status: provisional (not yet settled)

#### Meaning

A prohibition that fits none of the others.

Question that decides: Does no other prohibition label fit?

#### Applies

No line in the labelled set was given this label.

#### Does not apply

- 사업주는 기계ㆍ기구 또는 설비에 설치한 방호장치를 해체하거나 사용을 **정지해서는 아니 된다**. (산업안전보건기준에 관한 규칙 제93조제1항)

  An employer's ban fits an existing label. gets instead: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A named person or business must not do an act of its own. → [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

Often confused with: [Ban on a particular actor (`hs5-prohibition/status_holder_conduct_ban`)](#hs5-prohibition-status_holder_conduct_ban)

<a id="hs5-prohibition-not_this_modality"></a>

### Not a prohibition (`hs5-prohibition/not_this_modality`)

Status: provisional (not yet settled)

#### Meaning

The line is not a prohibition.

Question that decides: Is it in fact a finding or a description?

#### Applies

- 사건관계인의 진술이나 수사심의신청서에 따라 수사심의를 신청한 사건에서 피의자의 혐의가 인정되지 않거나 **죄가 안 되거나** 공소권이 없는 것이 명백하여 수사심의조사를 진행할 필요가 없다고 판단되는 경우 (중대범죄수사청 조직 및 운영에 관한 법률 시행령 제22조제5항제3호)

  "The act is not a crime" is a finding, not a ban.

#### Does not apply

- 누구든지 전사자의 유해 또는 유품을 훼손하거나 임의로 **처리하여서는 아니 된다**. (6ㆍ25 전사자유해의 발굴 등에 관한 법률 제8조제1항)

  A real ban. gets instead: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- Nobody may do it ("누구든지", or no addressee at all). → [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

Often confused with: [Ban on everyone (`hs5-prohibition/universal_conduct_ban`)](#hs5-prohibition-universal_conduct_ban)

<a id="hs5-prohibition-unclear"></a>

### Cannot be read (`hs5-prohibition/unclear`)

Status: provisional (not yet settled)

#### Meaning

A table cell that cannot be read.

Question that decides: Is there no readable sentence?

#### Applies

The lines given this label are cells of drawn tables that cannot usefully be quoted.

#### Does not apply

- 회수압력용기는 수용량이 3천 리터를 **초과해서는 안 된다**. (위험물 선박운송 및 저장규칙 제6조제8항)

  A full sentence. gets instead: [Cap on a number (`hs5-prohibition/numeric_cap`)](#hs5-prohibition-numeric_cap)

#### Resulting classification

- Reading: none
- Formal kind: none
- Can be violated: depends

No reading.

It is classed differently when:

- A quantity must not exceed a limit. → [Cap on a number (`hs5-prohibition/numeric_cap`)](#hs5-prohibition-numeric_cap)

Often confused with: [Cap on a number (`hs5-prohibition/numeric_cap`)](#hs5-prohibition-numeric_cap)
