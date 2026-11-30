# Lab 2 — Dump & Unpack Firmware

**Module:** 2 · **Time:** 2–4 h · **Hardware:** CH341A + SOIC-8 clip *or* ST-Link · **Software:** flashrom, binwalk, EMBA

## Diagrams

### SOIC-8 SPI NOR pinout (top view) and clip wiring

```text
                 ┌───∪───┐
   CS#  (→ CS)  1│●      │8  VCC  (→ 3.3 V)
   DO   (→ MISO)2│       │7  HOLD#/RESET#  (tie high)
   WP#  (high)  3│       │6  CLK  (→ SCK)
   GND  (→ GND) 4│       │5  DI   (→ MOSI)
                 └───────┘
   ● = pin 1 dot. Clip's red wire goes to pin 1.
```

### Typical embedded-Linux flash layout you should recover

```text
 0x000000 ┌──────────────┐ bootloader (U-Boot)        ← binwalk: "uImage header" nearby
 0x040000 ├──────────────┤ U-Boot env (CRC + text)    ← strings: bootcmd=, bootargs=
 0x050000 ├──────────────┤ kernel (uImage, LZMA)
 0x200000 ├──────────────┤ rootfs (squashfs, xz)      ← binwalk -Me extracts this
 0xE00000 ├──────────────┤ config / jffs2 (writable)  ← device-unique secrets often here
 0xFF0000 ├──────────────┤ ART / calibration (Wi-Fi)  ← MAC addresses, radio cal
 0x1000000└──────────────┘ (16 MiB)
```

## Part A: SPI NOR dump (router/camera from Lab 1)
1. Locate the 8-pin SPI flash (e.g. `W25Q128`, `MX25L…`). Note pin 1 (dot).
2. With the device **unpowered**, attach the clip (pin 1 to the red wire).
3. `flashrom -p ch341a_spi -r d1.bin && flashrom -p ch341a_spi -r d2.bin && sha256sum d*.bin`
   - If the reads differ or the chip isn't detected, the SoC may be back-powered through the clip. Try holding the SoC in reset, or lift the flash's VCC pin.
4. Alternatively, download the same firmware version from the vendor site and compare.

## Part B: unpack and triage
```bash
binwalk d1.bin              # partition layout
binwalk -E d1.bin           # entropy plot: is anything encrypted?
binwalk -Me d1.bin          # extract recursively
cd _d1.bin.extracted/squashfs-root
grep -rniE "passw|secret|api_key|BEGIN (RSA|EC|OPENSSH) PRIVATE" etc/ usr/ 2>/dev/null | head
cat etc/passwd etc/shadow 2>/dev/null
find . -name "*.pem" -o -name "*.key" -o -name "*.crt"
ls etc/init.d/ ; cat etc/inittab        # which services start? telnetd? dropbear?
```
Then run EMBA on the image and review its report for known-vulnerable components (BusyBox, OpenSSL, and kernel versions).

## Part C: Cortex-M with SWD (your own Blue Pill/Nucleo)
1. Flash any example firmware to the board.
2. Dump it: `openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -c "init; reset halt; dump_image fw.bin 0x08000000 0x10000; exit"`
3. **Now enable RDP Level 1** (STM32CubeProgrammer → Option bytes → RDP = 0xBB) and try again. Record what OpenOCD reports.
4. Revert to RDP 0. This **mass-erases** the chip, which is the point of the protection.

## Deliverable
- Partition map, list of findings (credentials, keys, outdated components) ranked by severity.
- For each finding: is it **per-device** or **fleet-wide**?
- Before/after evidence for RDP.
