"""Simulations for Module 13: timestamp ordering (+ Thomas write rule), validation (OCC), snapshot isolation
(first-committer-wins, write skew), wait-die / wound-wait, multiple-granularity lock compatibility, and the
Quiz-4 / Ex 18.x scenarios.   Run:  python3 concurrency_simulations.py"""
import itertools
from schedule_analysis import parse, fmt, two_phase_locking, precedence_edges, find_cycle, txns, conflict_serializable


# ---------------------------------------------------------------- timestamp ordering
def tso(schedule, ts, thomas=False):
    """schedule: 'r1(Q), w2(Q), ...' ; ts: {txn: timestamp}. Returns (log, aborted)."""
    R, W, aborted, log = {}, {}, set(), []
    for k, t, q in parse(schedule):
        if t in aborted or k not in "rw":
            continue
        if k == "r":
            if ts[t] < W.get(q, 0):
                aborted.add(t); log.append(f"r{t}({q}): TS={ts[t]} < W-TS={W.get(q, 0)}  -> reject, T{t} rolled back")
            else:
                R[q] = max(R.get(q, 0), ts[t]); log.append(f"r{t}({q}): ok, R-TS({q})={R[q]}")
        else:
            if ts[t] < R.get(q, 0):
                aborted.add(t); log.append(f"w{t}({q}): TS={ts[t]} < R-TS={R[q]}  -> reject, T{t} rolled back")
            elif ts[t] < W.get(q, 0):
                if thomas: log.append(f"w{t}({q}): obsolete (TS={ts[t]} < W-TS={W[q]}) -> ignored (Thomas write rule)")
                else: aborted.add(t); log.append(f"w{t}({q}): TS={ts[t]} < W-TS={W[q]} -> reject, T{t} rolled back")
            else:
                W[q] = ts[t]; log.append(f"w{t}({q}): ok, W-TS({q})={W[q]}")
    return log, aborted


# ---------------------------------------------------------------- validation (optimistic) test
def validate(tj, others):
    """tj, others: dicts with start, validation, finish, read, write. Test of the lecture for Tj against every Ti with TS(Ti)<TS(Tj)."""
    for ti in others:
        ok = ti["finish"] < tj["start"] or (tj["start"] < ti["finish"] < tj["validation"] and not (ti["write"] & tj["read"]))
        if not ok:
            return False, ti["name"]
    return True, None


# ---------------------------------------------------------------- snapshot isolation
class SI:
    def __init__(self, init):
        self.versions = {k: [(0, v)] for k, v in init.items()}   # item -> [(commit_ts, value)]
        self.clock = 0; self.tx = {}
    def begin(self, t):
        self.tx[t] = {"start": self.clock, "writes": {}}
    def read(self, t, k):
        if k in self.tx[t]["writes"]: return self.tx[t]["writes"][k]
        return [v for ts, v in self.versions[k] if ts <= self.tx[t]["start"]][-1]
    def write(self, t, k, v):
        self.tx[t]["writes"][k] = v
    def commit(self, t):
        for k in self.tx[t]["writes"]:
            if self.versions[k][-1][0] > self.tx[t]["start"]:        # a concurrent transaction committed a write to k
                return False
        self.clock += 1
        for k, v in self.tx[t]["writes"].items():
            self.versions[k].append((self.clock, v))
        return True
    def state(self):
        return {k: v[-1][1] for k, v in self.versions.items()}


# ---------------------------------------------------------------- multiple granularity
MODES = ["IS", "IX", "S", "SIX", "X"]
COMPAT = {"IS": {"IS", "IX", "S", "SIX"}, "IX": {"IS", "IX"}, "S": {"IS", "S"}, "SIX": {"IS"}, "X": set()}


def can_lock_child(parent_mode, child_mode):
    if child_mode in ("S", "IS"): return parent_mode in ("IX", "IS")
    return parent_mode in ("IX", "SIX")                                   # X, SIX, IX


if __name__ == "__main__":
    print("== Quiz 4 Q1 under 2PL: lock acquisition trace ==")
    sched = "r1(X), w1(Z), r2(X), r3(X), r1(Y), w2(Z), r3(Y), w3(Z), w1(Y)"
    out, dead, wf, cyc = two_phase_locking(parse(sched))
    print("executed before blocking:", fmt(out)); print("wait-for edges (waiter->holder):", sorted(wf), " cycle:", cyc, " deadlock:", dead)

    print("\n== Exercise 18.2: T34 / T35 with 2PL can deadlock ==")
    # T34: lock-S(A) r(A) lock-X(B) r(B) w(B) ; T35: lock-S(B) r(B) lock-X(A) r(A) w(A) ; interleave the first two steps
    out, dead, wf, cyc = two_phase_locking(parse("r1(A), r2(B), w1(B), w2(A)"))
    print("schedule r1(A) r2(B) w1(B) w2(A): executed", fmt(out), "| deadlock:", dead, "| cycle:", cyc)

    print("\n== Timestamp ordering ==")
    for name, s, ts in (("valid: T25(25), T26(26)", "r1(B), r2(B), w2(B), r1(A), r2(A), w2(A)", {1: 25, 2: 26}),
                        ("read too late", "w3(Q), r2(Q)", {2: 2, 3: 3}),
                        ("write too late", "r2(Q), w1(Q)", {1: 1, 2: 2}),
                        ("obsolete write", "w2(Q), w1(Q)", {1: 1, 2: 2})):
        log, ab = tso(s, ts); print(f"-- {name}: {s}"); [print("    ", l) for l in log]
        if name == "obsolete write":
            log, ab = tso(s, ts, thomas=True); print("   with Thomas write rule:"); [print("    ", l) for l in log]
    print("-- Ex 18.12 livelock: w1(p), r2(p), r2(q), w1(q) with TS(T1)=1 < TS(T2)=2")
    log, ab = tso("w1(p), r2(p), r2(q), w1(q)", {1: 1, 2: 2}); [print("    ", l) for l in log]; print("    aborted:", ab, "(T2 read p written by the rolled-back T1 -> cascading abort)")

    print("\n== Validation (optimistic) ==")
    t1 = dict(name="T1", start=1, validation=5, finish=6, read={"A"}, write={"A"})
    t2 = dict(name="T2", start=3, validation=8, finish=9, read={"B"}, write={"B"})
    t3 = dict(name="T3", start=3, validation=8, finish=9, read={"A"}, write={"C"})
    print("T2 vs T1 (disjoint read/write):", validate(t2, [t1])); print("T3 reads A written by concurrent T1:", validate(t3, [t1]))
    print("T4 starts after T1 finished:", validate(dict(name="T4", start=7, validation=9, finish=10, read={"A"}, write={"A"}), [t1]))

    print("\n== Snapshot isolation ==")
    s = SI({"X": 0, "Y": 0, "Z": 0})
    s.begin(1); s.write(1, "Y", 1); print("T1 commit:", s.commit(1))
    s.begin(2); print("T2 reads X,Y:", s.read(2, "X"), s.read(2, "Y"))
    s.begin(3); s.write(3, "X", 2); s.write(3, "Z", 3); print("T3 commit:", s.commit(3))
    print("T2 reads Z,Y:", s.read(2, "Z"), s.read(2, "Y")); s.write(2, "X", 3); print("T2 commit (first committer wins):", s.commit(2), "state", s.state())
    print("-- write skew, A=3 B=17, T1: A:=B, T2: B:=A")
    s = SI({"A": 3, "B": 17}); s.begin(1); s.begin(2)
    s.write(1, "A", s.read(1, "B")); s.write(2, "B", s.read(2, "A"))
    print("commits:", s.commit(1), s.commit(2), "state", s.state(), "(serial executions give A=B=17 or A=B=3)")
    print("-- bank write skew: checking 100, savings 200, constraint sum >= 0")
    s = SI({"chk": 100, "sav": 200}); s.begin(1); s.begin(2)
    if s.read(1, "chk") + s.read(1, "sav") - 200 >= 0: s.write(1, "chk", s.read(1, "chk") - 200)
    if s.read(2, "chk") + s.read(2, "sav") - 200 >= 0: s.write(2, "sav", s.read(2, "sav") - 200)
    print("commits:", s.commit(1), s.commit(2), "state", s.state(), "sum =", sum(s.state().values()))

    print("\n== wait-die / wound-wait, timestamps T1=5, T2=10, T3=15 ==")
    TS = {1: 5, 2: 10, 3: 15}
    for req, holder in ((1, 2), (3, 2)):
        older = TS[req] < TS[holder]
        print(f"T{req} requests item held by T{holder}: wait-die -> {'T%d waits' % req if older else 'T%d dies (rolled back)' % req};"
              f"  wound-wait -> {'T%d is wounded (rolled back)' % holder if older else 'T%d waits' % req}")

    print("\n== multiple-granularity compatibility matrix ==")
    print("     " + "  ".join(f"{m:>3}" for m in MODES))
    for a in MODES: print(f"{a:>4} " + "  ".join(f"{'yes' if b in COMPAT[a] else ' no':>3}" for b in MODES))
    assert all((b in COMPAT[a]) == (a in COMPAT[b]) for a in MODES for b in MODES), "matrix must be symmetric"
    print("symmetric: True;  S on a node needs parent in IS/IX:", [m for m in MODES if can_lock_child(m, "S")],
          " X/IX/SIX needs parent in IX/SIX:", [m for m in MODES if can_lock_child(m, "X")])
