# Module 9 — Capstone: Designing a Secure Device

## Why it matters
Everything before this module was offense. This is where it pays off: you'll design
a product where a **fully compromised unit doesn't compromise the fleet**, and where
every stage of the kill chain is deliberately made more expensive.

## Case study: Reverse engineering a well-designed EV charger (Embedsys #128)
The source page calls this "a rare write-up on a well-designed device". The
researchers found **no obvious flaw**: debug locked, firmware protected, secure
boot in place. They had to escalate to harder techniques to get in — and even then,
the design limited what one compromised charger exposed.
What "well-designed" looked like:
- Debug interfaces locked by hardware, not software.
- Secrets in protected storage; firmware not trivially extractable.
- Signed firmware updates.
- **Per-device identity and credentials** — breaking one charger yields that charger's keys only.
- Backend doesn't trust devices blindly.

Contrast this with what you've seen: TCP-32764 (shared backdoor), Mirai (shared
default passwords), Hyundai IVI (public example key), Siemens S7-1500 (shared keys in
an unpatchable boot chain).

## Diagrams & algorithms

### Figure 9.1: Reference architecture of a smart lock, with trust boundaries

```mermaid
flowchart LR
    subgraph PHYS["Physical boundary: lock housing"]
        subgraph SOC["MCU / SoC trust boundary"]
            ROM[Boot ROM + OTP<br/>root key hash]
            APP[App firmware<br/>MPU-isolated tasks]
            SE[(Secure element:<br/>device key, PIN check,<br/>attempt counter)]
        end
        FLASH[(External SPI flash<br/>encrypted with device key)]
        KP[Keypad]
        MOT[Motor driver]
        RADIO[BLE / Wi-Fi radio]
    end
    PHONE[Phone app]
    CLOUD[Cloud backend:<br/>per-device certs,<br/>authorization, revocation]
    KP -->|untrusted input| APP
    RADIO -->|untrusted input| APP
    APP <--> SE
    APP <--> FLASH
    APP --> MOT
    PHONE <-->|BLE, mutual auth| RADIO
    RADIO <-->|mTLS| CLOUD
    ROM -->|verifies| APP
```

### Figure 9.2: Attack tree for "open the door without authorization"

```mermaid
flowchart TD
    G(["GOAL: unlock without authorization"])
    G --> R[Remote]
    G --> L[Local radio]
    G --> P[Physical]
    R --> R1["Cloud API authz bug<br/>(IDOR on lock ID)"]
    R --> R2["Malicious OTA update<br/>→ needs signing key"]
    L --> L1["BLE parser overflow<br/>(Module 4)"]
    L --> L2["Replay captured<br/>unlock command"]
    L --> L3["Relay attack on<br/>phone proximity unlock"]
    P --> P1["UART / SWD console<br/>(Modules 1–2)"]
    P --> P2["Dump flash → shared key<br/>→ ALL locks (BORE)"]
    P --> P3["Glitch PIN check<br/>(Module 6)"]
    P --> P4["Timing attack on PIN<br/>(Module 6)"]
    P --> P5["Roll back to old<br/>vulnerable firmware (Module 5)"]
    P --> P6["Mechanical / motor wire<br/>(out of scope for firmware)"]

    R1 -.-> M1[server-side authz tests]
    R2 -.-> M2[HSM + secure boot]
    L1 -.-> M3[fuzzing + MPU]
    L2 -.-> M4[nonce / counter in protocol]
    L3 -.-> M5[distance bounding / explicit tap]
    P1 -.-> M6[fused debug lock]
    P2 -.-> M7[per-device keys + flash encryption]
    P3 -.-> M8[secure element / hardened code]
    P4 -.-> M9[constant-time compare]
    P5 -.-> M10[anti-rollback counter]
    classDef mit fill:#e6f4ea,stroke:#2e7d32;
    class M1,M2,M3,M4,M5,M6,M7,M8,M9,M10 mit;
```

### Algorithm 9.1: Scoring the attack tree to pick what to fix first

```text
SCORE(node):
    if node is leaf:
        node.cost   = estimate(equipment $, expertise, time, physical access needed)
        node.scales = (node.result affects other devices)          # BORE
        return node
    children = [SCORE(c) for c in node.children]
    if node.type == OR:  node.cost = min(c.cost for c in children)   # attacker picks cheapest
    if node.type == AND: node.cost = sum(c.cost for c in children)   # must do all
    node.scales = any(c.scales for c in children if c.cost == node.cost)
    return node

PRIORITIZE(tree):
    leaves = sorted(all_leaves(tree), key = λ l: (not l.scales, l.cost))
    fix leaves in that order until root.cost ≥ value_of_asset and root.scales == False
```

### Figure 9.3: Secure device lifecycle

```mermaid
flowchart LR
    D[Design:<br/>threat model] --> I[Implement:<br/>secure coding,<br/>fuzzing in CI]
    I --> V[Verify:<br/>pentest, red team]
    V --> M[Manufacture:<br/>provision per-device keys,<br/>burn fuses, lock debug]
    M --> O[Operate:<br/>monitor fleet, PSIRT,<br/>signed OTA]
    O --> E[End of life:<br/>revoke certs,<br/>wipe keys]
    O -->|vulnerability report| D
```

## The secure embedded design checklist (consolidated)

### Hardware & silicon
- [ ] MCU/SoC with immutable ROM, OTP/eFuses, hardware crypto, TRNG, and ideally a secure element or TEE.
- [ ] Debug ports fused off or behind authenticated debug.
- [ ] Read-out protection at maximum level; external flash encrypted with a per-device key.
- [ ] Brown-out detection; tamper detection if the threat model needs it.

### Boot & update
- [ ] Chain of trust from ROM; asymmetric signatures; key hash in OTP.
- [ ] Anti-rollback counters; A/B slots with safe fallback (MCUboot, SWUpdate, RAUC, Mender).
- [ ] Minimal pre-verification attack surface.
- [ ] Signing keys in an HSM; revocation plan.

### Software
- [ ] CERT C / MISRA, static analysis, fuzzing of every external parser.
- [ ] MPU/MMU isolation, stack protection, no-exec data.
- [ ] Constant-time & glitch-hardened security decisions.
- [ ] Memory-safe languages for new high-risk components where feasible.
- [ ] SBOM + vulnerability monitoring for RTOS, network/TLS stacks, bootloader.

### Identity & fleet
- [ ] Unique per-device keys/certificates provisioned in a secure factory step.
- [ ] No default passwords; no shared secrets in firmware.
- [ ] Mutual TLS to the cloud; server-side authorization; rate limiting and anomaly detection.
- [ ] Ability to revoke a single compromised device.

### Process & compliance
- [ ] Threat model maintained per release.
- [ ] Vulnerability disclosure policy + PSIRT; security updates for a defined support period.
- [ ] Regulatory mapping: **EU Cyber Resilience Act**, **ETSI EN 303 645** (consumer IoT), **UK PSTI**, **US Cyber Trust Mark**, **IEC 62443** (industrial), **ISO/SAE 21434 / UNECE R155** (automotive), **FDA premarket cybersecurity** (medical).

## Capstone project

Pick one product (or use the suggested one): **a smart door lock** with BLE, Wi-Fi, a
keypad, an STM32/nRF MCU, external SPI flash, and a cloud app.

Deliverables:
1. **Architecture diagram** with trust boundaries.
2. **Threat model**: assets, attacker tiers (remote / local radio / physical 5-minute / lab), STRIDE per interface.
3. **Attack tree** for "unlock the door without authorization", referencing at least five techniques from this course (UART console, SWD dump, BLE parser overflow, PIN glitch, rolled-back firmware, timing side channel...).
4. **Mitigation plan** mapping every leaf of the attack tree to a control from the checklist, with residual risk.
5. **Red-team your design**: hand it to a peer, have them find the cheapest remaining path.
6. *(Optional, hands-on)* Implement on a Nucleo/Black Pill: MCUboot secure boot, RDP enabled, a glitch-hardened PIN check (Lab 6), and fuzz the BLE command parser (Lab 4).

### Grading rubric
| Criterion | Weight |
|---|---|
| Threat model completeness & realistic attacker tiers | 25% |
| Attack tree uses real techniques correctly | 20% |
| Mitigations are specific, layered, and mapped to threats | 30% |
| BORE analysis: one unit compromised ≠ fleet compromised | 15% |
| Clarity, compliance mapping | 10% |

## Final exam — scenario questions
1. Your camera's firmware contains a hard-coded AES key used to decrypt updates. A researcher posts it online. What's the impact and what should the architecture have been?
2. A customer reports that their device's UART prints "U-Boot 2016.01 ... Hit any key to stop autoboot: 3". List three attacks this enables and three fixes.
3. Your product's PIN check is `if (memcmp(pin, stored, 6) == 0) unlock();`. Name two independent attacks and fix it.
4. You use a third-party TCP/IP stack. A Ripple20-style advisory drops. What do you need to already have in place to respond within 48 hours?

<details><summary>Model answers</summary>

1. Anyone can now decrypt *and* forge updates for every unit (BORE). Should have been: asymmetric signature verification with the public key hash in OTP; if confidentiality is needed, per-device or per-batch encryption keys wrapped by a device key; keys in an HSM.
2. Attacks: edit `bootargs` to `init=/bin/sh` for a root shell; dump flash with `md`/`sf read`; boot an unsigned image via TFTP/USB. Fixes: `bootdelay=-2`/no console in production, verified boot with required FIT signatures and signed environment, update U-Boot (old versions have known CVEs).
3. Timing side channel (byte-by-byte guessing) and voltage glitching of the comparison/branch; also offline brute force if attempts aren't limited. Fix: constant-time compare, hardened constants/redundant checks, persistent attempt counter with lockout, ideally keep the PIN check in a secure element.
4. An accurate SBOM per firmware version, a mapping of which products/versions ship which component, a signed OTA pipeline with staged rollout, a PSIRT process and customer communication template.
</details>
