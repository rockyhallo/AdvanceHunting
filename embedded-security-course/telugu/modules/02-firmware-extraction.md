# Module 2 — Firmware బయటకు తీయడం (Extraction)

## ఇది ఎందుకు ముఖ్యం
Firmware image అంటే పరికరం యొక్క పూర్తి మ్యాప్: passwords, keys, protocols, bugs అన్నీ అందులోనే.
ఒకసారి బయటకు తీస్తే, attacker దాన్ని offline లో ఎంతకాలమైనా అధ్యయనం చేయగలడు.
Designer గా మీ పని: తీయడాన్ని కష్టతరం చేయడం **మరియు** తీసినా కూడా అంతా అయిపోకుండా చూసుకోవడం.

## Concepts — తీసే పద్ధతుల నిచ్చెన (చౌకైనది ముందు)

| పద్ధతి | శ్రమ | ఉదాహరణ |
|---|---|---|
| Vendor website / OTA URL నుంచి download | నిమిషాలు | Update traffic ను sniff చేయడం, లేదా support పేజీ నుంచి `.bin` తీసుకోవడం |
| Bootloader commands | నిమిషాలు | U-Boot `md`, `nand dump`, `tftpput`, `sf read` |
| పరికరంలో shell ఉంటే | నిమిషాలు | `cat /dev/mtdX > /tmp/x` తర్వాత బయటకు copy |
| Debug port (JTAG/SWD) | గంట | OpenOCD `dump_image` |
| Board పైనే flash చదవడం | గంట | SPI NOR పై CH341A + SOIC clip |
| Chip-off (chip ను తీసి చదవడం) | గంటలు | BGA/TSOP ను desolder చేసి socket programmer లో చదవడం |
| Read-out protection ను దాటడం | రోజులు–వారాలు | Glitching, debug logic లోపాలు (కింద చూడండి) |

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 2.1: ఏ పద్ధతి వాడాలి? (చౌకైనది ముందు)

```mermaid
flowchart TD
    S([Firmware కావాలి]) --> W{Vendor site లో లేదా<br/>OTA traffic లో image ఉందా?}
    W -- అవును --> DL[Download / sniff చేయండి] --> U
    W -- లేదు --> SH{పరికరంలో shell ఉందా?}
    SH -- అవును --> MTD["cat /dev/mtdX, బయటకు copy"] --> U
    SH -- లేదు --> BL{Bootloader prompt ఉందా?}
    BL -- అవును --> BLR["U-Boot: sf read / nand dump / md"] --> U
    BL -- లేదు --> DBG{JTAG/SWD పనిచేస్తుందా?}
    DBG -- అవును --> OCD[OpenOCD dump_image] --> U
    DBG -- లేదు --> EXT{బయట flash chip ఉందా?}
    EXT -- "అవును, SPI NOR" --> CLIP[Board పైనే చదవడం:<br/>CH341A + SOIC clip] --> ENC
    EXT -- "BGA / eMMC / NAND" --> CO[Chip-off + socket reader] --> ENC
    EXT -- "లేదు, లోపలి flash మాత్రమే" --> RDP[Read-out protection దాటడం:<br/>debug లోపం లేదా glitch]
    RDP --> U
    ENC{Entropy ≈ 1.0?<br/>encrypt అయిందా}
    ENC -- కాదు --> U([binwalk తో unpack])
    ENC -- అవును --> KEY[Key కావాలి:<br/>SoC / bootloader / RAM లో వెతకండి] --> U
```

### చిత్రం 2.2: nRF51 read-back protection ను దాటిన పద్ధతి

ఈ protection debugger నుంచి *memory చదవడాన్ని* ఆపింది — కానీ *registers మార్చడం, ఒక్కో instruction నడపడం (single-step)* ఆపలేదు.
కాబట్టి attacker, రక్షిత CPU తోనే memory ని చదివించాడు.

```mermaid
sequenceDiagram
    participant A as Attacker (SWD)
    participant C as Cortex-M0 core
    participant F as రక్షిత flash
    A->>C: halt (ఆపు)
    Note over A: ఒక్కసారి కనుగొన్నది: flash లో ఒక gadget,<br/>ఉదా: "ldr r3, [r3, #0]" చిరునామా G వద్ద
    loop addr = 0 నుంచి flash_size వరకు, 4 చొప్పున
        A->>C: R3 = addr అని రాయి
        A->>C: PC = G అని రాయి
        A->>C: 1 instruction single-step
        C->>F: ldr r3, [addr]  (CPU చదవడానికి అనుమతి ఉంది)
        F-->>C: word
        A->>C: R3 చదువు
        C-->>A: addr వద్ద ఉన్న word
    end
    Note over A: పూర్తి firmware image దొరికింది
```

```text
ALGORITHM NRF51_DUMP(swd, flash_size):
    swd.halt()
    # 1. find a load gadget: single-step from the reset vector and watch for an
    #    instruction whose result register depends on a register we control
    for (G, Rd, Rn) in candidate_load_instructions(swd):
        swd.write_reg(Rn, KNOWN_ADDR); swd.write_reg(PC, G); swd.step()
        if swd.read_reg(Rd) == known_value_at(KNOWN_ADDR): break
    # 2. use it as an arbitrary-read primitive
    image = []
    for addr in range(0, flash_size, 4):
        swd.write_reg(Rn, addr); swd.write_reg(PC, G); swd.step()
        image.append(swd.read_reg(Rd))
    return image
```

### చిత్రం 2.3: binwalk entropy plot ఎలా చదవాలి
Entropy = data ఎంత "random" గా ఉందో కొలత. Code సుమారు 0.6–0.8, ఖాళీ flash (0xFF) సుమారు 0, compressed లేదా encrypted data దాదాపు 1.0.
**Image మొత్తం** 1.0 వద్ద చదునుగా ఉంటే — అది encrypt అయి ఉండే అవకాశం ఎక్కువ.

```text
 entropy
 1.0 ┤        ┌─────────────────┐                 ┌────────── ← compressed (LZMA kernel, squashfs)
     │        │                 │                 │              or ENCRYPTED if flat across the WHOLE image
 0.5 ┤   ┌────┘                 └───┐  ┌──────┐   │
     │   │  ← code (ARM/MIPS ~0.6-0.8)  │      │ ← strings / config
 0.0 ┼───┘                            └──┘      └───┘ ← 0xFF padding (erased flash)
     └──────────────────────────────────────────────────── offset
       bootloader    kernel (lzma)      env/cfg     rootfs (squashfs)
```

### అల్గారిథమ్ 2.1: నమ్మకమైన dump
రెండుసార్లు చదివి hash పోల్చండి. తేడా వస్తే — SoC కూడా clip ద్వారా power పొందుతూ bus ను వాడుతోంది అని అర్థం.

```text
RELIABLE_DUMP(programmer):
    repeat:
        d1 = programmer.read();  d2 = programmer.read()
        if sha256(d1) == sha256(d2) and not all_bytes(d1, 0xFF) and not all_bytes(d1, 0x00):
            return d1
        # mismatch → bus contention: SoC is powered through the clip
        hold SoC in reset  OR  lift flash VCC pin  OR  desolder chip
```

## నిజ జీవిత ఉదాహరణలు

### 1. nRF51 read-back protection దాటడం (*Firmware dumping technique for an ARM Cortex-M0 SoC*, Embedsys #26)
Nordic nRF51 లోని "read-back protection" debugger ను flash *నేరుగా* చదవకుండా ఆపింది. కానీ debugger ఇంకా
**core ను ఆపగలదు, registers మార్చగలదు, single-step చేయగలదు.** Researcher రక్షిత code లో `ldr r0, [r1]` లాంటి
instruction కనుగొని, `r1` లో ఏ చిరునామానైనా పెట్టి, `PC` ను ఆ gadget వైపు చూపించి, ఒక్క step నడిపి `r0` చదివాడు.
అన్ని చిరునామాలకూ ఇలా చేస్తే → పూర్తి dump.
**పాఠం:** "memory చదవలేరు" ≠ "CPU ను నియంత్రించలేరు". Protection అన్ని debug యాక్సెస్‌లనూ ఆపాలి (తర్వాతి Nordic APPROTECT, STM32 RDP Level 2).

### 2. nRF52 APPROTECT, STM32 RDP glitches (LimitedResults, 2020; ఇతర పరిశోధకులు)
పూర్తి debug lock కూడా boot సమయంలో flash/OTP నుంచి చదివే ఒక విలువ మాత్రమే. ఆ చదివే క్షణంలో సరైన సమయానికి voltage glitch ఇస్తే,
chip తను unlock అయ్యిందని నమ్ముతుంది. దీనితో consumer పరికరాల నుంచి nRF52 firmware తీశారు; వేరుగా STM32F1 RDP Level 1 పై కూడా ఇలాగే చేశారు.
Vendors కొత్త silicon revisions తో స్పందించారు (nRF52 "rev 3" లో APPROTECT ను firmware నియంత్రణలోకి మార్చారు).
**పాఠం:** RDP attacker ఖర్చు పెంచుతుంది, కానీ రహస్యాలను పూర్తిగా కాపాడదు. పట్టుదల ఉన్న attacker image సంపాదిస్తాడు అనుకోండి.

### 3. Renesas RX65 protection దాటడం (Embedsys #98)
Bootloader ID-code check తో "రక్షించిన" మరో MCU ను glitching తో దాటారు — అదే పద్ధతి, వేరే vendor.
మీ threat model లో ల్యాబ్ ఉన్న attacker ఉంటే, దీనికి ప్లాన్ చేయండి.

### 4. బహిరంగంగా ఉన్న firmware URLs
చాలా IoT update servers encrypt / sign చేయని images ను HTTP ద్వారా ఇస్తాయి. Attacker కి hardware అవసరమే లేదు;
update మధ్యలో దూరి (MITM) తన firmware ను install కూడా చేయగలడు (దీనికి పరిష్కారం **signed** updates — Module 5).

## Hands-on

```bash
# --- In-circuit SPI NOR dump with a CH341A + SOIC-8 clip (device unpowered!) ---
flashrom -p ch341a_spi                      # detect chip
flashrom -p ch341a_spi -r dump1.bin
flashrom -p ch341a_spi -r dump2.bin
sha256sum dump1.bin dump2.bin               # must match; otherwise reseat clip

# --- From a U-Boot prompt (interrupt autoboot with a key) ---
=> printenv
=> sf probe 0
=> sf read 0x82000000 0x0 0x1000000         # 16 MiB into RAM
=> md.b 0x82000000 0x1000000                # hex dump over UART (slow; log it and convert with a script)

# --- Over SWD with OpenOCD (Cortex-M, unprotected) ---
openocd -f interface/stlink.cfg -f target/stm32f1x.cfg \
        -c "init; reset halt; dump_image fw.bin 0x08000000 0x10000; exit"

# --- Unpack ---
binwalk fw.bin                  # signatures: uImage, squashfs, LZMA, gzip...
binwalk -E fw.bin               # entropy: flat ~1.0 = encrypted/compressed
binwalk -Me fw.bin              # recursive extract
# Automated analysis across the whole image:
# EMBA (Embedsys #84):  sudo ./emba -l ./logs -f fw.bin -p ./scan-profiles/default-scan.emba
```

**Entropy plot చదవడం:** image మొత్తం 1.0 దగ్గర చదునుగా ఉంటే encrypted (లేదా ఒకే పెద్ద compressed blob).
మధ్యమధ్యలో పడిపోయే వేర్వేరు విభాగాలు ఉంటే — సాధారణ, encrypt కాని firmware.

➡️ **[ల్యాబ్ 2: Firmware dump & unpack](../labs/lab02-dump-and-unpack.md)**

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] Ship చేసే ముందు మీ MCU లోని అత్యంత బలమైన read-out protection ఆన్ చేయండి (production line లో దాన్ని పరీక్షించండి కూడా).
- [ ] బయట flash లోని data, SoC లో ఉండే **ప్రతి పరికరానికి వేరే key** తో encrypt అయి ఉంది (ఉదా: ESP32 flash encryption, i.MX BEE/OTFAD).
- [ ] Production లో bootloader console ఆపేశారు లేదా password తో రక్షించారు (U-Boot: `CONFIG_BOOTDELAY=-2`, `CONFIG_AUTOBOOT_KEYED`, లేదా shell తీసేయడం).
- [ ] Updates sign చేయబడ్డాయి; వీలైతే encrypt కూడా.
- [ ] అన్ని పరికరాల్లో ఒకేలా ఉండే రహస్యాలు firmware లో లేవు.

## క్విజ్
1. nRF51 దాడిలో, dump సాధ్యమయ్యేలా debugger కి ఏ సామర్థ్యం మిగిలి ఉంది?
2. binwalk లో entropy ~1.0 వద్ద చదునుగా ఉంటే దాని అర్థం ఏమిటి?
3. Flash ను రెండుసార్లు ఎందుకు dump చేయాలి?

<details><summary>సమాధానాలు</summary>

1. CPU registers ను నియంత్రించడం, single-step చేయడం — రక్షిత code తోనే చదివించగలిగింది.
2. Image encrypt అయి ఉంది (లేదా మొత్తం compress అయి ఉంది).
3. Clip సరిగా తగలకపోవడం లేదా bus పోటీ వల్ల వచ్చే చదివే లోపాలను పట్టుకోవడానికి.
</details>

## ఇంకా చదవడానికి
- *Firmware dumping technique for an ARM Cortex-M0 SoC* (Embedsys #26)
- *Binwalk* (Embedsys #5), *EMBA* (Embedsys #84)
- *How to Identify a Microcontroller Model Using Firmware Analysis* (Embedsys #131)
