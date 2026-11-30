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

## Diagrams & algorithms

### Figure 1.1: Recon workflow

```mermaid
flowchart LR
    L[Read the label:<br/>FCC ID] --> F[fccid.io<br/>internal photos]
    F --> O[Open the case,<br/>photograph PCB]
    O --> I[Identify chips:<br/>SoC, flash, RAM, radio]
    I --> DS[Read datasheets:<br/>debug pin locations]
    DS --> H[Locate headers / test pads]
    H --> U{4 pins in a row?}
    U -- yes --> UART[Probe as UART]
    U -- "2x5, 2x7, 2x10" --> JT[Probe as JTAG/SWD]
```

### Figure 1.2: Algorithm for identifying UART pins

```mermaid
flowchart TD
    S([Unknown header, power OFF]) --> G[Continuity test each pin<br/>against a ground plane]
    G --> G1[Beeping pin = GND]
    G1 --> P[Power ON, measure each<br/>remaining pin vs GND]
    P --> Q{Voltage behaviour<br/>during first 10 s of boot}
    Q -- "steady 3.3 V,<br/>never moves" --> V{Pulled-up pin or supply?}
    V -- "stays high when<br/>loaded by 1 kΩ to GND" --> VCC[VCC: do not connect]
    V -- "drops when loaded" --> RX[RX: device input]
    Q -- "fluctuates, then<br/>idles high" --> TX[TX: device output]
    TX --> B[Logic analyzer on TX:<br/>measure narrowest pulse t]
    B --> BR["baud ≈ 1 / t<br/>snap to nearest standard rate"]
    BR --> C[Connect GND-GND, RX-TX, TX-RX<br/>open terminal at that baud]
```

### Figure 1.3: What a UART byte looks like on the wire (8N1, sending `'A'` = 0x41)

```text
 idle  start  b0  b1  b2  b3  b4  b5  b6  b7  stop  idle
 ─────┐     ┌───┐                       ┌───┐   ┌──────────
      │     │   │                       │   │   │
      └─────┘   └───────────────────────┘   └───┘
         0    1   0   0   0   0   0   1   0    1
            |<->| one bit time = 1/baud  (115200 baud → 8.68 µs)
 Bits are sent LSB first: 0x41 = 0100 0001 → 1,0,0,0,0,0,1,0
```

### Algorithm 1.1: Baud-rate detection from a capture

```text
DETECT_BAUD(edges[]):                       # timestamps of every transition on TX
    widths = [edges[i+1] - edges[i] for i in 0..len-2]
    t_bit  = min(widths)                    # shortest pulse = one bit (over many bytes)
    raw    = 1 / t_bit
    STANDARD = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]
    return argmin_{b in STANDARD} |b - raw|
```

### Algorithm 1.2: JTAG pin brute force (JTAGulator / JTAGenum IDCODE scan)

```text
JTAG_SCAN(pins[]):                          # n candidate pins, all at target voltage
    for each ordered triple (TCK, TMS, TDO) of distinct pins:
        drive TMS=1 for 5 TCK cycles        # TAP → Test-Logic-Reset
        # after reset, IDCODE (or BYPASS) is selected in DR
        move TAP to Shift-DR (TMS: 0,1,0,0)
        id = clock out 32 bits on TDO
        if id[0] == 1 and id != 0xFFFFFFFF and id != 0x00000000:
            report (TCK, TMS, TDO, id)      # bit 0 of a valid IDCODE is always 1
            # then find TDI: for each remaining pin, shift a pattern in BYPASS
            # mode and look for it on TDO one cycle later
    # cost: n·(n-1)·(n-2) attempts → 8 pins = 336, 24 pins ≈ 12k, done in seconds
```

### Figure 1.4: JTAG TAP state machine (the part you need)

```mermaid
stateDiagram-v2
    direction LR
    [*] --> TLR: TMS=1 ×5
    TLR: Test-Logic-Reset
    RTI: Run-Test/Idle
    TLR --> RTI: TMS=0
    RTI --> SelDR: TMS=1
    SelDR: Select-DR
    SelDR --> SelIR: TMS=1
    SelIR: Select-IR
    SelDR --> CapDR: TMS=0
    CapDR: Capture-DR
    CapDR --> ShDR: TMS=0
    ShDR: Shift-DR (data out on TDO)
    ShDR --> ShDR: TMS=0
    ShDR --> Ex1DR: TMS=1
    Ex1DR: Exit1-DR
    Ex1DR --> UpdDR: TMS=1
    UpdDR: Update-DR
    UpdDR --> RTI: TMS=0
    SelIR --> CapIR: TMS=0
    CapIR: Capture-IR
    CapIR --> ShIR: TMS=0
    ShIR: Shift-IR (load instruction)
    ShIR --> ShIR: TMS=0
    ShIR --> UpdIR: TMS=1,1
    UpdIR: Update-IR
    UpdIR --> RTI: TMS=0
```

### Figure 1.5: Mirai infection loop

```mermaid
sequenceDiagram
    participant B as Infected bot
    participant V as Victim camera/DVR
    participant R as Report server
    participant L as Loader
    loop forever
        B->>V: SYN scan random IPv4 on TCP 23/2323
        V-->>B: Telnet login prompt
        B->>V: try ~60 default user/pass pairs
        V-->>B: shell
        B->>R: report IP + working credentials
    end
    R->>L: queue victim
    L->>V: login, detect arch, download bot binary
    V->>V: run bot, kill competing malware, close Telnet
    Note over V: Victim is now a scanner and DDoS node
```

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
