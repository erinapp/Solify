# Solify, in Sol style

This file is the [main README](README.md) rewritten under the rules it documents. Same content,
same claims, same numbers.

---

Solify is a measured method for building an agent skill, not a hand-written style guide.

Write rules from measurement rather than intuition. Pick a target model, control the harness,
measure what differs, encode it, re-run, then test for regressions. The output here is a Claude
Code skill that makes Opus write like GPT-5.6 Sol — 68% fewer words, same conclusions. The
method transfers to any behaviour you can observe.

Three findings intuition would have gotten wrong:

- Sol uses harder words than Opus, not simpler ones
- Two explicitly written rules moved their metric by zero
- Compressed answers scored better on correctness traps, not worse

## Method

Seven steps. Each one changed the rules.

1. Pick a target you can run — Sol, same CLI as Opus
2. Control the harness — only the model varies; a third arm rules out artifacts
3. Span the behaviour — eight question types, style varies by type
4. Measure, don't eyeball — word counts, then formatting, then lexical
5. Isolate mechanism, not symptom — "35-word bullets", not "verbose"
6. Encode, re-run, compare — keep the prior run to see what moved
7. Test regressions — claim coverage, trap questions, agentic oracle

Swap the target and the benchmark; the same seven steps build a different skill.

## Result

Eight benchmark questions, one harness, judged by Grok — independent of both model families.

| | words | critical claims kept |
|---|---|---|
| Opus | 4253 | 94% |
| Opus + `/sol` | **1349** | **90%** |
| Sol | 1256 | 88% |

Opus also runs 2.0× longer wall-clock, because it generates faster but writes more.

## Install

Installed at `~/.claude/skills/sol/SKILL.md`. Type `/sol`; it holds for the conversation.

- Always on — append `SOL-STYLE.md` to `~/.claude/CLAUDE.md`
- One session — `claude --append-system-prompt "$(cat SOL-STYLE.md)"`
- Output styles were removed in Claude Code 2.x; use skills

## What drives the gap

Opus writes 35-word bullets. Sol writes 8-word bullets. That is most of it.

The rest:

- Adjacent expertise nobody asked for — GDPR, pgbouncer, lodash internals
- Tutorial code — 45 lines where Sol wrote zero
- Fifteen numbered findings where seven grouped themes suffice
- Clarifying questions asked before delivering any value
- Closing offers instead of priorities

## Why Sol reads easier

Not vocabulary. Sol uses *harder* words — 23% polysyllabic against 14%, and a worse Flesch score.

| | Sol | Opus |
|---|---|---|
| content-word density | 67.6% | 57.8% |
| anaphora per 1000 words | 23 | 54 |
| content words per sentence | 6.3 | 11.0 |
| subordinate-clause openings | 4% | 16% |
| imperative openings | 18% | 6% |

Opus makes the reader resolve twice as many back-references, and holds clauses open before the
point arrives. Sol optimises for extraction. Opus optimises for reading.

Two traits resisted every explicit rule: anaphora density and clause ordering. Length, mood, and
formatting all responded.

## Safety

Compression does not degrade the answers.

- Trap questions built to punish over-compression: control 5/6, treatment 6/6
- Agentic bug fix: narration halved, tool calls unchanged at 6, 3/3 correct
- Critical claims retained 90%, against 94% uncompressed

Six critical claims were lost across eight questions. Two matter: `SET LOCAL` rather than `SET`
for tenant context, and running Postgres as a non-`BYPASSRLS` role.

## Reproduce

Requires `cursor-agent` and a Cursor account with access to both models.

```bash
./experiment/run.sh                 # Sol vs Opus baseline
./experiment/validate.sh            # Opus + directive
python3 experiment/coverage.py      # judged claim coverage
python3 experiment/regression.py    # 6 traps, correctness not length
python3 experiment/agentic.py       # multi-turn bug fix, 3 reps
```

Edit `SOL-STYLE.md`, re-run, compare. Keep the prior run to see whether a rule moved anything.

## Limits

- Opus only. Fable and Sonnet untested.
- One sample per cell on the style numbers.
- The agentic check is a single one-character bug fix.
- Coverage and traps rest on one judge pass, which missed an off-task control answer.
