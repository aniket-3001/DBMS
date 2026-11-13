"""Cost formulas and small simulations for Module 10 (sorting, joins) - verifies the numbers in the notes."""
import heapq
import math


def passes(N, M):
    """External merge sort passes (slides): 1 + ceil(log_{M-1} ceil(N/M))."""
    runs, p = math.ceil(N / M), 1
    while runs > 1:
        runs = math.ceil(runs / (M - 1)); p += 1
    return p


def sort_io(N, M):
    return 2 * N * passes(N, M)


def external_sort_runs(tuples, mem_blocks, tuples_per_block=1, key=lambda t: t[0]):
    """Return the runs of every pass (a merge takes mem_blocks-1 runs at a time)."""
    cap = mem_blocks * tuples_per_block
    runs = [sorted(tuples[i:i + cap], key=key) for i in range(0, len(tuples), cap)]
    history = [runs]
    while len(runs) > 1:
        k = mem_blocks - 1
        runs = [list(heapq.merge(*runs[i:i + k], key=key)) for i in range(0, len(runs), k)]
        history.append(runs)
    return history


def bnlj_reads(b_outer, b_inner, M, reserve_for_inner=1):
    """Block nested-loop join: the outer relation is read in chunks of M - reserve blocks."""
    chunk = M - reserve_for_inner
    return b_outer + math.ceil(b_outer / chunk) * b_inner


def bnlj_simulated(b_outer, b_inner, M):
    reads, i = 0, 0
    while i < b_outer:
        n = min(M - 1, b_outer - i); reads += n; i += n      # load a chunk of the outer relation
        reads += b_inner                                      # scan the whole inner relation once
    return reads


def hash_join_two_pass_ok(bs, M):
    """Smaller relation's partitions (bs/(M-1) blocks each) must fit in M-1 blocks."""
    return math.ceil(bs / (M - 1)) <= M - 1


def min_M_two_pass_hash(b_small):
    M = 2
    while not hash_join_two_pass_ok(b_small, M):
        M += 1
    return M


if __name__ == "__main__":
    print("--- sorting (slides): 8 pages ---")
    for M in (3, 5):
        print(f"M={M}: passes={passes(8, M)}, I/O={sort_io(8, M)}")
    print("passes for N=1_000_000 pages: M=3 ->", passes(10**6, 3), " M=11 ->", passes(10**6, 11), " M=101 ->", passes(10**6, 101))

    print("\n--- Exercise 15.1 (memory = 3 one-tuple blocks) ---")
    T = [("kangaroo", 17), ("wallaby", 21), ("emu", 1), ("wombat", 13), ("platypus", 3), ("lion", 8),
         ("warthog", 4), ("zebra", 11), ("meerkat", 6), ("hyena", 9), ("hornbill", 2), ("baboon", 12)]
    idx = {t: f"t{i + 1}" for i, t in enumerate(T)}
    for p, runs in enumerate(external_sort_runs(T, 3)):
        print(f"pass {p} (2-way merge, memory 3 blocks):", [[idx[t] for t in r] for r in runs])
    # the printed key merges 3 runs at a time (needs 4 blocks: 3 inputs + 1 output)
    cap, runs = 3, [sorted(T[i:i + 3]) for i in range(0, 12, 3)]
    r2 = [list(heapq.merge(*runs[i:i + 3])) for i in range(0, 4, 3)]
    print("textbook-key style (3-way merge):", [[idx[t] for t in r] for r in r2])

    print("\n--- Quiz 4: block nested-loop join, 500 and 200 blocks, 40 buffers ---")
    for outer, inner in ((200, 500), (500, 200)):
        print(f"outer={outer}: M-1 chunk: {bnlj_reads(outer, inner, 40)} (sim {bnlj_simulated(outer, inner, 40)});"
              f"   all 40 buffers hold outer: {bnlj_reads(outer, inner, 40, 0)}")

    print("\n--- Quiz 4: two-pass hash join ---")
    for b in (1000, 2000):
        print(f"smaller relation {b} blocks -> min M = {min_M_two_pass_hash(b)}  (sqrt={math.sqrt(b):.2f})")
    print("M=33: 32 partitions of ceil(1000/32)=", math.ceil(1000 / 32), "blocks <= 32 ok;  M=32: ceil(1000/31)=", math.ceil(1000 / 31), "> 31 fail")

    print("\n--- Exercise 15.3: r1 (20000 tuples, 25/block) join r2 (45000 tuples, 30/block) ---")
    br, bs = 20000 // 25, 45000 // 30
    print("blocks:", br, bs)
    print("nested loop, r1 outer: transfers", 20000 * bs + br, " seeks", 20000 + br)
    print("nested loop, r2 outer: transfers", 45000 * br + bs, " seeks", 45000 + bs)
    for M in (102,):
        for o, i, nm in ((br, bs, "r1"), (bs, br, "r2")):
            ch = math.ceil(o / (M - 2))
            print(f"block NLJ M={M}, {nm} outer: transfers {ch * i + o}, seeks {2 * ch}")
        nh = math.ceil(br / (M - 1))
        print(f"hash join M={M}: build r1 ({br}), partitions nh>={nh}; transfers 3*(br+bs)+4*nh = {3 * (br + bs) + 4 * nh}; no recursion needed:",
              M > nh + 1)
        srt = lambda b: 2 * b * (math.ceil(math.log(b / M, M - 1)) + 1)
        print(f"merge join (unsorted inputs): sort costs {srt(br)} + {srt(bs)} + merge {br + bs} = {srt(br) + srt(bs) + br + bs}")
    print("hash join, plain 3(br+bs) =", 3 * (br + bs))
