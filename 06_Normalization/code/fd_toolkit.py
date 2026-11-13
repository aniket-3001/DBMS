"""A small toolkit for functional-dependency theory (Module 06).
FDs are written as strings like "A->BC; CD->E" over single-letter attributes (or use 'AB' style sets).
Functions: closure, candidate_keys, canonical_cover, project_fds, is_bcnf, bcnf_decompose, is_3nf,
synthesize_3nf, lossless_join, dependency_preserving."""
from itertools import combinations


def parse(s):
    fds = []
    for part in s.replace("\n", ";").split(";"):
        part = part.strip()
        if part:
            l, r = part.split("->")
            fds.append((frozenset(l.replace(",", "").replace(" ", "")), frozenset(r.replace(",", "").replace(" ", ""))))
    return fds


def fmt(attrs):
    return "".join(sorted(attrs))


def show(fds):
    return ", ".join(f"{fmt(l)}->{fmt(r)}" for l, r in fds)


def closure(attrs, fds):
    """Attribute closure alpha+ under F."""
    result = set(attrs)
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            if l <= result and not r <= result:
                result |= r
                changed = True
    return frozenset(result)


def implies(fds, fd):
    l, r = fd
    return r <= closure(l, fds)


def is_superkey(attrs, R, fds):
    return closure(attrs, fds) >= frozenset(R)


def candidate_keys(R, fds):
    R = frozenset(R)
    keys = []
    for k in range(1, len(R) + 1):
        for comb in combinations(sorted(R), k):
            c = frozenset(comb)
            if any(key <= c for key in keys):
                continue
            if closure(c, fds) >= R:
                keys.append(c)
    return keys


def canonical_cover(fds):
    """Textbook algorithm (union rule, then remove extraneous attributes one at a time)."""
    fc = [(l, r) for l, r in fds]
    changed = True
    while changed:
        changed = False
        # union rule
        merged = {}
        for l, r in fc:
            merged[l] = merged.get(l, frozenset()) | r
        new = list(merged.items())
        if new != fc:
            fc, changed = new, True
        # extraneous attributes
        for i, (l, r) in enumerate(fc):
            for a in sorted(l):
                if len(l) > 1:
                    rest = fc[:i] + [(l - {a}, r)] + fc[i + 1:]
                    if a in closure(l - {a}, fc) | closure(l - {a}, rest) and r <= closure(l - {a}, fc):
                        fc[i] = (l - {a}, r); changed = True; break
            else:
                for a in sorted(r):
                    if len(r) > 1:
                        rest = fc[:i] + [(l, r - {a})] + fc[i + 1:]
                        if a in closure(l, rest):
                            fc[i] = (l, r - {a}); changed = True; break
                else:
                    continue
                break
            if changed:
                break
    return [(l, r - l) for l, r in fc if r - l]


def project_fds(Ri, fds):
    """Restriction of F+ to schema Ri (as a list of minimal non-trivial FDs X -> Y)."""
    Ri = frozenset(Ri)
    out = []
    for k in range(1, len(Ri) + 1):
        for comb in combinations(sorted(Ri), k):
            x = frozenset(comb)
            y = (closure(x, fds) & Ri) - x
            if y:
                out.append((x, y))
    return out


def is_bcnf(R, fds):
    R = frozenset(R)
    for l, r in project_fds(R, fds):
        if not (closure(l, fds) >= R):
            return False, (l, r)
    return True, None


def bcnf_decompose(R, fds, prefer=None):
    """BCNF decomposition; `prefer` optionally orders violating FDs (list of (lhs,rhs) strings)."""
    result = [frozenset(R)]
    while True:
        for Ri in list(result):
            viol = [(l, r) for l, r in project_fds(Ri, fds) if not (closure(l, fds) >= Ri)]
            if viol:
                if prefer:
                    pl = [parse(f"{a}->{b}")[0] for a, b in prefer]
                    viol.sort(key=lambda v: next((i for i, p in enumerate(pl) if p[0] == v[0]), 99))
                l, r = viol[0]
                a = closure(l, fds) & Ri
                result.remove(Ri)
                result += [a, Ri - (a - l)]
                break
        else:
            return result


def is_3nf(R, fds):
    R = frozenset(R)
    prime = set().union(*candidate_keys(R, fds)) if candidate_keys(R, fds) else set()
    for l, r in project_fds(R, fds):
        if closure(l, fds) >= R:
            continue
        if not (r - l) <= prime:
            return False
    return True


def synthesize_3nf(R, fds):
    fc = canonical_cover(fds)
    schemas = []
    for l, r in fc:
        s = l | r
        if not any(s <= t for t in schemas):
            schemas.append(frozenset(s))
    if not any(any(k <= s for k in candidate_keys(R, fds)) for s in schemas):
        schemas.append(frozenset(candidate_keys(R, fds)[0]))
    return [s for s in schemas if not any(s < t for t in schemas)]


def lossless_join(R, decomposition, fds):
    """Chase test for a lossless-join decomposition (works for any number of schemas)."""
    R = sorted(R); n = len(decomposition)
    table = [{a: ("a" if a in Ri else f"b{i}{a}") for a in R} for i, Ri in enumerate(decomposition)]
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            for i in range(n):
                for j in range(i + 1, n):
                    if all(table[i][a] == table[j][a] for a in l):
                        for a in r:
                            if table[i][a] != table[j][a]:
                                keep = "a" if "a" in (table[i][a], table[j][a]) else min(table[i][a], table[j][a])
                                old = {table[i][a], table[j][a]} - {keep}
                                for row in table:
                                    if row[a] in old:
                                        row[a] = keep
                                changed = True
    return any(all(v == "a" for v in row.values()) for row in table)


def dependency_preserving(R, decomposition, fds):
    for l, r in fds:
        result = set(l)
        changed = True
        while changed:
            changed = False
            for Ri in decomposition:
                t = closure(result & Ri, fds) & Ri
                if not t <= result:
                    result |= t; changed = True
        if not r <= result:
            return False, (l, r)
    return True, None
