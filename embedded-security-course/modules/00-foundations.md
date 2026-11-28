# Module 0 — Foundations & Toolkit

## Why it matters
Every hardware attack ends in software: reading compiled code. Before touching a
soldering iron you need to be comfortable reading disassembly for ARM, MIPS and the
odd 8/16-bit MCU, and you need a threat model so you know *why* you're attacking.

## Concepts

### The attacker's kill chain (and the defender's mirror)

| Stage | Attacker does | Defender counters with |
|---|---|---|
| Recon | Opens case, reads chip markings, finds test pads | Potting, unmarked parts (weak), *no secrets on the device that unlock the fleet* (strong) |
| Debug access | Connects to UART/JTAG/SWD | Disable/lock debug in production, authenticated debug |
| Firmware extraction | Dumps flash via debug, bootloader, or chip-off | Read-out protection (RDP/APPROTECT), encrypted external flash |
| Analysis | binwalk, Ghidra, emulation | Don't rely on obscurity; assume firmware *will* be read |
| Exploitation | Memory bugs, logic bugs, glitching | Secure coding, secure boot, glitch-resistant code, per-device keys |

### Key principle: **Break once, run everywhere (BORE)**
The single most important design question is: *if one unit is fully compromised,
what does the attacker gain against the rest of the fleet?* A shared root password
or shared AES key turns one teardown into a fleet-wide compromise. You'll see this
theme in nearly every case study.

### Threat-modelling a device in 10 minutes (STRIDE-lite)
1. Draw the device: MCU/SoC, flash, radios, ports, cloud.
2. Mark trust boundaries (physical case, network, cloud API).
3. List assets: firmware IP, keys, user data, the ability to actuate (unlock, drive, pay).
4. List attackers: remote, local network, physical with 5 minutes, physical with a lab.
5. For each asset × attacker: what's the cheapest path? That's what you fix first.

## Real-world examples

**microcorruption (Embedsys #15)** — A browser-based CTF where you defeat an MSP430
electronic lock in a debugger. Early levels are hard-coded passwords; later levels
are stack overflows and heap corruption. It's the safest possible place to learn
exactly the bug classes found in real smart locks.

**"Reverse Engineering for Beginners" (Embedsys #68)** — Dennis Yurichev's free book
shows the same C snippet compiled for x86, ARM and MIPS. That is precisely the skill
you'll need when the "mystery" firmware turns out to be MIPS (most routers) or
Thumb-2 (most Cortex-M MCUs).

## Hands-on

1. Install Ghidra and work through Hackaday's free *Introduction to Reverse
   Engineering with Ghidra* course (Embedsys #106).
2. Read *"What're you telling me, Ghidra?"* (Embedsys #135) and get comfortable with
   the listing, decompiler, cross-references and the symbol tree.
3. Solve microcorruption levels **New Orleans**, **Sydney**, **Hanoi** and **Cusco**.
   For each, write one line: *bug class* and *the fix*.
4. Compile this with `arm-none-eabi-gcc -O2 -mthumb -mcpu=cortex-m3 -c ex.c` and
   open `ex.o` in Ghidra. Find the comparison.

```c
int check_pin(const char *in) {
    const char *pin = "4821";
    for (int i = 0; i < 4; i++)
        if (in[i] != pin[i]) return 0;   // early exit -> timing leak (Module 6)
    return 1;
}
```

## Defender's checklist
- [ ] A written threat model exists for the product, with attacker tiers.
- [ ] No secret on the device grants access to *other* devices (BORE test).
- [ ] The team assumes firmware will be extracted and reviewed by attackers.

## Quiz
1. What does "BORE" stand for and why does it matter?
2. Name the five stages of the hardware-hacking kill chain.
3. Why is chip-marking removal a weak defense?

<details><summary>Answers</summary>

1. Break Once, Run Everywhere — a design where compromising one unit compromises all; it decides the real-world impact of any finding.
2. Recon, debug access, firmware extraction, analysis, exploitation.
3. Parts can be identified by package, pinout, X-ray, or from the firmware itself (see Module 3, *How to Identify a Microcontroller Model Using Firmware Analysis*). It only costs the attacker minutes.
</details>
