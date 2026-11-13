"""
Small, deterministic simulations of the ideas in Module 15 (standard library only):
consistent hashing, quorum reads and writes, two-phase commit blocking, cache-aside with a stampede.
"""
import bisect, hashlib, random, threading, time
from collections import Counter

def h(key):                                    # a stable 32-bit hash (Python's hash() is randomised per process)
    return int(hashlib.md5(str(key).encode()).hexdigest()[:8], 16)

# ----------------------------------------------------------------------------------------- 1. partitioning
print("== 1. Adding a node: hash(key) mod N versus consistent hashing (10,000 keys)")
keys = [f"user{i}" for i in range(10_000)]
def mod_owner(key, n): return h(key) % n
moved_mod = sum(mod_owner(k, 4) != mod_owner(k, 5) for k in keys)
print(f"   mod N, 4 -> 5 nodes: {moved_mod / len(keys):.0%} of the keys move")

class Ring:
    def __init__(self, nodes, vnodes=100):
        self.points = sorted((h(f"{n}#{v}"), n) for n in nodes for v in range(vnodes))
        self.hashes = [p for p, _ in self.points]
    def owner(self, key):
        i = bisect.bisect(self.hashes, h(key)) % len(self.points)
        return self.points[i][1]
r4, r5 = Ring(["A", "B", "C", "D"]), Ring(["A", "B", "C", "D", "E"])
moved_ring = sum(r4.owner(k) != r5.owner(k) for k in keys)
only_to_new = all(r5.owner(k) == "E" for k in keys if r4.owner(k) != r5.owner(k))
print(f"   consistent hashing, 4 -> 5 nodes: {moved_ring / len(keys):.0%} of the keys move (ideal 20%), and every moved key went to the new node: {only_to_new}")
load = Counter(r5.owner(k) for k in keys)
print("   load per node with 100 virtual nodes each:", dict(sorted(load.items())))
r1 = Ring(["A", "B", "C", "D", "E"], vnodes=1); load1 = Counter(r1.owner(k) for k in keys)
print("   load per node with 1 virtual node each   :", dict(sorted(load1.items())), "(much less even)")

# ----------------------------------------------------------------------------------------- 2. quorums
print("\n== 2. Quorums: N = 3 replicas, a write reaches W of them, a read asks R of them")
def quorum_stale_probability(N, W, R, trials=20000, seed=1):
    rnd = random.Random(seed); stale = 0
    for _ in range(trials):
        written = set(rnd.sample(range(N), W))          # replicas that have version 2 (the others still hold version 1)
        asked = set(rnd.sample(range(N), R))
        if not (written & asked): stale += 1            # the read saw only old copies
    return stale / trials
for W, R in [(1, 1), (2, 1), (1, 2), (2, 2), (3, 1), (1, 3)]:
    p = quorum_stale_probability(3, W, R)
    print(f"   W={W} R={R}  R+W={W+R} {'> N: always overlaps' if W + R > 3 else '<= N: can miss  '}  stale reads: {p:.1%}")

# ----------------------------------------------------------------------------------------- 3. two-phase commit
print("\n== 3. Two-phase commit: the coordinator fails after the participants voted yes")
class Participant:
    def __init__(self, name): self.name, self.state = name, "init"
    def prepare(self): self.state = "prepared"; return "yes"         # promises to commit if told to: now holds its locks
    def decide(self, d): self.state = d
parts = [Participant("orders-db"), Participant("payments-db")]
votes = [p.prepare() for p in parts]
print("   phase 1: votes =", votes, "-> states:", [p.state for p in parts])
coordinator_alive = False                                            # the coordinator crashes before sending the decision
if coordinator_alive:
    for p in parts: p.decide("committed")
print("   coordinator crashed before phase 2 -> participant states:", [p.state for p in parts],
      "(they cannot commit or abort on their own: they are BLOCKED holding locks until the coordinator recovers)")
print("   happy path for comparison: all vote yes -> commit; any 'no' -> abort. Two round trips and forced log writes at every step.")

# ----------------------------------------------------------------------------------------- 4. caching
print("\n== 4. Cache-aside, and a cache stampede on a hot key")
class Backend:
    def __init__(self): self.calls = 0; self.lock = threading.Lock()
    def load(self, key):
        with self.lock: self.calls += 1
        time.sleep(0.05)                                              # a slow database query
        return f"value-of-{key}"
def cache_aside(cache, backend, key):
    if key in cache: return cache[key]                                # hit
    value = backend.load(key); cache[key] = value; return value       # miss: load and fill
def stampede(use_single_flight):
    cache, backend, locks, guard = {}, Backend(), {}, threading.Lock()
    def get(key):
        if key in cache: return cache[key]
        if not use_single_flight: return cache_aside(cache, backend, key)
        with guard: lock = locks.setdefault(key, threading.Lock())
        with lock:                                                    # only one thread per key loads; the others wait and then hit
            return cache_aside(cache, backend, key)
    threads = [threading.Thread(target=get, args=("hot",)) for _ in range(50)]
    [t.start() for t in threads]; [t.join() for t in threads]
    return backend.calls
print("   50 simultaneous requests for one cold key -> database calls without protection:", stampede(False))
print("   the same with per-key single-flight locking -> database calls:", stampede(True))
rnd = random.Random(7); cache, backend = {}, Backend(); backend.load = lambda k: (setattr(backend, "calls", backend.calls + 1), k)[1]
weights = [1 / (i + 1) for i in range(1000)]                           # skewed (Zipf-like) popularity
reqs = rnd.choices(range(1000), weights, k=20000)
for k in reqs: cache_aside(cache, backend, k)
print(f"   skewed workload, unbounded cache: {1 - backend.calls / len(reqs):.1%} hit ratio ({backend.calls} database reads for {len(reqs)} requests)")
