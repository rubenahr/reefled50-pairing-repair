# Red Sea ReefLED 50 will not pair: one memory block, rewritten over USB

A ReefLED 50 ran, but the ReefBeat app could not add it, and its Wi-Fi name had lost the `RSLED50` in front. One 4 kB block of its memory chip had gone blank. Rewriting that single block through a USB adapter and three soldered wires brought the light back on its original board: it paired and works.

This is the write-up of that one repair, with the wiring, the commands and the checks. Nothing here needs a new board.

> **Read this first.** One light, one repair, done by an owner, not a technician. Opening the light ends any warranty. You do this at your own risk. No connection to Red Sea; ReefLED and ReefBeat are Red Sea's names. See [Limits and warnings](#limits-and-warnings) and the [note on what happened after the first power-off](#what-happened-after-the-first-power-off).

## Contents

- [How to tell it is this fault](#how-to-tell-it-is-this-fault)
- [What was broken](#what-was-broken)
- [What you need](#what-you-need)
- [Wiring: three wires and one solder bridge](#wiring-three-wires-and-one-solder-bridge)
- [The repair, step by step](#the-repair-step-by-step)
- [Afterwards](#afterwards)
- [What happened after the first power-off](#what-happened-after-the-first-power-off)
- [Why the block went blank](#why-the-block-went-blank)
- [Limits and warnings](#limits-and-warnings)

## How to tell it is this fault

- The light's own Wi-Fi network shows up as a dash and a number, for example `-1234567`, instead of `RSLED50-1234567`.
- The ReefBeat app cannot find or add the light, and the 15-second factory reset changes nothing.
- The light is alive. Join its Wi-Fi and ask it who it is. The reply is malformed, so a browser may show nothing; use this command:

```
curl --http0.9 http://192.168.4.1/device-info
```

A damaged light answers with `"hw_model":""` and a name that starts with a dash. A healthy one answers `"hw_model":"RSLED50"` behind a normal `HTTP/1.1 200 OK` line.

If your light shows no Wi-Fi at all, or stays dark, this is a different fault and this guide does not apply.

## What was broken

The light is built around an ESP8266 Wi-Fi chip (an Espressif ESP-WROOM-02 module) with a 4 MB flash memory. Reading that memory out and comparing it with Red Sea's program file, version 2.1.1, showed one difference: the 4 kB block at address `0x7d000` held only zeros. Every other byte of the program was correct. That is 1 block out of 1,024.

That block happens to hold short pieces of text: `RSLED50`, `POST`, `Content-Type`, `HTTP/1.` Without them:

- the light cannot build its own name, so the Wi-Fi name starts with a dash;
- every reply is missing its first line and its type, so the app throws the replies away;
- the light no longer recognises a "do this" request (`POST`), so it cannot be told to join a Wi-Fi or to update itself.

The last point is why no reset and no update over Wi-Fi can fix it. The repair has to go in through the board.

## What you need

- A USB-to-serial adapter with **3.3 V signals**. A CP2102 adapter was used here; its data sheet limits the signal to 3.6 V. Do not use a 5 V adapter.
- Three thin wires, a soldering iron, and a multimeter with a continuity beep.
- A computer with Python 3 and [esptool](https://github.com/espressif/esptool) (version 5.7.0 was used).
- The light's own power supply. The adapter does not power the light.

## Wiring: three wires and one solder bridge

Open the light and find the small red board marked `RS50-BTM v0.1` with the metal Wi-Fi module on it (sold as a spare under the name "electronic board top"). Next to the module is a row of six empty holes marked `JP1`. Hole 1 is the end nearest the `RS50-BTM` print; hole 6 is next to the `JP1` label.

![The board with the six JP1 holes numbered: hole 1 to GND, hole 4 to TXD, hole 5 to RXD on the adapter; holes 1 and 2 joined by a solder bridge](wiring.jpg)

Wire colours do not matter. Go by the names printed on your adapter.

| JP1 hole | Signal on the board | Connect to |
|---|---|---|
| 1 | GND | Adapter GND |
| 2 | IO0 | Solder bridge to hole 1, only during the repair |
| 3 | 3V3 | Nothing |
| 4 | RXD (the chip listens) | Adapter TXD |
| 5 | TXD (the chip talks) | Adapter RXD |
| 6 | RST | Nothing |

**Solder with the light unplugged. Leave the adapter's 3V3 and 5V pins unconnected.** The light runs from its own supply; a second supply on the same line can damage the board or the computer.

The bridge between holes 1 and 2 is what puts the chip into programming mode at power-up. The button on the light does not do this. After soldering, check with the beep that holes 2 and 3, 3 and 4, 4 and 5, and 5 and 6 are *not* joined.

## The repair, step by step

Nothing is written to the light until step 6. Every step before it only reads.

The commands are written for Windows. On Linux or macOS use `tool-env/bin/python`, a port such as `/dev/ttyUSB0` in place of `COM3`, and `sha256sum` / `md5sum` in place of `certutil`.

### 1. Install the tool

```
python -m venv tool-env
tool-env\Scripts\python -m pip install esptool
```

### 2. Talk to the chip

Plug the adapter into the computer, then plug in the light. With the bridge in place the chip waits for commands and the light does not start its program.

```
tool-env\Scripts\python -m esptool --chip esp8266 --port COM3 --baud 115200 --before no-reset --after no-reset flash-id
```

Expected: an ESP8266EX with a 4 MB flash (here manufacturer `c8`, device `4016`). No answer: swap the wires on holes 4 and 5, then unplug the light and plug it in again. There is no reset wire, so a power cycle is the reset; it is also needed after any command that fails halfway.

### 3. Back up the whole memory, twice

```
tool-env\Scripts\python -m esptool --chip esp8266 --port COM3 --baud 115200 --before no-reset --after no-reset read-flash 0 0x400000 backup1.bin
tool-env\Scripts\python -m esptool --chip esp8266 --port COM3 --baud 115200 --before no-reset --after no-reset read-flash 0 0x400000 backup2.bin
certutil -hashfile backup1.bin SHA256
certutil -hashfile backup2.bin SHA256
```

Each read takes several minutes. The two fingerprints must be identical; if they are not, the connection is unreliable and nothing should be written.

A faster speed (460800) broke off part-way here. If a read still breaks off, use [`backup_in_pieces.py`](backup_in_pieces.py): it reads the memory in 256 kB pieces, carries on where it stopped, and joins the pieces at the end.

Keep the backup: it holds everything needed to put the light back as it was. **Keep it private.** It contains your Wi-Fi name and password.

### 4. Get a known-good copy of the program

The light keeps a second copy of its program at address `0x274000`, left there by its last update. In this light that copy was intact and identical to Red Sea's file. Read it out:

```
tool-env\Scripts\python -m esptool --chip esp8266 --port COM3 --baud 115200 --before no-reset --after no-reset read-flash 0x274000 571808 good.bin
certutil -hashfile good.bin MD5
```

For version 2.1.1 the file is 571,808 bytes and its MD5 is `a1091eb7891de852d890e7eb07602f13`. If your MD5 matches, you hold the genuine program and need nothing from the internet.

If it does not match, your light has another version or no second copy: stop here. Red Sea's update server hands out the same file to any light that asks, with the MD5 in its reply, so that is the other source. This repository does not contain the program file.

### 5. Find the damage

[`find_damage.py`](find_damage.py) compares the backup with the good file in 4 kB blocks and saves the good version of every block that differs. It only reads.

```
tool-env\Scripts\python find_damage.py backup1.bin good.bin
```

Here the answer was one line: `block at 0x7d000 differs (all zeros)`. Your damaged block may sit at another address; use the address the script prints. If it lists more than a few blocks, the two files are different versions. Do not write anything in that case.

### 6. Write the one block back

```
tool-env\Scripts\python -m esptool --chip esp8266 --port COM3 --baud 115200 --before no-reset --after no-reset write-flash 0x7d000 block-7d000.bin
```

The address and the file name must belong together. This erases and rewrites 4 kB and touches nothing else, so settings and the rest of the program stay exactly as they were.

### 7. Check it

```
tool-env\Scripts\python -m esptool --chip esp8266 --port COM3 --baud 115200 --before no-reset --after no-reset read-flash 0 0x8c000 program-after.bin
tool-env\Scripts\python find_damage.py program-after.bin good.bin
```

The script must now report `0 damaged block(s)`.

## Afterwards

1. Unplug the light and remove the solder bridge between holes 1 and 2. With the bridge left in, the light never starts its program. Check with the beep that the two holes are separate.
2. Plug the light in. Its Wi-Fi name is complete again (`RSLED50-` and the number). Here it was right on the first start.
3. Add the light in the ReefBeat app as if it were new. If the name is still short, hold the button for 15 seconds once more: the earlier reset had saved the broken name.
4. When it works, unsolder the three wires, clean the area around the holes well, and close the light.

Result here: the light joined the home Wi-Fi, answered in the correct form, reported version 2.1.1 (still the current one in December 2026) and paired in the app.

## What happened after the first power-off

This part is not flattering, so it belongs here.

After the repair the light paired and worked. Then it was unplugged, the three wires were unsoldered, and it was moved to the aquarium. Plugged in again, it did not start for about twenty minutes of trying: two status LEDs on, no Wi-Fi name, no reaction to the button. That is the same look as in programming mode. Then it started normally. It answers in the correct form again, with the right name and version, so the memory is intact.

Why those starts failed is not known. The first suspect is the area around holes 1 and 2 (a trace of flux or solder pulling IO0 low at power-on), not the memory. That is a guess. If your light does this after you remove the wires, look there first.

## Why the block went blank

Not known.

What was measured: exactly one erase block, on its exact boundaries, held zeros, and it accepted new data without complaint. What that suggests, as a guess: a single write that went wrong, for example during a dip in the supply while the light was saving something to the same chip. Memory that is wearing out usually shows scattered wrong bits, not one clean block.

The block is part of the program. The light writes there only when it installs an update; in daily use it saves its settings elsewhere on the same chip. If the same block goes blank again, the chip is failing and the board should be replaced. Keep the backup and the adapter so a repeat costs minutes.

## Limits and warnings

- This is one light, one repair, program version 2.1.1. The same program file also names the RSLED90, so the ReefLED 90 probably uses the same electronics; that was not tested.
- Opening the light ends any warranty. If yours is still covered, contact Red Sea support first; owners on forums report getting the controller replaced.
- Writing the wrong data, or to the wrong address, can leave the light unable to start. The two matching backups are what make that recoverable. Do not skip them.
- Never share your backup file: it contains your Wi-Fi name and password.
- The plain fix is a new board for the price of a part. This route costs an adapter and an evening, and it keeps a working board out of the bin.

## For reference: where things are in the 4 MB memory

Seen in this light, version 2.1.1:

| Address | Content |
|---|---|
| `0x000000` to `0x08bfff` | Running program (140 blocks of 4 kB) |
| `0x274000` to `0x2fffff` | Second copy of the program, left by the last update |
| `0x300000` to `0x3fafff` | Settings files (Wi-Fi, schedule, device name and so on) |
| `0x3fc000` to `0x3fffff` | The chip's own radio and Wi-Fi settings |

The number in the Wi-Fi name is the chip's own ID, written in decimal. It is not stored in the memory, so rewriting memory cannot change it.

## Files

- [`find_damage.py`](find_damage.py): compares a memory copy with the good program and saves the good version of each damaged block. Reads only.
- [`backup_in_pieces.py`](backup_in_pieces.py): reads the whole memory in pieces, for connections that break off. Reads only. Set your port at the top.
- [`wiring.jpg`](wiring.jpg): the wiring picture.

## Licence

Public domain ([The Unlicense](LICENSE)). Copy it, quote it, improve it.

Written in December 2026.
