"""Disk geometry and performance calculations used in the Storage module.  Run: python3 disk_calculations.py"""
KB, MB, GB = 2**10, 2**20, 2**30

def geometry(capacity_bytes, cylinders, surfaces, block_bytes):
    per_cyl = capacity_bytes / cylinders
    blocks_per_cyl = per_cyl / block_bytes
    blocks_per_track = blocks_per_cyl / surfaces
    return per_cyl, blocks_per_cyl, blocks_per_track

print("Tutorial-6 / self-test Q2: 10 GB usable, 256 cylinders, 20 surfaces (10 platters x 2), 4 KB blocks")
pc, bc, bt = geometry(10 * GB, 256, 20, 4 * KB)
print(f"  bytes per cylinder = {pc/MB:.1f} MB ; blocks per cylinder = {bc:.0f} ; blocks per track = {bt:.0f}")
print(f"  address = cylinder 0..255, surface 0..19, block 0..{int(bt)-1}")
print("Quiz-3 Q2: 10 GB, 256 cylinders, 20 surfaces, 8 KB blocks")
pc, bc, bt = geometry(10 * GB, 256, 20, 8 * KB)
print(f"  bytes per cylinder = {pc/MB:.1f} MB ; blocks per cylinder = {bc:.0f} ; blocks per track = {bt:.0f}")
print(f"  address = cylinder 0..255, surface 0..19, block 0..{int(bt)-1}")
print("  (if 'GB' meant 10^9 bytes: bytes/cylinder =", 10**10/256/1e6, "MB, not a whole number of blocks:", 10**10/256/(8*KB), ")")

rpm = 3840; rot = 60 / rpm * 1000
print(f"\n3840 RPM: one rotation = {rot:.3f} ms ; average rotational latency = {rot/2:.3f} ms")
blocks_per_track = 512
print(f"Tutorial disk: 512 usable blocks/track (20% of the track is gaps) -> per-rotation transfer of {blocks_per_track*4/1024:.1f} MB usable")
block_time = 0.8 * rot / blocks_per_track
print(f"  time for one 4 KB block to pass under the head = {block_time:.4f} ms (the block itself takes 80% of its slot)")
print(f"  average random block read = seek 20 + latency {rot/2:.3f} + transfer {block_time:.4f} = {20 + rot/2 + block_time:.3f} ms")
print(f"  sustained sequential transfer rate (usable) = {blocks_per_track*4*KB/(rot/1000)/MB:.1f} MB/s")

print("\nRAID-5 four-disk parity question (Tutorial 6 Q4 / self-test Q4): disk1=01100 disk2=10101")
x = int("01100", 2) ^ int("10101", 2); print("  disk3 XOR disk4 must equal", format(x, "05b"))
for a, b in (("00111", "00010"), ("01010", "10011"), ("10101", "00111"), ("01111", "10101")):
    r = int(a, 2) ^ int(b, 2); print(f"  {a} and {b}: XOR = {r:05b} -> {'OK' if r == x else 'no'}")

print("\nMTTF examples from the lecture")
print("  100 disks, MTTF 100,000 h  -> system MTTF =", 100000 / 100, "h =", round(100000/100/24, 1), "days")
mttf, mttr = 100000, 10
mttdl = mttf**2 / (2 * mttr)
print(f"  mirrored pair: MTTDL = MTTF^2/(2*MTTR) = {mttdl:.2e} h = {mttdl/8760:,.0f} years")

print("\nFlash translation table (Ex 12.3): 64 GB flash, 4096-byte pages, 32-bit (4-byte) entries")
pages = 64 * GB // 4096; print(f"  pages = {pages:,} ; table = {pages*4/MB:.0f} MB")
