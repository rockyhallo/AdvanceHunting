# Module 8 — Silicon & Chip-Level Reverse Engineering

## Why it matters
Mask ROMs, microcode and hidden CPU features sit below all your software defenses.
Understanding chip-level RE tells you what "immutable" and "hardware root of trust"
really guarantee — and what they don't.

## Concepts
- **Decapsulation:** remove packaging (fuming nitric acid, or mechanical/laser) to expose the die.
- **Delayering & imaging:** optical microscope for older nodes, SEM for modern ones.
- **Mask ROM readout:** bits are physically visible (presence/absence of a transistor, contact or implant). Photograph → detect bits (e.g. `rompar`, `bitract`) → determine bit ordering → disassemble.
- **Microcode:** many CPUs translate instructions via internal microcode, sometimes encrypted/signed (Intel, AMD) — and sometimes hiding undocumented behaviour.

## Diagrams & algorithms

### Figure 8.1: Mask ROM extraction pipeline

```mermaid
flowchart LR
    A[Decapsulate<br/>acid / laser] --> B[Delayer to the<br/>ROM programming layer]
    B --> C[Image the array<br/>optical or SEM, stitch]
    C --> D[Grid + threshold<br/>rompar / bitract]
    D --> E[Raw bit matrix]
    E --> F[Find bit/word order<br/>Algorithm 8.1]
    F --> G[Binary image]
    G --> H[Disassemble<br/>known or unknown ISA]
```

### Figure 8.2: What a bit looks like in a contact/via-programmed ROM

```text
 column lines (bit lines) →   B0    B1    B2    B3
 row (word line) W0  ────────●─────┼─────●─────●────     ● = transistor/contact present → reads 0 (or 1)
 row (word line) W1  ────────┼─────●─────┼─────●────     ┼ = absent                     → reads the opposite
 row (word line) W2  ────────●─────●─────┼─────┼────
 Photograph: dots visible/invisible on a regular grid → 1 pixel cluster = 1 bit
```

### Algorithm 8.1: Recovering bit ordering and ISA from a raw bit matrix

```text
DESCRAMBLE(M[rows][cols]):
    best = None
    for invert in [False, True]:                    # does a dot mean 0 or 1?
      for word_width in [8, 12, 16, 32]:
        for layout in [row_major, col_major, interleaved(k) for k in 2,4,8]:
          for bit_order in [msb_first, lsb_first, column_groups]:
            img = assemble(M, invert, word_width, layout, bit_order)
            score = max( ascii_string_score(img),             # readable strings?
                         entropy_score(img),                  # code-like, not random
                         known_isa_score(img) )               # valid opcodes, plausible branches
            best = max(best, (score, params))
    return best
# Unknown ISA: histogram opcodes; the most frequent ones are usually loads, moves, branches;
# branch targets should land on instruction boundaries; reset vector at 0 or top of ROM.
```

### Figure 8.3: Rosenbridge (VIA C3): user mode to kernel through a hidden core

```mermaid
sequenceDiagram
    participant U as Ring 3 process
    participant X as x86 core
    participant DEC as Deeply embedded RISC core
    participant M as Kernel memory
    Note over X: Undocumented MSR bit enables the "launch" instruction<br/>(enabled by default on some systems)
    U->>X: execute launch instruction (0F 3F)
    X->>DEC: following instructions routed to hidden core
    U->>DEC: RISC instructions encoded as x86 "bound" instructions
    DEC->>M: read/write any memory, no privilege checks
    M-->>U: kernel compromised → root
```

## Real-world case studies

### 1. Hardware backdoors in x86 CPUs — VIA C3 "Rosenbridge" (Christopher Domas, Black Hat 2018; Embedsys #82)
Domas found a hidden RISC co-processor ("deeply embedded core") inside VIA C3
processors — CPUs used in embedded systems, thin clients and ATMs. A special
instruction sequence (enabled by an undocumented model-specific register bit,
which on some systems was **enabled by default**) let unprivileged ring-3 code feed
instructions to the hidden core, which had unrestricted access to memory —
**user-mode to kernel privilege escalation** in hardware.
**Lessons:** undocumented silicon features are attack surface; check vendor-default
MSR/fuse settings; for high-assurance systems, know your silicon's provenance.

### 2. Pulling bits from ROM silicon die images — unknown architecture (Embedsys #94)
A step-by-step first IC-RE project: photograph a mask ROM, extract the bit matrix,
work out the bit/word ordering and figure out an unknown instruction set from the
statistics of the data.

### 3. Reverse-engineering the HP-35 calculator (Embedsys #6)
The 1972 HP-35's algorithms (e.g. its CORDIC-style trig) recovered from **macro
photographs** of its ROM. A classic demonstrating that ROM contents are readable
with a camera.

### 4. Microcode & ROM in modern security
- **Intel Atom microcode decryption (2020–2022, Ermolov/Goryachy/Sklyarov; Embedsys #110):** using a red-unlock debug mode, researchers extracted the key used to decrypt Intel microcode updates for some Atom/Goldmont parts.
- **checkm8 (2019, axi0mX):** a use-after-free in the USB DFU code of Apple's **boot ROM** (A5–A11). Unpatchable on hundreds of millions of iPhones — the ultimate "bug in the immutable root of trust".
- **Nintendo Switch Fusée Gelée (2018, CVE-2018-6242):** a missing length check in the Tegra X1 boot ROM's USB recovery mode → code execution before secure boot. Fixed only in new silicon.

These echo the Nest Hub lesson (Module 5): **USB in the boot ROM is a recurring source of unpatchable bugs.**

## Hands-on
1. Download a public die image dataset (e.g. from the `siliconpr0n` archive) of a mask ROM.
2. Use `rompar` to overlay a grid and extract bits.
3. Try different bit orderings until the output contains plausible opcodes or ASCII strings.
4. Write a short report: what assumptions about "ROM secrecy" does this invalidate?

## Defender's checklist
- [ ] Treat boot ROM contents as **public**; never rely on ROM secrecy for security.
- [ ] Keep boot ROM features minimal (USB/recovery modes are a frequent unpatchable bug source); disable recovery paths via fuses when not needed.
- [ ] Use silicon with a security certification and published errata; track ROM-level advisories.
- [ ] Verify vendor-default debug/MSR/fuse configurations on production units.

## Quiz
1. Why are boot ROM bugs (checkm8, Fusée Gelée) so severe?
2. What made Rosenbridge exploitable from user mode?

<details><summary>Answers</summary>

1. The ROM is immutable — shipped devices can never be fixed, and the bug sits *before* every signature check.
2. An undocumented control bit enabling the hidden core was set by default on some systems, and the trigger instruction was executable from ring 3.
</details>

## Further reading
- *Hardware backdoors in x86 CPUs* (Embedsys #82)
- *Pulling Bits From ROM Silicon Die Images: Unknown Architecture* (Embedsys #94)
- *Reverse-engineering the HP-35* (Embedsys #6)
- *How the 8086 microcode engine works* (Embedsys #131)
