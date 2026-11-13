"""Log-based recovery (redo phase + undo phase with compensation log records) and an ARIES analysis pass.
Log records: ('start',T) ('update',T,X,old,new) ('clr',T,X,val) ('commit',T) ('abort',T) ('checkpoint',[active])"""


def recover(log, db):
    """db: dict with the disk contents at the crash (possibly stale). Returns (db, new_log_records, redo_set, undone)."""
    db = dict(db); new = []
    last_cp = max((i for i, r in enumerate(log) if r[0] == "checkpoint"), default=-1)
    undo = set(log[last_cp][1]) if last_cp >= 0 else set()
    for r in log[last_cp + 1:]:                                    # redo phase: repeat history
        if r[0] == "start": undo.add(r[1])
        elif r[0] == "update": db[r[2]] = r[4]
        elif r[0] == "clr": db[r[2]] = r[3]
        elif r[0] in ("commit", "abort"): undo.discard(r[1])
    todo = set(undo)
    for r in reversed(log):                                         # undo phase: backwards
        if not todo: break
        if r[0] == "update" and r[1] in todo:
            db[r[2]] = r[3]; new.append(("clr", r[1], r[2], r[3]))
        elif r[0] == "start" and r[1] in todo:
            new.append(("abort", r[1])); todo.discard(r[1])
    return db, new, undo


def show(rs): return ", ".join("<" + ", ".join(map(str, r)) + ">" for r in rs)


if __name__ == "__main__":
    base = [("start", "T0"), ("update", "T0", "A", 1000, 950), ("update", "T0", "B", 2000, 2050), ("commit", "T0"),
            ("start", "T1"), ("update", "T1", "C", 700, 600), ("commit", "T1")]
    stale = {"A": 1000, "B": 2000, "C": 700}
    for name, n in (("(a) crash before <T0 commit>", 3), ("(b) crash before <T1 commit>", 6), ("(c) crash after <T1 commit>", 7)):
        for disk in (stale, {"A": 950, "B": 2050, "C": 600}):      # recovery must work whatever reached the disk
            db, new, undo = recover(base[:n], disk)
            print(name, "| disk was", disk, "->", db, "| undone:", sorted(undo), "| new log:", show(new))
    print("\nCheckpoint example: T1 commits before the checkpoint; T2 spans it; T3 commits after; T4 active at the crash")
    log = [("start", "T1"), ("update", "T1", "P", 1, 2), ("commit", "T1"), ("start", "T2"), ("update", "T2", "Q", 1, 2),
           ("checkpoint", ["T2"]), ("start", "T3"), ("update", "T3", "R", 1, 2), ("commit", "T2"), ("commit", "T3"),
           ("start", "T4"), ("update", "T4", "S", 1, 2)]
    print(recover(log, {"P": 2, "Q": 2, "R": 1, "S": 2}))
    print("\nExercise 19.7: log WITHOUT the compensation records (incorrect) vs correct log")
    wrong = [("start", "T1"), ("update", "T1", "A", 1000, 900), ("start", "T2"), ("update", "T2", "A", 1000, 2000), ("commit", "T2")]
    right = [("start", "T1"), ("update", "T1", "A", 1000, 900), ("clr", "T1", "A", 1000), ("abort", "T1"),
             ("start", "T2"), ("update", "T2", "A", 1000, 2000), ("commit", "T2")]
    print("incorrect log ->", recover(wrong, {"A": 1000})[0], "(T2's committed 2000 is lost)")
    print("correct log   ->", recover(right, {"A": 1000})[0])
    print("\nExercise 19.1: undoing in forward vs reverse order (A: 1 -> 2 -> 3)")
    ups = [("A", 1, 2), ("A", 2, 3)]
    a = {"A": 3}
    for x, old, new in ups: a[x] = old
    b = {"A": 3}
    for x, old, new in reversed(ups): b[x] = old
    print("forward undo gives A =", a["A"], "(wrong);  reverse undo gives A =", b["A"])

    print("\n== ARIES analysis pass on a small log ==")
    LOG = [  # (lsn, txn, kind, page, prevLSN)
        (1, "T1", "update", "P1", None), (2, "T2", "update", "P2", None), (3, "T1", "update", "P3", 1),
        (4, None, "checkpoint", None, None), (5, "T2", "update", "P1", 2), (6, "T1", "commit", None, 3),
        (7, "T3", "update", "P4", None), (8, "T1", "end", None, 6), (9, "T3", "update", "P2", 7)]
    cp_dirty = {"P1": 1, "P2": 2, "P3": 3}                       # DirtyPageTable at the checkpoint: page -> RecLSN
    cp_active = {"T1": 3, "T2": 2}                               # active txns -> LastLSN
    dirty, undo = dict(cp_dirty), dict(cp_active)
    redo_lsn = min(dirty.values())
    for lsn, t, kind, page, prev in LOG:
        if lsn <= 4: continue
        if t and kind != "end" and t not in undo: undo[t] = lsn
        if kind == "update":
            undo[t] = lsn
            if page not in dirty: dirty[page] = lsn
        if kind == "end": undo.pop(t, None)
        if kind == "commit": pass
    print("RedoLSN =", redo_lsn, "| dirty pages (RecLSN) =", dirty, "| undo-list (LastLSN) =", undo)
