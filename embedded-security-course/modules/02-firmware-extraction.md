# Module 2 — Firmware Extraction

## Why it matters
The firmware image is the map of the device: credentials, keys, protocols, bugs.
Once extracted, an attacker can study it offline forever. Your job as a designer is
to make extraction hard **and** to make sure that extraction alone isn't game over.

## Concepts — the extraction ladder (cheapest first)

| Method | Effort | Example |
|---|---|---|
| Download from vendor website / OTA URL | Minutes | Sniff the update traffic, or grab the `.bin` from the support page |
| Bootloader commands | Minutes | U-Boot `md`, `nand dump`, `tftpput`, `sf read` |
| Shell on device | Minutes | `cat /dev/mtdX > /tmp/x` then copy out |
| Debug port (JTAG/SWD) | Hour | OpenOCD `dump_image` |
| In-circuit flash read | Hour | CH341A + SOIC clip on a SPI NOR |
| Chip-off | Hours | Desolder BGA/TSOP, read in a socket programmer |
| Bypassing read-out protection | Days–weeks | Glitching, debug-logic bugs (see below) |

## Diagrams & algorithms

### Figure 2.1: Choosing an extraction method (cheapest first)

```mermaid
flowchart TD
    S([Need the firmware]) --> W{Image on vendor site<br/>or in OTA traffic?}
    W -- yes --> DL[Download / sniff it] --> U
    W -- no --> SH{Shell on device?}
    SH -- yes --> MTD["cat /dev/mtdX, copy out"] --> U
    SH -- no --> BL{Bootloader prompt?}
    BL -- yes --> BLR["U-Boot: sf read / nand dump / md"] --> U
    BL -- no --> DBG{JTAG/SWD live?}
    DBG -- yes --> OCD[OpenOCD dump_image] --> U
    DBG -- no --> EXT{External flash chip?}
    EXT -- "yes, SPI NOR" --> CLIP[In-circuit read:<br/>CH341A + SOIC clip] --> ENC
    EXT -- "BGA / eMMC / NAND" --> CO[Chip-off + socket reader] --> ENC
    EXT -- "no, internal flash only" --> RDP[Bypass read-out protection:<br/>debug logic bug or glitch]
    RDP --> U
    ENC{Entropy ≈ 1.0?<br/>encrypted}
    ENC -- no --> U([Unpack with binwalk])
    ENC -- yes --> KEY[Need the key:<br/>look in SoC / bootloader / RAM] --> U
```

### Figure 2.2: The nRF51 read-back protection bypass

The protection blocked *memory reads* from the debugger, but not *register access and single-stepping*.
The attacker makes the protected CPU do the reading.

```mermaid
sequenceDiagram
    participant A as Attacker (SWD)
    participant C as Cortex-M0 core
    participant F as Protected flash
    A->>C: halt
    Note over A: Found once: a gadget in flash,<br/>e.g. "ldr r3, [r3, #0]" at address G
    loop for addr in 0 .. flash_size step 4
        A->>C: write R3 = addr
        A->>C: write PC = G
        A->>C: single-step 1 instruction
        C->>F: ldr r3, [addr]  (CPU fetch is allowed)
        F-->>C: word
        A->>C: read R3
        C-->>A: word at addr
    end
    Note over A: Full firmware image reconstructed
```

```text
ALGORITHM NRF51_DUMP(swd, flash_size):
    swd.halt()
    # 1. find a load gadget: single-step from the reset vector and watch for an
    #    instruction whose result register depends on a register we control
    for (G, Rd, Rn) in candidate_load_instructions(swd):
        swd.write_reg(Rn, KNOWN_ADDR); swd.write_reg(PC, G); swd.step()
        if swd.read_reg(Rd) == known_value_at(KNOWN_ADDR): break
    # 2. use it as an arbitrary-read primitive
    image = []
    for addr in range(0, flash_size, 4):
        swd.write_reg(Rn, addr); swd.write_reg(PC, G); swd.step()
        image.append(swd.read_reg(Rd))
    return image
```

### Figure 2.3: Reading binwalk's entropy plot

```text
 entropy
 1.0 ┤        ┌─────────────────┐                 ┌────────── ← compressed (LZMA kernel, squashfs)
     │        │                 │                 │              or ENCRYPTED if flat across the WHOLE image
 0.5 ┤   ┌────┘                 └───┐  ┌──────┐   │
     │   │  ← code (ARM/MIPS ~0.6-0.8)  │      │ ← strings / config
 0.0 ┼───┘                            └──┘      └───┘ ← 0xFF padding (erased flash)
     └──────────────────────────────────────────────────── offset
       bootloader    kernel (lzma)      env/cfg     rootfs (squashfs)
```

### Algorithm 2.1: Reliable in-circuit dump

```text
RELIABLE_DUMP(programmer):
    repeat:
        d1 = programmer.read();  d2 = programmer.read()
        if sha256(d1) == sha256(d2) and not all_bytes(d1, 0xFF) and not all_bytes(d1, 0x00):
            return d1
        # mismatch → bus contention: SoC is powered through the clip
        hold SoC in reset  OR  lift flash VCC pin  OR  desolder chip
```

## Real-world case studies

### 1. nRF51 read-back protection bypass (*Firmware dumping technique for an ARM Cortex-M0 SoC*, Embedsys #26)
Nordic's nRF51 offered "read-back protection" that blocked the debugger from reading
flash *directly*. But the debugger could still **halt the core, set registers and
single-step**. The researcher found an instruction in the protected code like
`ldr r0, [r1]`, set `r1` to any address, pointed `PC` at that gadget, stepped once
and read `r0`. Loop over all addresses → full dump.
**Lesson:** "can't read memory" ≠ "can't control the CPU". Protection must block *all*
debug access (Nordic's later APPROTECT, STM32 RDP Level 2), not just memory reads.

### 2. nRF52 APPROTECT and STM32 RDP glitches (LimitedResults, 2020; multiple researchers)
Even full debug lock is just a value read from flash/OTP at boot. A well-timed
voltage glitch during that read can make the chip believe it's unlocked. This was
used to dump nRF52 firmware from consumer devices and, separately, against STM32F1
RDP Level 1. Vendors responded with silicon revisions (nRF52 "rev 3" moved APPROTECT
into firmware control).
**Lesson:** RDP raises cost; it doesn't make secrets safe. Assume a motivated attacker gets the image.

### 3. Renesas RX65 protection bypass (Embedsys #98)
Another MCU "protected" by a bootloader ID-code check was bypassed by glitching —
same pattern, different vendor. If your threat model includes a lab attacker, plan
for it.

### 4. Firmware URLs in the clear
Countless IoT update servers serve unencrypted, unsigned images over HTTP. Attackers
don't need hardware at all, and can also MITM the update to install their own
firmware (fixed by **signed** updates — Module 5).

## Hands-on

```bash
# --- In-circuit SPI NOR dump with a CH341A + SOIC-8 clip (device unpowered!) ---
flashrom -p ch341a_spi                      # detect chip
flashrom -p ch341a_spi -r dump1.bin
flashrom -p ch341a_spi -r dump2.bin
sha256sum dump1.bin dump2.bin               # must match; otherwise reseat clip

# --- From a U-Boot prompt (interrupt autoboot with a key) ---
=> printenv
=> sf probe 0
=> sf read 0x82000000 0x0 0x1000000         # 16 MiB into RAM
=> md.b 0x82000000 0x1000000                # hex dump over UART (slow; log it and convert with a script)

# --- Over SWD with OpenOCD (Cortex-M, unprotected) ---
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
        -c "init; reset halt; dump_image fw.bin 0x08000000 0x10000; exit"

# --- Unpack ---
binwalk fw.bin                  # signatures: uImage, squashfs, LZMA, gzip...
binwalk -E fw.bin               # entropy: flat ~1.0 = encrypted/compressed
binwalk -Me fw.bin              # recursive extract
# Automated analysis across the whole image:
# EMBA (Embedsys #84):  sudo ./emba -l ./logs -f fw.bin -p ./scan-profiles/default-scan.emba
```

**Reading the entropy plot:** a flat line near 1.0 across the whole image means
encrypted (or one big compressed blob). Mixed sections with sharp drops are normal,
unencrypted firmware.

➡️ **[Lab 2: Dump & unpack firmware](../labs/lab02-dump-and-unpack.md)**

## Defender's checklist
- [ ] Enable the strongest read-out protection your MCU offers before shipping (and verify it on the production line).
- [ ] External flash content is **encrypted with a per-device key** held in the SoC (e.g. ESP32 flash encryption, i.MX BEE/OTFAD).
- [ ] Bootloader console disabled or authenticated in production (U-Boot: `CONFIG_BOOTDELAY=-2`, `CONFIG_AUTOBOOT_KEYED`, or remove the shell).
- [ ] Updates are signed; ideally encrypted too.
- [ ] No secrets in firmware that are the same on every device.

## Quiz
1. In the nRF51 attack, what capability did the debugger keep that made the dump possible?
2. What does a flat entropy of ~1.0 in binwalk suggest?
3. Why dump flash twice?

<details><summary>Answers</summary>

1. Control of CPU registers and single-stepping — it could make the protected code itself perform the reads.
2. The image is encrypted (or wholly compressed).
3. To check for read errors from a poor clip connection or bus contention.
</details>

## Further reading
- *Firmware dumping technique for an ARM Cortex-M0 SoC* (Embedsys #26)
- *Binwalk* (Embedsys #5), *EMBA* (Embedsys #84)
- *How to Identify a Microcontroller Model Using Firmware Analysis* (Embedsys #131)
