# Module 0 — పునాదులు & టూల్స్

## ఇది ఎందుకు ముఖ్యం
ప్రతి హార్డ్‌వేర్ దాడి చివరికి software దగ్గరే ముగుస్తుంది — compile అయిన code ను చదవడం.
Soldering iron పట్టుకునే ముందు ARM, MIPS, చిన్న 8/16-bit MCU ల disassembly చదవడం అలవాటు చేసుకోవాలి.
అలాగే *ఎందుకు* దాడి చేస్తున్నారో తెలియడానికి ఒక threat model కావాలి.

## Concepts

### Attacker వెళ్ళే దారి (kill chain) — దానికి ఎదురుగా defender

| దశ | Attacker ఏం చేస్తాడు | Defender ఎలా ఆపుతాడు |
|---|---|---|
| పరిశీలన (Recon) | Case తెరిచి, chip పేర్లు చదివి, test pads వెతుకుతాడు | Potting, పేర్లు చెరిపిన chips (బలహీనం); *ఒక పరికరంలో అన్ని పరికరాలను తెరిచే రహస్యం ఉండకూడదు* (బలమైనది) |
| Debug యాక్సెస్ | UART/JTAG/SWD కి కనెక్ట్ అవుతాడు | Production లో debug ని lock చేయడం, authenticated debug |
| Firmware తీయడం | Debug, bootloader, లేదా chip-off ద్వారా flash dump | Read-out protection (RDP/APPROTECT), external flash encryption |
| విశ్లేషణ | binwalk, Ghidra, emulation | రహస్యంగా దాచడంపై ఆధారపడవద్దు — firmware *తప్పకుండా* చదవబడుతుంది అనుకోండి |
| దాడి (Exploit) | Memory bugs, logic bugs, glitching | Secure coding, secure boot, glitch-resistant code, ప్రతి పరికరానికి వేరే key |

### ముఖ్య సూత్రం: **BORE — Break Once, Run Everywhere (ఒక్కసారి బ్రేక్ చేస్తే, అంతటా పనిచేస్తుంది)**
Design లో అతి ముఖ్యమైన ప్రశ్న: *ఒక పరికరం పూర్తిగా hack అయితే, మిగతా అన్ని పరికరాలపై attacker కి ఏం దొరుకుతుంది?*
అన్ని పరికరాల్లో ఒకటే root password లేదా ఒకటే AES key ఉంటే — ఒక్క పరికరాన్ని విప్పితే చాలు, అన్నీ దొరికిపోతాయి.
ఈ విషయం దాదాపు ప్రతి case study లోనూ మళ్ళీ మళ్ళీ కనిపిస్తుంది.

### 10 నిమిషాల్లో threat model (STRIDE-lite)
1. పరికరాన్ని గీయండి: MCU/SoC, flash, radios, ports, cloud.
2. నమ్మకపు సరిహద్దులు (trust boundaries) గుర్తించండి — physical case, network, cloud API.
3. విలువైనవి (assets) రాయండి: firmware, keys, user data, తలుపు తెరవడం / వాహనం నడపడం / డబ్బు చెల్లించడం లాంటి చర్యలు.
4. Attackers ను వర్గీకరించండి: రిమోట్, లోకల్ network, 5 నిమిషాల physical access, పూర్తి ల్యాబ్ ఉన్నవాడు.
5. ప్రతి asset × attacker జంటకు: అతి చౌకైన దాడి దారి ఏది? దాన్నే ముందు సరిచేయండి.

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 0.1: Kill chain — ప్రతి రక్షణ దాన్ని ఎక్కడ కోస్తుంది

```mermaid
flowchart LR
    R["1. పరిశీలన<br/>case తెరవడం, chips చదవడం"] --> D["2. Debug యాక్సెస్<br/>UART / JTAG / SWD"]
    D --> X["3. Firmware తీయడం<br/>debug, bootloader, chip-off"]
    X --> A["4. విశ్లేషణ<br/>binwalk, Ghidra, emulation"]
    A --> E["5. దాడి<br/>memory bugs, glitching"]
    E --> F{"మిగతా పరికరాలపై<br/>ప్రభావం?"}
    F -- "అందరికీ ఒకే రహస్యం" --> BAD["అన్ని పరికరాలూ hack<br/>(BORE)"]
    F -- "ప్రతి పరికరానికి వేరే key" --> OK["ఒక్క పరికరం మాత్రమే"]

    d1["Fuse తో debug lock /<br/>authenticated debug"] -. ఆపుతుంది .-> D
    d2["Read-out protection +<br/>encrypted flash"] -. ఆపుతుంది .-> X
    d3["Secure coding,<br/>fuzzing, MPU"] -. ఆపుతుంది .-> E
    d4["Secure boot +<br/>glitch hardening"] -. ఆపుతుంది .-> E
    d5["ప్రత్యేక device identity,<br/>server-side checks"] -. పరిమితం చేస్తుంది .-> F

    classDef def fill:#e6f4ea,stroke:#2e7d32;
    classDef bad fill:#fdecea,stroke:#c62828;
    class d1,d2,d3,d4,d5,OK def;
    class BAD bad;
```

### చిత్రం 0.2: Threat model తయారు చేసే అల్గారిథమ్ (STRIDE-lite)

```mermaid
flowchart TD
    S([మొదలు]) --> A1[System గీయండి:<br/>MCU, flash, radios, ports, cloud]
    A1 --> A2[Trust boundaries గుర్తించండి]
    A2 --> A3[Assets రాయండి:<br/>firmware, keys, user data, actions]
    A3 --> A4[Attacker స్థాయిలు:<br/>రిమోట్, LAN/radio, 5 ని. physical, ల్యాబ్]
    A4 --> L{{ప్రతి asset × attacker కి}}
    L --> P[అతి చౌకైన దాడి దారి కనుగొనండి]
    P --> C{Attacker ఖర్చు<br/>≥ asset విలువ?}
    C -- కాదు --> M[ఆ దారికి ఒక<br/>రక్షణ జోడించండి] --> P
    C -- అవును --> N{ఇంకా జంటలు ఉన్నాయా?}
    N -- అవును --> L
    N -- లేవు --> B{BORE పరీక్ష:<br/>ఒక పరికరం ఇతరులను తెరుస్తుందా?}
    B -- అవును --> M2[ప్రతి పరికరానికి వేరే రహస్యం] --> B
    B -- లేదు --> E([మిగిలిన ప్రమాదాన్ని రాసుకోండి])
```

### అల్గారిథమ్ 0.1: BORE పరీక్ష
సరళంగా: పరికరంలోని ప్రతి రహస్యాన్ని చూడండి. అది రెండు లేదా అంతకంటే ఎక్కువ పరికరాల్లో ఒకేలా ఉండి,
దానితో login / decrypt / sign / unlock చేయగలిగితే — అది **మొత్తం fleet కి ప్రమాదం**.

```text
BORE_TEST(device_image, secrets_inventory):
    for each secret s in secrets_inventory:
        if s is identical across ≥ 2 devices:          # same password, key, cert
            if s grants access/authority (auth, decrypt, sign, unlock):
                report "FLEET-WIDE: compromise of one unit leaks " + s
    for each listening service / debug interface i:
        if i authenticates with a shared secret:
            report "FLEET-WIDE: " + i
    return findings          # empty => compromise is contained to one unit
```

## నిజ జీవిత ఉదాహరణలు

**microcorruption (Embedsys #15)** — Browser లో ఆడే ఒక CTF ఆట. MSP430 ఆధారిత electronic lock ను debugger లో ఓడించాలి.
మొదటి levels లో password code లోనే ఉంటుంది; తర్వాతి levels లో stack overflow, heap corruption ఉంటాయి.
నిజమైన smart locks లో దొరికే bugs నే ఇక్కడ పూర్తి సురక్షితంగా నేర్చుకోవచ్చు.

**"Reverse Engineering for Beginners" (Embedsys #68)** — Dennis Yurichev రాసిన ఉచిత పుస్తకం. ఒకే C code ను
x86, ARM, MIPS కి compile చేస్తే ఎలా కనిపిస్తుందో చూపిస్తుంది. "తెలియని" firmware MIPS (చాలా routers) లేదా
Thumb-2 (చాలా Cortex-M MCUs) అని తేలినప్పుడు సరిగ్గా ఈ నైపుణ్యమే కావాలి.

## Hands-on

1. Ghidra install చేసి, Hackaday వారి ఉచిత *Introduction to Reverse Engineering with Ghidra* కోర్సు (Embedsys #106) చేయండి.
2. *"What're you telling me, Ghidra?"* (Embedsys #135) చదవండి — listing, decompiler, cross-references, symbol tree అలవాటు చేసుకోండి.
3. microcorruption లో **New Orleans**, **Sydney**, **Hanoi**, **Cusco** levels పూర్తి చేయండి.
   ప్రతి దానికీ ఒక లైన్ రాయండి: *bug రకం* మరియు *పరిష్కారం*.
4. కింది code ను `arm-none-eabi-gcc -O2 -mthumb -mcpu=cortex-m3 -c ex.c` తో compile చేసి, `ex.o` ను Ghidra లో తెరవండి.
   PIN పోల్చే చోటు కనుగొనండి.

```c
int check_pin(const char *in) {
    const char *pin = "4821";
    for (int i = 0; i < 4; i++)
        if (in[i] != pin[i]) return 0;   // early exit -> timing leak (Module 6)
    return 1;
}
```

(గమనిక: తప్పు అక్షరం దొరకగానే వెంటనే return అవుతుంది — ఎన్ని అక్షరాలు సరైనవో సమయం ద్వారా లీక్ అవుతుంది. Module 6 లో చూస్తాము.)

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] Attacker స్థాయిలతో కూడిన threat model రాతపూర్వకంగా ఉంది.
- [ ] పరికరంలోని ఏ రహస్యమూ *ఇతర* పరికరాలను తెరవదు (BORE పరీక్ష పాస్).
- [ ] Firmware ను attackers బయటకు తీసి చదువుతారు అని టీమ్ మొత్తం ఊహించుకుని పని చేస్తుంది.

## క్విజ్
1. "BORE" అంటే ఏమిటి? అది ఎందుకు ముఖ్యం?
2. Hardware hacking kill chain లోని ఐదు దశలు చెప్పండి.
3. Chip పై పేరు చెరిపేయడం ఎందుకు బలహీనమైన రక్షణ?

<details><summary>సమాధానాలు</summary>

1. Break Once, Run Everywhere — ఒక పరికరాన్ని hack చేస్తే అన్నీ hack అయ్యే design. ఏ లోపం దొరికినా దాని నిజమైన ప్రభావం ఎంత అనేది ఇదే నిర్ణయిస్తుంది.
2. పరిశీలన, debug యాక్సెస్, firmware తీయడం, విశ్లేషణ, దాడి.
3. Package, pinout, X-ray, లేదా firmware నుంచే (Module 3 చూడండి) chip ను గుర్తించవచ్చు. Attacker కి కొన్ని నిమిషాలే పడుతుంది.
</details>
