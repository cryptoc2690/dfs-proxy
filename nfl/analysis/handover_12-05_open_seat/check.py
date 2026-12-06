#!/usr/bin/env python3
"""The check script of the 12-05 handover, with the open-seat switch (SECOND_SET).  Review only: reads files and prints.
  The switch is read from the expected folder's INPUTS.txt (a line "--second-set 20"); --second-set N given here replaces it.  No such line = off = the
  12-05 build, so this script run on the 12-05 folders (../../source/handover/expected/<slate>) proves that the switch off changes nothing.

  python3 check.py --expected expected/11-29 --got "<the tool's upload.csv or lineups.csv>"
        the tool's build, made from the files and seed in expected/11-29/INPUTS.txt:
        every lineup as a DraftKings roster and against the eight steps of the list (a break is a failure), no lineup twice in a set,
        and each contest's lineups against the expected ones, pick for pick (the same contest in expected/<slate>/lineups.csv; if the contest is not there,
        the standard sets: lineups_150.csv then lineups_150_second.csv for a set of more than 20, lineups_20.csv then lineups_20_second.csv for 20 or fewer).
  python3 check.py --expected expected/11-29 --pile "<a file with the tool's pile after the list, one lineup a row: QB,RB,RB,WR,WR,WR,TE,FLEX,DST>"
        the pile itself: its size and fingerprint against counts.json (the check to run first: if the pile is the same, only the two picks are left to port).
  python3 check.py --expected expected/11-29 --second-pile "<a file with the tool's second pile, one lineup a row>"
        the second pile (the lineups holding a named back, after the list): its size and fingerprint against counts.json.
  python3 check.py --expected expected/11-29 --rebuild
        makes the build again from the five files and compares every file with the expected folder (proves the folder and the script still agree).
  The five files are read from the folder's INPUTS.txt; --proj, --lineups, --dk, --pool or --linestar given here replace the path in INPUTS.txt.
  Exit code 0 = everything passed."""
import argparse, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pile_build as PB
KEYS = ("proj", "lineups", "dk", "pool", "linestar")
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--expected", required=True); ap.add_argument("--got"); ap.add_argument("--pile"); ap.add_argument("--second-pile"); ap.add_argument("--rebuild", action="store_true"); ap.add_argument("--jobs", type=int, default=None)
    for k in KEYS: ap.add_argument("--" + k)
    ap.add_argument("--second-set", type=int, default=None)
    a = ap.parse_args(); paths = {}; seed = 0; second = 0; f = os.path.join(a.expected, "INPUTS.txt")
    if os.path.exists(f):
        for line in open(f).read().splitlines():
            if line.startswith("--") and " " in line:
                k, v = line[2:].split(" ", 1)
                if k in KEYS: paths[k] = v.strip()
                if k == "seed": seed = int(v.split()[0])
                if k == "second-set": second = int(v.split()[0])
    for k in KEYS:
        if getattr(a, k): paths[k] = getattr(a, k)
    if "proj" not in paths: raise SystemExit("no projections file: give --proj or an expected folder with INPUTS.txt")
    miss = [f"{k}: {v}" for k, v in paths.items() if not os.path.exists(v)]
    if miss: raise SystemExit("file(s) not found:\n  " + "\n  ".join(miss))
    if a.second_set is not None: second = a.second_set
    argv = [x for k, v in paths.items() for x in ("--" + k, v)] + ["--second-set", str(second)]
    print(f"the switch: {'ON, ' + str(second) + ' of a 150' if second else 'off (the 12-05 build)'}")
    if a.rebuild:
        with tempfile.TemporaryDirectory() as tmp:
            rc = PB.main(argv + ["--out", tmp, "--seed", str(seed)] + (["--jobs", str(a.jobs)] if a.jobs else [])); bad = 0
            for name in ("lineups.csv", "upload.csv", "lineups_150.csv", "lineups_150_second.csv", "lineups_20.csv", "lineups_20_second.csv"):
                same = open(os.path.join(tmp, name), "rb").read() == open(os.path.join(a.expected, name), "rb").read(); bad += not same; print(f"  {name}: " + ("the same  OK" if same else "DIFFERENT"))
            J, E = json.load(open(os.path.join(tmp, "counts.json"))), json.load(open(os.path.join(a.expected, "counts.json"))); same = (J["pile"], J["pile_fingerprint"], J["draws"]) == (E["pile"], E["pile_fingerprint"], E["draws"]); bad += not same
            print(f"  the pile: {J['pile']:,} lineups from {J['draws']} draws, fingerprint {J['pile_fingerprint']}: " + ("the same  OK" if same else f"DIFFERENT (expected {E['pile']:,} from {E['draws']}, {E['pile_fingerprint']})"))
            if second:
                same = (J.get("second_pile"), J.get("second_pile_fingerprint"), J.get("named_backs")) == (E.get("second_pile"), E.get("second_pile_fingerprint"), E.get("named_backs")); bad += not same
                print(f"  the second pile: {J.get('second_pile', 0):,} lineups holding {', '.join(J.get('named_backs') or ['nobody'])}, fingerprint {J.get('second_pile_fingerprint')}: " + ("the same  OK" if same else f"DIFFERENT (expected {E.get('second_pile')}, {E.get('second_pile_fingerprint')}, {E.get('named_backs')})"))
        print("ALL CHECKS PASS." if not (bad or rc) else f"{bad} FILE(S) DIFFER."); sys.exit(1 if (bad or rc) else 0)
    if a.pile:
        E = json.load(open(os.path.join(a.expected, "counts.json"))); ns = argparse.Namespace(remove=None, **{k: paths.get(k) for k in KEYS}); D = PB.prepare(ns, say=lambda t: None); got = [lu for _c, _n, v in PB.read_sets(a.pile, D["ids"]) for lu in v]; fp = PB.fingerprint(got)
        brk = sum(1 for lu in got if PB.legal(lu, D["P"]) or PB.list_break(lu, D["P"], D["L"])); same = (len(got), fp) == (E["pile"], E["pile_fingerprint"])
        print(f"the pile given: {len(got):,} lineups ({len(set(got)):,} different), fingerprint {fp}; {brk} break the roster rules or the list")
        print(f"expected:       {E['pile']:,} lineups from {E['draws']} draws, fingerprint {E['pile_fingerprint']}")
        print("THE SAME PILE." if same and not brk else "NOT THE SAME PILE. First look at draw 0 alone: counts.json gives, for every draw, the lineups drawn, the lineups the list keeps and a fingerprint of the draw.")
        sys.exit(0 if same and not brk else 1)
    if a.second_pile:
        E = json.load(open(os.path.join(a.expected, "counts.json"))); ns = argparse.Namespace(remove=None, **{k: paths.get(k) for k in KEYS}); D = PB.prepare(ns, say=lambda t: None); P = D["P"]; got = [lu for _c, _n, v in PB.read_sets(a.second_pile, D["ids"]) for lu in v]; fp = PB.fingerprint(got)
        named = set(PB.named_backs(P, D["pool"], D["removed"])); brk = sum(1 for lu in got if PB.legal(lu, P) or PB.list_break(lu, P, D["L"]) or sum(1 for x in lu if x in named) != 1 or any(x not in D["elig"] and x not in named for x in lu))
        same = (len(got), fp) == (E.get("second_pile"), E.get("second_pile_fingerprint"))
        print(f"the second pile given: {len(got):,} lineups ({len(set(got)):,} different), fingerprint {fp}; {brk} break the roster rules, the list or 'exactly one named back and nobody else from outside the pool'")
        print(f"expected:              {E.get('second_pile', 0):,} lineups holding {', '.join(E.get('named_backs') or ['nobody'])}, fingerprint {E.get('second_pile_fingerprint')}")
        print("THE SAME SECOND PILE." if same and not brk else "NOT THE SAME SECOND PILE. First check the named backs printed by the run, then draw 0 alone: counts.json, second_draws, gives each draw's lineups drawn, holding a named back and kept by the list.")
        sys.exit(0 if same and not brk else 1)
    if not a.got: raise SystemExit("give --got <the tool's upload.csv>, --pile <the tool's pile>, --second-pile <the tool's second pile> or --rebuild")
    sys.exit(PB.main(argv + ["--got", a.got, "--expected", a.expected]))
if __name__ == "__main__": main()
