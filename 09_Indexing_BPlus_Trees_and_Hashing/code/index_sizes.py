"""Index-size calculations for Tutorial 7 / Quiz 3 / Self Test (Emp and Dept relations)."""
import math

BLOCK, HDR = 8192, 100
USABLE = BLOCK - HDR                     # 8092 bytes per block
EMP_N, EMP_LEN, ID_LEN = 500, 500, 40
DEPT_N, DEPT_LEN, DNAME_LEN = 100, 200, 20
BPTR, RPTR = 6, 8


def blocks_for(entries, entry_size):
    per = USABLE // entry_size
    return per, math.ceil(entries / per)


print("usable bytes per block:", USABLE)
# ---------- sequential organisation ----------
emp_per = USABLE // EMP_LEN
emp_blocks = math.ceil(EMP_N / emp_per)
dept_per = USABLE // DEPT_LEN
dept_blocks = math.ceil(DEPT_N / dept_per)
print(f"SEQUENTIAL: Emp {emp_per}/block -> {emp_blocks} blocks;  Dept {dept_per}/block -> {dept_blocks} blocks")
print("  INDEX1 (primary on Emp.id) dense :", blocks_for(EMP_N, ID_LEN + RPTR), "(entries/block, blocks)")
print("  INDEX1 (primary on Emp.id) sparse:", blocks_for(emp_blocks, ID_LEN + BPTR), "(one entry per Emp block)")
# ---------- clustered organisation ----------
cl_rec = DEPT_LEN + 5 * EMP_LEN
cl_per = USABLE // cl_rec
print(f"CLUSTERED: dept+5 emps = {cl_rec} bytes; {cl_per} departments per block -> {math.ceil(DEPT_N / cl_per)} blocks"
      f" (3 would need {3 * cl_rec} > {USABLE})")
print("  INDEX1 (secondary on Emp.id) dense :", blocks_for(EMP_N, ID_LEN + RPTR))
print("  INDEX1 sparse: not meaningful (a secondary index key order differs from file order)")
print("INDEX2 on Dept.location (secondary, dense; 100 entries) as a function of the location length L:")
for L in (1, 10, 20, 40, 72, 73, 100, 150, 180):
    per, b = blocks_for(DEPT_N, L + RPTR)
    print(f"   L={L:3d} bytes: entry {L + RPTR:3d} B, {per:3d}/block -> {b} block(s)")
print("   largest L (location is part of a 200-byte tuple holding the 20-byte dname):", DEPT_LEN - DNAME_LEN)
# ---------- 4-level B+-tree with 100 key slots ----------
n = 101                                  # pointers per node
root_min, root_max = 2, n
int_min, int_max = math.ceil(n / 2), n
leaf_min, leaf_max = (n) // 2, n - 1     # keys in a leaf: floor((n)/2)=50 .. 100
print("B+-tree, 100 keys per node: root ptrs", (root_min, root_max), " interior ptrs", (int_min, int_max),
      " leaf keys", (leaf_min, leaf_max))
print("   min records:", root_min * int_min * int_min * leaf_min, "  max records:", root_max * n * n * leaf_max)
# ---------- exercise 14.8 ----------
print("Ex 14.8b: 10,000,000 inserts x 20 ms =", 10_000_000 * 0.020, "s =", round(10_000_000 * 0.020 / 3600, 1), "hours")
