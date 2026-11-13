"""Runs the lecture examples and textbook Chapter 7 exercises with fd_toolkit (python3 normalization_checks.py)."""
from fd_toolkit import *
F = parse
def kk(R, f): return [fmt(k) for k in candidate_keys(R, f)]
print("== Lecture: closure example R=(A,B,C,G,H,I)  F: A->B, A->C, CG->H, CG->I, B->H")
f = F("A->B; A->C; CG->H; CG->I; B->H"); R = "ABCGHI"
print("  (AG)+ =", fmt(closure("AG", f)), "| AG superkey:", is_superkey("AG", R, f), "| candidate keys:", kk(R, f))
print("== Lecture: canonical cover R=(A,B,C)  F: A->BC, B->C, A->B, AB->C")
print("  Fc =", show(canonical_cover(F("A->BC; B->C; A->B; AB->C"))))
print("== Lecture: BCNF decomposition of class(...)")
R = "CTDQSMYBRPK"   # course_id=C title=T dept=D credits=Q sec_id=S semester=M year=Y building=B room=R capacity=P time_slot=K
f = F("C->TDQ; BR->P; CSMY->BRK")
print("  keys:", kk(R, f)); print("  BCNF decomposition:", sorted(fmt(s) for s in bcnf_decompose(R, f)))
print("== Lecture: dept_advisor (s_ID=S, i_ID=I, dept_name=D)  F: I->D, SD->I")
R = "SID"; f = F("I->D; SD->I")
print("  keys:", kk(R, f), "| BCNF:", is_bcnf(R, f)[0], "| 3NF:", is_3nf(R, f))
dec = bcnf_decompose(R, f); print("  BCNF decomposition:", sorted(fmt(s) for s in dec), "| dependency preserving:", dependency_preserving(R, dec, f)[0])
print("== Lecture: 3NF synthesis cust_banker_branch (C=customer_id, E=employee_id, B=branch_name, T=type)  F: CE->BT, E->B, CB->E")
R = "CEBT"; f = F("CE->BT; E->B; CB->E")
print("  Fc =", show(canonical_cover(f))); print("  3NF schemas:", sorted(fmt(s) for s in synthesize_3nf(R, f)))
print("\n== Ex 7.1  R=(A,B,C,D,E) F: A->BC, CD->E, B->D, E->A ; decomposition (A,B,C),(A,D,E)")
R = "ABCDE"; f = F("A->BC; CD->E; B->D; E->A"); dec = [frozenset("ABC"), frozenset("ADE")]
print("  A+ =", fmt(closure("A", f)), "| lossless (chase):", lossless_join(R, dec, f))
print("== Ex 7.6  keys:", kk(R, f), " closures: A+=", fmt(closure("A", f)), " BC+=", fmt(closure("BC", f)), " CD+=", fmt(closure("CD", f)), " E+=", fmt(closure("E", f)), " B+=", fmt(closure("B", f)))
print("== Ex 7.7  canonical cover of F:", show(canonical_cover(f)), "(equals F:", set(canonical_cover(f)) == set(f), ")")
print("== Ex 7.13 dependency preserving?", dependency_preserving(R, dec, f))
print("== Ex 7.2  FDs holding in the instance of Fig 7.17")
rows = [("a1","b1",1),("a1","b1",2),("a2","b1",1),("a2","b1",3)]; names = "ABC"
from itertools import combinations as comb
holds = []
for k in (1, 2):
    for X in comb(range(3), k):
        for Y in range(3):
            if Y in X: continue
            ok = all(r1[Y] == r2[Y] for r1 in rows for r2 in rows if all(r1[x] == r2[x] for x in X))
            if ok: holds.append("".join(names[x] for x in X) + "->" + names[Y])
print("  non-trivial single-RHS FDs:", holds)
print("== Ex 7.14 two different canonical covers of X->YZ, Y->XZ, Z->XY")
f = F("X->YZ; Y->XZ; Z->XY")
def cover_from(order_y):   # remove the extraneous attributes in a chosen order
    g = list(f)
    for (l, r), drop in order_y:
        g = [(ll, (rr - {drop}) if (ll, rr) == (l, r) else rr) for ll, rr in g]
    return g
c1 = [(frozenset("X"), frozenset("Y")), (frozenset("Y"), frozenset("Z")), (frozenset("Z"), frozenset("X"))]
c2 = [(frozenset("X"), frozenset("Z")), (frozenset("Y"), frozenset("X")), (frozenset("Z"), frozenset("Y"))]
for name, c in (("cover 1", c1), ("cover 2", c2)):
    eq = all(implies(c, fd) for fd in f) and all(implies(f, fd) for fd in c)
    print(f"  {name}: {show(c)}  equivalent to F: {eq}")
print("== Ex 7.17 R=(A,B,C,D) F: A->B, C->D, B->C : three lossless BCNF decompositions")
R = "ABCD"; f = F("A->B; C->D; B->C")
for d in ([ "AB", "CD", "BC"], ["AB", "CD", "AC"], ["BC", "AD", "AB"]):
    dd = [frozenset(x) for x in d]
    print("  ", d, "| all BCNF:", all(is_bcnf(x, f)[0] for x in dd), "| lossless:", lossless_join(R, dd, f))
print("  algorithm output (varying choice of violating FD):")
for pref in (None, [("B","C")], [("C","D")]):
    print("    prefer", pref, "->", sorted(fmt(s) for s in bcnf_decompose(R, f, prefer=pref)))
