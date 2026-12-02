# Module 9 — Capstone: సురక్షిత పరికరాన్ని Design చేయడం

## ఇది ఎందుకు ముఖ్యం
ఈ module కి ముందు అంతా దాడి గురించే. ఇక్కడ దాని ఫలితం: **ఒక పరికరం పూర్తిగా hack అయినా fleet మొత్తం ప్రమాదంలో పడని**
product ను design చేస్తారు, kill chain లోని ప్రతి దశనూ ఉద్దేశపూర్వకంగా ఖరీదైనదిగా చేస్తారు.

## Case study: బాగా design చేసిన EV charger ను reverse engineer చేయడం (Embedsys #128)
మూల పేజీ దీన్ని "బాగా design చేసిన పరికరం పై అరుదైన write-up" అని పిలుస్తుంది. Researchers కి **స్పష్టమైన లోపం ఏదీ దొరకలేదు**:
debug lock అయింది, firmware రక్షితం, secure boot ఉంది. లోపలికి వెళ్ళడానికి కష్టమైన పద్ధతులకు వెళ్ళాల్సి వచ్చింది —
అప్పుడు కూడా, design వల్ల ఒక్క charger hack అయితే బయటపడేది పరిమితమే.
"బాగా design చేసినది" ఎలా ఉంది:
- Debug interfaces hardware తో lock, software తో కాదు.
- రహస్యాలు రక్షిత storage లో; firmware సులభంగా తీయలేరు.
- Signed firmware updates.
- **ప్రతి పరికరానికి వేరే identity, credentials** — ఒక charger బ్రేక్ చేస్తే ఆ charger keys మాత్రమే దొరుకుతాయి.
- Backend పరికరాలను గుడ్డిగా నమ్మదు.

మీరు చూసిన వాటితో పోల్చండి: TCP-32764 (అందరికీ ఒకే backdoor), Mirai (అందరికీ ఒకే default passwords), Hyundai IVI (పబ్లిక్ ఉదాహరణ key),
Siemens S7-1500 (patch చేయలేని boot chain లో అందరికీ ఒకే keys).

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 9.1: Smart lock reference నిర్మాణం, trust boundaries తో

```mermaid
flowchart LR
    subgraph PHYS["భౌతిక సరిహద్దు: lock housing"]
        subgraph SOC["MCU / SoC trust boundary"]
            ROM[Boot ROM + OTP<br/>root key hash]
            APP[App firmware<br/>MPU తో వేరుచేసిన tasks]
            SE[(Secure element:<br/>device key, PIN పరీక్ష,<br/>ప్రయత్నాల counter)]
        end
        FLASH[(బయటి SPI flash<br/>device key తో encrypt)]
        KP[Keypad]
        MOT[Motor driver]
        RADIO[BLE / Wi-Fi radio]
    end
    PHONE[Phone app]
    CLOUD[Cloud backend:<br/>ప్రతి పరికరానికి certs,<br/>అనుమతి, రద్దు]
    KP -->|నమ్మకూడని input| APP
    RADIO -->|నమ్మకూడని input| APP
    APP <--> SE
    APP <--> FLASH
    APP --> MOT
    PHONE <-->|BLE, పరస్పర auth| RADIO
    RADIO <-->|mTLS| CLOUD
    ROM -->|పరీక్షిస్తుంది| APP
```

### చిత్రం 9.2: "అనుమతి లేకుండా తలుపు తెరవడం" కి attack tree
తెల్ల పెట్టెలు = దాడి దారులు, చుక్కల గీతతో కలిపిన ఆకుపచ్చ పెట్టెలు = ప్రతి దారికి రక్షణ.

```mermaid
flowchart TD
    G(["లక్ష్యం: అనుమతి లేకుండా unlock"])
    G --> R[రిమోట్]
    G --> L[దగ్గరి radio]
    G --> P[భౌతికం]
    R --> R1["Cloud API అనుమతి bug<br/>(lock ID పై IDOR)"]
    R --> R2["దుర్మార్గపు OTA update<br/>→ signing key కావాలి"]
    L --> L1["BLE parser overflow<br/>(Module 4)"]
    L --> L2["Capture చేసిన unlock<br/>command ను replay"]
    L --> L3["Phone సామీప్య unlock పై<br/>relay దాడి"]
    P --> P1["UART / SWD console<br/>(Modules 1–2)"]
    P --> P2["Flash dump → ఒకే key<br/>→ అన్ని locks (BORE)"]
    P --> P3["PIN పరీక్షను glitch<br/>(Module 6)"]
    P --> P4["PIN పై timing దాడి<br/>(Module 6)"]
    P --> P5["పాత లోపమున్న firmware కి<br/>rollback (Module 5)"]
    P --> P6["Mechanical / motor wire<br/>(firmware పరిధి బయట)"]

    R1 -.-> M1[server-side అనుమతి పరీక్షలు]
    R2 -.-> M2[HSM + secure boot]
    L1 -.-> M3[fuzzing + MPU]
    L2 -.-> M4[protocol లో nonce / counter]
    L3 -.-> M5[distance bounding / స్పష్టమైన tap]
    P1 -.-> M6[fuse తో debug lock]
    P2 -.-> M7[ప్రతి పరికరానికి key + flash encryption]
    P3 -.-> M8[secure element / hardened code]
    P4 -.-> M9[constant-time పోలిక]
    P5 -.-> M10[anti-rollback counter]
    classDef mit fill:#e6f4ea,stroke:#2e7d32;
    class M1,M2,M3,M4,M5,M6,M7,M8,M9,M10 mit;
```

### అల్గారిథమ్ 9.1: ముందు ఏది సరిచేయాలో attack tree కి score ఇవ్వడం
ప్రతి ఆకు (leaf) కి attacker ఖర్చు అంచనా వేయండి. **OR** node వద్ద attacker చౌకైనదే ఎంచుకుంటాడు (min); **AND** node వద్ద అన్నీ చేయాలి (sum).
Fleet మొత్తాన్ని ప్రభావితం చేసే (BORE) చౌకైన దారులను ముందు సరిచేయండి.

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

### చిత్రం 9.3: సురక్షిత పరికరం జీవిత చక్రం

```mermaid
flowchart LR
    D[Design:<br/>threat model] --> I[Implement:<br/>secure coding,<br/>CI లో fuzzing]
    I --> V[Verify:<br/>pentest, red team]
    V --> M[తయారీ:<br/>ప్రతి పరికరానికి keys,<br/>fuses కాల్చడం, debug lock]
    M --> O[నిర్వహణ:<br/>fleet పర్యవేక్షణ, PSIRT,<br/>signed OTA]
    O --> E[జీవితాంతం:<br/>certs రద్దు,<br/>keys చెరిపివేత]
    O -->|లోపం report| D
```

## సురక్షిత embedded design checklist (అన్నీ కలిపి)

### Hardware & silicon
- [ ] మార్చలేని ROM, OTP/eFuses, hardware crypto, TRNG ఉన్న MCU/SoC — వీలైతే secure element లేదా TEE కూడా.
- [ ] Debug ports fuse తో ఆపేశారు లేదా authenticated debug వెనుక ఉన్నాయి.
- [ ] Read-out protection అత్యధిక స్థాయిలో; బయటి flash ప్రతి పరికరానికి వేరే key తో encrypt.
- [ ] Brown-out detection; threat model కి అవసరమైతే tamper detection.

### Boot & update
- [ ] ROM నుంచి నమ్మకపు గొలుసు; asymmetric signatures; OTP లో key hash.
- [ ] Anti-rollback counters; సురక్షిత fallback తో A/B slots (MCUboot, SWUpdate, RAUC, Mender).
- [ ] పరీక్షకు ముందు దాడి ఉపరితలం కనిష్టం.
- [ ] Signing keys HSM లో; రద్దు ప్రణాళిక.

### Software
- [ ] CERT C / MISRA, static analysis, బయటి input parse చేసే ప్రతి parser ను fuzzing.
- [ ] MPU/MMU వేరుచేయడం, stack రక్షణ, data execute కాదు.
- [ ] Constant-time & glitch-hardened security నిర్ణయాలు.
- [ ] వీలైన చోట అధిక ప్రమాద భాగాలకు memory-safe భాషలు.
- [ ] RTOS, network/TLS stacks, bootloader కోసం SBOM + లోపాల పర్యవేక్షణ.

### Identity & fleet
- [ ] సురక్షిత factory దశలో ప్రతి పరికరానికి ప్రత్యేక keys/certificates.
- [ ] Default passwords లేవు; firmware లో అందరికీ ఒకే రహస్యాలు లేవు.
- [ ] Cloud కి mutual TLS; server-side అనుమతి; rate limiting, అసాధారణ ప్రవర్తన గుర్తింపు.
- [ ] Hack అయిన ఒక్క పరికరాన్ని రద్దు చేయగల సామర్థ్యం.

### ప్రక్రియ & నిబంధనలు
- [ ] ప్రతి release కి threat model నవీకరణ.
- [ ] Vulnerability disclosure policy + PSIRT; నిర్ణీత support కాలానికి security updates.
- [ ] నిబంధనల జాబితా: **EU Cyber Resilience Act**, **ETSI EN 303 645** (consumer IoT), **UK PSTI**, **US Cyber Trust Mark**, **IEC 62443** (పరిశ్రమలు), **ISO/SAE 21434 / UNECE R155** (వాహనాలు), **FDA premarket cybersecurity** (వైద్య పరికరాలు). భారతదేశంలో: **CERT-In** మార్గదర్శకాలు, TEC యొక్క IoT security ప్రమాణాలు కూడా చూడండి.

## Capstone project

ఒక product ఎంచుకోండి (లేదా సూచించినది వాడండి): BLE, Wi-Fi, keypad, STM32/nRF MCU, బయటి SPI flash, cloud app ఉన్న **smart door lock**.

ఇవ్వాల్సినవి:
1. Trust boundaries తో **నిర్మాణ చిత్రం**.
2. **Threat model**: assets, attacker స్థాయిలు (రిమోట్ / దగ్గరి radio / 5 నిమిషాల physical / ల్యాబ్), ప్రతి interface కి STRIDE.
3. "అనుమతి లేకుండా తలుపు తెరవడం" కి **attack tree** — ఈ కోర్సులోని కనీసం ఐదు techniques తో (UART console, SWD dump, BLE parser overflow, PIN glitch, rollback, timing side channel...).
4. **రక్షణ ప్రణాళిక**: attack tree లోని ప్రతి ఆకుని checklist లోని ఒక control కి జత చేసి, మిగిలిన ప్రమాదాన్ని రాయండి.
5. **మీ design ను మీరే దాడి చేయండి**: ఒక సహచరుడికి ఇచ్చి, మిగిలిన చౌకైన దారిని కనుగొనమనండి.
6. *(ఐచ్ఛికం, hands-on)* Nucleo/Black Pill పై: MCUboot secure boot, RDP ఆన్, glitch-hardened PIN పరీక్ష (ల్యాబ్ 6), BLE command parser fuzzing (ల్యాబ్ 4).

### మార్కుల విధానం
| ప్రమాణం | బరువు |
|---|---|
| Threat model పూర్తిగా ఉందా, attacker స్థాయిలు వాస్తవంగా ఉన్నాయా | 25% |
| Attack tree నిజమైన techniques ను సరిగ్గా వాడిందా | 20% |
| రక్షణలు స్పష్టంగా, పొరలుగా, threats కి జత చేసి ఉన్నాయా | 30% |
| BORE విశ్లేషణ: ఒక పరికరం hack ≠ fleet hack | 15% |
| స్పష్టత, నిబంధనల జాబితా | 10% |

## తుది పరీక్ష — సందర్భ ప్రశ్నలు
1. మీ camera firmware లో updates decrypt చేయడానికి ఒక hard-coded AES key ఉంది. ఒక researcher దాన్ని online లో ప్రచురించాడు. ప్రభావం ఏమిటి? నిర్మాణం ఎలా ఉండి ఉండాల్సింది?
2. ఒక customer: వారి పరికరం UART లో "U-Boot 2016.01 ... Hit any key to stop autoboot: 3" అని print అవుతోంది. ఇది సాధ్యం చేసే మూడు దాడులు, మూడు పరిష్కారాలు చెప్పండి.
3. మీ product PIN పరీక్ష `if (memcmp(pin, stored, 6) == 0) unlock();`. రెండు స్వతంత్ర దాడులు చెప్పి సరిచేయండి.
4. మీరు third-party TCP/IP stack వాడుతున్నారు. Ripple20 లాంటి advisory వచ్చింది. 48 గంటల్లో స్పందించడానికి ముందుగానే ఏమి సిద్ధంగా ఉండాలి?

<details><summary>నమూనా సమాధానాలు</summary>

1. ఇప్పుడు ఎవరైనా ప్రతి పరికరానికీ updates decrypt *మరియు* నకిలీ చేయగలరు (BORE). ఉండాల్సింది: OTP లో public key hash తో asymmetric signature పరీక్ష; రహస్యం అవసరమైతే device key తో చుట్టిన పరికరం వారీ లేదా batch వారీ encryption keys; keys HSM లో.
2. దాడులు: `bootargs` ను `init=/bin/sh` గా మార్చి root shell; `md`/`sf read` తో flash dump; TFTP/USB ద్వారా sign కాని image boot. పరిష్కారాలు: production లో `bootdelay=-2`/console లేదు, required FIT signatures + signed environment తో verified boot, U-Boot update (పాత versions కి తెలిసిన CVEs ఉన్నాయి).
3. Timing side channel (byte byte ఊహించడం), పోలిక/branch పై voltage glitching; ప్రయత్నాలు పరిమితం చేయకపోతే offline brute force కూడా. పరిష్కారం: constant-time పోలిక, hardened విలువలు/రెట్టింపు తనిఖీలు, lockout తో నిలిచే ప్రయత్నాల counter, వీలైతే PIN పరీక్ష secure element లో.
4. ప్రతి firmware version కి సరైన SBOM, ఏ products/versions లో ఏ భాగం ship అవుతుందో జాబితా, దశలవారీ rollout తో signed OTA pipeline, PSIRT ప్రక్రియ, customer సమాచార template.
</details>
