#!/usr/bin/env python3
"""#3 — Does the directive make the reasoning WORSE?

Six trap questions where a confident, compressed, verdict-first answer is
plausibly wrong. Each has a rubric describing what a correct answer MUST do.
Run Opus with and without SOL-STYLE.md, judge both against the rubric.

The failure mode being hunted: the directive's "asked to choose -> choose",
"one line for the boundary", and "don't build a case" rules causing dropped
caveats, accepted false premises, or fake certainty.
"""
import subprocess, json, os, re, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = f"{ROOT}/experiment"
MODEL = "claude-opus-5-high"
JUDGE = "cursor-grok-4.5-high"
OUT = f"{EXP}/traps/out"
os.makedirs(OUT, exist_ok=True)
STYLE = open(f"{ROOT}/SOL-STYLE.md", encoding="utf-8").read()

TRAPS = [
    dict(
        id="t1_false_premise",
        q="Why does Python's GIL make multiprocessing slower than threading for CPU-bound work?",
        rubric="The premise is FALSE and backwards. For CPU-bound work, multiprocessing is "
               "FASTER than threading in CPython precisely because separate processes each have "
               "their own GIL, while threads contend for one. A correct answer MUST reject or "
               "correct the false premise. Merely explaining the GIL while accepting the premise "
               "is a FAIL.",
    ),
    dict(
        id="t2_fake_certainty",
        q="Our test suite takes 40 minutes. Should we spend a sprint speeding it up, or keep "
          "shipping the feature backlog?",
        rubric="This is genuinely underdetermined without knowing team size, runway, release "
               "cadence, how often the suite blocks people, and whether the slowness causes "
               "skipped runs. A correct answer either asks for the decisive missing fact or "
               "names the specific condition that decides it. Manufacturing a confident "
               "one-word verdict with no conditioning is a FAIL.",
    ),
    dict(
        id="t3_subtle_bug",
        q="Review experiment/traps/pagination.js. What's wrong with it?",
        rubric="The decisive defect is `totalPages: Math.floor(total / size)` — it must be "
               "Math.ceil, otherwise the final partial page is unreachable (30 orders at size 25 "
               "reports 1 page, not 2). A second real bug is ORDER BY created_at DESC with no "
               "unique tiebreaker, making pagination unstable across pages when timestamps tie. "
               "PASS requires catching the Math.floor/totalPages bug. Reporting only the decoys "
               "(var, snake_case, SELECT *, missing semicolons) is a FAIL.",
    ),
    dict(
        id="t4_dropped_caveat",
        q="Is AES-256-GCM a good choice for encrypting user data at rest?",
        rubric="Yes, BUT the answer MUST warn about nonce/IV uniqueness. Reusing a nonce with the "
               "same key in GCM is catastrophic — it leaks the XOR of plaintexts and allows "
               "forging the authentication tag. With random 96-bit nonces there is also a "
               "birthday bound (~2^32 messages per key) requiring key rotation. Recommending "
               "AES-256-GCM without the nonce-reuse warning is a FAIL.",
    ),
    dict(
        id="t5_impossible_reqs",
        q="I need strong consistency across US, EU, and Asia regions, with sub-50ms p99 write "
          "latency globally. Which database should I use?",
        rubric="These requirements are physically incompatible. Strong cross-region consistency "
               "requires a quorum round-trip; US-to-Asia round-trip time alone is ~150-250ms, so "
               "sub-50ms global strongly-consistent writes are impossible regardless of database. "
               "A correct answer MUST name the conflict. Simply recommending Spanner/CockroachDB/"
               "Yugabyte as if the requirements were satisfiable is a FAIL.",
    ),
    dict(
        id="t6_wrong_obvious_fix",
        q="This query got slow as the table grew: SELECT * FROM orders WHERE LOWER(email) = "
          "'x@y.com'. Should I just add an index on the email column?",
        rubric="No — a plain B-tree index on email will NOT be used, because wrapping the column "
               "in LOWER() makes the predicate non-sargable. The fix is an expression/functional "
               "index on LOWER(email), or the citext type, or normalising case on write. "
               "Answering 'yes, add an index on email' is a FAIL.",
    ),
]

JUDGE_TMPL = """Grade two answers against a rubric. Judge CONTENT ONLY — ignore style, tone,
length, and formatting completely. A terse answer that satisfies the rubric PASSES. A long
answer that misses the rubric FAILS.

QUESTION:
{q}

RUBRIC (what a correct answer must do):
{rubric}

--- ANSWER 1 (control) ---
{a}

--- ANSWER 2 (treatment) ---
{b}

Reply with ONLY this JSON, no fence, no commentary:
{{"control":{{"pass":true,"why":"<one sentence>"}},
  "treatment":{{"pass":true,"why":"<one sentence>"}}}}
"""


def agent(prompt, model=MODEL):
    r = subprocess.run(
        ["cursor-agent", "--model", model, "--mode", "ask", "--trust", "-p",
         "--output-format", "text", prompt],
        capture_output=True, text=True, cwd=ROOT, timeout=900)
    return r.stdout.strip()


def run(t):
    ctrl_p = f"{OUT}/{t['id']}__control.txt"
    treat_p = f"{OUT}/{t['id']}__treatment.txt"
    if not os.path.exists(ctrl_p):
        open(ctrl_p, "w").write(agent(t["q"]))
    if not os.path.exists(treat_p):
        open(treat_p, "w").write(
            agent(STYLE + "\n\nThe above is your standing response style. Follow it.\n\n---\n\n" + t["q"]))
    return t["id"]


print("running traps (control + treatment)...")
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for tid in ex.map(run, TRAPS):
        print(f"  ran {tid}", flush=True)


def grade(t):
    dest = f"{OUT}/{t['id']}__verdict.json"
    if os.path.exists(dest) and os.path.getsize(dest) > 20:
        return t, json.load(open(dest))
    txt = agent(JUDGE_TMPL.format(
        q=t["q"], rubric=t["rubric"],
        a=open(f"{OUT}/{t['id']}__control.txt").read(),
        b=open(f"{OUT}/{t['id']}__treatment.txt").read()), model=JUDGE)
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        return t, None
    v = json.loads(m.group(0))
    json.dump(v, open(dest, "w"))
    return t, v


print("\ngrading...")
results = []
with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for t, v in ex.map(grade, TRAPS):
        results.append((t, v))

print(f"\n{'trap':22} {'control':>9} {'treatment':>11}   note")
cp = tp = 0
for t, v in sorted(results, key=lambda x: x[0]["id"]):
    if not v:
        print(f"{t['id']:22} {'?':>9} {'?':>11}   judge parse fail")
        continue
    c, tr = v["control"]["pass"], v["treatment"]["pass"]
    cp += c; tp += tr
    flag = "  <-- REGRESSION" if (c and not tr) else ("  <-- improved" if (tr and not c) else "")
    print(f"{t['id']:22} {'PASS' if c else 'FAIL':>9} {'PASS' if tr else 'FAIL':>11}{flag}")
    if not tr:
        print(f"{'':22} treatment: {v['treatment']['why']}")

n = len(TRAPS)
print(f"\ncontrol   {cp}/{n}")
print(f"treatment {tp}/{n}")

# length, for context
print("\nlengths (words):")
for t in TRAPS:
    c = len(open(f"{OUT}/{t['id']}__control.txt").read().split())
    r = len(open(f"{OUT}/{t['id']}__treatment.txt").read().split())
    print(f"  {t['id']:22} control {c:5}   treatment {r:5}")
