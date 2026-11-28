# Module 4 — Vulnerabilities in Embedded Software

## Why it matters
Most embedded code is C/C++, often running without an MMU, ASLR, stack canaries or
DEP. A bug that would be "just a crash" on a desktop is frequently **reliable code
execution** on an MCU — and on a fleet of millions of identical devices.

## Concepts

### Bug classes that keep showing up
| Class | Typical embedded form |
|---|---|
| Stack/heap buffer overflow | Copying a length-prefixed network/BLE/CAN field into a fixed buffer |
| Integer overflow / truncation | `uint16_t len = hdr->len + 4;` wraps; timer counters overflow |
| Missing bounds/length checks | Trusting the length field in a packet header |
| Command injection | `sprintf(cmd, "ping %s", user); system(cmd);` in web UIs |
| Use-after-free / double free | Connection teardown races in network stacks |
| Logic/state bugs | Skipping auth by sending messages out of order |
| API misuse | Using a crypto/TLS library incorrectly |

### Why MCUs are easier to exploit
- No MMU → no memory isolation; one bug owns everything.
- Often no **MPU** configuration → stack, RAM and peripherals are executable/writable.
- Fixed addresses → no ASLR; exploits are deterministic across the fleet.
- `-fstack-protector` often not enabled; `newlib` `memcpy` has no bounds.

## Real-world case studies

### 1. TLStorm 2.0 — NanoSSL misuse in network switches (Armis, 2022; Embedsys #99)
Several vendors' switches (Aruba, Avaya/Extreme) used the Mocana **NanoSSL** library
for their captive-portal / web management. The vendors' *glue code* misused the API
(e.g. memory handling around the TLS connection teardown), leading to heap
overflows and pre-auth **remote code execution** — e.g. CVE-2022-23676, CVE-2022-23677.
**Lessons:** a well-written library doesn't save you from misusing it; read the
library's documented ownership/lifetime rules; fuzz your integration, not just the library.

### 2. Boeing 787 "51 days" (FAA AD 2020-06-14; Embedsys #124)
The FAA required 787 operators to **power-cycle the aircraft at least every 51 days**,
because after that time internal counters in the Common Core System caused stale
data to be accepted as valid. (An earlier 2015 directive required a reboot every
248 days because a generator control unit counter overflowed — 2³¹ centiseconds ≈ 248.5 days.)
IOActive's write-up reverses the firmware to explain the mechanism.
**Lesson:** integer overflow of time counters is a classic safety *and* security bug.
Use wide counters, wrap-safe comparisons, and test long uptimes in simulation.

```c
// WRONG: breaks when 'now' wraps around
if (now > deadline) timeout();
// RIGHT: wrap-safe for unsigned 32-bit tick counters
if ((int32_t)(now - deadline) >= 0) timeout();
```

### 3. Ripple20 (JSOF, 2020) & URGENT/11 (Armis, 2019) — shared network stacks
**Ripple20:** 19 vulnerabilities in the Treck TCP/IP stack, licensed into hundreds of
millions of devices (printers, infusion pumps, UPSs, industrial controllers). Several
were memory-corruption bugs in IP/DNS parsing (e.g. CVE-2020-11896, CVSS 10).
**URGENT/11:** 11 bugs in VxWorks' IPnet stack, including a TCP Urgent Pointer
handling flaw leading to RCE.
**Lessons:** you inherit your stack's bugs; maintain an **SBOM** so you can answer
"are we affected?" in hours, not months; fuzz every parser exposed to the network.

### 4. Memory corruption on FreeRTOS (Embedsys #39)
Shows that RTOS-based devices are exploitable much like 1990s desktops: overwrite a
saved return address on a task stack and jump to injected code. Also see the
**FreeRTOS+TCP** bugs found by Zimperium in 2018 (CVE-2018-16522..16528) — 13
vulnerabilities in AWS FreeRTOS's TCP/IP stack, including RCE.
**Defenses:** enable the Cortex-M **MPU** (FreeRTOS-MPU port), make stacks
non-executable, `configCHECK_FOR_STACK_OVERFLOW`, stack canaries.

### 5. U-Boot IP defragmentation bugs (NCC Group, CVE-2022-30790 / 30552; Embedsys #104)
The bootloader's own network stack (used for TFTP/netboot) had a hole-descriptor
overwrite and a large-buffer overflow in IP fragment reassembly. A bootloader bug is
especially bad: it runs **before** the OS's protections and may sit in the secure-boot chain.

## Hands-on: spot the bugs

```c
// Parses a TLV received over BLE. How many bugs can you find?
#define MAX_NAME 32
struct dev { char name[MAX_NAME]; uint8_t level; };

void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len) {
    uint8_t type = pkt[0];
    uint8_t len  = pkt[1];
    const uint8_t *val = &pkt[2];

    switch (type) {
    case 0x01:                         // set name
        memcpy(d->name, val, len);     // (1)
        d->name[len] = '\0';           // (2)
        break;
    case 0x02:                         // set level
        d->level = val[0];             // (3)
        break;
    }
}
```

<details><summary>Answers</summary>

0. `pkt_len` is never checked: reading `pkt[0]`, `pkt[1]` and `val[...]` can read out of bounds if the packet is short (`len` can exceed `pkt_len - 2`).
1. `len` up to 255 copied into a 32-byte buffer → stack/struct overflow.
2. Off-by-one: even with `len <= MAX_NAME`, `name[32]` is out of bounds. Needs `len < MAX_NAME`.
3. Reads `val[0]` without checking `len >= 1` / `pkt_len >= 3`.

Fixed version:
```c
void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len) {
    if (pkt_len < 2) return;
    uint8_t type = pkt[0], len = pkt[1];
    if (len > pkt_len - 2) return;
    const uint8_t *val = &pkt[2];
    switch (type) {
    case 0x01:
        if (len >= MAX_NAME) return;
        memcpy(d->name, val, len);
        d->name[len] = '\0';
        break;
    case 0x02:
        if (len != 1) return;
        d->level = val[0];
        break;
    }
}
```
</details>

➡️ **[Lab 4: Find & fix the overflow (with fuzzing)](../labs/lab04-find-and-fix.md)**

## Defender's checklist
- [ ] Coding standard enforced (CERT C / MISRA C, *JPL Power of Ten*), with static analysis in CI (cppcheck, clang-tidy, CodeQL).
- [ ] Every parser of external input is **fuzzed** (libFuzzer/AFL++ on host builds).
- [ ] Compile with `-fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wall -Wextra -Wconversion`.
- [ ] MPU configured: no-execute RAM, guarded stacks.
- [ ] SBOM maintained; subscribe to advisories for your RTOS, TCP/IP, TLS and bootloader.
- [ ] Consider memory-safe languages for new components (Rust/Embassy, Ada/SPARK — both appear repeatedly in Embedsys issues).
- [ ] Wrap-safe time arithmetic and long-uptime tests.

## Further reading
- *Vulnerabilities 1001: C-Family Software Implementation Vulnerabilities* (OpenSecurityTraining2, Embedsys #103)
- *Modern Memory Safety: C/C++ Vulnerability Discovery, Exploitation, Hardening* (Embedsys #63)
- *TLStorm 2* (Embedsys #99), *Exploiting Memory Corruption on FreeRTOS* (Embedsys #39)
- *A Reverse Engineer's Perspective on the Boeing 787 "51 days" AD* (Embedsys #124)
