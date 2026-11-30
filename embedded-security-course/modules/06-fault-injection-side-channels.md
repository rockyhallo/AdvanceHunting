# Module 6 — Fault Injection & Side Channels

## Why it matters
When the software is correct, attackers attack the **physics**. A glitch on the
supply voltage can make a CPU skip a single instruction — the one that says "signature
invalid". Power consumption can leak the key being used. These attacks used to need
a lab; today they need a $50 board.

## Concepts

### Fault injection (FI)
| Technique | How | Cost |
|---|---|---|
| Voltage glitching (crowbar) | Short VCC/VCORE to GND for ~10–500 ns via a MOSFET | $ |
| Clock glitching | Insert a too-short clock edge | $ (needs external clock) |
| Electromagnetic FI (EMFI) | Pulse from a coil above the die | $$ (ChipSHOUTER, PicoEMP) |
| Laser FI | Laser on decapsulated die | $$$ |

Typical effects: instruction skip, corrupted register/compare result, wrong branch.
**Targets:** read-out protection checks at boot, signature verification result,
PIN/password comparisons, loop counters.

Attack loop: sweep **delay** (from a trigger, e.g. reset release or a UART byte) and
**width** until you get the "success" outcome. Thousands of attempts are fine — it's automated.

### Side-channel analysis (SCA) (Embedsys #94)
- **Timing:** early-exit comparisons leak how many bytes were correct.
- **Simple power analysis (SPA):** see operations in one trace (e.g. square vs multiply in RSA).
- **Differential/Correlation power analysis (DPA/CPA):** statistically correlate many traces with a model (e.g. Hamming weight of the AES S-box output) to recover the key byte by byte.

## Diagrams & algorithms

### Figure 6.1: Voltage glitch setup

```text
          Glitch controller (ChipWhisperer / Pi Pico / FPGA)
            │ trigger in                │ glitch out
            │ (GPIO, UART byte,         │ (pulse: delay d after trigger, width w)
            │  reset release)           ▼
            │                    ┌─────────────┐
            │                    │   N-MOSFET  │ gate
            │                    └──┬───────┬──┘
            │               drain ──┘       └── source
            │                 │                 │
   ┌────────┴────────┐        │                GND
   │     TARGET      │ VCORE ─┘   (decoupling caps removed so the dip is sharp)
   │  MCU / SoC      │
   └─────────────────┘

 VCORE ─────────┐  ┌──────────────   for w ≈ 10–500 ns, the supply sags; the CPU
                └──┘                 mis-executes one instruction (skip / corrupted register)
              |←d→|←w→|
```

### Algorithm 6.1: Glitch parameter search

```text
GLITCH_CAMPAIGN(target, d_range, w_range, tries_per_point):
    results = {}
    for d in d_range:                       # delay after trigger, e.g. 0 – 20 µs in 10 ns steps
        for w in w_range:                   # glitch width, e.g. 20 – 300 ns
            for k in 1..tries_per_point:
                target.reset(); arm(d, w); target.send_wrong_pin()
                r = target.observe(timeout)
                outcome = classify(r)       # NORMAL | RESET (too strong) | MUTE | SUCCESS
                results[d, w][outcome] += 1
                if outcome == SUCCESS: log(d, w)
    # Typical heat map: RESET region at large w, NORMAL at small w,
    # SUCCESS points on the boundary between them → narrow the search there.
    return results
```

```mermaid
flowchart TD
    S([Start: coarse grid]) --> G[Sweep delay × width]
    G --> C{Classify each attempt}
    C -->|always resets| W1[Width too large → reduce]
    C -->|always normal| W2[Width too small → increase]
    C -->|mixed| B[Boundary region found]
    W1 --> G
    W2 --> G
    B --> F[Fine sweep around boundary,<br/>many tries per point]
    F --> SU{Success seen?}
    SU -- no --> T[Move trigger closer to<br/>target instruction] --> G
    SU -- yes --> R([Repeat to measure success rate])
```

### Figure 6.2: Starlink modchip, glitch during the ROM signature check

```mermaid
sequenceDiagram
    participant MC as Modchip (RP2040 + MOSFETs)
    participant PSU as SoC core supply
    participant ROM as SoC boot ROM
    participant FL as eMMC (attacker-modified bootloader)
    Note over MC,PSU: Modchip is soldered onto the core supply rail<br/>and watches the boot to get a trigger
    MC->>ROM: reset / power-on, start timer
    ROM->>FL: load first-stage bootloader
    ROM->>ROM: verify signature ...
    MC->>PSU: precisely timed voltage dip (glitch)
    ROM->>ROM: signature check result corrupted → "valid"
    ROM->>FL: execute modified bootloader
    Note over ROM,FL: Root on the terminal. ROM can't be patched on shipped units
```

### Algorithm 6.2: Timing attack against an early-exit compare

```text
TIMING_ATTACK(oracle, n_bytes):
    known = []
    for pos in 0..n_bytes-1:
        best, best_t = None, 0
        for guess in 0..255:
            candidate = known + [guess] + [0] * (n_bytes - pos - 1)
            t = median(time(oracle(candidate)) for _ in 1..N)    # repeat to beat noise
            if t > best_t: best, best_t = guess, t              # correct byte → one more loop iteration
        known.append(best)
    return known
# Cost: 256 · n · N queries instead of 256^n → a 16-byte MAC falls in 4096·N tries
```

### Algorithm 6.3: Correlation Power Analysis (CPA) on AES first round

```text
CPA(traces T[N][S], plaintexts P[N]):      # N traces, S samples each
    for byte b in 0..15:
        for key_guess k in 0..255:
            for i in 0..N-1:
                H[i] = HammingWeight( SBOX[ P[i][b] XOR k ] )     # leakage model
            for s in 0..S-1:
                rho[k][s] = |pearson( H[0..N-1], T[0..N-1][s] )|
        key[b] = argmax_k ( max_s rho[k][s] )
    return key
# Unprotected software AES on an 8/32-bit MCU: often < 100–1000 traces.
# Countermeasures: masking (randomize intermediate values), shuffling, hardware AES with noise.
```

```text
 correlation |ρ| vs. sample (for one key byte)
  0.8 ┤                 ▲  ← correct key guess: sharp peak at the S-box output time
  0.4 ┤                 █
  0.1 ┤▁▂▁▂▁▁▂▁▁▂▁▂▁▁▂▁█▁▂▁▁▂▁▁▂▁  ← 255 wrong guesses stay near noise floor
      └──────────────────────────── sample
```

### Figure 6.3: Glitch-hardened decision flow

```mermaid
flowchart TD
    S([verify PIN]) --> RD1[random delay]
    RD1 --> C1["r = ct_equal ? AUTH_OK : AUTH_FAIL<br/>(32-bit constants, high Hamming distance)"]
    C1 --> ST1[steps++]
    ST1 --> RD2[random delay]
    RD2 --> C2{"ct_equal again<br/>(redundant)"}
    C2 -- differs --> FAILV[r = AUTH_FAIL]
    C2 -- equal --> ST2
    FAILV --> ST2[steps++]
    ST2 --> D{r == AUTH_OK?}
    D -- yes --> RE{"re-check r == AUTH_OK<br/>AND steps == 2<br/>AND ct_equal"}
    RE -- pass --> U([unlock])
    RE -- fail --> FD([fault detected:<br/>wipe keys, count, reset])
    D -- no --> V{r == AUTH_FAIL?}
    V -- yes --> DENY([deny, count attempt])
    V -- "neither value" --> FD
```

## Real-world case studies

### 1. Starlink User Terminal modchip (Lennert Wouters, KU Leuven COSIC, Black Hat 2022; Embedsys #128)
Wouters built a **custom modchip** PCB, soldered onto the Starlink dish's main board,
that performs **voltage fault injection** on the SoC during the ROM bootloader's
signature check. That bypassed secure boot in the ROM — unpatchable on shipped
units — and gave root on the terminal, letting him explore the Starlink network.
The schematics, PCB and code are public. SpaceX's response included firmware
mitigations and a bug-bounty acknowledgment; the ROM flaw required new silicon.
**Lessons:** a determined attacker *will* glitch your boot ROM. Make sure a single
rooted terminal doesn't compromise the network: per-device keys, server-side checks,
rate limiting.

### 2. Trezor One hardware wallet (Kraken Security Labs 2020 / wallet.fail 2018; *Replicant*, Embedsys #116)
The Trezor One uses an STM32F205 with RDP. Researchers used voltage glitching to
downgrade RDP and read the **encrypted seed** from flash, then brute-forced the
weak 4-digit PIN-based encryption offline. Because the issue is in the MCU silicon,
it can't be fixed by firmware; the mitigation is a strong **BIP39 passphrase**.
*Replicant* reproduces such an attack from scratch with clear explanations.
**Lessons:** don't store secrets on a general-purpose MCU if your threat model
includes physical theft; use a **secure element** with FI countermeasures (newer
wallets do), and never let offline brute force be possible against a short PIN.

### 3. Glitching the Olimex LPC-P1343 (Embedsys #136)
NXP's LPC1343 implements **Code Read Protection (CRP)** by checking a magic word in
flash at boot. A well-timed voltage glitch during that check makes the bootloader
treat the chip as unprotected → ISP read-out. A step-by-step guide to setting up
your first glitch attack (trigger, MOSFET, sweep).

### 4. Other notable examples
- **Xbox 360 Reset Glitch Hack (2011):** pulsing the CPU reset line caused a hash comparison to pass, booting unsigned code.
- **AirTag (2021, stacksmashing):** glitching the nRF52 APPROTECT check to dump and modify AirTag firmware.
- **Timing attacks on HMAC compares:** many IoT and web stacks used `memcmp` for MAC verification; fix with constant-time compare.

## Hands-on: glitch-resistant and timing-safe code

```c
// 1) Constant-time comparison (defeats timing side channels)
int ct_equal(const uint8_t *a, const uint8_t *b, size_t n) {
    volatile uint8_t diff = 0;
    for (size_t i = 0; i < n; i++) diff |= a[i] ^ b[i];
    return diff == 0;
}

// 2) Glitch-hardened decision: non-trivial constants, redundant checks,
//    random delays, and a counter to detect skipped instructions.
#define AUTH_OK   0x3CA5965Au   // high Hamming distance from 0 / 0xFFFFFFFF
#define AUTH_FAIL 0xC35A69A5u

volatile uint32_t steps = 0;

uint32_t verify_pin(const uint8_t *in, const uint8_t *ref) {
    random_delay();                      // desynchronize glitch timing
    uint32_t r = ct_equal(in, ref, 4) ? AUTH_OK : AUTH_FAIL;
    steps++;
    random_delay();
    if (!ct_equal(in, ref, 4)) r = AUTH_FAIL;   // redundant check
    steps++;
    return r;
}

void unlock_if_ok(const uint8_t *in) {
    uint32_t r = verify_pin(in, stored_pin);
    if (r == AUTH_OK) {
        random_delay();
        if (r != AUTH_OK || steps != 2) fault_detected();  // double-check + flow integrity
        unlock();
    } else if (r != AUTH_FAIL) {
        fault_detected();                // neither valid value → glitch suspected
    }
}
// fault_detected(): erase sensitive RAM, increment a persistent tamper counter, reset.
```

Also: enable brown-out detection (BOR) at the highest level; use the MCU's clock
security system; consider hardware glitch detectors if the part has them.

➡️ **[Lab 6: Glitch-harden a PIN check](../labs/lab06-glitch-hardening.md)**

## Defender's checklist
- [ ] Threat model explicitly states whether lab-grade physical attackers are in scope.
- [ ] If yes: secrets live in a **secure element** / SoC with certified FI & SCA countermeasures (CC EAL5+, SESIP, PSA Certified L3).
- [ ] Security decisions use non-boolean constants, redundancy, random delays, flow counters.
- [ ] Constant-time comparisons for all MACs, PINs, passwords.
- [ ] Crypto implementations are side-channel hardened (masking, constant-time), preferably in hardware.
- [ ] Attempt counters persist across resets (an attacker resets after each failed glitch).
- [ ] A glitched device can't compromise the fleet (per-device keys, server-side authorization).

## Quiz
1. Why does `if (memcmp(mac, expected, 16) == 0)` leak information?
2. Why use `0x3CA5965A` instead of `1` for "success"?
3. Why couldn't the Trezor One and Starlink issues be patched in software?

<details><summary>Answers</summary>

1. `memcmp` may return at the first differing byte; the response time reveals how many leading bytes were correct, enabling byte-by-byte guessing.
2. A single glitch rarely turns an arbitrary value into a specific 32-bit pattern, while a skipped instruction or zeroed register easily produces 0/1.
3. The vulnerable code/behaviour is in silicon (boot ROM / MCU protection logic), which firmware can't change.
</details>

## Further reading
- *Glitching the Olimex LPC-P1343* (Embedsys #136)
- *Replicant: Reproducing a Fault Injection Attack on the Trezor One* (Embedsys #116)
- *Starlink User Terminal Modchip* (Embedsys #128)
- *Understanding Side Channel Attack Basics* (Embedsys #94)
- *Microcode decryption* (Embedsys #110)
