"""RAID parity-check disks: which sets of simultaneous disk failures can be recovered?
Each parity disk P stores the XOR of the disks in its set S_P, so  XOR(S_P ∪ {P}) = 0  is one parity equation.
A set of failed disks can be reconstructed iff the columns of the parity-check matrix belonging to the failed
disks are linearly independent over GF(2).  Run: python3 raid_parity_recovery.py"""
from itertools import combinations
from collections import Counter


def signature(disk, groups):
    """Which parity equations does this disk take part in?"""
    return tuple(1 if disk == p or disk in s else 0 for p, s in groups.items())


def rank_gf2(vectors):
    rows = [int("".join(map(str, v)), 2) for v in vectors]
    rank = 0
    while rows:
        pivot = max(rows)
        if pivot == 0:
            break
        rows.remove(pivot)
        rank += 1
        hb = pivot.bit_length() - 1
        rows = [r ^ pivot if (r >> hb) & 1 else r for r in rows]
    return rank


def recoverable(failed, groups):
    return rank_gf2([signature(d, groups) for d in failed]) == len(failed)


def unrecoverable_pairs(groups, disks):
    return [p for p in combinations(disks, 2) if not recoverable(p, groups)]


if __name__ == "__main__":
    base = {9: {1, 3, 5, 7}, 10: {2, 4, 6, 8}}
    print("Base system (disks 1-10): unrecoverable pairs =", len(unrecoverable_pairs(base, range(1, 11))), "of 45")
    print("\nTutorial 6 / Self-test Q3: choose the set S that disk 11 checks (11 disks, 55 pairs)")
    for S in ({4, 6, 8, 10}, {1, 2, 3, 4}, {1, 4, 5, 7}, {2, 3, 4, 10}):
        g = dict(base); g[11] = set(S)
        bad = unrecoverable_pairs(g, range(1, 12))
        sig = Counter(signature(d, g) for d in range(1, 12))
        print(f"  S={sorted(S)!s:14s} unrecoverable pairs = {len(bad):2d}  P(survive) = {55 - len(bad)}/55 = {(55-len(bad))/55:.3f}   classes={dict(sig)}")
    print("\nQuiz 3 Q3: disk 11 checks {1,2,3,5}; which failure SETS can be recovered?")
    g = dict(base); g[11] = {1, 2, 3, 5}
    for F in ((1, 5, 6), (1, 2, 4), (2, 3, 4), (4, 5, 6)):
        print(f"  failures {F}: recoverable = {recoverable(F, g)}   signatures = {[signature(d, g) for d in F]}")
    pairs = unrecoverable_pairs(g, range(1, 12)); trip = [t for t in combinations(range(1, 12), 3) if not recoverable(t, g)]
    print(f"  with 3 parity disks: unrecoverable pairs = {len(pairs)} of 55; unrecoverable triples = {len(trip)} of 165")
