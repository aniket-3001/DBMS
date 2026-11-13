"""Schedule analysis toolkit: precedence graph, conflict / view serializability, recoverability,
cascadelessness (ACA), strictness, and a 2PL deadlock check (also used by Module 13).

A schedule is written like  "r1(X), w1(Z), c1, a2"  (r/w = read/write, c = commit, a = abort)."""
import itertools
import re


def parse(s):
    ops = []
    for tok in re.findall(r"[rwca]\d+(?:\(\w+\))?", s.replace(" ", "").lower()):
        m = re.match(r"([rwca])(\d+)(?:\((\w+)\))?", tok)
        ops.append((m.group(1), int(m.group(2)), (m.group(3) or "").upper() or None))
    return ops


def fmt(ops):
    return ", ".join(f"{k}{t}({x})" if x else f"{k}{t}" for k, t, x in ops)


def txns(ops):
    return sorted({t for _, t, _ in ops})


def precedence_edges(ops):
    edges = {}
    for i, (k1, t1, x1) in enumerate(ops):
        for k2, t2, x2 in ops[i + 1:]:
            if x1 and x1 == x2 and t1 != t2 and "w" in (k1, k2) and k1 in "rw" and k2 in "rw":
                edges.setdefault((t1, t2), set()).add(x1)
    return edges


def topo_order(nodes, edges):
    nodes, edges = list(nodes), set(edges)
    order = []
    while nodes:
        free = [n for n in nodes if not any(b == n for a, b in edges)]
        if not free:
            return None                     # cycle
        n = free[0]; order.append(n); nodes.remove(n)
        edges = {(a, b) for a, b in edges if a != n}
    return order


def find_cycle(nodes, edges):
    adj = {n: [b for a, b in edges if a == n] for n in nodes}
    def dfs(n, path):
        if n in path:
            return path[path.index(n):] + [n]
        for m in adj[n]:
            c = dfs(m, path + [n])
            if c: return c
    for n in nodes:
        c = dfs(n, [])
        if c: return c


def conflict_serializable(ops):
    e = precedence_edges(ops)
    order = topo_order(txns(ops), e.keys())
    return order is not None, order, e


def view_serializable(ops):
    """Brute force: a schedule is view serializable if some serial order has the same reads-from and final writes."""
    ops = [o for o in ops if o[0] in "rw"]
    def reads_from(seq):
        last, rf = {}, []
        for k, t, x in seq:
            if k == "r": rf.append((t, x, last.get(x)))
            else: last[x] = t
        return sorted(rf, key=str), last
    base = reads_from(ops)
    ts = txns(ops)
    for perm in itertools.permutations(ts):
        serial = [o for t in perm for o in ops if o[1] == t]
        if reads_from(serial) == base:
            return True, list(perm)
    return False, None


def recoverability(ops):
    """Return (recoverable, cascadeless, strict, dirty_reads)."""
    last_writer, committed, aborted, dirty = {}, set(), set(), []
    commit_pos = {t: i for i, (k, t, _) in enumerate(ops) if k == "c"}
    reads_from = []                                    # (reader, writer, read position)
    writers_uncommitted = {}                           # item -> txn with an uncommitted write
    strict = True
    for i, (k, t, x) in enumerate(ops):
        if k == "w":
            w = last_writer.get(x)
            if w is not None and w != t and w not in committed and w not in aborted: strict = False
            last_writer[x] = t
        elif k == "r":
            w = last_writer.get(x)
            if w is not None and w != t:
                if w not in committed:
                    dirty.append((t, w, x)); strict = False
                reads_from.append((t, w, i))
        elif k == "c": committed.add(t)
        elif k == "a":
            aborted.add(t)
            for it, w in list(last_writer.items()):
                if w == t: del last_writer[it]
    cascadeless = not dirty
    recoverable = True
    for r, w, i in reads_from:
        if r in commit_pos and (w not in commit_pos or commit_pos[w] > commit_pos[r]): recoverable = False
        if w in [t for k, t, _ in ops if k == "a"]: recoverable = recoverable and r not in commit_pos
    return recoverable, cascadeless, strict, dirty


def two_phase_locking(ops):
    """Run the schedule under basic 2PL (S/X locks held until the transaction's last operation), delaying
    operations whose lock is not available. Returns (log, deadlocked, wait_for edges)."""
    last_op = {}
    for i, (k, t, x) in enumerate(ops):
        last_op[t] = i
    locks, pending, log, done = {}, {t: [] for t in txns(ops)}, [], set()
    queue = list(enumerate(ops))
    blocked = {}
    def can(t, k, x):
        holders = locks.get(x, {})
        others = {u: m for u, m in holders.items() if u != t}
        if k == "r": return all(m == "S" for m in others.values()) or not others
        return not others
    progress = True
    remaining = {t: [(i, o) for i, o in queue if o[1] == t] for t in txns(ops)}
    schedule_out = []
    while progress:
        progress = False
        # try operations in the original global order, each transaction in its own order
        for i, o in queue:
            k, t, x = o
            if (i, o) not in remaining[t] or remaining[t][0] != (i, o): continue
            if k in "rw":
                if not can(t, k, x):
                    blocked[t] = (k, x); continue
                m = locks.setdefault(x, {})
                m[t] = "X" if (k == "w" or m.get(t) == "X") else "S"
            remaining[t].pop(0); blocked.pop(t, None)
            schedule_out.append(o); progress = True
            if not remaining[t]:                       # transaction finished: release locks
                for it in list(locks):
                    locks[it].pop(t, None)
            break
    stuck = {t for t in remaining if remaining[t]}
    wait_for = set()
    for t in stuck:
        if t in blocked:
            k, x = blocked[t]
            for u in locks.get(x, {}):
                if u != t: wait_for.add((t, u))
    cyc = find_cycle(sorted(stuck), wait_for) if stuck else None
    return schedule_out, bool(stuck), wait_for, cyc


def run_numeric(ops_code, init):
    """Execute a schedule of arbitrary Python statements: [(txn, statement)], statements use dict `db` and local `v`."""
    db, loc = dict(init), {}
    for t, stmt in ops_code:
        exec(stmt, {}, {"db": db, "v": loc.setdefault(t, {})})
    return db


def report(name, s):
    ops = parse(s)
    cs, order, e = conflict_serializable(ops)
    print(f"--- {name}: {fmt(ops)}")
    print("   precedence edges:", {f"T{a}->T{b}": sorted(x) for (a, b), x in e.items()})
    print("   conflict serializable:", cs, ("serial order T" + ", T".join(map(str, order))) if cs else f"cycle {find_cycle(txns(ops), e.keys())}")
    vs, vo = view_serializable(ops)
    print("   view serializable:", vs, vo)
    rec, cl, st, dirty = recoverability(ops)
    print(f"   recoverable={rec}  cascadeless={cl}  strict={st}  dirty reads={dirty}")
    return ops


if __name__ == "__main__":
    report("Quiz 4 Q1", "r1(X), w1(Z), r2(X), r3(X), r1(Y), w2(Z), r3(Y), w3(Z), w1(Y)")
    out, dead, wf, cyc = two_phase_locking(parse("r1(X), w1(Z), r2(X), r3(X), r1(Y), w2(Z), r3(Y), w3(Z), w1(Y)"))
    print("   2PL: executed", fmt(out), "| deadlock:", dead, "| wait-for:", sorted(wf), "| cycle:", cyc)
    report("Quiz 4 Q4", "r1(X), r2(X), w1(Y), w1(X), w1(Z), c1, r2(Y), w2(Z), c2")
    report("Slide S (3 txns)", "r1(A), r3(B), r3(A), r2(B), r2(C), w3(B), w2(C), r1(C), w1(A), w1(C)")
    report("Slide S (A only)", "r1(A), w2(A), w1(A), w3(A), r1(A), w1(A), w2(A), w3(A)")
    report("Lost update", "r1(A), r2(A), w2(A), w1(A)")
    report("Dirty read, not recoverable (T8,T9)", "r8(A), w8(A), r9(A), w9(A), c9, r8(B), c8")
    report("Recoverable but cascading rollback (T10-T12)", "r10(A), r10(B), w10(A), r11(A), w11(A), r12(A)")
    report("Cascadeless", "w1(A), c1, r2(A), w2(A), c2")
    print("\nPractice 17.6 precedence graph: T1->T2,T1->T3,T1->T4,T2->T3,T2->T4,T3->T5,T4->T5 :",
          topo_order([1, 2, 3, 4, 5], [(1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 5), (4, 5)]))
    print("\n--- bank examples (A=1000, B=2000): T1 transfers 50 from A to B; T2 moves 10% of A to B")
    t1 = {"r": "v['a']=db['A']", "dec": "v['a']-=50", "w": "db['A']=v['a']", "rb": "v['b']=db['B']", "inc": "v['b']+=50", "wb": "db['B']=v['b']"}
    def T1(n): return (1, t1[n])
    t2 = {"r": "v['a']=db['A']; v['t']=v['a']*0.1", "w": "db['A']=v['a']-v['t']", "rb": "v['b']=db['B']", "wb": "db['B']=v['b']+v['t']"}
    def T2(n): return (2, t2[n])
    s1 = [T1("r"), T1("dec"), T1("w"), T1("rb"), T1("inc"), T1("wb"), T2("r"), T2("w"), T2("rb"), T2("wb")]
    s2 = [T2("r"), T2("w"), T2("rb"), T2("wb"), T1("r"), T1("dec"), T1("w"), T1("rb"), T1("inc"), T1("wb")]
    s3 = [T1("r"), T1("dec"), T1("w"), T2("r"), T2("w"), T1("rb"), T1("inc"), T1("wb"), T2("rb"), T2("wb")]
    s4 = [T1("r"), T1("dec"), T2("r"), T2("w"), T1("w"), T1("rb"), T1("inc"), T1("wb"), T2("rb"), T2("wb")]
    for name, s in (("Schedule 1 (T1;T2)", s1), ("Schedule 2 (T2;T1)", s2), ("Schedule 3 (interleaved)", s3), ("Schedule 4 (interleaved, bad)", s4)):
        r = run_numeric(s, {"A": 1000, "B": 2000}); print(f"  {name}: A={r['A']:.0f} B={r['B']:.0f} sum={r['A'] + r['B']:.0f}")
    print("\n--- interest example (A=B=1000): T1: A-=100,B+=100 ; T2: A*=1.06,B*=1.06")
    a1 = (1, "db['A']-=100"); b1 = (1, "db['B']+=100"); a2 = (2, "db['A']*=1.06"); b2 = (2, "db['B']*=1.06")
    for name, s in (("T1;T2", [a1, b1, a2, b2]), ("T2;T1", [a2, b2, a1, b1]), ("T1.A, T2.A, T2.B, T1.B", [a1, a2, b2, b1])):
        r = run_numeric(s, {"A": 1000, "B": 1000}); print(f"  {name}: A={r['A']:.0f} B={r['B']:.0f}")
