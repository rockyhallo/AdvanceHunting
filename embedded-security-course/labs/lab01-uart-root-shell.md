# Lab 1 — UART to Root Shell

**Module:** 1 · **Time:** 2–3 h · **Hardware:** old router/IP camera, USB-UART (3.3 V), multimeter, logic analyzer (optional)

> Only use a device you own.

## Goal
Find the UART on a real board, determine its pinout and baud rate, and get a console.

## Diagrams

### Wiring (cross TX/RX, never connect VCC)

```text
   USB-UART adapter (3.3 V)              Target board header
  ┌──────────────────────┐              ┌──────────────────┐
  │                  GND ├──────────────┤ GND              │
  │                  RXD ├──────────────┤ TX  (device out) │
  │                  TXD ├──────────────┤ RX  (device in)  │
  │                  VCC │   ✗ open     │ VCC 3.3 V        │
  └──────────────────────┘              └──────────────────┘
  Check the target's voltage first: a 5 V adapter can damage a 3.3 V or 1.8 V SoC.
```

### Decision path once you're connected

```mermaid
flowchart TD
    C([Console connected]) --> L{Readable boot log?}
    L -- "garbage chars" --> BR[Wrong baud rate: re-measure] --> C
    L -- "nothing" --> SW[TX/RX swapped, or wrong pin] --> C
    L -- yes --> S{Shell after boot?}
    S -- "root prompt" --> ROOT([Root: document & stop])
    S -- "login prompt" --> CR[Try documented default creds] --> ROOT
    S -- "no input accepted" --> UB{Bootloader<br/>interrupt key?}
    CR -- fail --> UB
    UB -- yes --> ENV["printenv → append init=/bin/sh<br/>to bootargs → boot"] --> ROOT
    UB -- no --> NEXT([Move to JTAG / flash dump: Lab 2])
```

## Steps
1. **Recon.** Find the FCC ID on the label and look up the internal photos on fccid.io. Open the case, photograph the PCB, identify SoC, flash and RAM from their markings. Write down the part numbers.
2. **Find candidates.** Look for 4-pin headers or 4 pads in a row near the SoC.
3. **GND:** power off, continuity test against the shield or the power jack's outer barrel.
4. **VCC:** power on, the pin with a steady 3.3 V. **Do not connect it.**
5. **TX:** the pin whose voltage fluctuates for the first ~10 s after power-on. On a logic analyzer, measure the narrowest pulse and compute the baud rate.
6. **Connect:** adapter GND→GND, adapter RX→device TX, adapter TX→device RX. `picocom -b 115200 /dev/ttyUSB0`.
7. **Observe the boot log.** Record: bootloader name and version, kernel version, kernel command line, flash partition table (`mtdparts`).
8. **Get a shell.** Try in this order:
   - Press Enter: is there a shell already? Try `id`.
   - Login prompt: try the vendor default credentials from the manual. Do not brute force.
   - Interrupt the bootloader (`Hit any key to stop autoboot`), then `printenv`. In U-Boot: `setenv bootargs "${bootargs} init=/bin/sh"; boot`.

## Deliverable: a one-page finding write-up
| Field | Your answer |
|---|---|
| Device / FW version | |
| Interface & pinout | |
| Baud rate | |
| Access obtained (none / bootloader / user / root) | |
| Root cause | |
| Recommended fix (reference Module 1 checklist) | |
| BORE: does this help attack *other* units? | |

## Stretch
- Use `cat /proc/mtd` and `dd` to copy each partition to a USB stick or over `nc`. That is your input for Lab 2.
- Locate the JTAG header and try to get an IDCODE with OpenOCD or JTAGenum.
