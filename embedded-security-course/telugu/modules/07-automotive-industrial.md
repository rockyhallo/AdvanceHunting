# Module 7 — వాహనాలు & పారిశ్రామిక వ్యవస్థలు (Automotive & Industrial)

## ఇది ఎందుకు ముఖ్యం
ఇక్కడ exploits ఉక్కును కదిలిస్తాయి: steering, brakes, valves, motors. ఈ వ్యవస్థలు **safety** (యాదృచ్ఛిక వైఫల్యాలు) కోసం
design చేశారు, **security** (తెలివైన శత్రువు) కోసం కాదు. అవి 10–30 సంవత్సరాలు వాడుకలో ఉంటాయి.

## Concepts

### 5 నిమిషాల్లో CAN bus
- అందరికీ వినిపించే (broadcast) bus — పంపినవారి చిరునామా లేదు, **authentication లేదు**, encryption లేదు.
- Messages: 11/29-bit ID (ఇదే priority కూడా) + 8 bytes వరకు data (CAN FD లో 64).
- ఏ node అయినా ఏ ID నైనా పంపగలదు → bus పైకి చేరితే నకిలీ messages పంపడం చాలా సులభం.
- Diagnostics CAN పై **UDS (ISO 14229)** ద్వారా నడుస్తాయి: memory చదవడం/రాయడం, ECUs flash చేయడం, "SecurityAccess" seed/key (service `0x27`).
- రక్షణలు: buses ను విభజించే gateways, **AUTOSAR SecOC** (కుదించిన MACs + freshness counters), intrusion detection (Embedsys #115: *Defending CAN buses against attacks*).

### పారిశ్రామిక (ICS/OT)
- PLCs ladder logic నడుపుతాయి; Modbus/TCP, S7comm, DNP3 లాంటి protocols లో చారిత్రకంగా authentication లేదు.
- ప్రమాణాలు: **IEC 62443** (భాగం & వ్యవస్థ security స్థాయిలు).

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 7.1: Classic CAN 2.0A data frame
ID తక్కువైతే priority ఎక్కువ. Frame లో **పంపినవారి చిరునామా లేదు, authentication లేదు, encryption లేదు** — కాబట్టి
ప్రసారం చేయగల ఏ node అయినా ఇంకో node లా నటించగలదు.

```text
 ┌───┬─────────────┬───┬───┬───┬──────┬──────────────────┬─────────┬───┬───┬───┬─────────┐
 │SOF│ Identifier  │RTR│IDE│r0 │ DLC  │   Data 0–8 bytes │  CRC-15 │CRC│ACK│ACK│   EOF   │
 │ 1 │   11 bits   │ 1 │ 1 │ 1 │4 bits│     0–64 bits    │ 15 bits │del│ 1 │del│ 7 bits  │
 └───┴─────────────┴───┴───┴───┴──────┴──────────────────┴─────────┴───┴───┴───┴─────────┘
       ▲ lower ID = higher priority (arbitration)
       ✗ no source address   ✗ no authentication   ✗ no encryption
       → any node that can transmit can impersonate any other node
```

### చిత్రం 7.2: Security gateway తో విభజించిన వాహన నిర్మాణం

```mermaid
flowchart LR
    subgraph EXT["బయటి interfaces (నమ్మకూడనివి)"]
        CELL[Cellular / telematics]
        WIFI[Wi-Fi / Bluetooth]
        OBD[OBD-II port]
    end
    subgraph INFO["Infotainment విభాగం"]
        IVI[Head unit / IVI]
    end
    subgraph GW["కేంద్ర gateway"]
        G[Firewall నియమాలు:<br/>దిశ వారీగా అనుమతించిన IDs,<br/>rate limits, UDS session నియంత్రణ,<br/>IDS logging]
    end
    subgraph SAFE["Powertrain & chassis (ప్రాణ రక్షణకు కీలకం)"]
        ECU1[Engine ECU]
        ECU2[Brake ECU]
        ECU3[Steering ECU]
    end
    CELL --> IVI
    WIFI --> IVI
    IVI --> G
    OBD --> G
    G -- "SecOC తో ధృవీకరించిన frames మాత్రమే" --> ECU1
    G --> ECU2
    G --> ECU3
```

### చిత్రం 7.3: Jeep Cherokee (2015) దాడి గొలుసు

```mermaid
flowchart LR
    A[Sprint cellular<br/>network లో attacker] -->|"port 6667 పై<br/>D-Bus service తెరిచి ఉంది"| B[Uconnect head unit<br/>OMAP chip: code execution]
    B -->|"V850 CAN controller ను<br/>reflash (signature check లేదు)"| C[V850 ఇప్పుడు ఏ<br/>CAN frames అయినా పంపుతుంది]
    C -->|"CAN-C bus,<br/>authentication లేదు"| D[ECUs నకిలీ diagnostic &<br/>control messages ను అంగీకరిస్తాయి]
    D --> E([తక్కువ వేగంలో steering, brakes,<br/>transmission, wipers, radio])
    style B fill:#fff3e0
    style C fill:#fdecea,stroke:#c62828
```

### చిత్రం 7.4: UDS SecurityAccess (service 0x27) — బలహీనం vs. బలమైనది

```mermaid
sequenceDiagram
    participant T as Tester (OBD tool)
    participant E as ECU
    T->>E: 10 03 (DiagnosticSessionControl: extended)
    T->>E: 27 01 (requestSeed)
    E-->>T: 67 01 + seed (ఉదా: 4 bytes)
    Note over T: key = f(seed)
    T->>E: 27 02 + key (sendKey)
    alt key సరైనది
        E-->>T: 67 02 (unlock → memory చదవడం/రాయడం, reflash)
    else తప్పు
        E-->>T: 7F 27 35 (invalidKey), N ప్రయత్నాల తర్వాత ఆలస్యం
    end
    Note over T,E: బలహీనం: f = ప్రతి కారులో ఒకే XOR/shift → firmware నుంచి ఒక్కసారి reverse చేస్తే చాలు<br/>బలమైనది: key = CMAC(ప్రతి ECU కి వేరే key, seed) లేదా backend sign చేసిన challenge
```

### అల్గారిథమ్ 7.1: ఏ CAN ID ఏ పని నియంత్రిస్తుందో కనుగొనడం (bit-diffing)
ఏమీ చేయకుండా 10 సెకన్లు capture, తర్వాత ఒక పని చేస్తూ (ఉదా: "unlock" నొక్కుతూ) 10 సెకన్లు capture. రెండింటి మధ్య మారిన bytes ఉన్న IDs అభ్యర్థులు.
Bench పై replay చేసి నిర్ధారించండి.

```text
FIND_CONTROL_ID(bus, action):
    baseline = capture(bus, 10 s)                  # no interaction
    active   = capture(bus, 10 s, while doing action e.g. pressing "unlock")
    for id in ids(active):
        changed = bytes that vary in active[id] but are constant in baseline[id]
        if changed: candidates.add(id, changed)
    for (id, byte) in candidates:                  # confirm by replay on a bench
        replay(active frames for id) → observe action?
    return confirmed (id, byte, value)
```

### అల్గారిథమ్ 7.2: AUTOSAR SecOC message authentication
పంపేవారు ప్రతి message కి పెరిగే counter (freshness) + MAC జోడిస్తారు. స్వీకరించేవారు: counter పాతదైతే (replay) వదిలేస్తారు; MAC సరిపోకపోతే (నకిలీ) వదిలేస్తారు.

```text
SENDER(id, payload):
    fv  = ++freshness_counter[id]                    # monotonic, synchronised
    mac = truncate( CMAC_AES128(K_id, id ‖ payload ‖ fv), 24–64 bits )
    send(id, payload ‖ trunc(fv) ‖ mac)

RECEIVER(id, payload, fv_trunc, mac):
    fv = reconstruct(fv_trunc, last_accepted_fv[id])
    if fv <= last_accepted_fv[id]: drop               # replay
    if mac != truncate(CMAC_AES128(K_id, id ‖ payload ‖ fv)): drop   # spoof
    last_accepted_fv[id] = fv; accept
```

## నిజ జీవిత ఉదాహరణలు

### 1. Jeep Cherokee రిమోట్ hack (Miller & Valasek, 2015)
Cellular network ద్వారా Uconnect head unit ను చేరారు (Sprint network పై D-Bus port తెరిచి ఉంది), head unit లోని V850 CAN controller
firmware ను reflash చేశారు (signature check లేదు), steering (తక్కువ వేగంలో), brakes, transmission ను నియంత్రించే CAN messages పంపారు.
ఫలితం: **14 లక్షల వాహనాలు recall.**
**మూల కారణాల గొలుసు:** బహిర్గతమైన service → bridge chip పై firmware signing లేదు → CAN పై విభజన/authentication లేదు.

### 2. VW Golf power-steering ECU ను hack చేయడం (Embedsys #85, నాలుగు భాగాలు)
ECU firmware ను (దాని debug/flash interface ద్వారా) తీసి, TriCore code ను reverse చేసి calibration tables, checksums కనుగొని, మార్చి,
**మళ్ళీ flash చేశారు** — ఇక్కడ openpilot కోసం lane-assist steering ఆన్ చేయడానికి.
**పాఠం:** checksums ≠ signatures. సరైన CRC ఉన్న ఏ firmware నైనా ECU అంగీకరిస్తే, OBD access ఉన్న ఎవరైనా safety సంబంధిత ప్రవర్తనను మార్చగలరు.

### 3. Hyundai IVI custom firmware (greenluigi1, 2022; Embedsys #110)
Firmware update encryption/signing పబ్లిక్ documentation లోని ఉదాహరణ keys పై ఆధారపడింది → head unit పై custom firmware. Module 5 చూడండి.

### 4. Volvo CAN & diagnostics RE, BMW gear selector (Embedsys #106, #107)
Controls నడుపుతూ bus ను sniff చేసి, captures ను పోల్చి, IDs ను పనులకు జత చేయడం — car hackers, IDS designers ఇద్దరికీ ప్రామాణిక పద్ధతి.

### 5. Siemens S7-1500 root-of-trust లోపం (Red Balloon, 2023; Embedsys #135)
PLCs పై మార్చిన firmware నడపనిచ్చే hardware boot లోపం (Module 5). 100+ మోడల్స్ ప్రభావితం, ఉన్న పరికరాలకు fix లేదు — రక్షణ physical access నియంత్రణకే పరిమితం.

### 6. Stuxnet (2010) & TRITON/TRISIS (2017)
- **Stuxnet** ఇరాన్ centrifuges ను నియంత్రించే Siemens S7-300 PLCs ను reprogram చేసింది, operators కి మాత్రం సాధారణ విలువలను replay చేసి చూపింది — PLC authentication లేని logic downloads ను అంగీకరించింది.
- **TRITON** ఒక petrochemical plant లోని Schneider Triconex *safety* controllers ను లక్ష్యంగా చేసుకుంది — firmware లోని zero-day తో RAT install చేసింది. Safety Instrumented System ను లక్ష్యంగా చేసుకున్న మొదటి malware. Malware లోని ఒక bug plant ను సురక్షిత shutdown లోకి పంపడంతో బయటపడింది.

## Hands-on (bench పై మాత్రమే, రోడ్డుపై వాహనంపై ఎప్పుడూ కాదు)

```bash
# Virtual CAN for practice — no hardware needed
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan && sudo ip link set up vcan0
# ICSim (Craig Smith) simulates a dashboard + controls on vcan0
./icsim vcan0 &  ./controls vcan0 &
candump -l vcan0                 # capture while pressing "unlock"
cansniffer -c vcan0              # watch changing bytes per ID
canplayer -I candump-*.log       # replay attack
cansend vcan0 19B#00000E000000   # (example) inject a door-unlock frame
```

వ్యాయామం: **ఒక CAN ECU కి threat model** (ఉదా: electronic parking brake). ప్రవేశ మార్గాలు (OBD-II, telematics, IVI, sensors),
అది నమ్మే IDs, బహిర్గతమైన UDS services జాబితా చేసి — SecOC + gateway నియమాలు + signed flashing ప్రతిపాదించండి.

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] Network విభజన: infotainment/telematics మరియు powertrain/chassis మధ్య gateway ECU filter చేస్తుంది.
- [ ] Safety సంబంధిత messages పై SecOC (MAC + freshness).
- [ ] ECU reflashing కి **signed** images అవసరం; UDS SecurityAccess బలమైన, ECU వారీ keys వాడుతుంది (స్థిర XOR కాదు).
- [ ] రిమోట్ services కనిష్టం; telematics → వాహన bus ను నమ్మకూడని సరిహద్దుగా చూస్తారు.
- [ ] నిబంధనలు: వాహనాలకు **ISO/SAE 21434**, **UNECE R155/R156**; పరిశ్రమలకు **IEC 62443**.

## క్విజ్
1. CAN పై నకిలీ messages పంపడం ఎందుకు సులభం?
2. ECU checksum పరీక్షించడం మరియు signature పరీక్షించడం మధ్య తేడా ఏమిటి?
3. TRITON ఎలా బయటపడింది?

<details><summary>సమాధానాలు</summary>

1. CAN frames లో పంపినవారి authentication లేదు; ఏ node అయినా ఏ ID నైనా పంపగలదు.
2. Firmware మార్చిన తర్వాత ఎవరైనా checksum లెక్కించగలరు; key ఉన్నవారు మాత్రమే సరైన signature తయారు చేయగలరు.
3. Malware లోని లోపం safety controller ను సురక్షిత shutdown లోకి పంపింది, దాంతో విచారణ మొదలైంది.
</details>

## ఇంకా చదవడానికి
- *Hacking a VW Golf Power Steering ECU* (Embedsys #85)
- *Hacking a Hyundai in-vehicle infotainment system* (Embedsys #110)
- *Defending CAN buses against attacks* (Embedsys #115)
- Miller & Valasek, *Remote Exploitation of an Unaltered Passenger Vehicle* (2015)
