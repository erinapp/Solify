#!/usr/bin/env python3
"""Pass 2: information density and referential load.

Pass 1 showed Sol uses LONGER, MORE abstract words than Opus. So why does it
read easier? Hypothesis: Sol spends words on content, Opus spends them on glue
and on references the reader must resolve.
"""
import re, glob, collections

CORPORA = {
    "sol":        "raw/q*__sol.txt",
    "opus":       "raw/q*__opus.txt",
    "opus+rules": "raw_styled/q*.txt",
}

FUNCTION = set("""a an the and or but so yet for nor of in on at to from by with without
into onto over under about as than then that this these those it its it's they them their
there here he she his her you your yours we us our i me my is are was were be been being am
do does did done have has had having will would shall should can could may might must
if unless until while when where which who whom whose what how why not no nor also very
just only even still already yet more most much many few some any each every both either
neither all such same other another one two three up down out off again further once during
before after above below between through against because since although though whereas
however moreover furthermore therefore thus consequently additionally""".split())

ANAPHORA = set("it its it's this that these those they them their there which who whom "
               "he she his her him one ones such same".split())

def load(pat):
    t = ""
    for f in sorted(glob.glob(pat)):
        t += open(f, encoding="utf-8").read() + "\n"
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"`[^`]*`", " CODE ", t)
    t = re.sub(r"\|[^\n]*\|", " ", t)
    t = re.sub(r"^\s*#+\s.*$", " ", t, flags=re.M)
    return t

def units(t):
    """Bullets and sentences both count as one readable unit."""
    out = []
    for line in t.split("\n"):
        s = line.strip()
        if not s: continue
        if re.match(r"^\s*([-*]|\d+[.)])\s", s):
            out.append(re.sub(r"^\s*([-*]|\d+[.)])\s*", "", s))
        else:
            for p in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"'*])", s):
                if len(p.split()) >= 3: out.append(p)
    return [u for u in out if len(u.split()) >= 3]

def words(t): return re.findall(r"[A-Za-z][A-Za-z'’-]*", t.lower())

# finite-verb-ish proxy for clause count
VERBISH = re.compile(r"\b(is|are|was|were|be|been|being|am|do|does|did|have|has|had|"
                     r"can|could|will|would|shall|should|may|might|must|\w+s|\w+ed)\b")

print(f"{'':22} {'SOL':>10} {'OPUS':>10} {'OPUS+RULES':>12}")
rows = collections.OrderedDict()
for name, pat in CORPORA.items():
    t = load(pat)
    ws = words(t)
    n = len(ws)
    us = units(t)
    fn = sum(1 for w in ws if w in FUNCTION)
    an = sum(1 for w in ws if w in ANAPHORA)
    # commas per unit = internal syntactic branching
    commas = t.count(",") / len(us)
    # units that open with a subordinate clause / connective
    sub_open = sum(1 for u in us if u.split() and u.split()[0].lower().strip(",")
                   in {"if","when","while","because","since","although","though","whereas",
                       "however","but","and","so","that","which","as","after","before"})
    # imperative-ish: starts with a bare verb
    imper = sum(1 for u in us if re.match(r"^(use|add|set|start|run|check|store|avoid|keep|"
                r"pick|cut|write|hash|rotate|move|make|don't|do|never|always|prefer|choose|"
                r"generate|validate|enable|apply|map|take|give|send|ask|measure|fix|replace)\b",
                u.strip().lower()))
    rows.setdefault("content-word %", []).append(f"{(n-fn)/n*100:.1f}%")
    rows.setdefault("function-word %", []).append(f"{fn/n*100:.1f}%")
    rows.setdefault("anaphora /1000", []).append(f"{an/n*1000:.0f}")
    rows.setdefault("readable units", []).append(f"{len(us)}")
    rows.setdefault("words per unit", []).append(f"{n/len(us):.1f}")
    rows.setdefault("content words/unit", []).append(f"{(n-fn)/len(us):.1f}")
    rows.setdefault("commas per unit", []).append(f"{commas:.2f}")
    rows.setdefault("subordinate opens %", []).append(f"{sub_open/len(us)*100:.0f}%")
    rows.setdefault("imperative opens %", []).append(f"{imper/len(us)*100:.0f}%")

for k, v in rows.items():
    print(f"{k:22} {v[0]:>10} {v[1]:>10} {v[2]:>12}")

# how often is a domain noun repeated vs pronominalised
print("\n--- top repeated content nouns (repetition = no reference to resolve) ---")
for name, pat in CORPORA.items():
    ws = words(load(pat))
    c = collections.Counter(w for w in ws if w not in FUNCTION and len(w) > 3)
    n = len(ws)
    top = ", ".join(f"{w}×{k}" for w, k in c.most_common(8))
    print(f"  {name:11} {top}")
