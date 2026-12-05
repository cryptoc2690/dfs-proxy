#!/usr/bin/env python3
"""The check script of the 12-05 handover.  Review only: reads files and prints.

  python3 check.py --expected expected/11-29 --got "<the tool's upload.csv or lineups.csv>"
        the tool's build, made from the files and seed in expected/11-29/INPUTS.txt:
        every lineup as a DraftKings roster and against the eight steps of the list (a break is a failure), no lineup twice in a set,
        and each contest's lineups against the expected ones, pick for pick (the same contest in expected/<slate>/lineups.csv; if the contest is not there,
        the standard sets: lineups_150.csv then lineups_150_second.csv for a set of more than 20, lineups_20.csv then lineups_20_second.csv for 20 or fewer).
  python3 check.py --expected expected/11-29 --pile "<a file with the tool's pile after the list, one lineup a row: QB,RB,RB,WR,WR,WR,TE,FLEX,DST>"
        the pile itself: its size and fingerprint against counts.json (the check to run first: if the pile is the same, only the two picks are left to port).
  python3 check.py --expected expected/11-29 --rebuild
        makes the build again from the five files and compares every file with the expected folder (proves the folder and the script still agree).
  The five files are read from the folder's INPUTS.txt; --proj, --lineups, --dk, --pool or --linestar given here replace the path in INPUTS.txt.
  Exit code 0 = everything passed."""
import argparse, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pile_build as PB
KEYS = ("proj", "lineups", "dk", "pool", "linestar")
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--expected", required=True); ap.add_argument("--got"); ap.add_argument("--pile"); ap.add_argument("--rebuild", action="store_true"); ap.add_argument("--jobs", type=int, default=None)
    for k in KEYS: ap.add_argument("--" + k)
    a = ap.parse_args(); paths = {}; seed = 0; f = os.path.join(a.expected, "INPUTS.txt")
    if os.path.exists(f):
        for line in open(f).read().splitlines():
            if line.startswith("--") and " " in line:
                k, v = line[2:].split(" ", 1)
                if k in KEYS: paths[k] = v.strip()
                if k == "seed": seed = int(v.split()[0])
    for k in KEYS:
        if getattr(a, k): paths[k] = getattr(a, k)
    if "proj" not in paths: raise SystemExit("no projections file: give --proj or an expected folder with INPUTS.txt")
    miss = [f"{k}: {v}" for k, v in paths.items() if not os.path.exists(v)]
    if miss: raise SystemExit("file(s) not found:\n  " + "\n  ".join(miss))
    argv = [x for k, v in paths.items() for x in ("--" + k, v)]
    if a.rebuild:
        with tempfile.TemporaryDirectory() as tmp:
            rc = PB.main(argv + ["--out", tmp, "--seed", str(seed)] + (["--jobs", str(a.jobs)] if a.jobs else [])); bad = 0
            for name in ("lineups.csv", "upload.csv", "lineups_150.csv", "lineups_150_second.csv", "lineups_20.csv", "lineups_20_second.csv"):
                same = open(os.path.join(tmp, name), "rb").read() == open(os.path.join(a.expected, name), "rb").read(); bad += not same; print(f"  {name}: " + ("the same  OK" if same else "DIFFERENT"))
            J, E = json.load(open(os.path.join(tmp, "counts.json"))), json.load(open(os.path.join(a.expected, "counts.json"))); same = (J["pile"], J["pile_fingerprint"], J["draws"]) == (E["pile"], E["pile_fingerprint"], E["draws"]); bad += not same
            print(f"  the pile: {J['pile']:,} lineups from {J['draws']} draws, fingerprint {J['pile_fingerprint']}: " + ("the same  OK" if same else f"DIFFERENT (expected {E['pile']:,} from {E['draws']}, {E['pile_fingerprint']})"))
        print("ALL CHECKS PASS." if not (bad or rc) else f"{bad} FILE(S) DIFFER."); sys.exit(1 if (bad or rc) else 0)
    if a.pile:
        E = json.load(open(os.path.join(a.expected, "counts.json"))); ns = argparse.Namespace(remove=None, **{k: paths.get(k) for k in KEYS}); D = PB.prepare(ns, say=lambda t: None); got = [lu for _c, _n, v in PB.read_sets(a.pile, D["ids"]) for lu in v]; fp = PB.fingerprint(got)
        brk = sum(1 for lu in got if PB.legal(lu, D["P"]) or PB.list_break(lu, D["P"], D["L"])); same = (len(got), fp) == (E["pile"], E["pile_fingerprint"])
        print(f"the pile given: {len(got):,} lineups ({len(set(got)):,} different), fingerprint {fp}; {brk} break the roster rules or the list")
        print(f"expected:       {E['pile']:,} lineups from {E['draws']} draws, fingerprint {E['pile_fingerprint']}")
        print("THE SAME PILE." if same and not brk else "NOT THE SAME PILE. First look at draw 0 alone: counts.json gives, for every draw, the lineups drawn, the lineups the list keeps and a fingerprint of the draw.")
        sys.exit(0 if same and not brk else 1)
    if not a.got: raise SystemExit("give --got <the tool's upload.csv>, --pile <the tool's pile> or --rebuild")
    sys.exit(PB.main(argv + ["--got", a.got, "--expected", a.expected]))
if __name__ == "__main__": main()
