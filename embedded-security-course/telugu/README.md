# హార్డ్‌వేర్ హ్యాకింగ్ & ఎంబెడెడ్ సెక్యూరిటీ — ప్రాక్టికల్ కోర్సు (తెలుగులో)

> పరికరాలు (devices) ఎలా బ్రేక్ అవుతాయో తెలుసుకోండి — అప్పుడే బ్రేక్ కాని పరికరాలు తయారు చేయగలరు.

🌐 **English version:** [../README.md](../README.md)

ఈ కోర్సు [Embedsys Weekly *Hardware Hacking & Embedded Security*](https://embedsysweekly.com/topics/embedded-security/)
పేజీలోని ఆర్టికల్స్ ఆధారంగా తయారు చేయబడింది. 2013 నుంచి వచ్చిన మంచి write-ups ని అక్కడ topic వారీగా పెట్టారు.
వాటిని మేము ఒక క్రమమైన కోర్సుగా మార్చాము. ప్రతి module లో ఉండేవి:

- సులభంగా అర్థమయ్యే concepts
- **నిజ జీవిత ఉదాహరణలు (real-world case studies)** — ఏం జరిగింది, ఎందుకు జరిగింది, designers ఏం చేసి ఉండాల్సింది
- **డయాగ్రమ్స్ & అల్గారిథమ్స్**
- చేతితో చేసే ల్యాబ్స్ (hands-on labs)
- డిఫెండర్ చెక్‌లిస్ట్ (మీ product ని సురక్షితం చేయడానికి)
- చిన్న క్విజ్ (సమాధానాలతో)

> **భాష గురించి ఒక మాట:** UART, JTAG, firmware, secure boot లాంటి technical పదాలను ఇంగ్లీష్‌లోనే ఉంచాము —
> ఎందుకంటే datasheets, tools, ఇంటర్వ్యూలు అన్నీ ఈ పదాలనే వాడతాయి. వివరణ మాత్రం తెలుగులో ఉంటుంది.
> Code, commands అన్నీ అసలు రూపంలోనే ఉంటాయి (వాటిని మార్చితే పని చేయవు).

కోర్సు మొత్తం attacker వెళ్ళే ఈ 5 దశల దారిని అనుసరిస్తుంది:

```
 1. పరిశీలన  ──►  2. Debug యాక్సెస్  ──►  3. Firmware బయటకు తీయడం  ──►  4. విశ్లేషణ  ──►  5. దాడి (Exploit)
 (case తెరిచి,     (UART / JTAG /          (debug port, bootloader,       (binwalk,        (memory bugs,
  chips గుర్తించడం)   SWD తెరిచి ఉంటే)         chip-off)                      Ghidra)          glitching)
```

…తర్వాత ప్రతి దశనూ తిప్పి చూస్తాము: **designer గా మీరు ఈ దారిని ఎక్కడ ఎలా ఆపగలరు?**

---

## ⚠️ నియమాలు (చాలా ముఖ్యం)

ఈ techniques ను **మీ సొంత పరికరాలపై** లేదా **రాతపూర్వక అనుమతి** ఉన్న పరికరాలపై మాత్రమే ప్రయత్నించండి
(pentest scope, bug bounty నియమాలు, CTF పోటీలు). వాడుకలో ఉన్న పరికరాలు, రోడ్డుపై తిరిగే వాహనాలు,
ప్రాణాలకు సంబంధించిన (safety-critical) వ్యవస్థలపై ఎప్పుడూ ప్రయత్నించవద్దు.
లోపం (vulnerability) దొరికితే vendor PSIRT లేదా CERT-In / CERT/CC ద్వారా బాధ్యతాయుతంగా తెలియజేయండి.

---

## ఈ కోర్సు ఎవరి కోసం?

| ఎవరు | మీకు ఏం దొరుకుతుంది |
|---|---|
| Embedded / firmware ఇంజనీర్లు | మీ product కి threat model, సురక్షితం చేసే స్పష్టమైన checklist |
| Security ఇంజనీర్లు / pentesters | IoT, embedded పరికరాల assessment కి ఒక క్రమమైన పద్ధతి |
| విద్యార్థులు | "UART అంటే ఏంటి?" నుంచి fault injection, secure boot వరకు ఒక దారి |

**ముందుగా తెలిసి ఉండాల్సినవి:** C programming, basic electronics (voltage, ground, multimeter వాడకం),
Linux shell. Assembly తెలిస్తే మంచిది, కానీ కోర్సులో నేర్చుకుంటారు.

---

## సిలబస్

| # | Module | ముఖ్యమైన నిజ జీవిత ఉదాహరణలు | ల్యాబ్ |
|---|---|---|---|
| 0 | [పునాదులు & టూల్స్](modules/00-foundations.md) | microcorruption, *RE for Beginners* | Ghidra + ₹1000 ల్యాబ్ సెటప్ |
| 1 | [పరిశీలన & debug ports కనుగొనడం](modules/01-recon-debug-ports.md) | Router UART, WRT120N JTAG, Mirai | [ల్యాబ్ 1: UART తో root shell](labs/lab01-uart-root-shell.md) |
| 2 | [Firmware బయటకు తీయడం](modules/02-firmware-extraction.md) | nRF51 protection bypass, SPI flash dump | [ల్యాబ్ 2: Dump & unpack](labs/lab02-dump-and-unpack.md) |
| 3 | [Ghidra తో firmware reverse engineering](modules/03-firmware-re-ghidra.md) | PBX backdoor, TCP-32764 | [ల్యాబ్ 3: Ghidra లో Cortex-M](labs/lab03-cortex-m-ghidra.md) |
| 4 | [Embedded software లోపాలు](modules/04-embedded-software-vulns.md) | TLStorm 2, Boeing 787 "51 రోజులు", Ripple20 | [ల్యాబ్ 4: Overflow కనుగొని సరిచేయండి](labs/lab04-find-and-fix.md) |
| 5 | [Secure boot & boot chain](modules/05-secure-boot.md) | Nest Hub, U-Boot CVEs, Qualcomm KeyMaster | [ల్యాబ్ 5: Verified boot chain](labs/lab05-verified-boot.md) |
| 6 | [Fault injection & side channels](modules/06-fault-injection-side-channels.md) | Starlink modchip, Trezor One | [ల్యాబ్ 6: PIN check ను glitch నుంచి కాపాడండి](labs/lab06-glitch-hardening.md) |
| 7 | [వాహనాలు & పరిశ్రమలు](modules/07-automotive-industrial.md) | Jeep Cherokee, VW ECU, Stuxnet | CAN ECU threat model |
| 8 | [Silicon & chip స్థాయి RE](modules/08-silicon-chip-level.md) | VIA C3 hidden core, checkm8 | Die image నుంచి bits చదవడం |
| 9 | [సురక్షిత పరికరం design (capstone)](modules/09-capstone-secure-design.md) | EV charger teardown | పూర్తి threat model + hardening plan |

సూచించిన వేగం: **వారానికి ఒక module** (సుమారు 4–6 గంటలు: 1–2 గం. చదవడం, 3–4 గం. ల్యాబ్).

---

## ల్యాబ్ హార్డ్‌వేర్ (సుమారు ₹5,000 – ₹12,000)

| వస్తువు | ఎందుకు | సుమారు ధర |
|---|---|---|
| USB-UART adapter (3.3 V, CP2102 / FT232) | Serial console కోసం | ₹300 |
| Multimeter | GND/VCC కనుగొనడానికి | ₹800 |
| Logic analyzer (8-ch + PulseView) | Baud rate, SPI/I²C చూడడానికి | ₹800 |
| ST-Link v2 clone / J-Link EDU Mini | Cortex-M SWD debugging | ₹400–₹1,500 |
| CH341A programmer + SOIC-8 clip | SPI flash dump చేయడానికి | ₹700 |
| Blue Pill / Black Pill (STM32) లేదా Nucleo board | Secure boot, glitch ల్యాబ్స్ కోసం మీ సొంత target | ₹400–₹1,500 |
| పాత router / IP camera (సెకండ్ హ్యాండ్) | Recon ల్యాబ్ కి నిజమైన target | ₹500–₹1,500 |
| *(ఐచ్ఛికం)* ChipWhisperer లేదా Raspberry Pi Pico + MOSFET | Voltage glitching | ₹4,000–₹20,000 |

Software (అన్నీ ఉచితం): Ghidra, binwalk, EMBA, OpenOCD, flashrom, sigrok/PulseView, QEMU,
Python 3, `arm-none-eabi-gcc`, MCUboot, Depthcharge.

---

## ముఖ్యమైన పదాల నిఘంటువు (Glossary)

| English పదం | తెలుగులో అర్థం |
|---|---|
| Firmware | పరికరం లోపల నడిచే software (flash memory లో ఉంటుంది) |
| Debug port (UART / JTAG / SWD) | తయారీదారు పరీక్షల కోసం board పై వదిలిన "వెనుక తలుపు" లాంటి కనెక్షన్ |
| Flash / OTP / eFuse | Flash = మళ్ళీ రాయగల memory; OTP/eFuse = ఒక్కసారి మాత్రమే రాయగల memory (మార్చలేము) |
| Bootloader | Power on అయినప్పుడు మొదట నడిచే చిన్న program, అది main firmware ను start చేస్తుంది |
| Secure boot | "నేను నడపబోయే code నిజంగా తయారీదారు sign చేసినదేనా?" అని ప్రతి boot లో పరీక్షించడం |
| Signature / Key | డిజిటల్ సంతకం / తాళం చెవి — నిజమైనదో కాదో నిరూపించేది |
| Read-out protection (RDP) | Chip లోని firmware ను బయటకు చదవకుండా ఆపే రక్షణ |
| Buffer overflow | ఒక పెట్టెలో పట్టేదానికంటే ఎక్కువ data పెట్టడం వల్ల పక్క memory పాడవడం |
| Fault injection / Glitch | Voltage లేదా clock ని క్షణకాలం దెబ్బతీసి CPU ఒక instruction తప్పుగా చేసేలా చేయడం |
| Side channel | Power వినియోగం, సమయం లాంటి "పక్క దారుల" ద్వారా రహస్యాలు లీక్ అవ్వడం |
| Threat model | ఎవరు, దేనిని, ఎలా దాడి చేయగలరో ముందుగా ఆలోచించి రాసుకునే ప్రణాళిక |
| BORE (Break Once, Run Everywhere) | ఒక పరికరం బ్రేక్ చేస్తే అన్ని పరికరాలూ బ్రేక్ అయ్యే చెడ్డ design |
| Fleet | కంపెనీ అమ్మిన అదే మోడల్ పరికరాలన్నీ కలిపి |
| Exploit | లోపాన్ని (bug) ఉపయోగించుకుని నియంత్రణ పొందడం |
| CVE | ప్రపంచవ్యాప్తంగా తెలిసిన security లోపానికి ఇచ్చే గుర్తింపు సంఖ్య |

---

## ప్రతి module ఎలా ఉంటుంది

1. **ఇది ఎందుకు ముఖ్యం** – ఈ దశలో attacker లక్ష్యం ఏంటి.
2. **Concepts** – అవసరమైనంత theory, తర్వాత **డయాగ్రమ్స్ & అల్గారిథమ్స్**.
3. **నిజ జీవిత ఉదాహరణలు** – జరిగిన సంఘటనలు, మూల కారణం, పరిష్కారం.
4. **Hands-on** – commands, code, ల్యాబ్.
5. **డిఫెండర్ చెక్‌లిస్ట్** – *మీ* product లో ఏం మార్చాలి.
6. **క్విజ్** – సమాధానాలు చివర్లో.
7. **ఇంకా చదవడానికి** – Embedsys Weekly లోని అసలు ఆర్టికల్స్ (issue నంబర్లతో).

---

## క్రెడిట్స్

ఆర్టికల్ జాబితా, నిర్మాణం Embedsys Weekly
[Hardware Hacking & Embedded Security](https://embedsysweekly.com/topics/embedded-security/) పేజీ నుంచి ప్రేరణ పొందినవి.
అన్ని case studies పబ్లిక్ పరిశోధనల సారాంశాలు; పూర్తి వివరాలకు అసలు రచయితల లింక్స్ చూడండి.
