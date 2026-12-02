# Module 1 — పరిశీలన (Recon) & Debug Ports కనుగొనడం

## ఇది ఎందుకు ముఖ్యం
తయారీదారులు production boards పై debug interfaces ను ఆశ్చర్యకరంగా తరచుగా వదిలేస్తారు.
పనిచేసే UART ఒక్కటి దొరికితే చాలు — ఏ exploit అవసరం లేకుండానే నేరుగా root shell లేదా bootloader prompt వస్తుంది.

## Concepts

### పరిశీలన ఎలా చేయాలి
1. **బయట నుంచి:** label పై ఉన్న FCC ID ని fccid.io లో వెతకండి — తరచుగా board లోపలి ఫోటోలు అక్కడే దొరుకుతాయి.
2. **Case తెరవండి:** PCB రెండు వైపులా high resolution ఫోటోలు తీయండి.
3. **Chips గుర్తించండి:** SoC/MCU, flash (SPI NOR: 8 కాళ్ళ SOIC "25Q…"; NAND: TSOP-48; eMMC: BGA), RAM, radios.
4. **Datasheets చదవండి:** UART/JTAG/SWD pins ఎక్కడికి వెళ్తాయో pinout చెబుతుంది.
5. **Headers / test pads వెతకండి:** 4 pins వరుస (UART), 2×5 / 2×7 / 2×10 (JTAG/SWD), `TP`, `J`, `CN` అని రాసి ఉన్నవి.

### UART pins గుర్తించడం (Embedsys #9)
| Pin | ఎలా కనుగొనాలి |
|---|---|
| GND | Power **ఆఫ్** లో, shield/ground plane తో continuity (multimeter beep) |
| VCC | స్థిరమైన 3.3 V (లేదా 1.8/5 V) — దీన్ని మీ adapter కి **కనెక్ట్ చేయవద్దు** |
| TX (పరికరం → మీకు) | Boot సమయంలో text పంపుతూ voltage మారుతూ ఉంటుంది; ఖాళీగా ఉన్నప్పుడు high |
| RX (మీ నుంచి → పరికరానికి) | స్థిరంగా ఉంటుంది, సాధారణంగా high కి pull చేయబడి ఉంటుంది |

**Baud rate:** logic analyzer లో అతి చిన్న pulse ను కొలవండి: `baud ≈ 1 / bit_time`.
8.68 µs → 115200. సాధారణ rates: 115200, 57600, 38400, 9600.

### JTAG vs SWD
- **JTAG:** TCK, TMS, TDI, TDO (+ TRST). చాలా SoCs లో ఉంటుంది, boundary scan కూడా చేయగలదు.
- **SWD:** SWCLK, SWDIO — ARM Cortex-M కోసం 2 వైర్ల రూపం.
- Pinout తెలియదా? **JTAGulator** లేదా open-source *JTAGenum* (Arduino/Pico) అన్ని pin కలయికలనూ ప్రయత్నించి సరైన IDCODE వచ్చే వరకు వెతుకుతాయి.

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 1.1: పరిశీలన ప్రక్రియ

```mermaid
flowchart LR
    L[Label చదవండి:<br/>FCC ID] --> F[fccid.io<br/>లోపలి ఫోటోలు]
    F --> O[Case తెరిచి<br/>PCB ఫోటో తీయండి]
    O --> I[Chips గుర్తించండి:<br/>SoC, flash, RAM, radio]
    I --> DS[Datasheets చదవండి:<br/>debug pins ఎక్కడ]
    DS --> H[Headers / test pads కనుగొనండి]
    H --> U{వరుసగా 4 pins?}
    U -- అవును --> UART[UART గా పరీక్షించండి]
    U -- "2x5, 2x7, 2x10" --> JT[JTAG/SWD గా పరీక్షించండి]
```

### చిత్రం 1.2: UART pins గుర్తించే అల్గారిథమ్

```mermaid
flowchart TD
    S([తెలియని header, power ఆఫ్]) --> G[ప్రతి pin ను ground plane తో<br/>continuity పరీక్షించండి]
    G --> G1[Beep వచ్చిన pin = GND]
    G1 --> P[Power ఆన్ చేసి, మిగతా pins<br/>voltage GND తో కొలవండి]
    P --> Q{Boot అయిన మొదటి 10 సెకన్లలో<br/>voltage ఎలా ఉంది?}
    Q -- "స్థిరంగా 3.3 V,<br/>అసలు మారదు" --> V{Pull-up pin ఆ లేక supply ఆ?}
    V -- "1 kΩ load పెట్టినా<br/>high గానే ఉంటుంది" --> VCC[VCC: కనెక్ట్ చేయవద్దు]
    V -- "load పెడితే తగ్గుతుంది" --> RX[RX: పరికరం input]
    Q -- "మారుతూ ఉండి,<br/>తర్వాత high లో ఆగుతుంది" --> TX[TX: పరికరం output]
    TX --> B[TX పై logic analyzer:<br/>అతి చిన్న pulse t కొలవండి]
    B --> BR["baud ≈ 1 / t<br/>దగ్గరి standard rate ఎంచుకోండి"]
    BR --> C[GND-GND, RX-TX, TX-RX కలిపి<br/>ఆ baud లో terminal తెరవండి]
```

### చిత్రం 1.3: ఒక UART byte wire పై ఎలా కనిపిస్తుంది (8N1, `'A'` = 0x41 పంపుతున్నప్పుడు)
ఖాళీగా ఉన్నప్పుడు line high లో ఉంటుంది. ఒక "start bit" (low) తర్వాత 8 data bits — **చిన్న bit (LSB) ముందు** — వస్తాయి, చివర "stop bit" (high).
ఒక bit ఎంతసేపు ఉంటుంది = 1/baud.

```text
 idle  start  b0  b1  b2  b3  b4  b5  b6  b7  stop  idle
 ─────┐     ┌───┐                       ┌───┐   ┌──────────
      │     │   │                       │   │   │
      └─────┘   └───────────────────────┘   └───┘
         0    1   0   0   0   0   0   1   0    1
            |<->| one bit time = 1/baud  (115200 baud → 8.68 µs)
 Bits are sent LSB first: 0x41 = 0100 0001 → 1,0,0,0,0,0,1,0
```

### అల్గారిథమ్ 1.1: Capture నుంచి baud rate కనుగొనడం
అన్ని pulses లో అతి చిన్నది = ఒక bit సమయం. దాని విలోమం (1/t) తీసుకుని, దగ్గర్లో ఉన్న standard rate ఎంచుకోండి.

```text
DETECT_BAUD(edges[]):                       # timestamps of every transition on TX
    widths = [edges[i+1] - edges[i] for i in 0..len-2]
    t_bit  = min(widths)                    # shortest pulse = one bit (over many bytes)
    raw    = 1 / t_bit
    STANDARD = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]
    return argmin_{b in STANDARD} |b - raw|
```

### అల్గారిథమ్ 1.2: JTAG pins ను brute force తో కనుగొనడం (JTAGulator / JTAGenum)
ప్రతి (TCK, TMS, TDO) కలయికకూ: TAP ను reset చేసి, 32 bits చదవండి. సరైన IDCODE లో చివరి bit (bit 0) ఎప్పుడూ 1 ఉంటుంది,
అన్నీ 0 లేదా అన్నీ 1 కాకూడదు. 8 pins కి 336 ప్రయత్నాలే — సెకన్లలో పూర్తవుతుంది.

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

### చిత్రం 1.4: JTAG TAP state machine (మీకు అవసరమైన భాగం)
TMS pin తో ఈ states మధ్య కదులుతారు. 5 సార్లు TMS=1 ఇస్తే ఎక్కడ ఉన్నా reset కి వస్తుంది.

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
    ShDR: Shift-DR (TDO పై data బయటకు)
    ShDR --> ShDR: TMS=0
    ShDR --> Ex1DR: TMS=1
    Ex1DR: Exit1-DR
    Ex1DR --> UpdDR: TMS=1
    UpdDR: Update-DR
    UpdDR --> RTI: TMS=0
    SelIR --> CapIR: TMS=0
    CapIR: Capture-IR
    CapIR --> ShIR: TMS=0
    ShIR: Shift-IR (instruction లోడ్)
    ShIR --> ShIR: TMS=0
    ShIR --> UpdIR: TMS=1,1
    UpdIR: Update-IR
    UpdIR --> RTI: TMS=0
```

### చిత్రం 1.5: Mirai botnet ఎలా వ్యాపించింది

```mermaid
sequenceDiagram
    participant B as Infect అయిన bot
    participant V as బాధిత camera/DVR
    participant R as Report server
    participant L as Loader
    loop ఎప్పటికీ
        B->>V: Random IPv4 లో TCP 23/2323 scan
        V-->>B: Telnet login prompt
        B->>V: సుమారు 60 default user/pass జంటలు ప్రయత్నం
        V-->>B: shell
        B->>R: IP + పనిచేసిన password పంపడం
    end
    R->>L: బాధితుడిని queue లో పెట్టడం
    L->>V: login, architecture గుర్తించి bot binary download
    V->>V: bot నడుస్తుంది, ఇతర malware ను చంపి, Telnet మూసేస్తుంది
    Note over V: ఇప్పుడు ఈ పరికరం కూడా scanner + DDoS యంత్రం
```

## నిజ జీవిత ఉదాహరణలు

### 1. Router UART → root shell (*Practical RE Part 1: Hunting for Debug Ports*, Embedsys #48)
ఒక సాధారణ home router: SoC ను గుర్తించి, board పై ఖాళీగా ఉన్న 4-pin header కనుగొని, pins solder చేసి,
3.3 V adapter కలిపితే — boot log తో పాటు console వచ్చేసింది.
**మూల కారణం:** debug console ఆన్‌లోనే వదిలేశారు, password కూడా లేదు.
**పరిష్కారం:** production builds లో console ఆపేయాలి (kernel cmdline నుంచి `console=` తీసేయడం, `getty` నడపకపోవడం), లేదా ప్రతి పరికరానికి వేరే password.

### 2. Linksys WRT120N లో JTAG మళ్ళీ ఆన్ చేయడం (Embedsys #16)
ఇక్కడ JTAG ను *firmware ద్వారా* ఆపేశారు — boot మొదట్లోనే ఆ pins ను GPIO గా మార్చేవారు.
ఆ code నడవక ముందే boot ను ఆపి / patch చేసి, OpenOCD తో debugger ను మళ్ళీ తెచ్చారు.
**పాఠం:** debug ను *software తో* ఆపడం బలహీనం — మీ code నడిచే ముందు ఒక చిన్న సమయం ఉంటుంది.
Reset నుంచే పనిచేసే **hardware fuses / OTP lock bits** వాడండి (ఉదా: STM32 RDP Level 2, nRF APPROTECT, i.MX `JTAG_SMODE` fuse).

### 3. Mirai botnet (2016) — "debug ఆన్‌లో వదిలేయడం" కి రిమోట్ కవల
Mirai వందల వేల cameras, DVRs ను Telnet లో సుమారు 60 default username/password జంటలతో login అయి పట్టుకుంది.
తర్వాత చరిత్రలో అతిపెద్ద DDoS దాడులు చేసింది (Krebs on Security, OVH, Dyn DNS).
Open UART కి ఉన్న మూల కారణమే ఇక్కడ కూడా: **maintenance interface + అందరికీ ఒకే password + production లో వదిలేయడం.**
**పరిష్కారం:** default passwords వద్దు (ఇప్పుడు UK PSTI Act, ETSI EN 303 645 ప్రకారం తప్పనిసరి), label పై ప్రతి పరికరానికి వేరే password, Telnet వద్దు.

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

➡️ **[ల్యాబ్ 1: UART తో root shell](../labs/lab01-uart-root-shell.md)**

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] Production firmware లో password లేని console లేదు (UART, Telnet, ADB, USB CDC).
- [ ] Debug ports **fuses** తో lock చేశాము, software pin-muxing తో కాదు.
- [ ] Field లో debug అవసరమైతే: **authenticated debug** (ప్రతి పరికరానికి వేరే key తో challenge–response, ఉదా: ARM PSA ADAC).
- [ ] Test pads తీసేయడం *మంచిదే*, కానీ దానిపై మాత్రమే ఆధారపడవద్దు.
- [ ] ఎక్కడా default / అందరికీ ఒకే password లేదు.

## క్విజ్
1. తెలియని 4-pin header లో TX, RX ఎలా గుర్తిస్తారు?
2. Firmware లో pins మార్చి JTAG ఆపడం ఎందుకు బలహీనం?
3. మీరు చూసిన అతి చిన్న pulse 26 µs. Baud rate ఎంత ఉండవచ్చు?

<details><summary>సమాధానాలు</summary>

1. Boot సమయంలో TX మారుతూ ఉంటుంది (పరికరం print చేస్తోంది); RX స్థిరంగా / high లో ఉంటుంది.
2. Reset నుంచి ఆ code నడిచే వరకు debug పనిచేస్తుంది (దాన్ని glitch తో దాటవేయవచ్చు కూడా); WRT120N దీనికి ఉదాహరణ. Fuses reset నుంచే పనిచేస్తాయి.
3. 1/26 µs ≈ 38 400 baud.
</details>

## ఇంకా చదవడానికి
- *Practical Reverse Engineering Part 1: Hunting for Debug Ports* (Embedsys #48)
- *Reverse engineering serial ports* (Embedsys #9)
- *Re-enabling JTAG and Debugging the WRT120N* (Embedsys #16)
- *How to use JTAG for debugging and boundary scan* (Embedsys #111)
