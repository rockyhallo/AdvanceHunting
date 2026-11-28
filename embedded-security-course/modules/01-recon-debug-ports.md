# Module 1 — Recon & Finding Debug Ports

## Why it matters
Manufacturers leave debug interfaces on production boards surprisingly often.
A live UART frequently drops you straight into a root shell or a bootloader prompt
— no exploit needed.

## Concepts

### Recon workflow
1. **External:** FCC ID on the label → search fccid.io for internal photos (often shows the board before you open it).
2. **Open the case:** photograph both sides of the PCB at high resolution.
3. **Identify chips:** SoC/MCU, flash (SPI NOR: 8-pin SOIC "25Q…"; NAND: TSOP-48; eMMC: BGA), RAM, radios.
4. **Read datasheets:** pinouts tell you where UART/JTAG/SWD pins route.
5. **Look for headers / test pads:** rows of 4 (UART), 2×5 / 2×7 / 2×10 (JTAG/SWD), labelled `TP`, `J`, `CN`.

### UART identification (Embedsys #9)
| Pin | How to find it |
|---|---|
| GND | Continuity to a shield/ground plane (multimeter beep) with power **off** |
| VCC | Steady 3.3 V (or 1.8/5 V) — **do not connect** it to your adapter |
| TX (device → you) | Fluctuates during boot as text is sent; idle-high |
| RX (you → device) | Steady, often pulled high, no activity |

**Baud rate:** measure the shortest pulse on a logic analyzer: `baud ≈ 1 / bit_time`.
8.68 µs → 115200. Common rates: 115200, 57600, 38400, 9600.

### JTAG vs SWD
- **JTAG:** TCK, TMS, TDI, TDO (+ TRST). Daisy-chainable, boundary scan, used on most SoCs.
- **SWD:** SWCLK, SWDIO — ARM Cortex-M's 2-wire variant.
- Unknown pinout? Tools like **JTAGulator** or open-source *JTAGenum* (Arduino/Pico) brute-force pin assignments by looking for a valid IDCODE.

## Real-world case studies

### 1. Router UART → root shell (*Practical RE Part 1: Hunting for Debug Ports*, Embedsys #48)
A consumer router series: identify the SoC, find an unpopulated 4-pin header, solder
pins, attach a 3.3 V adapter and get the boot log plus a console.
**Root cause:** debug console left enabled, no authentication.
**Fix:** disable console in production builds (`console=` removed from kernel cmdline, `getty` not spawned), or require a per-device password.

### 2. Re-enabling JTAG on the Linksys WRT120N (Embedsys #16)
JTAG was disabled *in firmware* — the pins were reconfigured as GPIO early in boot.
The researcher interrupted boot before that code ran / patched it, and brought the
debugger back with OpenOCD.
**Lesson:** disabling debug *in software* is weak; there's a window before your code
runs. Use **hardware fuses / OTP lock bits** (e.g. STM32 RDP Level 2, nRF APPROTECT,
i.MX JTAG fuse `JTAG_SMODE`) that take effect from reset.

### 3. Mirai botnet (2016) — the remote twin of "debug left on"
Mirai infected hundreds of thousands of cameras and DVRs by logging into Telnet with
~60 default username/password pairs, then launched record-setting DDoS attacks
(Krebs on Security, OVH, Dyn DNS). Same root cause as an open UART: a
**maintenance interface, shared credentials, shipped to production.**
**Fix:** no default passwords (now required by the UK PSTI Act and ETSI EN 303 645),
per-device credentials printed on the label, no Telnet.

## Hands-on

```bash
# Connect: adapter GND->GND, adapter RX->device TX, adapter TX->device RX. Leave VCC unconnected.
picocom -b 115200 /dev/ttyUSB0
# or
screen /dev/ttyUSB0 115200

# Unsure of the baud rate? Try common ones quickly:
for b in 9600 38400 57600 115200; do echo "== $b"; timeout 3 picocom -qb $b /dev/ttyUSB0; done

# SWD on a Cortex-M with an ST-Link:
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg
# then in another shell
telnet localhost 4444
> halt
> mdw 0x08000000 16        # read the first words of flash (vector table)
```

➡️ **[Lab 1: UART to root shell](../labs/lab01-uart-root-shell.md)**

## Defender's checklist
- [ ] Production firmware has no unauthenticated console (UART, Telnet, ADB, USB CDC).
- [ ] Debug ports locked by **fuses**, not by software pin-muxing.
- [ ] If field debugging is required: **authenticated debug** (challenge–response with a per-device key, e.g. ARM PSA ADAC).
- [ ] Test pads removed or unpopulated is *nice*, but never relied upon.
- [ ] No default/shared credentials anywhere.

## Quiz
1. How do you identify TX vs RX on an unknown 4-pin header?
2. Why is disabling JTAG by reconfiguring pins in firmware weak?
3. A pulse of 26 µs is the shortest you see. What's the likely baud rate?

<details><summary>Answers</summary>

1. TX toggles during boot (device is printing); RX sits steady/pulled-high with no activity.
2. Debug is live from reset until that code runs (and can be glitched/skipped); the WRT120N showed this. Fuses act from reset.
3. 1/26 µs ≈ 38 400 baud.
</details>

## Further reading
- *Practical Reverse Engineering Part 1: Hunting for Debug Ports* (Embedsys #48)
- *Reverse engineering serial ports* (Embedsys #9)
- *Re-enabling JTAG and Debugging the WRT120N* (Embedsys #16)
- *How to use JTAG for debugging and boundary scan* (Embedsys #111)
