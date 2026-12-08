"""Copy the ReefLED light's whole 4 MB memory to the PC in small pieces. READ ONLY.

Each piece is its own file, so a dropped connection loses one piece, not everything.
Run it again and it carries on where it stopped.

Usage: python backup_in_pieces.py <backup folder> <copy name> [baud]
"""
import hashlib
import pathlib
import subprocess
import sys

PORT = "COM3"             # change to your adapter's port, e.g. /dev/ttyUSB0
TOTAL = 0x400000          # 4 MB
PIECE = 0x40000           # 256 kB
TRIES = 3

folder = pathlib.Path(sys.argv[1])
name = sys.argv[2]
baud = sys.argv[3] if len(sys.argv) > 3 else "115200"
pieces = folder / f"{name}-pieces"
pieces.mkdir(parents=True, exist_ok=True)


def read_piece(start: int, target: pathlib.Path) -> bool:
    cmd = [sys.executable, "-I", "-m", "esptool", "--chip", "esp8266", "--port", PORT,
           "--baud", baud, "--before", "no-reset", "--after", "no-reset",
           "read-flash", hex(start), hex(PIECE), str(target)]
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if done.returncode == 0 and target.exists() and target.stat().st_size == PIECE:
        return True
    target.unlink(missing_ok=True)
    last = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()][-1:]
    print(f"   failed: {last}", flush=True)
    return False


for start in range(0, TOTAL, PIECE):
    target = pieces / f"{start:06x}.bin"
    if target.exists() and target.stat().st_size == PIECE:
        print(f"{start:#08x} already saved", flush=True)
        continue
    for attempt in range(1, TRIES + 1):
        print(f"{start:#08x} reading (try {attempt})", flush=True)
        if read_piece(start, target):
            break
    else:
        print(f"STOPPED at {start:#08x}: the chip no longer answers.", flush=True)
        sys.exit(2)

whole = folder / f"{name}.bin"
with whole.open("wb") as out:
    for start in range(0, TOTAL, PIECE):
        out.write((pieces / f"{start:06x}.bin").read_bytes())
print(f"COMPLETE {whole.name} {whole.stat().st_size} bytes sha256 "
      f"{hashlib.sha256(whole.read_bytes()).hexdigest()}", flush=True)
