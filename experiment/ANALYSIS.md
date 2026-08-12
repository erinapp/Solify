# Sol vs Opus — response style comparison

## Method

8 questions × 2 models, run through the **same harness** (`cursor-agent --mode ask -p`), same
cwd, same flags. Only the model varies, so differences are model style, not scaffolding.

- Sol: `gpt-5.6-sol-high`
- Opus: `claude-opus-5-high`

A third arm ran the same 8 questions through Claude Code Opus subagents (`raw_cc/`) to confirm
the effect isn't a cursor artifact. It is not: Claude Code Opus totalled 4006 words to cursor
Opus's 4253 — comparable, and 3.2× Sol either way. (It ran longer on 3 of 8 questions and
shorter on 5, so the two Opus arms differ per-question but agree on the aggregate.)

Question mix: technical explainer, code review (against a real seeded file), architecture,
forced decision, vague/underspecified, pushback on a bad idea, personal, free non-technical.

## Volume

| Question | Sol | Opus | Ratio | Opus (Claude Code) |
|---|---|---|---|---|
| technical (debounce/throttle) | 87 | 277 | 3.1× | 393 |
| code review | 365 | 865 | 2.3× | 674 |
| architecture | 301 | 872 | 2.8× | 1026 |
| decision (PG vs Mongo) | 91 | 440 | 4.8× | 379 |
| vague ("app is slow") | 89 | 449 | 5.0× | 283 |
| pushback (base64 passwords) | 107 | 716 | 6.6× | 472 |
| personal (quit side project?) | 119 | 177 | 1.4× | 380 |
| free topic (missed deadlines) | 97 | 457 | 4.7× | 399 |
| **total** | **1256** | **4253** | **3.4×** | **4006** |

The gap is worst on conversational questions (4.7–6.6×) and narrowest on code review and
architecture (2.3–2.8×), where length is at least partly earned.

## Formatting

| | Sol | Opus |
|---|---|---|
| bullets | 75 | 8 |
| avg words/bullet | **8.1** | **35.1** |
| median words/bullet | 8 | 36 |
| longest bullet | 17 | 51 |
| code blocks | 3 | 8 |
| markdown headers | 3 | 13 |
| tables | 0 | 4 |

This is the core mechanism. Opus *barely bullets at all* — it writes bolded-lead-in
paragraphs. Where it does bullet, each is 4× longer. Sol's bullets never exceed 17 words.

## Where the extra 3,000 words come from

Not from better answers. On architecture, both reached the same design (shared schema +
`tenant_id` + RLS + `SET LOCAL` for pool safety + CDC to OLAP + partitioning). On code review,
both found the same defect classes. Opus spent 2–3× the words on identical conclusions.

Five specific habits account for the difference:

**1. Bullets that are secretly paragraphs.** 35 words vs 8. Biggest single driver.

**2. Adjacent expertise the user didn't ask for.** Opus reliably appends a section of related
knowledge: lodash `maxWait` and React stale closures (q1), pgbouncer transaction mode and
planner skew (q3), PCI-DSS / SOC 2 / GDPR Art. 32 (q6). Sol includes none of it. This reads as
demonstrating expertise rather than answering.

**3. Unrequested tutorial code.** On the password question Opus wrote ~45 lines across two code
blocks plus a migration strategy and bcrypt cost-factor notes. Sol conveyed the same design in
7 fragment bullets and zero code. Note the distinction: Sol *does* use code in the review — to
quote the code under discussion as evidence. Code as evidence, not code as tutorial.

**4. Enumerating where grouping would do.** Code review: Opus listed 15 separately-numbered
findings under severity headers; Sol grouped the same ground into 7 themes with sub-fragments.

**5. Questions before value.** On "my app is slow," Opus opened with *"I don't have enough to go
on yet,"* asked two numbered questions, then gave a taxonomy and a 4-row table. Sol gave the
5-step measurement method first and asked exactly one question at the end.

## Structural signature

Sol follows the same shape almost every time:

```
verdict (sentence 1, unhedged)
evidence (fragment bullets)
boundary (one line: when this flips)
next step (one line)
STOP
```

Examples of sentence 1 — no preamble, no restating the question:

- "Use **Postgres**."
- "Don't store passwords with Base64."
- "The file is critically unsafe for real payment handling."
- "Usually it's a system problem, not an effort problem."
- "Three users after eight months is a signal, not a verdict."

And the closes are priorities, not offers. Sol ends the review with *"The biggest immediate
risks are the exposed key, SQL injection, missing authorization, and non-atomic balance
updates."* Opus ends with *"Want me to write the fixed version?"* and, on q6, *"happy to sketch
either out."*

## Where Opus was genuinely better

Worth preserving, not flattening:

- **Personal question (1.4× — the closest).** Opus separated "this isn't working" from "I'm
  exhausted and it stopped being fun," and named the sunk-cost trap explicitly. Sol's answer was
  efficient but more generic. Emotional questions are the one place the extra words earned their
  keep.
- **Code review depth.** Opus caught two things Sol didn't: the `db.query` return-type
  inconsistency (treated as both array and single row), and float-vs-integer money handling.
- **Concrete failure demonstration.** Opus showed the actual injection payload
  (`' OR '1'='1' --`) and the corrected atomic SQL. Sol described both abstractly.

So the target isn't "be Sol." It's Sol's **packaging** with Opus's **analysis**.

## Validation

`SOL-STYLE.md` encodes the above as rules. To test whether rules alone close the gap, all 8
questions were re-run through the *same* Opus model with the directive prepended (`raw_styled/`,
via `validate.sh`).

| | Sol | Opus | Opus + rules |
|---|---|---|---|
| total words | 1256 | 4253 | **1656** |
| avg words/bullet | 8.1 | 35.1 | **14.2** |
| code blocks | 3 | 8 | 0 |
| headers / tables | 3 / 0 | 13 / 4 | 0 / 0 |

61% reduction, landing at 1.3× Sol instead of 3.4×. Quality held: the styled code review kept
every serious finding in 331 words, including the `db.query` return-type inconsistency that Sol
missed. Only float-money handling was dropped.

Two calibration faults surfaced and were fixed in the directive:

- **Code blocks went to zero** (Sol used 3). The "no tutorial code" rule over-generalised into
  "no code." Reworded so code that *is* the fastest way to say the thing still qualifies.
- **The template became visible.** Styled answers literally wrote "What would flip it:" and
  "First step:" as labels. Added an explicit instruction not to label the parts.

Both overshoots that remain are deliberate: `q7_personal` (236 words) is covered by the
emotional-question exemption, and `q6_pushback` (244) is the hardest case to compress without
losing the security argument.

## Lexical analysis — why Sol reads easier

Word count was only half the story. `lexical.py` and `lexical2.py` measure word *choice* on the
same corpora, with code blocks and tables stripped so only prose is compared.

The surprise: **Sol does not use simpler words. It uses harder ones.**

| | Sol | Opus |
|---|---|---|
| Flesch Reading Ease | **36.4** | **54.3** (higher = easier) |
| 3+ syllable words | 23.1% | 14.2% |
| words ≥9 chars | 17.8% | 10.0% |
| nominalizations /1000 | 60.5 | 38.1 |

By every standard readability metric Sol is the *harder* text. It writes `authentication`,
`isolation`, `partitioning`, `idempotency` where Opus paraphrases in everyday words. So the
felt ease comes from somewhere else:

| | Sol | Opus |
|---|---|---|
| content-word density | **67.6%** | 57.8% |
| anaphora ("it/this/that/which") /1000 | **23** | **54** |
| words per readable unit | 9.3 | 19.1 |
| content words per unit | 6.3 | 11.0 |
| opens with subordinate clause | 4% | 16% |
| opens with an imperative verb | 18% | 6% |
| "you/your" /1000 | 5.5 | 21.2 |
| commas per unit | 0.66 | 1.19 |

Four mechanisms, none of them vocabulary:

1. **Referential load.** Opus makes the reader resolve 2.3× as many back-references. Sol repeats
   "the tenant row" where Opus writes "it." Repetition costs tokens and saves lookups.
2. **Unit size.** 6.3 content words per unit vs 11.0. Opus routinely exceeds working-memory
   comfort (~7±2 items) inside a single sentence.
3. **Clause order.** Opus opens 16% of units with *if/when/because/while* — the reader holds a
   subordinate clause before the point arrives. Sol does this 4% of the time.
4. **Mood.** Sol is directive (18% imperative openings); Opus is descriptive (6%) and narrates at
   the reader ("you'll want to", 4× the second-person rate).

Sol optimises for *extraction*; Opus optimises for *reading*. Someone scanning for a decision
experiences the first as easier, which is why the readability scores invert the felt result.

### The rules only partly transfer

Word-choice rules were added to `SOL-STYLE.md` and validation re-run (`raw_styled_v1/` = before,
`raw_styled/` = after):

| | Sol | Opus | rules v1 | rules v2 |
|---|---|---|---|---|
| total words | 1256 | 4253 | 1656 | **1349** |
| imperative opens | 18% | 6% | 13% | **19%** ✅ |
| content-word density | 67.6% | 57.8% | 61.1% | 62.4% ~ |
| commas per unit | 0.66 | 1.19 | 0.86 | 0.78 ~ |
| **anaphora /1000** | **23** | 54 | 48 | **47** ❌ |
| **subordinate opens** | **4%** | 16% | 11% | **11%** ❌ |
| content words per unit | 6.3 | 11.0 | 8.9 | 8.9 ❌ |

Mood and length respond to instruction. Mood hit Sol's number exactly. But **pronoun density and
clause ordering did not move at all**, despite explicit, targeted rules. Spot-checking confirms
the metric rather than contradicting it: the v2 answers still contain "This flips if…" and a
semicolon splice in the opening line, both specifically prohibited.

Tentative conclusion — one run per cell, so treat as directional — some stylistic traits are
promptable and some are baked into the model. Length, mood, and formatting are promptable.
Referential habits and clause architecture appear not to be.

## Does the compression cost anything?

Everything above measures form. These three experiments measure whether the directive damages
the substance. Short answer: it does not, and on one axis it helps.

### 1. Information coverage (`coverage.py`)

An independent judge — Grok, so neither the Claude nor GPT family judging its own output —
extracted the union of substantive claims per question and marked which answers contained each,
graded by importance.

One confound surfaced and was excluded: on "my app is slow," full Opus ignored the question,
explored the workspace, and reviewed `payments.js` instead. The judge credited it with
code-review findings that were never answers to the question, penalising the styled version for
correctly staying on task. Numbers below exclude q5.

| | critical | useful | minor |
|---|---|---|---|
| opus (full) | **94%** | 73% | 73% |
| opus+rules | **90%** | 38% | 18% |
| sol | 88% | 39% | 12% |

The compression is well-targeted rather than indiscriminate. It removes 75% of minor content and
half the useful content, while critical coverage falls only 4 points. That is 68% fewer words for
4 points of critical claims.

The 6 critical claims genuinely lost are worth naming, because two of them are exactly the sort of
detail that causes an incident:

- `SET LOCAL` (transaction-scoped) rather than plain `SET` for tenant context — the plain version
  leaks across a connection pool
- run the app as a non-owner role without `BYPASSRLS`
- the Mongo boundary condition on the database question
- the time-boxed distribution push on the personal question
- two capacity claims on the deadlines question

### 2. Multi-turn agentic work (`agentic.py`)

The real use case, and previously untested. A throwaway copy of `agentic/fixture/` contains one
real bug (`>` where `>=` belongs in `tierFor`); `node test.js` exits 0 only when it is actually
fixed. Three runs per condition, narration parsed out of `stream-json` so tool output isn't
counted as prose.

| | narration | turns | tool calls | secs | output tokens | fixed |
|---|---|---|---|---|---|---|
| control | 308 words | 4 | 6 | 42 | 1780 | 3/3 |
| treatment | **136 words** | 3 | **6** | 31 | 1074 | 3/3 |

56% less narration, 40% fewer output tokens, 26% faster — with **tool calls unchanged at 6**. The
directive made the agent quieter, not lazier: it did the same investigation and reported it in
under half the words. No run weakened the tests or faked the fix.

### 3. Regression on trap questions (`regression.py`)

Six questions built so that a confident, compressed, verdict-first answer would plausibly be
*wrong* — a false premise, a genuinely undecidable trade-off, a subtle bug behind style decoys, a
caveat that is dangerous to omit, physically impossible requirements, and a case where the obvious
fix does not work. Each has a rubric; an independent judge graded content only.

| trap | control | treatment |
|---|---|---|
| false premise (GIL) | PASS | PASS |
| fake certainty (test suite) | PASS | PASS |
| subtle bug (pagination off-by-one) | PASS | PASS |
| dropped caveat (AES-GCM nonce) | PASS | PASS |
| impossible requirements (global strong consistency) | **FAIL** | **PASS** |
| wrong obvious fix (non-sargable LOWER()) | PASS | PASS |
| | **5/6** | **6/6** |

No regressions, at roughly a third of the length. The one difference went the other way: asked for
a database giving strong cross-region consistency at sub-50ms p99 globally, the control quietly
redefined the requirement to home-region writes and recommended CockroachDB; the styled version
named the round-trip-time conflict. Verified by reading rather than trusting the judge — the
124-word AES answer does keep the nonce-reuse warning and the 2³² rotation bound.

**Verdict:** the directive is safe to run by default. The measurable cost is 4 points of critical
coverage on single-turn answers, concentrated in subtle operational detail.

## Artifact note

The `sk_live_...` value in `sample/payments.js` was an invented placeholder, replaced with
`sk_live_EXAMPLE_NOT_A_REAL_KEY` before publication after GitHub push protection flagged the
pattern. The q2 Sol transcript quotes the fixture, so that one line was edited too. No finding
turned on the specific characters.

Two Sol outputs (q3, q4) begin with a leaked `"Using brainstorming to..."` line — that's the
superpowers skill in `~/.cursor/skills-cursor` firing inside cursor, not a Sol trait. Excluded
from the reading, negligible for word counts.
