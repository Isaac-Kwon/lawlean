# Open coding: the senses of one modality (HS3, first pass)

You get one JSONL file of about 300 lines. Every line is one clause-final predicate of a sentence of Korean statute text, all of
the same modality (the field `modality`: prohibition, obligation, may, negation, deeming, presumption, declarative or amendment). The
modality comes from a script that matches the ending of the clause ("하여야 한다" -> obligation, "할 수 있다" -> may, "로 본다" ->
deeming, no modal ending -> declarative). The script knows the surface ending only. Your job is to say which different things
this ending does in the sentences of the file, before anyone fixes a label set.

Fields: `pid`, `uid`, `law`, `kind` (법률/시행령/시행규칙/...), `force` (in_force or not_yet_in_force), `article`, `modality`, `sentence`,
`clause` (the clause the script cut out, may be rewritten at the end), `attached` (the verb in dictionary form that the ending
attaches to; `(none)` when the script found none), `object` and `subject` (found by particles: may be empty or wrong), `condition`
(head condition, may be empty or wrong), `proviso` (the hit stands after 다만), `group` (modality and attached verb), `role`
(assertion: the last clause of the sentence; coordinated: an earlier clause joined by 하며, 하고, 하거나 ... as a rule-level coordination; condition: an earlier clause that states a condition, the sentence goes on with a 경우/때/자 phrase), `form` (the matched ending), `negated` (a +not form such as 아니할 수 있다: `attached` stays the positive verb), `joiner` (the connective that followed a non-final clause), `attached_quality` (ok or suspicious: a suspicious `attached` is a script artifact such as a time or number plus 하다).

Do not decide whether a rule is good or valid. Findings are review candidates; legal discretion and interpretation may make a
reading valid. Read all lines first, then propose senses. Do not copy the label set of any other study: derive the senses from the lines.

## What to propose
The distinct senses the modality has in this file, as legal acts, not as grammar. Examples of the kind of distinction meant (not a
list to use): whether a "수 있다" grants a competence to a body, a freedom or permission to a person, a discretion that the body may
exercise or not, or only states a possibility; whether an obligation is a duty of a person, a duty of the State or a body, a
procedural step, or a standard of how something is done; whether a declarative clause defines a term, states a fact or status,
lists contents, delegates to a decree, or is something else. Split a sense when the deciding cues differ or when a later reader
would need to treat the two differently; merge when only the subject matter differs. Aim for 4 to 10 senses; one `other` for what
fits nowhere (with what you saw in it) and one `unclear` if some lines cannot be read.

## Output
One JSON object, nothing else:
`{"modality": "<modality>", "n_lines": <lines read>, "senses": [ {"name": "<short snake_case name>", "definition": "<one or two sentences>", "cues": ["<deciding cue: a word, particle, verb class, subject type, position in the sentence>", ...], "examples": ["<pid>", "<pid>"], "share": <rough share of the lines as a number between 0 and 1>, "by_verb": "<which attached verbs or verb classes carry it>"} , ...], "notes": "<at most 80 words: where the script's modality or the attached verb misleads, groups that split across senses, lines the script cut wrongly>"}`

`examples` are 2 pids per sense, chosen as clear cases; give pids, do not quote the sentence. Do not quote more than a few words of
any sentence anywhere. Shares should add up to about 1. Say in `notes` how sure you are that the senses are stable if the file were
three times as long.
