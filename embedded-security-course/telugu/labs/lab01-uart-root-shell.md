# ల్యాబ్ 1 — UART తో Root Shell

**Module:** 1 · **సమయం:** 2–3 గంటలు · **Hardware:** పాత router/IP camera, USB-UART (3.3 V), multimeter, logic analyzer (ఐచ్ఛికం)

> మీ సొంత పరికరాన్ని మాత్రమే వాడండి.

## లక్ష్యం
నిజమైన board పై UART కనుగొని, దాని pinout, baud rate తెలుసుకుని, console పొందడం.

## డయాగ్రమ్స్

### వైరింగ్ (TX/RX అడ్డంగా కలపండి, VCC ఎప్పుడూ కలపవద్దు)
Adapter GND → board GND, adapter RXD → board TX, adapter TXD → board RX. ముందుగా target voltage తనిఖీ చేయండి:
5 V adapter 3.3 V లేదా 1.8 V SoC ను పాడు చేయగలదు.

```text
   USB-UART adapter (3.3 V)              Target board header
  ┌──────────────────────┐              ┌──────────────────┐
  │                  GND ├──────────────┤ GND              │
  │                  RXD ├──────────────┤ TX  (device out) │
  │                  TXD ├──────────────┤ RX  (device in)  │
  │                  VCC │   ✗ open     │ VCC 3.3 V        │
  └──────────────────────┘              └──────────────────┘
  Check the target's voltage first: a 5 V adapter can damage a 3.3 V or 1.8 V SoC.
```

### కనెక్ట్ అయిన తర్వాత నిర్ణయ దారి

```mermaid
flowchart TD
    C([Console కనెక్ట్ అయింది]) --> L{Boot log చదవగలుగుతున్నారా?}
    L -- "చెత్త అక్షరాలు" --> BR[Baud rate తప్పు: మళ్ళీ కొలవండి] --> C
    L -- "ఏమీ రాలేదు" --> SW[TX/RX తారుమారు, లేదా తప్పు pin] --> C
    L -- అవును --> S{Boot తర్వాత shell?}
    S -- "root prompt" --> ROOT([Root: రాసుకుని ఆపండి])
    S -- "login prompt" --> CR[Manual లోని default passwords ప్రయత్నించండి] --> ROOT
    S -- "input తీసుకోవడం లేదు" --> UB{Bootloader ఆపే<br/>key ఉందా?}
    CR -- ఫెయిల్ --> UB
    UB -- అవును --> ENV["printenv → bootargs కి<br/>init=/bin/sh జోడించి → boot"] --> ROOT
    UB -- లేదు --> NEXT([JTAG / flash dump కి వెళ్ళండి: ల్యాబ్ 2])
```

## దశలు
1. **పరిశీలన.** Label పై FCC ID కనుగొని fccid.io లో లోపలి ఫోటోలు చూడండి. Case తెరిచి PCB ఫోటో తీసి, SoC, flash, RAM లను వాటిపై రాసిన పేర్లతో గుర్తించండి. Part numbers రాసుకోండి.
2. **అభ్యర్థులను కనుగొనండి.** SoC దగ్గర 4-pin headers లేదా వరుసగా 4 pads వెతకండి.
3. **GND:** power ఆఫ్ లో, shield లేదా power jack బయటి భాగంతో continuity పరీక్ష.
4. **VCC:** power ఆన్ లో, స్థిరంగా 3.3 V ఉన్న pin. **దీన్ని కనెక్ట్ చేయవద్దు.**
5. **TX:** power ఆన్ అయిన మొదటి ~10 సెకన్లలో voltage మారుతూ ఉండే pin. Logic analyzer లో అతి చిన్న pulse కొలిచి baud rate లెక్కించండి.
6. **కనెక్ట్:** adapter GND→GND, adapter RX→పరికరం TX, adapter TX→పరికరం RX. `picocom -b 115200 /dev/ttyUSB0`.
7. **Boot log గమనించండి.** రాసుకోండి: bootloader పేరు, version, kernel version, kernel command line, flash partition table (`mtdparts`).
8. **Shell పొందండి.** ఈ క్రమంలో ప్రయత్నించండి:
   - Enter నొక్కండి: shell ఇప్పటికే ఉందా? `id` ప్రయత్నించండి.
   - Login prompt: manual లోని vendor default passwords ప్రయత్నించండి. Brute force చేయవద్దు.
   - Bootloader ఆపండి (`Hit any key to stop autoboot`), తర్వాత `printenv`. U-Boot లో: `setenv bootargs "${bootargs} init=/bin/sh"; boot`.

## ఇవ్వాల్సింది: ఒక పేజీ finding report
| అంశం | మీ సమాధానం |
|---|---|
| పరికరం / FW version | |
| Interface & pinout | |
| Baud rate | |
| పొందిన యాక్సెస్ (ఏమీ లేదు / bootloader / user / root) | |
| మూల కారణం | |
| సిఫార్సు చేసిన పరిష్కారం (Module 1 checklist చూడండి) | |
| BORE: ఇది *ఇతర* పరికరాలపై దాడికి సహాయపడుతుందా? | |

## అదనపు సవాలు
- `cat /proc/mtd`, `dd` తో ప్రతి partition ను USB stick కి లేదా `nc` ద్వారా copy చేయండి. ల్యాబ్ 2 కి ఇదే input.
- JTAG header కనుగొని OpenOCD లేదా JTAGenum తో IDCODE పొందడానికి ప్రయత్నించండి.
