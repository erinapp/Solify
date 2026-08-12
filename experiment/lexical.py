#!/usr/bin/env python3
"""Lexical analysis: word choice, not word count.

Compares Sol / Opus / Opus+rules. Because Opus+rules is nearly Sol's length,
any difference that survives there is word selection rather than verbosity.
"""
import re, glob, math, collections

CORPORA = {
    "sol":        "raw/q*__sol.txt",
    "opus":       "raw/q*__opus.txt",
    "opus+rules": "raw_styled/q*.txt",
}

def load(pat):
    t = ""
    for f in sorted(glob.glob(pat)):
        t += open(f, encoding="utf-8").read() + "\n"
    # drop fenced code and inline code so we measure prose
    t = re.sub(r"```.*?```", " ", t, flags=re.S)
    t = re.sub(r"`[^`]*`", " CODE ", t)
    t = re.sub(r"\|[^\n]*\|", " ", t)          # table rows
    t = re.sub(r"^\s*#+\s.*$", " ", t, flags=re.M)  # headers
    return t

def sentences(t):
    t = re.sub(r"^\s*[-*\d]+[.)]?\s*", "", t, flags=re.M)
    parts = re.split(r"(?<=[.!?:])\s+(?=[A-Z“\"'*])|\n\n+", t)
    return [s.strip() for s in parts if len(s.strip().split()) >= 3]

def words(t):
    return re.findall(r"[A-Za-z][A-Za-z'’-]*", t.lower())

VOWELS = "aeiouy"
def syllables(w):
    w = re.sub(r"[^a-z]", "", w)
    if not w: return 0
    n, prev = 0, False
    for c in w:
        v = c in VOWELS
        if v and not prev: n += 1
        prev = v
    if w.endswith("e") and n > 1: n -= 1
    return max(n, 1)

HEDGE = set("""may might could would perhaps possibly potentially generally typically usually
often sometimes tends tend arguably somewhat fairly relatively likely probably basically
essentially virtually generally roughly approximately""".split())

CONNECTIVE = set("""however moreover furthermore additionally nevertheless nonetheless
therefore thus consequently accordingly whereas although though while since because
which that when if unless until whether""".split())

NOMINAL = re.compile(r"\w+(tion|sion|ment|ance|ence|ity|ness|ization|isation)s?$")
BE = set("is are was were be been being")

def analyze(name, text):
    sents = sentences(text)
    ws = words(text)
    n = len(ws)
    syls = [syllables(w) for w in ws]
    sl = [len(s.split()) for s in sents]
    asl = sum(sl) / len(sl)
    asw = sum(syls) / n
    flesch = 206.835 - 1.015 * asl - 84.6 * asw
    fk = 0.39 * asl + 11.8 * asw - 15.59
    poly = sum(1 for s in syls if s >= 3) / n * 100
    nominal = sum(1 for w in ws if NOMINAL.match(w)) / n * 1000
    hedge = sum(1 for w in ws if w in HEDGE) / n * 1000
    conn = sum(1 for w in ws if w in CONNECTIVE) / n * 1000
    # passive approximation: be-verb followed by past participle-ish
    passive = len(re.findall(r"\b(is|are|was|were|be|been|being)\s+\w+(ed|en)\b", text.lower())) / n * 1000
    you = len(re.findall(r"\byou(r|rs)?\b", text.lower())) / n * 1000
    em = text.count("—") / n * 1000
    semi = text.count(";") / n * 1000
    paren = text.count("(") / n * 1000
    ttr = len(set(ws)) / n
    longw = sum(1 for w in ws if len(w) >= 9) / n * 100
    print(f"\n=== {name}  ({n} prose words, {len(sents)} sentences) ===")
    print(f"  avg sentence length      {asl:6.1f} words   (sd {statdev(sl):.1f}, max {max(sl)})")
    print(f"  avg syllables/word       {asw:6.2f}")
    print(f"  Flesch Reading Ease      {flesch:6.1f}   (higher = easier)")
    print(f"  Flesch-Kincaid grade     {fk:6.1f}")
    print(f"  3+ syllable words          {poly:5.1f}%")
    print(f"  words >=9 chars            {longw:5.1f}%")
    print(f"  type-token ratio          {ttr:6.3f}")
    print(f"  --- per 1000 words ---")
    print(f"  nominalizations (-tion…)  {nominal:6.1f}")
    print(f"  hedges                    {hedge:6.1f}")
    print(f"  subordinators/connectives {conn:6.1f}")
    print(f"  passive constructions     {passive:6.1f}")
    print(f"  'you/your'                {you:6.1f}")
    print(f"  em-dashes                 {em:6.1f}")
    print(f"  semicolons                {semi:6.1f}")
    print(f"  parentheticals            {paren:6.1f}")
    return collections.Counter(ws), n

def statdev(xs):
    m = sum(xs)/len(xs)
    return math.sqrt(sum((x-m)**2 for x in xs)/len(xs))

counts = {}
for name, pat in CORPORA.items():
    counts[name] = analyze(name, load(pat))

# ---- distinctive vocabulary: log-odds with informative Dirichlet prior ----
def distinctive(a, b, na, nb, label_a, label_b, top=22):
    vocab = set(a) | set(b)
    a0 = sum(a.values()); b0 = sum(b.values())
    scores = {}
    for w in vocab:
        ca, cb = a[w], b[w]
        if ca + cb < 4: continue
        pa = (ca + 0.5) / (a0 + 0.5 * len(vocab))
        pb = (cb + 0.5) / (b0 + 0.5 * len(vocab))
        lo = math.log(pa / (1 - pa)) - math.log(pb / (1 - pb))
        var = 1.0 / (ca + 0.5) + 1.0 / (cb + 0.5)
        scores[w] = lo / math.sqrt(var)
    ranked = sorted(scores.items(), key=lambda kv: kv[1])
    print(f"\n=== distinctive vocabulary: {label_a} vs {label_b} ===")
    print(f"  more {label_b}: " + ", ".join(w for w, _ in ranked[:top]))
    print(f"  more {label_a}: " + ", ".join(w for w, _ in ranked[-top:][::-1]))

distinctive(counts["sol"][0], counts["opus"][0], 0, 0, "SOL", "OPUS")
distinctive(counts["sol"][0], counts["opus+rules"][0], 0, 0, "SOL", "OPUS+RULES")
