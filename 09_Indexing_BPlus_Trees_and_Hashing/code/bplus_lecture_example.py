"""The lecture's running B+-tree example (n = 5: up to 4 keys per node), with the slide convention for leaf splits."""
from bplus_tree import BPlusTree, Node, show


def leaf(*k):
    x = Node(True); x.keys = list(k); return x


def inner(keys, kids):
    x = Node(False); x.keys, x.kids = list(keys), list(kids); return x


def initial():
    t = BPlusTree(5, left_heavy=False)
    L = [leaf(2, 3, 5, 7), leaf(14, 16), leaf(19, 20, 22), leaf(24, 27, 29), leaf(33, 34, 38, 39)]
    for a, b in zip(L, L[1:]):
        a.next = b
    t.root = inner([13, 17, 24, 30], L)
    return t


def deletion_tree():
    t = BPlusTree(5, left_heavy=False)
    L = [leaf(2, 3), leaf(5, 7, 8), leaf(14, 16), leaf(19, 20, 22), leaf(24, 27, 29), leaf(33, 34, 38, 39)]
    for a, b in zip(L, L[1:]):
        a.next = b
    t.root = inner([17], [inner([5, 13], L[:3]), inner([24, 30], L[3:])])
    return t


if __name__ == "__main__":
    t = initial(); show("initial", t)
    t.insert(8); show("after insert 8 (leaf split copies 5 up; root splits and pushes 17 up)", t)
    print("search 5:", t.search(5), " search 15:", t.search(15))
    t = deletion_tree(); show("\ndeletion example tree", t)
    for k in (19, 20, 24):
        t.delete(k); show(f"after delete {k}", t)
