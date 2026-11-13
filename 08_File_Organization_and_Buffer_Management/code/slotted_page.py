"""Slotted-page demo: variable-length records inside one block."""
class SlottedPage:
    def __init__(self, size=100):
        self.size = size
        self.slots = []          # (offset, length) or None (deleted); entry index = slot id
        self.data = bytearray(size)
        self.free_end = size     # records grow from the end towards the header

    def header_bytes(self):      # n entries + free-end pointer + (offset,len) per slot, 2 bytes each
        return 2 * (2 + 2 * len(self.slots))

    def free_space(self):
        return self.free_end - self.header_bytes()

    def insert(self, rec: bytes):
        if len(rec) + 4 > self.free_space():
            return None
        self.free_end -= len(rec)
        self.data[self.free_end:self.free_end + len(rec)] = rec
        self.slots.append((self.free_end, len(rec)))
        return len(self.slots) - 1

    def read(self, slot):
        o, l = self.slots[slot]
        return bytes(self.data[o:o + l])

    def delete(self, slot):
        o, l = self.slots[slot]
        self.slots[slot] = None
        # compact: shift every record stored before (at lower offsets than) o towards the end
        self.data[self.free_end + l:o + l] = self.data[self.free_end:o]
        self.slots = [None if s is None else ((s[0] + l, s[1]) if s[0] < o else s) for s in self.slots]
        self.free_end += l


if __name__ == "__main__":
    p = SlottedPage(100)
    ids = [p.insert(x) for x in (b"Srinivasan,Comp.Sci", b"Wu,Finance", b"Mozart,Music")]
    print("slots", ids, "free", p.free_space())
    p.delete(ids[1])
    print("after delete free", p.free_space())
    print(p.read(0), p.read(2))      # slot ids unchanged although records moved
