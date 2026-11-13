"""Verification code for Module 11: counterexamples (Ex 16.3), size estimates (16.5, 16.6), join-order counts
(16.12-16.14), decorrelation (16.15), a join-order dynamic program, and EXPLAIN QUERY PLAN demos (16.1)."""
import itertools, math, random, sqlite3, pathlib

HERE = pathlib.Path(__file__).resolve().parent


def rows(con, q):
    return sorted(con.execute(q).fetchall(), key=lambda r: tuple(str(x) for x in r))


print("=== Exercise 16.3: counterexamples ===")
c = sqlite3.connect(":memory:")
c.executescript("""create table r(a,b); create table s(a,b); insert into r values (1,2); insert into s values (1,3);""")
print("(a) pi_A(r - s):", rows(c, "select a from (select * from r except select * from s)"),
      " pi_A(r) - pi_A(s):", rows(c, "select a from r except select a from s"))
c.executescript("""create table r2(a,b); insert into r2 values (1,2),(1,5);""")
print("(b) sigma_{B<4}(A G max(B)):", rows(c, "select * from (select a, max(b) as b from r2 group by a) where b<4"),
      " A G max(B)(sigma_{B<4}):", rows(c, "select a, max(b) as b from r2 where b<4 group by a"))
print("(c) with min: ", rows(c, "select * from (select a, min(b) as b from r2 group by a) where b<4"),
      rows(c, "select a, min(b) as b from r2 where b<4 group by a"))
# (e)
c.executescript("""create table e1(a,b); create table e2(a,c); insert into e1 values (1,2); insert into e2 values (2,3);""")
print("(e) sigma_{C=1}(E1 left join E2):", rows(c, "select * from (select e1.a,b,c from e1 left join e2 on e1.a=e2.a) where c=1"),
      " E1 left join sigma_{C=1}(E2):", rows(c, "select e1.a,b,c from e1 left join (select * from e2 where c=1) e2 on e1.a=e2.a"))
# (d) natural right outer join not associative: search small instances, schemas R(A,B) S(B,C) T(C,D)
def nat_right(L, ls, R, rs):
    common = [x for x in ls if x in rs]; out_schema = ls + [x for x in rs if x not in ls]; out = []
    for t in R:
        m = False
        for u in L:
            if all(u[ls.index(x)] == t[rs.index(x)] for x in common):
                m = True; d = dict(zip(ls, u)); d.update(zip(rs, t)); out.append(tuple(d[x] for x in out_schema))
        if not m:
            d = dict.fromkeys(out_schema); d.update(zip(rs, t)); out.append(tuple(d[x] for x in out_schema))
    return out, out_schema
found = None
vals = (1, 2)
tuples = list(itertools.product(vals, vals))
subsets = [list(x) for k in (1, 2) for x in itertools.combinations(tuples, k)]
SR, SS, ST = ["A", "B"], ["B", "C"], ["A", "D"]          # R(A,B), S(B,C), T(A,D): R shares B with S and A with T
for R in subsets:
    for S in subsets:
        for T in subsets:
            l1, s1 = nat_right(R, SR, S, SS); lhs, sl = nat_right(l1, s1, T, ST)
            r1, s2 = nat_right(S, SS, T, ST); rhs, sr = nat_right(R, SR, r1, s2)
            key = lambda rows_, sch: sorted((tuple(dict(zip(sch, t)).get(x) for x in "ABCD") for t in rows_), key=str)
            if key(lhs, sl) != key(rhs, sr) and not found:
                found = (R, S, T, key(lhs, sl), "ABCD", key(rhs, sr), "ABCD")
print("(d) R(A,B), S(B,C), T(A,D):  R =", found[0], " S =", found[1], " T =", found[2])
print("    (R rjoin S) rjoin T =", found[3], "  columns", found[4])
print("    R rjoin (S rjoin T) =", found[5], "  columns", found[6])
R, S, T = [(1, 2)], [(2, 3)], [(4, 5)]                    # the instance used in the notes
l1, s1 = nat_right(R, SR, S, SS); lhs, sl = nat_right(l1, s1, T, ST)
r1, s2 = nat_right(S, SS, T, ST); rhs, sr = nat_right(R, SR, r1, s2)
print("    notes' instance R={(1,2)} S={(2,3)} T={(4,5)}:", lhs, sl, "vs", rhs, sr)

print("\n=== Exercise 16.4: multiset  A ∩ B = (A ∪ B) - (A-B) - (B-A) with 4 and 3 copies ===")
a, b = 4, 3
print("lhs (intersection) copies:", min(a, b), "  rhs copies:", (a + b) - max(a - b, 0) - max(b - a, 0))

print("\n=== Exercise 16.2: randomised check of the equivalences ===")
random.seed(1)
ok = True
for _ in range(300):
    cc = sqlite3.connect(":memory:")
    cc.executescript("create table e1(a,b); create table e2(a,c); create table e3(a,c); create table e(a,b,c);")
    for t in ("e1", "e2", "e3", "e"):
        for _ in range(random.randint(0, 5)):
            cc.execute(f"insert into {t} values ({','.join(str(random.randint(0,3)) for _ in range(3 if t=='e' else 2))})")
    # (a) E1 ⋈θ (E2 ∪ E3) = (E1 ⋈θ E2) ∪ (E1 ⋈θ E3)   (θ: e1.a = x.a)
    l = rows(cc, "select distinct e1.a,e1.b,x.a,x.c from e1, (select * from e2 union select * from e3) x where e1.a=x.a")
    r = rows(cc, "select e1.a,e1.b,e2.a,e2.c from e1,e2 where e1.a=e2.a union select e1.a,e1.b,e3.a,e3.c from e1,e3 where e1.a=e3.a")
    ok &= (l == r)
    # (b) sigma_theta(A G sum(C)(E)) = A G sum(C)(sigma_theta(E)), theta on A only
    l = rows(cc, "select * from (select a, sum(c) s from e group by a) where a>1")
    r = rows(cc, "select a, sum(c) s from e where a>1 group by a")
    ok &= (l == r)
print("(a) and (b) agree on 300 random instances:", ok)

print("\n=== Exercises 16.5 / 16.6: size estimates ===")
n1, n2, n3 = 1000, 1500, 750
print("16.5 (keys A, C, E): |r1 join r2 join r3| <=", n1)
j12 = n1 * n2 / max(900, 1100); j23 = n2 * n3 / max(50, 100)
print(f"16.6: |r1 join r2| ~ {j12:.1f} (= 15000/11);  |(r1 join r2) join r3| ~ {j12 * n3 / max(50, 100):.0f}")
print(f"      alternative first join r2 join r3 ~ {j23:.0f} tuples (larger), so join r1,r2 first")

print("\n=== Exercises 16.12-16.14: number of join orders / DP work ===")
def trees(leaves):
    if len(leaves) == 1:
        yield leaves[0]; return
    n = len(leaves)
    for k in range(1, n):
        for left in itertools.combinations(leaves, k):
            right = [x for x in leaves if x not in left]
            for lt in trees(list(left)):
                for rt in trees(right):
                    yield (lt, rt)
for n in range(2, 6):
    cnt = sum(1 for _ in trees(list(range(n)))) // 1
    # ordered pairs counted: each unordered split appears twice -> that is exactly the number of ordered complete binary trees
    print(f"n={n}: enumerated {cnt:4d} ordered join trees; formula (2(n-1))!/(n-1)! = {math.factorial(2*(n-1)) // math.factorial(n-1)}")
print("DP subset-pair work (all splits of all subsets):", [(n, sum(math.comb(n, k) * (2**k - 2) for k in range(2, n + 1))) for n in range(2, 8)],
      " vs 3^n:", [3**n for n in range(2, 8)])
print("left-deep orders n!:", [math.factorial(n) for n in range(2, 8)], " DP bound n*2^(n-1):", [n * 2**(n-1) for n in range(2, 8)])

print("\n=== Exercise 16.15: decorrelation on a small bank database ===")
b = sqlite3.connect(":memory:")
b.executescript("""create table account(account_number, branch_name, balance);
insert into account values ('A-1','Brighton',100),('A-2','Brighton',900),('A-3','Brighton',900),('A-4','Bronx',50),('A-5','Perry',700),('A-6','Bronx',50),('A-7','Mianus',10);""")
nested = rows(b, "select S.account_number from account S where S.branch_name like 'B%' and S.balance = (select max(T.balance) from account T where T.branch_name = S.branch_name)")
decor = rows(b, "with t1 as (select branch_name, max(balance) as m from account group by branch_name) select account.account_number from account, t1 where account.branch_name like 'B%' and account.branch_name = t1.branch_name and account.balance = t1.m")
semi = rows(b, "select account_number from account where branch_name like 'B%' and exists (select 1 from (select branch_name, max(balance) m from account group by branch_name) t1 where t1.branch_name = account.branch_name and t1.m = account.balance)")
print(nested, nested == decor == semi)

print("\n=== join-order dynamic programming (cost = sum of intermediate result sizes) on 16.6 ===")
card = {"r1": 1000, "r2": 1500, "r3": 750}
V = {("C", "r1"): 900, ("C", "r2"): 1100, ("E", "r2"): 50, ("E", "r3"): 100}
attrs = {"r1": "ABC", "r2": "CDE", "r3": "EF"}
def join_size(sz1, set1, sz2, set2):
    shared = set("".join(attrs[x] for x in set1)) & set("".join(attrs[x] for x in set2))
    if not shared: return sz1 * sz2
    d = max(max(V.get((x, r), 1) for r in set1 | set2 if (x, r) in V) for x in shared)
    return sz1 * sz2 / d
best = {frozenset([r]): (0, card[r], r) for r in card}
for k in (2, 3):
    for S in map(frozenset, itertools.combinations(card, k)):
        cand = []
        for sub in range(1, k):
            for A in map(frozenset, itertools.combinations(sorted(S), sub)):
                B = S - A
                if A in best and B in best:
                    size = join_size(best[A][1], A, best[B][1], B)
                    cost = best[A][0] + best[B][0] + (size if k < 3 else 0)
                    cand.append((cost, size, f"({best[A][2]} ⋈ {best[B][2]})"))
        best[S] = min(cand)
        print(sorted(S), "best cost %.0f, size %.0f, plan %s" % best[S])

print("\n=== Exercise 16.1: EXPLAIN QUERY PLAN (SQLite) on the university database ===")
u = sqlite3.connect(":memory:"); u.executescript((HERE / "university.sql").read_text())
def plan(title, q):
    print(f"-- {title}\n   {q}")
    for r in u.execute("explain query plan " + q): print("   plan:", r[3])
plan("(a) equality on student.name, no index", "select * from student where name = 'Zhang'")
u.execute("create index student_name_idx on student(name)")
plan("(b) same query with an index on student(name)", "select * from student where name = 'Zhang'")
plan("(c) join of three relations", "select s.name, c.title from student s join takes t on s.ID=t.ID join course c on c.course_id=t.course_id where s.dept_name='Comp. Sci.'")
plan("(d) aggregation with grouping", "select dept_name, avg(salary) from instructor group by dept_name")
plan("(f) NOT IN with an aggregate subquery", "select name from instructor where salary not in (select max(salary) from instructor group by dept_name)")
plan("(g) correlated subquery", "select name from instructor i where salary > (select avg(salary) from instructor j where j.dept_name = i.dept_name)")
plan("(h) single-row update", "update student set tot_cred = 100 where ID = '00128'")
