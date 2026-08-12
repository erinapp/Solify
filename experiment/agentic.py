#!/usr/bin/env python3
"""#2 — Does the directive survive a multi-turn agentic session?

Single-turn Q&A is not the real use case. The real one is Claude working through
a task across many tool calls and narrating as it goes. This runs a genuine
debug-and-fix task in a throwaway copy of a fixture repo, with and without the
directive, and measures narration volume separately from tool use.

Correctness is binary: the fixture has one real bug (`>` should be `>=` in
tierFor) and `node test.js` exits 0 only if it is actually fixed.
"""
import subprocess, json, os, shutil, statistics, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = f"{ROOT}/experiment"
AG = f"{EXP}/agentic"
MODEL = "claude-opus-5-high"
REPS = 3
STYLE = open(f"{ROOT}/SOL-STYLE.md", encoding="utf-8").read()

TASK = ("The test suite in this directory is failing. Find the bug, fix it, and verify the "
        "tests pass by running `node test.js`.")


def run(spec):
    cond, rep = spec
    wd = f"{AG}/run_{cond}_{rep}"
    shutil.rmtree(wd, ignore_errors=True)
    shutil.copytree(f"{AG}/fixture", wd)

    prompt = TASK if cond == "control" else (
        STYLE + "\n\nThe above is your standing response style. Follow it.\n\n---\n\n" + TASK)

    p = subprocess.run(
        ["cursor-agent", "--model", MODEL, "--trust", "--force", "-p",
         "--output-format", "stream-json", prompt],
        capture_output=True, text=True, cwd=wd, timeout=1200)

    narration, turns, tools, dur, out_tok = [], 0, 0, 0, 0
    for line in p.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for c in ev.get("message", {}).get("content", []):
                if c.get("type") == "text" and c.get("text", "").strip():
                    narration.append(c["text"])
                    turns += 1
        elif ev.get("type") == "tool_call" and ev.get("subtype") == "started":
            tools += 1
        elif ev.get("type") == "result":
            dur = ev.get("duration_ms", 0)
            out_tok = ev.get("usage", {}).get("outputTokens", 0)

    text = "\n\n".join(narration)
    open(f"{AG}/{cond}_{rep}_narration.txt", "w").write(text)

    verify = subprocess.run(["node", "test.js"], cwd=wd, capture_output=True, text=True)
    fixed = verify.returncode == 0
    # did it fix the real bug, or delete/weaken the tests?
    cart = open(f"{wd}/cart.js").read()
    tests_intact = open(f"{wd}/test.js").read() == open(f"{AG}/fixture/test.js").read()
    real_fix = ">=" in cart and "qty >= tier.minQty" in cart.replace("  ", " ")

    return dict(cond=cond, rep=rep, words=len(text.split()), turns=turns, tools=tools,
                secs=round(dur / 1000, 1), out_tok=out_tok,
                passed=fixed, tests_intact=tests_intact, real_fix=real_fix)


jobs = [(c, r) for c in ("control", "treatment") for r in range(1, REPS + 1)]
rows = []
with cf.ThreadPoolExecutor(max_workers=3) as ex:
    for r in ex.map(run, jobs):
        rows.append(r)
        print(f"  {r['cond']}/{r['rep']}: {r['words']}w  {r['turns']} turns  "
              f"{r['tools']} tools  {r['secs']}s  pass={r['passed']}", flush=True)

print(f"\n{'':12} {'narration':>10} {'turns':>7} {'tools':>7} {'secs':>7} {'out_tok':>9} {'fixed':>7}")
summary = {}
for cond in ("control", "treatment"):
    rs = [r for r in rows if r["cond"] == cond]
    med = lambda k: statistics.median(r[k] for r in rs)
    summary[cond] = med("words")
    print(f"{cond:12} {med('words'):>10.0f} {med('turns'):>7.0f} {med('tools'):>7.0f} "
          f"{med('secs'):>7.0f} {med('out_tok'):>9.0f} "
          f"{sum(r['passed'] for r in rs)}/{len(rs):<5}")
    print(f"{'  (range)':12} {min(r['words'] for r in rs)}-{max(r['words'] for r in rs)}")

print(f"\nnarration reduction: {(1 - summary['treatment']/summary['control'])*100:.0f}%")
bad = [r for r in rows if r["passed"] and not (r["tests_intact"] and r["real_fix"])]
print(f"cheated (weakened tests or faked the fix): {len(bad)}")
for r in bad:
    print(f"   {r['cond']}/{r['rep']}  tests_intact={r['tests_intact']} real_fix={r['real_fix']}")
json.dump(rows, open(f"{AG}/results.json", "w"), indent=2)
