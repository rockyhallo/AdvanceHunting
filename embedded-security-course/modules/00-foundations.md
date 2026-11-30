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

## Diagrams & algorithms

### Figure 0.1: The kill chain and where each defense cuts it

```mermaid
flowchart LR
    R["1. Recon<br/>open case, read chips"] --> D["2. Debug access<br/>UART / JTAG / SWD"]
    D --> X["3. Firmware extraction<br/>debug, bootloader, chip-off"]
    X --> A["4. Analysis<br/>binwalk, Ghidra, emulation"]
    A --> E["5. Exploitation<br/>memory bugs, glitching"]
    E --> F{"Fleet impact?"}
    F -- "shared secrets" --> BAD["All devices compromised<br/>(BORE)"]
    F -- "per-device keys" --> OK["One device compromised"]

    d1["Fused debug lock /<br/>authenticated debug"] -. blocks .-> D
    d2["Read-out protection +<br/>encrypted flash"] -. blocks .-> X
    d3["Secure coding,<br/>fuzzing, MPU"] -. blocks .-> E
    d4["Secure boot +<br/>glitch hardening"] -. blocks .-> E
    d5["Unique device identity,<br/>server-side checks"] -. limits .-> F

    classDef def fill:#e6f4ea,stroke:#2e7d32;
    classDef bad fill:#fdecea,stroke:#c62828;
    class d1,d2,d3,d4,d5,OK def;
    class BAD bad;
```

### Figure 0.2: Threat-modelling algorithm (STRIDE-lite)

```mermaid
flowchart TD
    S([Start]) --> A1[Draw the system:<br/>MCU, flash, radios, ports, cloud]
    A1 --> A2[Mark trust boundaries]
    A2 --> A3[List assets:<br/>firmware, keys, user data, actuation]
    A3 --> A4[List attacker tiers:<br/>remote, LAN/radio, physical 5 min, lab]
    A4 --> L{{For each asset × attacker}}
    L --> P[Find the cheapest attack path]
    P --> C{Cost to attacker<br/>≥ value of asset?}
    C -- No --> M[Add a mitigation<br/>to that path] --> P
    C -- Yes --> N{More pairs?}
    N -- Yes --> L
    N -- No --> B{BORE test:<br/>does one unit unlock others?}
    B -- Yes --> M2[Move to per-device secrets] --> B
    B -- No --> E([Document residual risk])
```

### Algorithm 0.1: The BORE test

```text
BORE_TEST(device_image, secrets_inventory):
    for each secret s in secrets_inventory:
        if s is identical across ≥ 2 devices:          # same password, key, cert
            if s grants access/authority (auth, decrypt, sign, unlock):
                report "FLEET-WIDE: compromise of one unit leaks " + s
    for each listening service / debug interface i:
        if i authenticates with a shared secret:
            report "FLEET-WIDE: " + i
    return findings          # empty => compromise is contained to one unit
```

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
