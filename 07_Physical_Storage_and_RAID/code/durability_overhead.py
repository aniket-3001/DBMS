"""Replication versus erasure coding: storage overhead and probability of data loss (simple independent-failure model)."""
from math import comb

def loss_probability(n_total, tolerated, p):
    """Data is lost when MORE than `tolerated` of the n_total pieces are lost; each piece lost independently with probability p."""
    return sum(comb(n_total, k) * p**k * (1 - p)**(n_total - k) for k in range(tolerated + 1, n_total + 1))

schemes = [
    ("1 copy (no redundancy)", 1, 0, 1.0),
    ("RAID 1 mirror (2 copies)", 2, 1, 2.0),
    ("3-way replication", 3, 2, 3.0),
    ("erasure code 6 data + 3 parity", 9, 3, 9 / 6),
    ("erasure code 10 data + 4 parity", 14, 4, 14 / 10),
]
p = 0.01
print(f"probability that any one piece is lost before it can be repaired: p = {p}")
print(f"{'scheme':34s} {'overhead':>9s} {'failures tolerated':>19s} {'P(data loss)':>14s}")
for name, n, tol, overhead in schemes:
    print(f"{name:34s} {overhead:8.2f}x {tol:19d} {loss_probability(n, tol, p):14.2e}")
