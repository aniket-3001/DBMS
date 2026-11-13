"""Extendible hashing simulator.  The directory is indexed by the first i bits (prefix=True, textbook /
Garcia-Molina convention used in Quiz 3) or by the last i bits (prefix=False, lecture-slide convention)."""


class Bucket:
    def __init__(self, depth):
        self.depth, self.items = depth, []


class ExtendibleHash:
    def __init__(self, cap, width=4, prefix=True):
        self.cap, self.width, self.prefix = cap, width, prefix
        self.gd = 0
        self.dir = [Bucket(0)]
        self.history = []                       # snapshots: (gd, {bucket_id: (local depth, items)})

    def _idx(self, h):
        b = format(h, f"0{self.width}b")
        return int(b[:self.gd], 2) if self.prefix and self.gd else (int(b[-self.gd:], 2) if self.gd else 0)

    def _bit(self, h, depth):                  # the bit that decides the split at local depth `depth`
        b = format(h, f"0{self.width}b")
        return int(b[depth]) if self.prefix else int(b[-(depth + 1)])

    def insert(self, h):
        while True:
            b = self.dir[self._idx(h)]
            if len(b.items) < self.cap:
                b.items.append(h)
                break
            if b.depth == self.gd:              # directory must double
                self.dir = [x for x in self.dir for _ in (0, 1)] if self.prefix else self.dir + self.dir
                self.gd += 1
            b.depth += 1
            nb = Bucket(b.depth)
            old, b.items = b.items, []
            for x in old:
                (nb if self._bit(x, b.depth - 1) else b).items.append(x)
            for j in range(len(self.dir)):      # repoint the directory entries
                if self.dir[j] is b:
                    k = format(j, f"0{self.gd}b")
                    pos = (b.depth - 1) if self.prefix else (self.gd - b.depth)
                    if k[pos] == "1":
                        self.dir[j] = nb
        self.history.append(self.snapshot())

    def snapshot(self):
        seen, out = {}, []
        for j, b in enumerate(self.dir):
            if id(b) not in seen:
                seen[id(b)] = len(seen)
            out.append(seen[id(b)])
        buckets = {}
        for b in self.dir:
            buckets[id(b)] = (b.depth, sorted(format(x, f"0{self.width}b") for x in b.items))
        return self.gd, list(buckets.values())

    def show(self):
        print("global depth", self.gd)
        done = set()
        for j, b in enumerate(self.dir):
            lab = format(j, f"0{self.gd}b") if self.gd else "-"
            print(f"  {lab} -> local {b.depth}: {[format(x, f'0{self.width}b') for x in b.items]}")


def quiz3_q5(prefix):
    h = ExtendibleHash(3, 4, prefix)
    for v in range(15, -1, -1):
        h.insert(v)
    return h


if __name__ == "__main__":
    for prefix in (True, False):
        print("\n######## Quiz 3 Q5, directory indexed by the", "FIRST" if prefix else "LAST", "i bits")
        h = ExtendibleHash(3, 4, prefix)
        for v in range(15, -1, -1):
            h.insert(v)
            gd, bks = h.history[-1]
            print(f"after {v:04b}: i={gd}  buckets:", " ".join(f"{d}:{{{','.join(it)}}}" for d, it in bks))
        # option checks: (i, set) appearing as one bucket's content at some time (i = global depth at the time)
        opts = {"i=2; {1000} only": (2, {"1000"}, True), "i=2; {1111,1011}": (2, {"1111", "1011"}, False),
                "i=3; {1011,0011}": (3, {"1011", "0011"}, False), "i=3; {1111,1011}": (3, {"1111", "1011"}, False)}
        for name, (i, s, only) in opts.items():
            hit = any(gd == i and any((set(it) == s) for d, it in bks) for gd, bks in h.history)
            print(f"   {name:24s} -> occurs: {hit}")

    print("\n######## Lecture example (bucket capacity 4, last 2 bits, start: A=4 12 32 16, B=1 5 21, C=10, D=15 7 19)")
    h = ExtendibleHash(4, 8, prefix=False)
    for v in (4, 12, 32, 16, 1, 5, 21, 10, 15, 7, 19):
        h.insert(v)
    h.show()
    for v in (13, 20, 9):
        h.insert(v)
        print("after inserting", v)
        h.show()
