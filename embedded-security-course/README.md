# Hardware Hacking & Embedded Security — A Practical Course

> Know how devices get broken, so you can build ones that don't.

🌐 **తెలుగులో చదవండి / Read in Telugu:** [telugu/README.md](telugu/README.md)

This course is built around the reading list curated on the
[Embedsys Weekly *Hardware Hacking & Embedded Security* topic page](https://embedsysweekly.com/topics/embedded-security/).
That page groups the best write-ups since 2013 by topic. This course turns them into a
structured curriculum: each module has the concepts, **real-world case studies**
(what happened, why, and what the designers should have done), hands-on labs, a
defender's checklist, and a short quiz.

The whole course follows the attacker's kill chain that the source page describes:

```
 1. Recon  ──►  2. Debug access  ──►  3. Firmware extraction  ──►  4. Analysis  ──►  5. Exploitation
 (open it,      (UART / JTAG /        (debug port, bootloader,     (binwalk, Ghidra,   (memory bugs, fault
  find chips)    SWD left enabled)     chip-off)                    emulation)          injection, side channels)
```

…and then flips every step around: **how do you, the designer, break that chain?**

---

## ⚠️ Rules of engagement

Only use these techniques on hardware **you own** or are **explicitly authorized** to test
(written scope for pentests, bug bounty terms, CTFs). Don't attack devices in service,
vehicles on public roads, or anything safety-critical. Report vulnerabilities through
coordinated disclosure (vendor PSIRT, CERT/CC, or national CERT).

---

## Who it's for

| Audience | What you'll get |
|---|---|
| Embedded / firmware engineers | A threat model for your product and a concrete hardening checklist |
| Security engineers / pentesters | A repeatable methodology for IoT and embedded assessments |
| Students | A path from "what is UART?" to fault injection and secure boot |

**Prerequisites:** C programming, basic electronics (voltage, ground, a multimeter),
comfort with a Linux shell. Assembly is helpful but taught along the way.

---

## Syllabus

| # | Module | Key real-world examples | Lab |
|---|---|---|---|
| 0 | [Foundations & toolkit](modules/00-foundations.md) | microcorruption, *RE for Beginners* | Set up Ghidra + a $10 lab |
| 1 | [Recon & finding debug ports](modules/01-recon-debug-ports.md) | Router UART hunting, WRT120N JTAG re-enable | [Lab 1: UART to root shell](labs/lab01-uart-root-shell.md) |
| 2 | [Firmware extraction](modules/02-firmware-extraction.md) | nRF51 read-back bypass, SPI flash dumps | [Lab 2: Dump & unpack firmware](labs/lab02-dump-and-unpack.md) |
| 3 | [Firmware reverse engineering](modules/03-firmware-re-ghidra.md) | PBX backdoor, TCP-32764, Kurzweil K2500 patch | [Lab 3: Raw Cortex-M in Ghidra](labs/lab03-cortex-m-ghidra.md) |
| 4 | [Vulnerabilities in embedded software](modules/04-embedded-software-vulns.md) | TLStorm 2, Boeing 787 "51 days", FreeRTOS, Ripple20 | [Lab 4: Find & fix the overflow](labs/lab04-find-and-fix.md) |
| 5 | [Secure boot & the boot chain](modules/05-secure-boot.md) | Nest Hub secure boot break, U-Boot CVEs, Qualcomm KeyMaster | [Lab 5: Build a verified boot chain](labs/lab05-verified-boot.md) |
| 6 | [Fault injection & side channels](modules/06-fault-injection-side-channels.md) | Starlink modchip, Trezor One, LPC1343 glitch | [Lab 6: Glitch-harden a PIN check](labs/lab06-glitch-hardening.md) |
| 7 | [Automotive & industrial](modules/07-automotive-industrial.md) | VW ECU, Hyundai IVI, Siemens S7-1500, CAN attacks | Threat model a CAN ECU |
| 8 | [Silicon & chip-level RE](modules/08-silicon-chip-level.md) | VIA C3 hidden core, ROM from die photos, HP-35 | Read bits from a die image |
| 9 | [Designing secure devices (capstone)](modules/09-capstone-secure-design.md) | EV charger "well-designed device" teardown | Full product threat model + hardening plan |

Suggested pace: **one module per week** (≈ 4–6 hours: 1–2 h reading, 3–4 h lab).

---

## Lab hardware (budget ≈ $60–$150)

| Item | Why | Approx. cost |
|---|---|---|
| USB-UART adapter (3.3 V, e.g. CP2102 / FT232) | Serial consoles | $5 |
| Multimeter | Find GND/VCC, measure levels | $15 |
| Logic analyzer (8-ch, Saleae clone + PulseView/sigrok) | Baud rate, SPI/I²C sniffing | $10 |
| ST-Link v2 clone or J-Link EDU Mini | SWD debugging of Cortex-M | $5–$20 |
| CH341A programmer + SOIC-8 clip | Dumping SPI flash | $10 |
| Blue Pill / Black Pill (STM32) or Nucleo board | Your own target for secure-boot & glitch labs | $5–$15 |
| An old router / IP camera from a thrift store | Real target for recon labs | $5–$20 |
| *(Optional)* ChipWhisperer-Nano/Lite or a Raspberry Pi Pico + MOSFET | Voltage glitching | $50–$250 |

Software (all free): Ghidra, binwalk, EMBA, OpenOCD, flashrom, sigrok/PulseView,
QEMU, Python 3, `arm-none-eabi-gcc`, MCUboot, Depthcharge.

---

## Diagrams & algorithms index

Each module has a **Diagrams & algorithms** section. GitHub renders the Mermaid diagrams
inline; bit-level timing, memory maps and wiring are drawn as text diagrams.

| Module | Diagrams | Algorithms |
|---|---|---|
| 0 | Kill chain with defenses · Threat-modelling flow | BORE test |
| 1 | Recon flow · UART pin identification · UART 8N1 waveform · JTAG TAP state machine · Mirai infection loop | Baud detection · JTAG pin brute force |
| 2 | Extraction decision tree · nRF51 bypass sequence · Entropy plot | nRF51 register-gadget dump · Reliable dump |
| 3 | Cortex-M memory map & vector table · Analysis workflow · TCP-32764 protocol | Base-address/MCU inference · Source-to-sink hunt |
| 4 | Stack overflow layout · Safe TLV parsing · Fuzzing loop · Tick-counter wrap | Crash triage |
| 5 | Chain of trust · Sign vs verify sequence · MCUboot A/B boot · Nest Hub chain · KeyMaster chain | Pre-verification attack-surface audit |
| 6 | Glitch setup · Glitch search flow · Starlink sequence · CPA correlation plot · Hardened decision flow | Glitch campaign · Timing attack · CPA |
| 7 | CAN frame · Gateway architecture · Jeep chain · UDS SecurityAccess | CAN bit-diffing · SecOC |
| 8 | ROM extraction pipeline · ROM bit cells · Rosenbridge sequence | ROM descrambling |
| 9 | Smart-lock architecture · Attack tree with mitigations · Secure lifecycle | Attack-tree scoring |
| Labs | UART wiring · SOIC-8 pinout · Flash layouts · Harness & simulator flows | — |

## How each module is structured

1. **Why it matters** – the attacker's goal at this stage.
2. **Concepts** – just enough theory, then **diagrams & algorithms**.
3. **Real-world case studies** – incidents and research, with the root cause and the fix.
4. **Hands-on** – commands, code, and a lab.
5. **Defender's checklist** – what to change in *your* product.
6. **Quiz** – answers at the bottom of each module.
7. **Further reading** – original articles from the Embedsys Weekly list (issue numbers noted).

---

## Credits

Reading list and structure inspired by Embedsys Weekly's
[Hardware Hacking & Embedded Security](https://embedsysweekly.com/topics/embedded-security/) page.
All case studies are summarized from public research; follow the links to the original authors.
