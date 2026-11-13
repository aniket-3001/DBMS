"""B+-tree with insertion (split) and deletion (borrow / merge).  n = max number of POINTERS per node
(so a node holds at most n-1 keys).  Conventions (textbook, Silberschatz):
  * leaf overflow (n keys): left leaf keeps ceil(n/2) keys, the right gets the rest, first key of right is COPIED up
  * internal overflow (n+1 pointers): left keeps ceil((n+1)/2) pointers, middle key is PUSHED up
  * min leaf keys = ceil((n-1)/2); min internal pointers = ceil(n/2)
  * underflow: borrow from left sibling if it can spare, else from right, else merge (left preferred)
left_heavy=False gives the lecture-slide (Ramakrishnan) leaf split: the left leaf keeps floor(n/2) keys."""
import math


class Node:
    def __init__(self, leaf):
        self.leaf, self.keys, self.kids, self.next = leaf, [], [], None


class BPlusTree:
    def __init__(self, n, left_heavy=True):
        self.n, self.left_heavy = n, left_heavy
        self.root = Node(True)

    # ---------- search ----------
    def find_leaf(self, k):
        x = self.root
        while not x.leaf:
            i = 0
            while i < len(x.keys) and k >= x.keys[i]:
                i += 1
            x = x.kids[i]
        return x

    def search(self, k):
        return k in self.find_leaf(k).keys

    # ---------- insert ----------
    def insert(self, k):
        r = self._ins(self.root, k)
        if r:
            key, right = r
            nr = Node(False)
            nr.keys, nr.kids = [key], [self.root, right]
            self.root = nr

    def _ins(self, x, k):
        n = self.n
        if x.leaf:
            if k in x.keys:
                return None
            x.keys.append(k); x.keys.sort()
            if len(x.keys) <= n - 1:
                return None
            cut = math.ceil(n / 2) if self.left_heavy else n // 2
            right = Node(True)
            right.keys, x.keys = x.keys[cut:], x.keys[:cut]
            right.next, x.next = x.next, right
            return right.keys[0], right
        i = 0
        while i < len(x.keys) and k >= x.keys[i]:
            i += 1
        r = self._ins(x.kids[i], k)
        if not r:
            return None
        key, child = r
        x.keys.insert(i, key); x.kids.insert(i + 1, child)
        if len(x.kids) <= n:
            return None
        lp = math.ceil((n + 1) / 2)             # pointers kept on the left
        up = x.keys[lp - 1]
        right = Node(False)
        right.keys, right.kids = x.keys[lp:], x.kids[lp:]
        x.keys, x.kids = x.keys[:lp - 1], x.kids[:lp]
        return up, right

    # ---------- delete ----------
    def delete(self, k):
        self._del(self.root, k, None, 0)
        if not self.root.leaf and len(self.root.kids) == 1:
            self.root = self.root.kids[0]

    def _min_keys(self, x):
        return math.ceil((self.n - 1) / 2) if x.leaf else math.ceil(self.n / 2) - 1

    def _del(self, x, k, parent, idx):
        if x.leaf:
            if k in x.keys:
                x.keys.remove(k)
        else:
            i = 0
            while i < len(x.keys) and k >= x.keys[i]:
                i += 1
            self._del(x.kids[i], k, x, i)
        if parent is not None and len(x.keys) < self._min_keys(x):
            self._fix(x, parent, idx)

    def _fix(self, x, p, i):
        left = p.kids[i - 1] if i > 0 else None
        right = p.kids[i + 1] if i + 1 < len(p.kids) else None
        mn = self._min_keys(x)
        if left and len(left.keys) > mn:                       # borrow from left
            if x.leaf:
                x.keys.insert(0, left.keys.pop()); p.keys[i - 1] = x.keys[0]
            else:
                x.keys.insert(0, p.keys[i - 1]); x.kids.insert(0, left.kids.pop())
                p.keys[i - 1] = left.keys.pop()
            return
        if right and len(right.keys) > mn:                     # borrow from right
            if x.leaf:
                x.keys.append(right.keys.pop(0)); p.keys[i] = right.keys[0]
            else:
                x.keys.append(p.keys[i]); x.kids.append(right.kids.pop(0))
                p.keys[i] = right.keys.pop(0)
            return
        if left:                                               # merge x into left
            self._merge(left, x, p, i - 1)
        else:                                                  # merge right into x
            self._merge(x, right, p, i)

    def _merge(self, a, b, p, i):                              # merge b into a; remove p.keys[i]
        if a.leaf:
            a.keys += b.keys; a.next = b.next
        else:
            a.keys += [p.keys[i]] + b.keys; a.kids += b.kids
        del p.keys[i]; del p.kids[i + 1]

    # ---------- display ----------
    def levels(self):
        out, lvl = [], [self.root]
        while lvl:
            out.append(" ".join("[" + " ".join(map(str, x.keys)) + "]" for x in lvl))
            lvl = [c for x in lvl if not x.leaf for c in x.kids]
        return out

    def height(self):
        h, x = 1, self.root
        while not x.leaf:
            x, h = x.kids[0], h + 1
        return h

    def dot(self):
        """Graphviz source (HTML-label nodes) for the notes."""
        lines = ['digraph G { node [shape=plaintext, fontname="Helvetica", fontsize=10]; edge [arrowsize=0.6];']
        ids, order, lvl = {}, [], [self.root]
        while lvl:
            for x in lvl:
                ids[id(x)] = f"n{len(ids)}"
            order.append(lvl)
            lvl = [c for x in lvl if not x.leaf for c in x.kids]
        for lv in order:
            for x in lv:
                fill = "#ecf8f2" if x.leaf else "#eef4ff"
                cells = "".join(f'<TD>{k}</TD>' for k in x.keys) or "<TD> </TD>"
                lines.append(f'{ids[id(x)]} [label=<<TABLE BORDER="1" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3" BGCOLOR="{fill}"><TR>{cells}</TR></TABLE>>];')
        for lv in order:
            for x in lv:
                if not x.leaf:
                    for c in x.kids:
                        lines.append(f"{ids[id(x)]} -> {ids[id(c)]};")
        for lv in order[-1:]:
            lines.append("{rank=same; " + " ".join(ids[id(x)] for x in lv) + "}")
            for a, b in zip(lv, lv[1:]):
                lines.append(f"{ids[id(a)]} -> {ids[id(b)]} [constraint=false, color=gray50, style=dashed];")
        lines.append("}")
        return "\n".join(lines)


def build(n, keys, **kw):
    t = BPlusTree(n, **kw)
    for k in keys:
        t.insert(k)
    return t


def show(title, t):
    print(title)
    for l in t.levels():
        print("   ", l)


if __name__ == "__main__":
    K = [2, 3, 5, 7, 11, 17, 19, 23, 29, 31]
    print("=== Exercise 14.3 / 14.4 ===")
    for n in (4, 6, 8):
        t = build(n, K)
        show(f"n={n} built from {K}", t)
        for op, k in (("insert", 9), ("insert", 10), ("insert", 8), ("delete", 23), ("delete", 19)):
            getattr(t, op)(k)
            show(f"   after {op} {k}", t)
    print("\n=== Quiz 3 Q4 (n=3, keys 2 3 5 7 4 17 19 23 29 31, in that order) ===")
    t = BPlusTree(3)
    for k in [2, 3, 5, 7, 4, 17, 19, 23, 29, 31]:
        t.insert(k)
        print(f"after {k:2d}: height {t.height()}  ", " | ".join(t.levels()))
    print("\n=== Tutorial-7 Q2 (n=3, keys 2 3 5 7 11 17 19 23 29 31) ===")
    t = BPlusTree(3)
    for k in K:
        t.insert(k)
        print(f"after {k:2d}: height {t.height()}  ", " | ".join(t.levels()))
