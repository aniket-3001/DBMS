"""OLAP: emulate CUBE and ROLLUP (SQLite has neither) with explicit GROUP BYs on the sales relation.
Run: python3 olap_cube_rollup.py"""
import sqlite3, itertools
con = sqlite3.connect(":memory:")
con.executescript("""create table sales(item_name text, color text, size text, quantity int);
insert into sales values
 ('skirt','dark','small',2),('skirt','dark','medium',5),('skirt','dark','large',1),
 ('skirt','pastel','small',11),('skirt','pastel','medium',9),('skirt','pastel','large',15),
 ('skirt','white','small',2),('skirt','white','medium',5),('skirt','white','large',3),
 ('dress','dark','small',2),('dress','dark','medium',6),('dress','dark','large',12),
 ('dress','pastel','small',4),('dress','pastel','medium',3),('dress','pastel','large',3),
 ('dress','white','small',2),('dress','white','medium',3),('dress','white','large',0);""")
ATTRS = ["item_name", "color", "size"]

def group_by_sets(sets):
    rows = []
    for s in sets:
        cols = [a if a in s else "null" for a in ATTRS]
        gb = f"group by {', '.join(s)}" if s else ""
        rows += con.execute(f"select {', '.join(cols)}, sum(quantity) from sales {gb}").fetchall()
    return rows

print("-- cross-tab item_name x color (sum of quantity)")
for r in con.execute("""select item_name, sum(case when color='dark' then quantity end) dark,
        sum(case when color='pastel' then quantity end) pastel, sum(case when color='white' then quantity end) white,
        sum(quantity) total from sales group by item_name"""): print(r)
print("total", con.execute("select sum(quantity) from sales").fetchone()[0])

cube_sets = [s for k in range(len(ATTRS), -1, -1) for s in itertools.combinations(ATTRS, k)]
cube = group_by_sets(cube_sets)
print("\nCUBE(item_name,color,size): groupings =", len(cube_sets), " result rows =", len(cube))
print("CUBE grouping sets:", [tuple(s) for s in cube_sets])

rollup_sets = [tuple(ATTRS[:k]) for k in range(len(ATTRS), -1, -1)]
roll = group_by_sets(rollup_sets)
print("\nROLLUP(item_name,color,size): groupings =", [tuple(s) for s in rollup_sets], " rows =", len(roll))
print("ROLLUP(item_name, color) rows (null = 'all'):")
for r in group_by_sets([("item_name","color"),("item_name",),()]): print("  ", r[:2], r[3])

print("\nrollup(item_name), rollup(color,size) -> grouping sets:",
      [tuple(a+b) for a in [("item_name",), ()] for b in [("color","size"),("color",),()]])
