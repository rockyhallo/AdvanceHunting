# Module 3 — Ghidra తో Firmware Reverse Engineering

## ఇది ఎందుకు ముఖ్యం
Firmware చాలా అరుదుగా symbols ఉన్న ELF ఫైల్‌గా వస్తుంది. తరచుగా అది headers కూడా లేని **raw binary**.
Architecture, base address, memory map — ఇవన్నీ మీరే Ghidra కి చెప్పాలి. తర్వాత వేలాది functions మధ్య
ఆసక్తికరమైన code (login, crypto, network parsers) వెతకాలి.

## Concepts

### Raw Cortex-M binary ను load చేయడం (Niall Cooling, Embedsys #132)
1. **Architecture:** `ARM:LE:32:Cortex` (Thumb).
2. **Base address:** flash సాధారణంగా `0x08000000` (STM32), `0x00000000` (nRF, NXP LPC), `0x10000000` (RP2040 XIP).
3. **Vector table:** మొదటి word = మొదటి stack pointer (RAM లోకి చూపాలి, ఉదా: `0x20005000`); రెండో word = reset handler చిరునామా, bit 0 = 1 (Thumb). మీరు ఎంచుకున్న base తో రెండో word అర్థవంతంగా ఉంటే, base సరైనదే.
4. **Memory map:** RAM (`0x20000000`), peripheral (`0x40000000`) blocks జోడించండి. **SVD ఫైల్** ను SVD-Loader script తో వాడితే, `*(0x40013804)` బదులు `USART1->DR` అని పేర్లు వస్తాయి.

### Image నుంచే MCU ను గుర్తించడం (Embedsys #131)
Code రాసే peripheral చిరునామాలు వేలిముద్ర లాంటివి: `0x40021018` (RCC_APB2ENR) కి write కనిపిస్తే అది STM32F1 అని అరుస్తుంది.
Vector table పొడవు interrupts సంఖ్యను చెబుతుంది, అది family ని తగ్గిస్తుంది.

### ఆసక్తికరమైన code ను త్వరగా కనుగొనడం
- **Strings:** `"password"`, `"admin"`, `"debug"`, `"%s:%d"`, URLs, `"/bin/sh"`, error messages → వాటి xrefs అనుసరించండి.
- **Crypto constants:** AES S-box `63 7c 77 7b`, SHA-256 `0x6a09e667` (FindCrypt plugin).
- **ప్రమాదకర functions (Linux firmware):** `system`, `popen`, `strcpy`, `sprintf` → వాటికి ఏ input చేరుతుందో చూడండి.
- **Emulation:** Ghidra emulator, Unicorn, Qiling, లేదా *STM32 Emulator* (Embedsys #111) లో functions నడిపి, hardware లేకుండానే ప్రవర్తన చూడండి.

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 3.1: Cortex-M memory map మరియు vector table
Cortex-M లో అన్నీ ఒకే address space లో ఉంటాయి: కింద flash (code), తర్వాత SRAM, తర్వాత peripherals.
Image మొదట్లో ఉండే vector table — మొదటి విలువ stack pointer (SRAM లో), రెండోది Reset_Handler (flash లో, బేసి సంఖ్య).

```text
 0xFFFFFFFF ┌──────────────────────┐
            │ System (NVIC, SysTick│ 0xE000E000
            │ SCB, debug)          │
 0xE0000000 ├──────────────────────┤
            │ External devices     │
 0x60000000 ├──────────────────────┤
            │ Peripherals          │ USART1 0x40013800, GPIOA 0x40010800 (STM32F1)
 0x40000000 ├──────────────────────┤
            │ SRAM                 │ ← initial SP points near the top of this
 0x20000000 ├──────────────────────┤
            │ Code / Flash         │ STM32: 0x08000000 (aliased at 0)
 0x00000000 └──────────────────────┘

 Vector table at the start of the image:
  offset 0x00 : 0x20005000   initial SP    → must fall inside SRAM
  offset 0x04 : 0x08000145   Reset_Handler → odd (Thumb bit), inside flash
  offset 0x08 : 0x0800018D   NMI_Handler
  offset 0x0C : 0x0800018F   HardFault_Handler
  ...           (16 system + N device IRQ vectors; N identifies the MCU family)
```

### అల్గారిథమ్ 3.1: Raw image నుంచి base address, MCU ను ఊహించడం
1. SP SRAM లో ఉందా, reset చిరునామా బేసి (Thumb) గా ఉందా చూడండి.
2. ఏ base తో reset చిరునామా image లోపల పడుతుందో ఆ base లను ఎంచుకోండి.
3. Vectors సంఖ్య, code వాడే peripheral చిరునామాలను SVD database తో పోల్చి family కనుగొనండి.

```text
INFER_LOAD(image):
    sp, reset = u32(image, 0), u32(image, 4)
    assert 0x20000000 <= sp < 0x20100000             # SP in SRAM? else not Cortex-M or not at offset 0
    assert reset & 1 == 1                            # Thumb bit
    for base in [0x00000000, 0x08000000, 0x10000000, 0x00400000, 0x1A000000]:
        if base <= (reset & ~1) < base + len(image):
            candidates.append(base)
    # count IRQ vectors: entries until the first value that is not (odd and in range)
    n_vectors = count_while(lambda v: v == 0 or (v & 1 and in_image(v)), words(image))
    # peripheral fingerprint: constants used as addresses by the code
    periph = histogram(c for c in literal_pool_constants(image) if 0x40000000 <= c < 0x60000000)
    family = match_svd_database(periph, n_vectors)   # e.g. 0x40021018 → STM32F1 RCC_APB2ENR
    return candidates, family
```

### చిత్రం 3.2: Firmware విశ్లేషణ ప్రక్రియ

```mermaid
flowchart LR
    BIN[fw.bin] --> BW[binwalk / EMBA]
    BW -->|Linux rootfs| LX[Filesystem పరిశీలన:<br/>passwd, init scripts,<br/>web CGI, keys]
    BW -->|raw MCU image| RAW[అల్గారిథమ్ 3.1:<br/>base + MCU]
    LX --> GH[ఆసక్తికరమైన ELF binaries<br/>Ghidra లో]
    RAW --> GH2[Ghidra raw import<br/>+ SVD peripherals]
    GH --> HUNT
    GH2 --> HUNT
    HUNT[వెతకడం:<br/>strings → xrefs,<br/>crypto constants,<br/>input handlers → sinks]
    HUNT --> EMU[Emulate / debug<br/>చేసి నిర్ధారించండి]
    EMU --> FIND([లోపం కనుగొన్నాం])
```

### అల్గారిథమ్ 3.2: Source నుంచి Sink వరకు వెతకడం
**Source** = బయటి నుంచి వచ్చే input (network, UART, BLE). **Sink** = ప్రమాదకరమైన చోటు (`system`, `strcpy`, `memcpy`…).
Source నుంచి sink కి data, మధ్యలో పొడవు/అక్షరాల తనిఖీ లేకుండా చేరితే — అక్కడ లోపం ఉండే అవకాశం ఉంది.

```text
SOURCES = {recv, recvfrom, read(uart_fd), getenv("QUERY_STRING"), USARTx->DR, BLE write callbacks}
SINKS   = {system, popen, execve, strcpy, sprintf, memcpy(len from input), flash_write}

for each sink call site s:
    for each argument a of s:
        if backward_dataflow(a) reaches any SOURCE without a length/charset check:
            flag(s, path)        # e.g. QUERY_STRING → sprintf(cmd, "ping %s") → system(cmd)
```

### చిత్రం 3.3: TCP-32764 backdoor protocol (సరళీకృతం)

```mermaid
sequenceDiagram
    participant A as LAN లో Attacker (కొన్ని మోడల్స్ లో WAN నుంచి కూడా)
    participant R as Router scfgmgr :32764
    A->>R: header: magic "ScMM" లేదా "MMcS", cmd, len, payload
    alt cmd = 1
        R-->>A: పూర్తి config dump (admin password, Wi-Fi keys, PPPoE వివరాలు)
    else cmd = 7
        R-->>A: root గా నడిపిన shell command ఫలితం
    end
    Note over R: 2014 "patch": ఒక ప్రత్యేక Ethernet packet<br/>(EtherType 0x8888) వచ్చాకే listener ఆన్ అవుతుంది<br/>→ backdoor దాచారు, తీసేయలేదు
```

## నిజ జీవిత ఉదాహరణలు

### 1. TCP-32764 router backdoor (Eloi Vanderbeken, 2013; Embedsys #11)
Netgear, Linksys, Cisco తదితర routers (అన్నీ ఒకే ODM — Sercomm — తయారు చేసినవి) TCP port **32764** పై ఒక రహస్య protocol తో
వింటూ ఉండేవి. దానితో config (admin password సహా) dump చేయవచ్చు, root గా commands నడపవచ్చు. Firmware లోని `scfgmgr` binary ని RE చేసి కనుగొన్నారు.
ఇంకా ఘోరం: 2014 లో vendor "patch" చేశాక, మళ్ళీ పరిశీలిస్తే backdoor ను కేవలం **దాచారు** అని తేలింది — ఒక ప్రత్యేక Ethernet packet తో మళ్ళీ ఆన్ అవుతుంది.
**పాఠాలు:** supply-chain/ODM code ను review చేయాలి; firmware ను diff చేసి "patches" నిజంగా పనిచేశాయో నిర్ధారించాలి; మీ product ని మీరే port scan చేయడం చౌకైన పరీక్ష.

### 2. PBX లోపల: firmware backdoor కనుగొనడం (Embedsys #85)
ఒక వాణిజ్య phone system firmware ను తీసి, Ghidra లో login routine చూస్తే — సాధారణ user database ను దాటవేసే hard-coded password దారి కనిపించింది.
**వెతకాల్సిన pattern:** అసలు తనిఖీకి ముందే `if (strcmp(user, "<constant>") == 0) return AUTH_OK;`.

### 3. 1996 నాటి embedded OS ను patch చేయడం (Kurzweil K2500, Embedsys #98)
68000 firmware ను reverse చేసి **మార్చారు** — తర్వాత నిజమైన hardware పై నడిపారు. RE లో రెండో భాగం ఇదే:
code అర్థమైతే, signature check లేకపోతే, దాన్ని **మార్చవచ్చు**. శాశ్వత malware install చేసే attacker చేసేది సరిగ్గా ఇదే — అందుకే Module 5 (secure boot).

### 4. Ghidra — leak నుంచి open source వరకు
Ghidra 2017 Vault 7 leak లో బయటపడింది, 2019 లో NSA దాన్ని open source చేసింది. ఒకప్పుడు ఖరీదైన IDA Pro license కావాల్సిన పని
ఇప్పుడు ఉచితం — కాబట్టి "ఎవరూ దీన్ని reverse చేయరు" అనే ఊహ ఇక చెల్లదు.

## Hands-on

```text
Ghidra: File → Import → fw.bin
  Format: Raw Binary
  Language: ARM:LE:32:Cortex:default
  Options → Block name: flash, Base address: 0x08000000
Window → Memory Map → add:
  ram   0x20000000  size 0x5000  (RW, uninitialized)
  periph 0x40000000 size 0x20000000 (volatile)
Script Manager → SVD-Loader.py → select STM32F103.svd
Analysis → Auto Analyze (enable "ARM Aggressive Instruction Finder")
At 0x08000004: right-click → Create pointer → follow → name it Reset_Handler
```

తర్వాత వెతకండి: **Search → For Strings**, `pass|key|admin|debug|secret` తో filter చేయండి.

➡️ **[ల్యాబ్ 3: Ghidra లో raw Cortex-M](../labs/lab03-cortex-m-ghidra.md)**

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] CI లో **మీ సొంత** release images పై binwalk/EMBA/strings నడపండి — keys, passwords, debug endpoints కోసం.
- [ ] Hard-coded passwords లేదా "service" backdoors లేవు (అవి *తప్పకుండా* బయటపడతాయి).
- [ ] Release builds నుంచి symbols, debug strings తీసేయండి (attacker శ్రమ పెరుగుతుంది, కానీ ఇది ఒక్కటే రక్షణ కాదు).
- [ ] Third-party / ODM binaries review చేయండి; ప్రతి release లో అనుకోని listeners కోసం diff చేయండి (నడుస్తున్న పరికరంలో `netstat -lntup`).

## క్విజ్
1. Base address సరైనదో కాదో vector table ఎలా నిర్ధారిస్తుంది?
2. TCP-32764 "fix" ఎందుకు ఒక హెచ్చరిక కథ?
3. తెలియని firmware లో login routine ను త్వరగా కనుగొనే రెండు మార్గాలు చెప్పండి.

<details><summary>సమాధానాలు</summary>

1. Word 0 RAM లోకి (మొదటి SP) చూపాలి; word 1 (reset handler, Thumb కాబట్టి బేసి) మీ flash పరిధిలోని సరైన code పై పడాలి.
2. Backdoor ను తీసేయలేదు, ఒక magic packet వెనుక దాచారు మాత్రమే — patches ను స్వతంత్రంగా నిర్ధారించాలి.
3. "password"/"login failed" లాంటి strings నుంచి xrefs అనుసరించడం; network లేదా UART input దగ్గర `strcmp`/`memcmp` calls వెతకడం.
</details>

## ఇంకా చదవడానికి
- *Disassembling a Cortex-M raw binary file with Ghidra* (Embedsys #132)
- *Patching an Embedded OS from 1996 with Ghidra* (Embedsys #98)
- *STM32 Emulator* (Embedsys #111)
- *Inside a PBX: Discovering a Firmware Backdoor* (Embedsys #85)
- *Backdoor TCP-32764* (Embedsys #11)
