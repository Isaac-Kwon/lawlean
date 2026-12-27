# SPDX-License-Identifier: Apache-2.0
"""Split statute sentences that carry several predicates into one clause per predicate, and slot each clause.

Isaac (2026-12-10): breaking a sentence with several predicates is the most important step before Lean.
한 문장에 술어가 여럿이면 술어마다 절로 깬다. 깬 절들은 주체·목적어·조건·양태를 나눠 가진다.

decompose(sentence) → list of Clause dicts:
  text       the clause alone, rewritten to end in a plain verb (수집하거나 → 수집한다)
  pred       action key via lawlean.nlp.actions.lemma (신고, 승인받다, 정하다 …)
  mod        modality (obligation/may/prohibition/cannot/negation/deeming/declarative …); a clause without its
             own modality ending takes the one of the last clause it is coordinated with, unless that one is negated
             or the clause stands inside a condition or a modifier (_in_condition)
  conj       how it joins the NEXT clause: and | or | seq (한 후/하여) | last
  shared     which slots were inherited from the sentence or a neighbour (actor, cond, obj, mod)
  frame      rule-based slots (see slot_frame): actor, target, recipient, means, cond, exc, deadline, threshold,
             refs, delegation, sanction, mutatis, definition, alias, deeming
Split points (depth 0 only, never inside ( ) 「 」 “ ”):
  -고/-며 (and), -거나 (or), -ㄴ 후/뒤/다음, -고 나서, -하여/-받아 + predicate (seq).
Not split: postposition-like verbs (위하여, 대하여, 따라, 불구하고, 제외하고 …), copula 이며/이고, and a connective
whose next verb is adnominal (수집하거나 이용하는 개인정보: the coordination modifies a noun).
"X 및/또는 Y하다" and "XㆍY하다" with bare action nouns expand to one clause per noun (및 → and, 또는 → or).
residual(clause) says whether a clause still looks like it holds more than one predicate (reported, not split).
"""
from __future__ import annotations

import re
from typing import Any

from lawlean.nlp.actions import FAMILIES, lemma

_OPEN, _CLOSE = "(「“[<", ")」”]>"

# verbs that work as postpositions / fixed connectives: never a split point
_FIXED = ("위하여", "위해", "대하여", "대해", "관하여", "관해", "의하여", "의해", "인하여", "인해", "통하여", "통해",
          "따라", "따라서", "불구하고", "제외하고", "제외하고는", "포함하고", "포함하여", "비롯하여", "고려하여",
          "감안하여", "참작하여", "갈음하여", "한하여", "한정하여", "준하여", "걸쳐", "대신하여", "아울러", "더불어",
          "말미암아", "대비하여", "응하여", "관련하여", "기초하여", "근거하여", "이용하여", "거쳐", "제외하며")
_SEQ_NEXT = re.compile(r"^\s*(후|뒤|다음|나서)\b")
# connective endings at the end of a word → conj
_CONN = [
    (re.compile(r"(?:하|되|받|두|알리|갖추|거치|따르|정하|내|보|두)?거나,?$"), "or"),
    (re.compile(r"(?<!이)며,?$"), "and"),
    (re.compile(r"(?<![이])고,?$"), "and"),
    (re.compile(r"(?:하여|받아|거쳐서?|두어|갖추어|알려|하여서),?$"), "seq"),
    (re.compile(r"(?:한|된|받은|둔|정한)$"), "seq?"),     # only if followed by 후/뒤/다음
]
_ADNOMINAL = re.compile(r"(하는|한|할|된|되는|될|받은|받는|받을|있는|없는|하던|둔|두는|정한|정하는|알린|갖춘|"
                        r"따른|따르는|거친|아닌|않은|않는)$")
_ADN_OK_NEXT = ("수", "때", "때에는", "경우", "경우에는", "경우를", "후", "뒤", "다음", "것으로", "때까지")
_PREDICATE = re.compile(r"(다|다\.|야|하여야|수|된다|한다|있다|없다|하며|하고|하거나|거나|며|고|서는|해서는|하여서는)$")
# adjectives used as noun modifiers inside a clause ("필요한 조치를 하여야"): never a coordinated verb
_ADJ = {"필요한", "적절한", "적합한", "일정한", "상당한", "중대한", "정당한", "부득이한", "특별한", "다른", "같은", "새로운",
        "모든", "해당하는", "현저한", "명백한", "충분한", "구체적인", "효율적인", "안전한", "공정한", "신속한", "적정한",
        "불가피한", "긴급한", "합리적인", "중요한", "최소한의", "정한", "정하는", "관련된", "관한", "따른"}
_JOSA_WORD = re.compile(r"(을|를|이|가|은|는|에|에게|에서|으로|로|의|와|과|및|또는|도|만|부터|까지|에는|에게는|로서|으로서)$")
_NOT_VERB_GO = re.compile(r"(이고|이며|등이고|등이며|및|또는)$")


def _depths(s: str) -> list[int]:
    d, out = 0, []
    for ch in s:
        if ch in _OPEN:
            d += 1
        out.append(d)
        if ch in _CLOSE:
            d = max(0, d - 1)
    return out


def _words(s: str) -> list[tuple[int, int, str]]:
    return [(m.start(), m.end(), m.group()) for m in re.finditer(r"\S+", s)]


def _first_verb(words: list[tuple[int, int, str]], i: int) -> tuple[str, str] | None:
    """Kind of the first verb-like word after index i: ('adn', w) adnominal before a noun, ('pred', w), or None."""
    args = False      # an argument (object, complement …) between the connective and this verb
    for j in range(i + 1, len(words)):
        w = words[j][2].rstrip(",.")
        nxt = words[j + 1][2].rstrip(",.") if j + 1 < len(words) else ""
        if w in _FIXED or w.endswith(_FIXED) or w in _ADJ:
            continue
        if _ADNOMINAL.search(w) and len(w) >= 3:
            if nxt in _ADN_OK_NEXT or nxt.startswith(("수", "것")):
                return "pred", w
            if args:
                continue      # "하여야 하고 그 목적에 필요한 범위에서 … 수집하여야 한다": modifier inside the next clause
            return "adn", w   # "수집하거나 이용하는 개인정보": the coordination modifies a noun
        if re.search(r"[가-힣](을|를|에게|에서|으로|로|에|와|과)$", w) or (len(w) >= 3 and re.search(r"[가-힣](이|가)$", w)):
            args = True
        if _PREDICATE.search(w) and not _JOSA_WORD.search(w) and not _NOT_VERB_GO.search(w):
            return "pred", w
    return None


_COND = re.compile(r"^(?P<cond>.*?(?:경우에는|경우에도|때에는|때에도|경우|때|한하여|한정하여))[,\s]+", re.S)
_ACTOR = re.compile(r"^(?P<actor>(?:[^\s,]+\s){0,6}?[^\s,]*?[가-힣)」](?<!에)(?<!에서)(?<!로)(?<!으로)(?<!경우에)(?<!때에)(?<!또)(?<!혹)(?<!하)(?<!되)(?<!받)(?<!있)(?<!없)(?<!않)(?:은|는))[,\s]")
# "방해하여서는 아니 된다" / "공개해서는 안 된다": the verb + 서는 of a prohibition ends in 는 too, but it is the predicate, never an actor.
# Decided from what follows: the prohibition tail (아니 / 안 / 못). Nouns in 서 ("확인서는 ...에 따른다") and 에서는 / 로서는 stay actors.
_PROHIB_SEO = re.compile(r"[가-힣](?<!에서)(?<!로서)\s*서는[,\s]?$")
_PROHIB_REST = re.compile(r"^(?:아니|안|않)(?:\s|[되돼된])")
_ACTOR_GA = re.compile(r"^(?P<actor>(?:[^\s,]+\s){0,3}?[^\s,]*?[가-힣)」](?:이|가))[,\s]")
# actor lists: "A와 C는" / "A, B 및 C는" → one clause per actor; "A나 C가" / "A 또는 C는" → any_of (not split)
_LIST_SEP_AND = re.compile(r"(?<=[가-힣])(?:와|과)\s|,\s|\s및\s")
_LIST_SEP_OR = re.compile(r"(?<=[가-힣])(?<!거)(?:이나|나)\s|\s또는\s|\s혹은\s")


def split_actor(actor: str) -> tuple[list[str], str]:
    """'국가와 지방자치단체는' → (['국가', '지방자치단체'], 'all'); '시장 또는 군수는' → ([...], 'any_of');
    anything with modifiers (의/에/관한 …) → ([actor], 'one')."""
    core = re.sub(r"(은|는|이|가)$", "", re.sub(r"\s*\([^()]*\)", "", actor.strip()))
    if re.search(r"(의|에|에서|관한|따른|하는|되는|한|된|할|거나|하고|하며|이|가)\s", core + " ") and not re.fullmatch(r"[^\s]+", core):
        return [core], "one"
    for rx, kind in ((_LIST_SEP_OR, "any_of"), (_LIST_SEP_AND, "all")):
        parts = [p.strip() for p in rx.split(core) if p and p.strip()]
        if len(parts) >= 2 and all(re.fullmatch(r"[가-힣ㆍ·]{2,14}(?:\s[가-힣ㆍ·]{2,10})?", p) for p in parts) \
                and not (kind == "all" and _LIST_SEP_OR.search(core)):
            return parts, kind
    return [core], "one"


_REPORT_NEXT = re.compile(r"\s+(?:의무|및|또는|의\s|대상|절차|방법|체계|사항|기한)")


def _split_points(s: str) -> list[tuple[int, int, str]]:
    """(start, end, conj) of depth-0 split points inside s (end = where the next clause starts)."""
    dep = _depths(s)
    ws = _words(s)
    pts = []
    for i, (a, b, w) in enumerate(ws[:-1]):
        if dep[b - 1] > 0:
            continue
        wc = w.rstrip(",")
        if wc in _FIXED or wc.endswith(_FIXED) or _NOT_VERB_GO.search(wc) or len(wc) < 2:
            continue
        conj = None
        for rx, c in _CONN:
            if rx.search(wc):
                conj = c
                break
        if conj is None:
            continue
        end = b
        if conj == "seq?":
            m = _SEQ_NEXT.match(s[b:])
            if not m:
                continue
            conj, end = "seq", b + m.end()
            i = next(k for k, (x, _, _) in enumerate(ws) if x >= end - 1) - 1 if end < len(s) else i
        elif conj == "and" and _SEQ_NEXT.match(s[b:]) and s[b:].lstrip().startswith("나서"):
            conj, end = "seq", b + _SEQ_NEXT.match(s[b:]).end()
        if conj == "and" and wc.endswith("고") and not re.search(r"(하|되|받|있|없|않|니|두|리|추|르|치|보|내|정하)고$", wc):
            continue  # nouns ending in 고 (보고, 신고, 공고, 경고 …)
        # "보고" is the verb only after what something is seen as ("…로 보고", "…다고 보고"); else it is the report
        if wc == "보고" and not (i and re.search(r"(로|고|게|로서)[,)」]?$", ws[i - 1][2]) and not _REPORT_NEXT.match(s[b:])):
            continue
        if conj == "seq" and wc.endswith(("하여", "받아", "두어", "알려", "갖추어")):
            if s[b:].lstrip().startswith(("야", "서는")):
                continue
        k = _first_verb(ws, i)
        if not k or k[0] != "pred":
            continue  # coordination inside a noun modifier, or nothing follows
        pts.append((a, end, conj))
    return pts


_VERB_STEM = [("하거나", "한다"), ("되거나", "된다"), ("받거나", "받는다"), ("거나", "다"), ("하며", "한다"), ("되며", "된다"),
              ("하고", "한다"), ("되고", "된다"), ("받고", "받는다"), ("하여서", "한다"), ("하여", "한다"),
              ("받아", "받는다"), ("거쳐서", "거친다"), ("거쳐", "거친다"), ("두어", "둔다"), ("알려", "알린다"),
              ("갖추어", "갖춘다"), ("있으며", "있다"), ("있고", "있다"), ("아니하며", "아니한다"), ("아니하고", "아니한다"),
              ("며", "다"), ("고", "다")]
_SEQ_TAIL = re.compile(r"(한|된|받은|둔|정한)\s*(후|뒤|다음)$|고\s*나서$")


def _finalize(c: str) -> str:
    c = c.strip(" ,")
    m = _SEQ_TAIL.search(c)
    if m:
        c = c[: m.start()] + {"한": "한다", "된": "된다", "받은": "받는다", "둔": "둔다", "정한": "정한다"}.get(m.group(1) or "", "다")
        return c + "."
    for a, b in _VERB_STEM:
        if c.endswith(a):
            return c[: -len(a)] + b + "."
    return c if c.endswith(".") else c + "."


_ACTION_NOUNS = {m for mem in FAMILIES.values() for m in mem if " " not in m and not m.endswith("다")}
_NOUN_COORD = re.compile(r"(?P<xs>(?:[가-힣]{2,4}(?:ㆍ|·|\s(?:및|또는|이나|나)\s|,\s))+)(?P<y>[가-힣]{2,4})(?P<tail>(?:하|되|받)[가-힣]*)$")


def _expand_nouns(c: str) -> list[tuple[str, str]]:
    """'수집 또는 이용하여서는 아니 된다' → [('수집하여서는 아니 된다', 'or'), ('이용…', 'last')] when every coordinated
    noun is a bare action noun (known action or ends like one); else [(c, 'last')]."""
    body = c.rstrip(" .")
    ws = body.split(" ")
    # find the verb word: the last word carrying 하/되/받 before modality words
    for vi in range(len(ws) - 1, -1, -1):
        if re.search(r"[가-힣]{2,}(하|되|받)[가-힣]*$", ws[vi]):
            break
    else:
        return [(c, "last")]
    head = " ".join(ws[:vi + 1])
    m = _NOUN_COORD.search(head)
    if not m:
        return [(c, "last")]
    xs = [x for x in re.split(r"ㆍ|·|\s(?:및|또는|이나|나)\s|,\s", m.group("xs")) if x]
    nouns = xs + [m.group("y")]
    dot_only = not re.search(r"\s", m.group("xs"))   # "관리ㆍ감독하여야": one word, always coordinated actions
    if not dot_only and not all(n in _ACTION_NOUNS or n.endswith(("신고", "승인", "허가", "등록", "제출", "수집", "이용", "제공", "처리",
                                                 "파기", "공개", "보관", "변경", "정정", "삭제", "열람", "통지"))
               for n in nouns) or len(nouns) < 2:
        return [(c, "last")]
    conj = "or" if re.search(r"또는|이나|\s나\s", m.group("xs")) else "and"
    pre, post = head[: m.start()], " ".join(ws[vi + 1:])
    out = []
    for k, n in enumerate(nouns):
        out.append(((pre + n + m.group("tail") + (" " + post if post else "")).strip() + ".",
                    conj if k < len(nouns) - 1 else "last"))
    return out


# ---------- slot frame (puzzle pieces; each is a rule, the LLM gets what stays empty or generic) ----------
_RX = {
    "recipient": re.compile(r"([^\s,]+?)(?:에게|에게는|에 대하여)(?=\s)"),
    "target": re.compile(r"([^\s,]+?)(?<![에])(?:을|를)(?=\s)"),
    "means": re.compile(r"([^\s,]+?)(?:으로|로)(?:써)?(?=\s)(?!\s*(?:정한다|정하는|한다|본다))"),
    "deadline": re.compile(r"(\d+\s*(?:일|개월|년|시간|주)\s*(?:이내|안|전까지|이상|이 지난|이 경과한|마다)?|지체 없이|즉시|미리|"
                           r"\d{4}년\s*\d{1,2}월\s*\d{1,2}일(?:까지|부터)?)"),
    "threshold": re.compile(r"(\d[\d,]*\s*(?:만|억)?\s*원|\d+\s*명|100분의\s*\d+|\d+분의\s*\d+|\d+\s*퍼센트|\d+\s*배)"
                            r"(?:\s*(?:이하|이상|미만|초과|이내))?"),
    "refs": re.compile(r"(「[^」]+」(?:\s*제\d+조(?:의\d+)?)?|제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호)?(?:[가-하]목)?|"
                       r"(?:같은 조|같은 항|이 조|이 법)|대통령령|총리령|[가-힣]+부령|[가-힣]+규칙)"),
    # only where the clause's own predicate is "…으로 정한다": "…으로 정하는 바에 따라 …하여야 한다" is a duty
    "delegation": re.compile(r"(대통령령|총리령|[가-힣]*부령|[가-힣]*규칙|조례|고시)(?:으로|로|에서)\s*"
                             r"(?:(?:따로|각각|별도로|함께)\s*)?정(?:한다|함)(?:\s*\([^()]*\))?[\s.]*$"),
    "sanction": re.compile(r"(\d+년\s*이하의\s*징역|[\d,]+만?\s*원\s*이하의\s*(?:벌금|과태료)|징역|벌금|과태료|과징금|이행강제금)"),
    "mutatis": re.compile(r"준용한다|준용된다"),
    "definition": re.compile(r"[“\"]?([^“”\"]+?)[”\"]?(?:이)?란\s.*말한다"),
    "alias": re.compile(r"\(이하\s*(?:이 (?:조|항|장|절)에서\s*)?[“\"]?([^”\")]+?)[”\"]?\s*(?:이)?라\s*한다\)"),
    "deeming": re.compile(r"(?:으로|로)\s*본다|추정한다"),
    "exc": re.compile(r"(다만,|[^\s,]+(?:를|을)?\s*제외하고는|그러하지 아니하다|예외로 한다|[^\s,]+ 경우를 제외하고)"),
}


def slot_frame(c: str) -> dict[str, Any]:
    f: dict[str, Any] = {}
    for k in ("recipient", "target", "means"):
        xs = [x for x in _RX[k].findall(c) if not re.fullmatch(r"제\d+.*|그|이|해당", x)]
        if xs:
            f[k] = xs
    for k in ("deadline", "threshold", "refs", "sanction"):
        xs = _RX[k].findall(c)
        if xs:
            f[k] = sorted(set(xs), key=xs.index)
    for k in ("delegation", "definition", "alias"):
        m = _RX[k].search(c)
        if m:
            f[k] = m.group(1)
    for k in ("mutatis", "deeming", "exc"):
        if _RX[k].search(c):
            f[k] = _RX[k].search(c).group(0) if k == "exc" else True
    return f


def residual(text: str) -> bool:
    """True if a clause still seems to hold several predicates at depth 0 (for the unsplit report)."""
    t = text.rstrip(" .")
    if not re.search(r"다$", t) or _RX["definition"].search(t):
        return False      # enumeration items (…경우, …권리) and definitions are noun phrases
    ws = [w for w in _words(t)]
    dep = _depths(t)
    n = 0
    for a, b, w in ws[:-1]:
        wc = w.rstrip(",")
        if dep[b - 1] or wc in _FIXED or wc.endswith(_FIXED):
            continue
        if re.search(r"(하|되|받)(고|며|거나)$", wc) and not _NOT_VERB_GO.search(wc) and not re.search(r"(신고|보고|공고|경고|광고|등록되고)$", wc):
            n += 1
    return n > 0


# ---------- which earlier clauses must not take the last predicate's modality ----------
# A condition (…한 경우, …할 때, …하면, …더라도) or a relative subject (…한 자는, …한 사람은) that opens in the sentence
_BOUNDARY = re.compile(r"[한은는인된될할을던]\s(?:(?:경우|때)(?:에는|에도|에|는|로서)?|시(?:에는|에|는)|자(?:는|가)|사람(?:은|이))(?=[\s,.])"
                       r"|(?:하|되|으|라|니|리|려|르|치|키|우|주|두|나|내|[가-힣]이)면(?=[\s,])"
                       r"|(?:더라도|하여도|되어도|않아도|없어도|있어도|아니어도)(?=[\s,])")
_OWN_CONDITION = re.compile(r"^(?:(?:특히\s)?(?:필요한|부득이한)\s(?:경우|때)|필요하면)")     # opens a condition of its own after the clause
_AUX_ADNOMINAL = re.compile(r"^있(?:는지|는|던|었던|다는|다고|음을)(?=[\s,.])")      # "보유하고 있는 …": the auxiliary of a modifier
_PAST_OR_STATE = re.compile(r"(?:[였았었했됐렸쳤겼켰왔]으?다|[가-힣](?:이|가)\s아니다)\.?$")      # a fact or a state, not an act


# the first of two main-clause choices: "…경우에는 X는 A를 명하거나, <a condition of its own> … 할 수 있다"
_HEAD = re.compile(r"[한은는인된될할을던진른]\s(?:경우|때)(?:에는|에도|에)[,\s]")          # a condition that is complete
_HEAD_VERB = re.compile(r"([^\s]+(?:하는|되는))\s(?:경우|때)")
_SUBJECT = re.compile(r"(?<![평국증인단])[가-힣](?:이|가)\s")
_RELATIVE_SUBJECT = re.compile(r"[^\s]+(?:이|가)\s(?:[^\s]+\s)?[^\s]*[된한]\s(?:자|사람)")       # "승인이 취소된 자"
_ACT = re.compile(r"(?:[을를]\s(?:[^\s,]+\s){0,2}?[^\s,]*(?:한다|된다)|게 한다)\.?$")            # an act on an object
_NEW_CONDITION = re.compile(r"(?:^|\s)원하(?:는\s|면)|[가-힣](?:이|가)\s[^,]{0,20}?지\s(?:아니할|않을)\s(?:경우|때)"
                            r"|필요한\s경우|있는\s경우에는\s그\s전부")
_PAREN = re.compile(r"\([^()]*\)")


# a predicate of the main clause inside a split piece that goes on after it: "징수하여야 하며, …초과하여"
_JOINED_MODAL = re.compile(r"(?:[아어여해]야\s(?:하며|하고|하거나|하되|되며|되고)|수\s(?:있으며|있고|있거나|있되|없으며|없고)"
                           r"|(?:아니|안)\s(?:되며|되고))(?=[\s,])")
# "… 제적된 사람에 대해서는", "종사하는 농업인[…]": the piece so far modifies a person
_PERSON = re.compile(r"[한된은는할던]\s(?:(?:사람|자)(?:에|은|는|이|가|,|\s)|[가-힣]*업인)")


_SUCH_CASE = re.compile(r"등의\s(?:경우|때)")            # "…하거나 …이 없는 등의 경우에는"


def _joined_class(found: str) -> str:
    return "may" if "있" in found else "cannot" if "없" in found else "prohibition" if found.startswith(("아니", "안")) else "obligation"


def _no_paren(text: str) -> str:
    return _PAREN.sub("", _PAREN.sub("", text))


def _main_choice(parts: list[tuple[str, str]], cond: str, i: int) -> bool:
    """True when clause i is an act of the main clause and the condition after its -거나 is the other choice's own: a
    complete condition stands before the act, no subject between them, and what follows states a new condition (a wish, a
    failure to do something, "필요한 경우", or the verb of the first condition again) or has it only in parentheses."""
    if not _ACT.search(parts[i][0]):
        return False
    before = _no_paren(" ".join([cond] + [t for t, _ in parts[:i + 1]]) + " ")
    heads = list(_HEAD.finditer(before))
    if not heads or _SUBJECT.search(_RELATIVE_SUBJECT.sub("", before[heads[-1].end():])):
        return False
    rest = _no_paren(" ".join(t for t, _ in parts[i + 1:]))
    opened = _BOUNDARY.search(rest)
    if not opened:
        return not re.search(r"[한된은는할]\s날(?:부터|까지|로)", rest)        # "…하거나 …이 면제된 날부터" modifies 날
    if _NEW_CONDITION.search(rest[:opened.end() + 12]):
        return True
    verb = _HEAD_VERB.findall(before[:heads[-1].end()])
    return bool(verb) and bool(re.search(r"(?:^|\s)" + re.escape(verb[-1]) + r"\s(?:경우|때)", rest[:opened.end() + 1]))


def _joined_modality(parts: list[tuple[str, str]], chunk: list[int], i: int) -> str | None:
    """The class of the coordinated predicate that a split piece after clause i holds in its middle ("A하거나 징수하여야
    하며, …초과하여"), when no condition and no person the clause would modify stands before it; else None."""
    for j in range(i + 1, len(parts)):
        if chunk[j] == chunk[i]:
            continue
        later = parts[j][0]
        opened, joined = _BOUNDARY.search(later) or _SUCH_CASE.search(later), _JOINED_MODAL.search(later)
        if joined and (not opened or joined.start() < opened.start()) and not _PERSON.search(later[:joined.start()]):
            return _joined_class(joined.group(0))
        r = lemma(later)
        if opened or (r and r[2] != "declarative"):
            break
    return None


# the next piece is a short purpose: "A하고 B하기 위하여"; for -거나 also "B하기 위한" and "A하거나 B하도록",
# but not "A하거나 B하도록 하여야", where 도록 is a causative and A is a choice of its own
_PURPOSE_WORD = r"(?:(?!이를|이에|이의|그\s|필요|이\s)[^\s,]+\s)"
_PURPOSE_OR = re.compile(r"^" + _PURPOSE_WORD + r"{0,4}?[^\s,]*기\s(?:위하여|위해|위한)(?=[\s,])"
                         r"|^(?:(?![^\s]*[을를]\s)[^\s,]+\s)?[^\s,]*도록(?=[\s,])(?!,?\s*[하한할함해])")
_PURPOSE_AND = re.compile(r"^" + _PURPOSE_WORD + r"{0,2}?[^\s,]*기\s(?:위하여|위해)(?=[\s,])")


def _in_purpose(text: str, later: str, rx: re.Pattern) -> bool:
    m = rx.match(later)
    if not m or _SUBJECT.search(m.group(0)):
        return False
    # "우대하거나 우대하도록 요청": the same verb done oneself or through another is a choice
    again = re.search(r"([^\s]+)하도록$", m.group(0))
    return not (again and text.rstrip(". ").endswith(again.group(1) + "한다"))


# a rule of its own before a later modal: it applies or borrows provisions, fixes a term or a period,
# or says who holds an office ("-고 / -며" pieces, seen here in their finalised "-ㄴ다" form)
_OWN_PROVISION = re.compile(
    r"준용한다\.?$"
    r"|제\d+(?:조|항|호)[^,]*?(?<!하여\s)적용(?:한다|하지\s?아니한다)\.?$"
    r"|(?:임기|기간|기한|위원장|부위원장|간사|의장)(?:은|는)\s[^,]*?로\s?한다\.?$"
    r"|(?:위원장|부위원장|간사|의장)(?:은|는)\s[^,]*?[이가]\s?된다\.?$")


def _in_condition(parts: list[tuple[str, str]], chunk: list[int], i: int, cond: str = "",
                  commas: frozenset[int] = frozenset()) -> bool:
    """True when clause i belongs to a condition or a modifier and not to the last predicate's scope. Only three signs count:
    it is joined by -거나 and a condition or a relative subject opens before the next predicate that has a modality of its
    own; it is coordinated inside a purpose (…하기 위하여); it is the "-고" of "-고 있는"; or it reports a past fact or "…이 아니다" (the "-고 / -며" of a ground)."""
    while i + 1 < len(parts) and chunk[i + 1] == chunk[i]:     # the nouns of one "A 또는 B하고" join as the last one does
        i += 1
    text, conj = parts[i]
    if conj == "and":
        if _PAST_OR_STATE.search(text):
            return True
        if i + 1 >= len(parts):
            return False
        later = parts[i + 1][0]
        return bool(_AUX_ADNOMINAL.match(later)) or chunk[i] not in commas and _in_purpose(parts[i][0], later, _PURPOSE_AND)
    if conj != "or" or _main_choice(parts, cond, i):
        return False
    if i + 1 < len(parts) and _in_purpose(parts[i][0], parts[i + 1][0], _PURPOSE_OR):
        return True
    first = True
    for j in range(i + 1, len(parts)):
        later = parts[j][0]
        if first and _OWN_CONDITION.match(later):
            return False                # "해임하거나, 필요한 경우에는 …": the alternative is stated before the condition
        first = False
        if _BOUNDARY.search(later):
            return True
        r = lemma(later)
        if r and r[2] != "declarative":
            return False
    return False


def decompose(sentence: str) -> list[dict[str, Any]]:
    s = sentence.strip()
    if s.startswith("다만"):
        s = s[2:].lstrip(", ")
    cond = actor = ""
    m = _COND.match(s)
    body = s
    if m and _depths(s)[m.end("cond") - 1] == 0 and len(m.group("cond")) < len(s) - 4 \
            and not re.search(r"[가-힣](며|고|거나),?\s", m.group("cond")):
        cond, body = m.group("cond"), s[m.end():]
    m = _ACTOR.match(body) or _ACTOR_GA.match(body)
    if m and not re.search(r"(경우|때)", m.group("actor")) and not (_PROHIB_SEO.search(m.group("actor")) and _PROHIB_REST.match(body[m.end():])) and not _split_points(m.group("actor") + " 한다"):
        actor, body = m.group("actor"), body[m.end():]
    pts = [] if _RX["definition"].search(s) else _split_points(body)   # "X란 … 말한다": the body is one noun phrase
    raw, cur = [], 0
    commas = frozenset(n for n, (_, end, _) in enumerate(pts) if body[:end].rstrip().endswith(","))
    for a, end, conj in pts:
        raw.append((body[cur:end].strip(" ,"), conj))
        cur = end
        while cur < len(body) and body[cur] in ", ":
            cur += 1
    raw.append((body[cur:].strip(" ,"), "last"))
    parts: list[tuple[str, str]] = []
    rewritten: list[bool] = []      # per part: its ending was written by _finalize, the sentence has a connective there
    chunk: list[int] = []           # per part: the split piece it comes from
    for n_raw, (txt, conj) in enumerate(raw):
        fin = _finalize(txt) if conj != "last" else txt
        ex = _expand_nouns(fin)
        for k, (t, cj) in enumerate(ex):
            parts.append((t, cj if cj != "last" else conj))
            rewritten.append(conj != "last")
            chunk.append(n_raw)
    out = []
    last_mod = None
    lem_last = lemma(parts[-1][0]) if parts else None
    if lem_last:
        last_mod = lem_last[2]
    # a negated ending is never shared backwards: it negates its own verb, and the earlier clauses are mostly conditions or
    # other acts ("감액하거나 지급하지 아니할 수 있다", "익명으로 기부하거나 ... 발급하지 않을 수 있다")
    if last_mod and (last_mod == "negation" or last_mod.endswith("+not")):
        last_mod = None
    prev_obj = ""
    for i, (t, conj) in enumerate(parts):
        r = lemma(t)
        shared = []
        mod = r[2] if r else "?"
        if rewritten[i] and t.rstrip(" .").endswith("않다"):
            mod = "declarative"      # _finalize wrote this 않다 from a connective 않고 / 않거나: no ending of its own
        if mod == "declarative" and i < len(parts) - 1 and last_mod and conj in ("and", "or", "seq"):
            joined = _joined_modality(parts, chunk, i) if conj == "or" else None
            provision = conj == "and" and _OWN_PROVISION.search(
                (f"{actor} " if actor and i == 0 else "") + parts[i][0])
            if joined or (last_mod and last_mod != "declarative" and not provision
                          and not _in_condition(parts, chunk, i, cond, commas)):
                mod = joined or last_mod
                shared.append("mod")
        fr = slot_frame(t)
        if "target" not in fr and prev_obj and conj != "seq" and i > 0:
            fr["target"] = [prev_obj]
            shared.append("obj")
        if fr.get("target"):
            prev_obj = fr["target"][-1]
        if cond:
            fr["cond"] = cond
            shared.append("cond")
        if actor:
            fr["actor"] = actor
            shared.append("actor")
        if i == 0:
            fr.update({k: v for k, v in slot_frame(cond + " " + actor).items() if k not in fr and k not in ("target",)})
        out.append({"text": t, "pred": r[0] if r else "", "lemma": r[1] if r else "", "mod": mod, "conj": conj,
                    "shared": shared, "frame": fr, "residual": residual(t)})
    if actor:
        actors, kind = split_actor(actor)
        if kind == "all":       # A와 C는 B를 한다 → A는 B를 한다 ∧ C는 B를 한다
            fan = []
            for a in actors:
                for c in out:
                    c2 = {**c, "frame": {**c["frame"], "actor": a}, "shared": c["shared"] + ["actor_list"]}
                    fan.append(c2)
            out = fan
        else:
            for c in out:
                c["frame"]["actor"] = actors[0] if kind == "one" else actors
                if kind == "any_of":    # A나 C가 B를 한다: one norm, actor set; meaning depends on modality → review
                    c["frame"]["actor_kind"] = "any_of"
                    c["review"] = "any_of_actor:" + c["mod"]
    return out
