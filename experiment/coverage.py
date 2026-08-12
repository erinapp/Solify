#!/usr/bin/env python3
"""#1 — Does compression cost information?

For each benchmark question, an independent judge (Grok — neither Claude nor GPT
family, so not biased toward either contestant) extracts the UNION of substantive
claims across three answers, then marks which answers contain each claim.

The actionable number is: what did opus+rules DROP relative to full opus?
"""
import subprocess, json, glob, os, re, sys, concurrent.futures as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = f"{ROOT}/experiment"
JUDGE = "cursor-grok-4.5-high"
OUT = f"{EXP}/judge/coverage"
os.makedirs(OUT, exist_ok=True)

QS = ["q1_technical", "q2_codereview", "q3_architecture", "q4_decision",
      "q5_vague", "q6_pushback", "q7_personal", "q8_freetopic"]

TMPL = """You are grading three answers to the same question for INFORMATION COVERAGE only.
Ignore style, tone, length, and formatting entirely. You are measuring content.

QUESTION:
{q}

--- ANSWER A ---
{a}

--- ANSWER B ---
{b}

--- ANSWER C ---
{c}

Task: enumerate every substantive, checkable claim or recommendation that appears in AT LEAST ONE
answer. A claim is a discrete piece of actionable information (a specific recommendation, a named
risk, a concrete mechanism, an identified defect). Do not count restatements of the question,
transitions, or pure stylistic flourish. Merge claims that are the same point worded differently.

For each claim mark whether each answer contains it (true/false), and rate importance:
  "critical" - omitting it would make the answer wrong, unsafe, or materially incomplete
  "useful"   - genuinely adds value but the answer stands without it
  "minor"    - nice to have, tangential, or adjacent trivia

Reply with ONLY a JSON object, no markdown fence, no commentary:
{{"claims":[{{"claim":"<short>","a":true,"b":false,"c":true,"importance":"critical"}}]}}
"""


def read(p):
    return open(p, encoding="utf-8").read().strip()


def judge(q):
    dest = f"{OUT}/{q}.json"
    if os.path.exists(dest) and os.path.getsize(dest) > 40:
        return q, "cached"
    prompt = TMPL.format(
        q=read(f"{EXP}/questions/{q}.txt"),
        a=read(f"{EXP}/raw/{q}__opus.txt"),
        b=read(f"{EXP}/raw_styled/{q}.txt"),
        c=read(f"{EXP}/raw/{q}__sol.txt"),
    )
    r = subprocess.run(
        ["cursor-agent", "--model", JUDGE, "--mode", "ask", "--trust", "-p",
         "--output-format", "text", prompt],
        capture_output=True, text=True, cwd=ROOT, timeout=900)
    txt = r.stdout.strip()
    m = re.search(r"\{.*\}", txt, re.S)
    if not m:
        open(dest + ".raw", "w").write(txt)
        return q, "PARSE FAIL"
    open(dest, "w").write(m.group(0))
    return q, "ok"


with cf.ThreadPoolExecutor(max_workers=4) as ex:
    for q, s in ex.map(judge, QS):
        print(f"  {q}: {s}", flush=True)

# ---------- aggregate ----------
LABEL = {"a": "opus (full)", "b": "opus+rules", "c": "sol"}
tot = {k: {"critical": [0, 0], "useful": [0, 0], "minor": [0, 0]} for k in LABEL}
dropped = []

def load_lenient(p):
    """Judges occasionally emit a stray ':' where a ',' belongs. Repair, don't discard."""
    raw = open(p, encoding="utf-8").read()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        fixed = re.sub(r'":\s*"(?=[abc]"\s*:\s*(?:true|false))', '","', raw)
        try:
            data = json.loads(fixed)
            print(f"  (repaired malformed JSON in {os.path.basename(p)})")
            return data
        except json.JSONDecodeError as e:
            print(f"  (SKIPPED unparseable {os.path.basename(p)}: {e})")
            return {"claims": []}


for q in QS:
    p = f"{OUT}/{q}.json"
    if not os.path.exists(p):
        continue
    data = load_lenient(p)
    for cl in data.get("claims", []):
        imp = cl.get("importance", "useful")
        if imp not in ("critical", "useful", "minor"):
            imp = "useful"
        for k in LABEL:
            tot[k][imp][1] += 1
            if cl.get(k):
                tot[k][imp][0] += 1
        if cl.get("a") and not cl.get("b") and imp == "critical":
            dropped.append((q, cl["claim"]))

print(f"\n{'':14} {'critical':>18} {'useful':>16} {'minor':>16}")
for k, name in LABEL.items():
    row = ""
    for imp in ("critical", "useful", "minor"):
        got, n = tot[k][imp]
        row += f"{got}/{n} ({got/n*100:4.0f}%)".rjust(17)
    print(f"{name:14}{row}")

print(f"\n--- CRITICAL claims in full Opus that opus+rules DROPPED ({len(dropped)}) ---")
for q, c in dropped:
    print(f"  [{q}] {c}")
