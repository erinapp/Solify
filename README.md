# Solify

**A measured method for building an agent skill — not a hand-written style guide.**

Most prompt and style guides are written from intuition. Someone notices Claude is verbose,
writes "be concise," ships it, and moves on. Nothing is measured, so nothing is known: not
whether the rules changed anything, not what they cost, not which ones did the work and which
were decoration.

Solify inverts that. Pick a target whose output you prefer, run a controlled comparison against
it, measure what actually differs, write rules against the measurements, re-run and check
whether the numbers moved — then test whether the change broke anything.

The concrete output is a Claude Code skill that makes Opus write like GPT-5.6 Sol. **The method
is the transferable part**, and it applies to any behaviour you can observe and measure.

It also produced three findings that intuition would have gotten wrong:

- Sol uses **harder** words than Opus, not simpler ones — the ease comes from elsewhere
- Two explicitly-written rules moved their target metric by **zero**
- The compressed answers scored **better** on correctness traps, not worse

> **The proof is in the pudding.** This README is **2289 words**. Here it is again under its own
> rules — [**README-sol.md**](README-sol.md) — at **686 words**. A 70% cut, every number and
> claim intact. Read both and judge whether anything was lost.

**Result:** the directive cuts Opus from 4253 words to 1349 across 8 benchmark questions — a 68%
reduction, landing within 7% of Sol. Independently judged, it retains 90% of critical claims
(vs 94% uncompressed), scores 6/6 on trap questions designed to punish over-compression, and
halves narration in agentic sessions without reducing tool use.

Scope: Opus only. Fable and Sonnet were not tested, and the directive is untested on them.

## Contents

| Path | What |
|---|---|
| `SOL-STYLE.md` | **The deliverable.** Editable master copy of the style rules. |
| `README-sol.md` | This README under its own rules — the demonstration. |
| — | Installed copy: `~/.claude/skills/sol/SKILL.md` (invoke with `/sol`). |
| `experiment/ANALYSIS.md` | Full findings, data tables, validation results. |
| `experiment/questions/` | The 8 benchmark questions. |
| `experiment/sample/payments.js` | Seeded vulnerable file for the code-review question. |
| `experiment/run.sh` | Runs all questions × models through cursor-agent. |
| `experiment/validate.sh` | Re-runs Opus *with* the directive, for measuring. |
| `experiment/raw/` | 16 transcripts — Sol and Opus, same harness. |
| `experiment/raw_cc/` | 8 transcripts — Opus via Claude Code, confounder check. |
| `experiment/raw_styled/` | 8 transcripts — Opus + directive (current). |
| `experiment/raw_styled_v1/` | 8 transcripts — directive before word-choice rules. |
| `experiment/lexical.py`, `lexical2.py` | Word-choice analysis: readability, density, anaphora. |
| `experiment/coverage.py` | Judged claim coverage — what compression drops. |
| `experiment/regression.py` | 6 trap questions + rubrics; grades correctness, not length. |
| `experiment/agentic.py` | Multi-turn bug-fix task, 3 reps per condition. |
| `experiment/traps/` | Trap fixtures and their control/treatment transcripts. |
| `experiment/agentic/fixture/` | Two-file repo with one real bug; `node test.js` is the oracle. |
| `experiment/judge/` | Cached judge verdicts (JSON). |

## Installing

Installed as a skill at `~/.claude/skills/sol/SKILL.md`. Type `/sol` in any Claude Code session
and it applies for the rest of that conversation.

> Output styles (`/output-style`) were removed in Claude Code 2.x — skills and agents replaced
> them. Verified absent in 2.1.221.

Other options, if you want it on without asking:

| Want | Do |
|---|---|
| On demand, mid-conversation | `/sol` — the installed default |
| Always on, every project | append `SOL-STYLE.md` to `~/.claude/CLAUDE.md` |
| Always on, this project only | append to `./CLAUDE.md` |
| One session | `claude --append-system-prompt "$(cat SOL-STYLE.md)"` |
| A dedicated persona | `~/.claude/agents/sol.md`, then `claude --agent sol` |

Note it overlaps with the `plainspeak` skill, which covers tone (no filler, no hedging). Sol
covers structure and length budgets. Running both is redundant but not contradictory.

## The method

Seven steps. Each one produced a finding that changed the rules — which is the argument for
doing it this way rather than writing the guide from intuition.

**1. Pick a target you can actually run.** GPT-5.6 Sol, reachable through the same CLI as Opus,
so both could be driven identically. A target you can only describe is a target you can't
measure against.

**2. Control the harness.** Same CLI, same flags, same cwd, same prompt text —
`cursor-agent --mode ask -p` — so the model is the only variable. Then a third arm through
Claude Code subagents to rule out a cursor artifact. Both Opus arms landed at ~3.2–3.4× Sol, so
the effect is the model, not the scaffolding.

**3. Build a benchmark that spans the behaviour.** Eight questions covering technical explainer,
code review against real vulnerable code, architecture, forced decision, deliberately vague,
pushback on a bad idea, personal, and free non-technical. Style varies by question type; a
benchmark of one kind would have produced one kind of rule.

**4. Measure, don't eyeball.** Word counts first. Then formatting counts, because "too long"
wasn't specific enough to write a rule against. Then a full lexical pass, because word count
turned out to explain only half the difference.

**5. Isolate mechanism, not symptom.** "Opus is verbose" is a symptom. "Opus writes 35-word
bullets where Sol writes 8-word bullets" is a mechanism, and you can write a rule against a
mechanism.

**6. Encode, re-run, compare.** Rules go in `SOL-STYLE.md`; `validate.sh` re-runs the benchmark
with them applied. Keep the previous run so you can tell what a rule change actually did. Two
rules — targeting anaphora density and clause ordering — moved their metrics by zero, which is
only visible because the before-run was kept.

**7. Test for regressions.** Compression that loses correctness is not a win. Three checks:
judged claim coverage, six trap questions built to punish over-compression, and a multi-turn
agentic task with a binary pass/fail oracle.

The loop is the deliverable. Swap the target model and the benchmark, and the same seven steps
build a different skill.

## Findings

Opus used **3.4× more words** than Sol. Worst on conversational questions — pushback 6.6×, vague
5.0×, decision 4.8×. Narrowest on code review and architecture (2.3–2.8×), where length is at
least partly earned.

The extra words don't buy better answers. On architecture both models landed on the identical
design (shared schema, `tenant_id`, RLS, `SET LOCAL` for pool safety, CDC to OLAP). Five habits
account for the difference:

| | Sol | Opus |
|---|---|---|
| avg words per bullet | **8.1** | **35.1** |
| bullets used | 75 | 8 |
| headers / tables | 3 / 0 | 13 / 4 |

1. **Bullets that are secretly paragraphs.** Opus barely bullets at all — it writes
   bolded-lead-in paragraphs. Biggest single driver.
2. **Adjacent expertise nobody asked for.** lodash `maxWait`, pgbouncer transaction mode, GDPR
   Art. 32. Sol includes none of it.
3. **Unrequested tutorial code.** ~45 lines on the password question where Sol used zero.
4. **Enumerating where grouping would do.** 15 numbered findings vs 7 grouped themes.
5. **Questions before value.** Opus opens with "I don't have enough to go on yet"; Sol gives the
   method first and asks one question at the end.

Sol's shape is always **verdict → evidence → boundary → next step**, and it closes with a
priority where Opus closes with "Want me to write the fixed version?"

### Verbosity costs latency

Opus generates *faster* than Sol — 10.1 words/sec vs 6.0 — but takes **2.0× longer wall-clock**
(419s vs 208s across the 8 questions) because it writes 3.4× more. Worst case was the pushback
question at 4.0×: 65s vs 16s. So the directive should roughly halve response time as a side
effect, independent of readability.

### Word choice, not just word count

`lexical.py` / `lexical2.py` compare vocabulary with length controlled. Sol does **not** use
simpler words — it uses harder ones, and still reads easier:

| | Sol | Opus |
|---|---|---|
| Flesch Reading Ease | **36.4** | **54.3** (higher = easier) |
| 3+ syllable words | 23.1% | 14.2% |
| content-word density | **67.6%** | 57.8% |
| anaphora ("it/this/that") /1000 | **23** | **54** |
| content words per unit | 6.3 | 11.0 |
| opens with subordinate clause | 4% | 16% |
| opens with imperative verb | 18% | 6% |

The ease comes from low referential load (half the pronouns to resolve), small self-contained
units, main-clause-first ordering, and directive mood — not from vocabulary. Sol optimises for
*extraction*; Opus optimises for *reading*.

**Not all of it is promptable.** Adding explicit word-choice rules fixed mood (6% → 19%
imperatives, matching Sol) and cut another 300 words, but anaphora density (47 vs Sol's 23) and
subordinate-clause openings (11% vs 4%) did not move at all. See `ANALYSIS.md`.

### Does the compression cost anything?

Three experiments testing substance rather than form. It does not, and on one axis it helps.

**Information coverage** — an independent judge (Grok, so neither contestant's family) extracted
the union of claims per question and marked coverage by importance:

| | critical | useful | minor |
|---|---|---|---|
| opus (full) | **94%** | 73% | 73% |
| opus+rules | **90%** | 38% | 18% |

Well-targeted, not indiscriminate: 75% of trivia gone, half the useful content gone, critical
coverage down only 4 points. Six critical claims were genuinely lost — two of them the kind that
causes incidents (`SET LOCAL` vs `SET` for tenant context; running as a non-`BYPASSRLS` role).

**Multi-turn agentic work** — a real bug-fix task in a fixture repo, 3 runs per condition,
narration parsed out of `stream-json`:

| | narration | tool calls | secs | output tokens | fixed |
|---|---|---|---|---|---|
| control | 308 words | 6 | 42 | 1780 | 3/3 |
| treatment | **136 words** | **6** | 31 | 1074 | 3/3 |

Tool calls unchanged — the directive made the agent quieter, not lazier. No run weakened the
tests or faked the fix.

**Regression traps** — six questions where a confident compressed answer would plausibly be
wrong (false premise, undecidable trade-off, subtle bug behind decoys, dangerous-to-omit caveat,
impossible requirements, wrong obvious fix). Control 5/6, treatment **6/6**, at a third of the
length. The one difference favoured the directive: the control quietly redefined an impossible
requirement instead of naming the conflict.

## Reproducing

Requires `cursor-agent` on `PATH` and a Cursor account with access to both models.

```bash
./experiment/run.sh        # baseline: Sol vs Opus, ~5 min
./experiment/validate.sh   # Opus + SOL-STYLE.md, ~3 min
python3 experiment/coverage.py     # claim coverage vs full Opus (judged)
python3 experiment/regression.py   # 6 trap questions, correctness not length
python3 experiment/agentic.py      # multi-turn bug-fix task, 3 reps/condition
```

`coverage.py` and `regression.py` cache judge verdicts, so re-runs are cheap. `agentic.py`
always runs fresh in throwaway copies of `agentic/fixture/`.

Then measure:

```bash
cd experiment
echo "sol         $(cat raw/q*__sol.txt   | wc -w | tr -d ' ')"
echo "opus        $(cat raw/q*__opus.txt  | wc -w | tr -d ' ')"
echo "opus+rules  $(cat raw_styled/q*.txt | wc -w | tr -d ' ')"

cat raw_styled/q*.txt | grep -E '^\s*([-*]|[0-9]+\.)\s' \
  | awk '{s+=NF-1; c++} END {printf "avg words/bullet: %.1f\n", s/c}'
```

For word choice rather than word count:

```bash
python3 lexical.py    # readability, syllables, nominalizations, hedges, distinctive vocab
python3 lexical2.py   # content density, anaphora, unit size, clause order, mood
```

Both read the corpora directly from `raw/` and `raw_styled/`, strip code blocks and tables so
only prose is compared, and normalise per 1000 words so the unequal corpus sizes don't skew it.

The loop is the point: edit `SOL-STYLE.md`, re-run `validate.sh`, then re-run the lexical scripts.
Tune the rules against evidence rather than impressions. Keep the previous run (as
`raw_styled_v1/`) so you can tell whether a rule change actually moved anything — two of them
didn't.

## Known limits

- **Agentic test is one task.** The multi-turn check uses a single small bug-fix on a two-file
  fixture. It shows narration halves while tool use holds, but a one-character fix is not a
  refactor or a debugging slog.
- **Judged coverage is one judge.** Claim extraction and rubric grading both come from a single
  Grok pass. One judge output needed JSON repair, and one question (q5) had to be excluded after
  the control answered off-task — the judge did not notice that on its own.
- **One sample per cell.** No repeated runs, so per-question numbers carry sampling noise. The
  aggregate 3.4× is large enough to survive it; individual ratios are indicative.
- **Word count is a proxy.** It captures the complaint but not answer quality. Quality was
  checked by reading, not measured. The lexical pass adds a second axis but still measures form,
  not correctness.
- **Two traits resisted instruction.** Anaphora density and clause ordering did not respond to
  explicit rules. One run per cell, so directional rather than conclusive — but if it holds, some
  of the gap is not reachable by prompting.
- **Sol isn't strictly better.** On the personal question Opus won — it separated "this isn't
  working" from "I'm burned out," which Sol flattened. Opus also caught two code-review defects
  Sol missed. The target is Sol's packaging with Opus's analysis, not Sol imitation.
- **The Stripe key was redacted for publication.** `experiment/sample/payments.js` originally
  held an invented but realistic-looking `sk_live_...` value, which GitHub push protection
  blocked. Both the fixture and the one transcript quoting it now read
  `sk_live_EXAMPLE_NOT_A_REAL_KEY`. No key was ever real, and no finding depended on the
  specific characters — but the archived transcript was edited, so it is flagged here.
- Two Sol transcripts (`q3`, `q4`) open with a leaked `"Using brainstorming to..."` line — that's
  the superpowers skill in `~/.cursor/skills-cursor`, not a Sol trait.
