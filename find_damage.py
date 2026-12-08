"""Compare a copy of the light's memory with the genuine program file, block by block.

Reads only. For every 4 kB block that differs it says how the damaged block looks
and saves the good block as block-<address>.bin in the current folder.

Usage: python find_damage.py <copy of the light's memory> <genuine program file>
"""
import sys

BLOCK = 0x1000  # the memory chip erases and writes in 4 kB blocks

dump = open(sys.argv[1], "rb").read()
good = open(sys.argv[2], "rb").read()

found = 0
for start in range(0, len(good), BLOCK):
    want = good[start:start + BLOCK]
    have = dump[start:start + len(want)]
    if have == want:
        continue
    found += 1
    looks = {b"\x00": "all zeros", b"\xff": "all ones (erased)"}.get(bytes(set(have)), "mixed data")
    name = f"block-{start:05x}.bin"
    open(name, "wb").write(want)
    print(f"block at {start:#07x} differs ({looks}); good block saved as {name}")

print(f"{found} damaged block(s) in {len(good) // BLOCK + 1} program blocks")
if found > 4:
    print("Many blocks differ: this is probably a different program version. Do not write anything.")
