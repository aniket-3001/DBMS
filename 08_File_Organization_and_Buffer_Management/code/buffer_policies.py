"""Buffer-replacement simulation: LRU vs MRU (with pinning) on a nested-loop join.

Join of r (R blocks) with s (S blocks): for each block of r, scan all of s.
Block-access trace: r0 s0 s1 .. s(S-1)  r1 s0 s1 .. ; r-block stays pinned while its s-scan runs.
"""
from collections import OrderedDict


def trace(R, S):
    t = []
    for i in range(R):
        t.append(("r", i))
        t += [("s", j) for j in range(S)]
    return t


def simulate(tr, frames, policy):
    buf = OrderedDict()       # key -> None ; order = recency (oldest first)
    misses = 0
    cur_r = None
    for n, blk in enumerate(tr):
        if blk[0] == "r":
            cur_r = blk
        if blk in buf:
            buf.move_to_end(blk)
            continue
        misses += 1
        if len(buf) >= frames:
            if policy == "LRU":
                buf.popitem(last=False)          # evict least recently used
            else:                                # MRU; the r-block being processed is pinned,
                for k in reversed(buf):          # finished r-blocks are tossed first
                    if k[0] == "r" and k != cur_r:
                        del buf[k]
                        break
                else:
                  for k in reversed(buf):
                    if k[0] == "s":
                        del buf[k]
                        break
                  else:
                    buf.popitem(last=False)
        buf[blk] = None
    return misses


if __name__ == "__main__":
    R, S, F = 3, 4, 4
    tr = trace(R, S)
    print("trace length", len(tr))
    for pol in ("LRU", "MRU"):
        print(pol, "block reads from disk:", simulate(tr, F, pol))
    # LRU: every s block is evicted just before it is needed again => R*S + R misses
    # MRU: keeps S-F+1... of s in memory across passes
