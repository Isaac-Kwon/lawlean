# Purpose

[한국어](purpose.ko.md)

Lawlean writes Korean statutes as formal statements in Lean 4 and links them to each other and to their source text.

## Goals

1. **Fun.** It is enjoyable to see how far the sentences of a statute can be turned into something a machine can check.
2. **Basic research on formalizing natural language.** Statutes are long, carefully drafted and public. That makes them a demanding test of how ordinary language can be turned into logic, and of where this fails.
3. **Drawing conclusions from formalized law.** Once provisions are formal, one can ask what follows from them for a given set of facts, for example by setting them next to court decisions.
4. **Making Lean better known.** Most people have never seen a proof assistant. Law is a subject close to everyday life, so it is a good place to show what Lean does.
5. **A linked network of statutes for users.** Citations, delegations, definitions and the concepts they share, presented so that a person can follow them from one provision to the next.

## Why aim so high

Formalizing all of the statutes may never be finished. The target is still useful, in the way a large question is useful in basic science: working towards it forces us to build tools. Parsers for Korean legal text, a reference graph, ways to check what a model produced, a Lean vocabulary for legal concepts and viewers for all of these are worth having on their own, even where the final target is out of reach.

## Not an error finder

The pipeline reports places that look inconsistent: a reference to a deleted article, a delegation with no matching rule, two definitions that disagree. These are **review candidates**, not errors. A statute may leave room for discretion on purpose, a provision may be read in a way the rules here do not capture, and the formalization itself may be wrong. Deciding what a candidate means is work for a person, and finally for the institutions that interpret the law.

How far the results can be trusted is discussed in [evaluation.md](evaluation.md).
