# Module 6 — Fault Injection & Side Channels

## ఇది ఎందుకు ముఖ్యం
Software సరిగ్గా ఉన్నప్పుడు, attackers **భౌతిక శాస్త్రం** పై దాడి చేస్తారు. Supply voltage పై ఒక చిన్న glitch ఇస్తే CPU
ఒక్క instruction ను దాటవేయగలదు — "signature సరైనది కాదు" అని చెప్పే ఆ ఒక్క instruction నే.
Power వినియోగం వాడుతున్న key ని లీక్ చేయగలదు. ఒకప్పుడు ఈ దాడులకు పెద్ద ల్యాబ్ కావాలి; ఇప్పుడు సుమారు ₹4,000 board చాలు.

## Concepts

### Fault injection (FI)
| పద్ధతి | ఎలా | ఖర్చు |
|---|---|---|
| Voltage glitching (crowbar) | MOSFET ద్వారా VCC/VCORE ను ~10–500 ns పాటు GND కి short చేయడం | తక్కువ |
| Clock glitching | చాలా చిన్న clock edge చొప్పించడం | తక్కువ (బయటి clock కావాలి) |
| Electromagnetic FI (EMFI) | Die పైన coil నుంచి pulse | మధ్యస్థం (ChipSHOUTER, PicoEMP) |
| Laser FI | Package తీసిన die పై laser | ఎక్కువ |

సాధారణ ఫలితాలు: instruction దాటవేయడం, register/పోలిక ఫలితం పాడవడం, తప్పు branch.
**లక్ష్యాలు:** boot సమయంలో read-out protection తనిఖీలు, signature పరీక్ష ఫలితం, PIN/password పోలికలు, loop counters.

దాడి loop: ఒక trigger (ఉదా: reset విడుదల లేదా UART byte) నుంచి **delay**, glitch **width** ను మార్చుతూ "విజయం" వచ్చే వరకు ప్రయత్నించండి.
వేలాది ప్రయత్నాలు పర్వాలేదు — అంతా automatic.

### Side-channel analysis (SCA) (Embedsys #94)
- **Timing:** తప్పు దొరకగానే ఆగే పోలికలు, ఎన్ని bytes సరైనవో లీక్ చేస్తాయి.
- **Simple power analysis (SPA):** ఒకే trace లో operations కనిపిస్తాయి (ఉదా: RSA లో square vs multiply).
- **Differential/Correlation power analysis (DPA/CPA):** అనేక traces ను ఒక model తో (ఉదా: AES S-box output యొక్క Hamming weight) గణాంకంగా పోల్చి key ను byte byte గా కనుగొనడం.

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 6.1: Voltage glitch setup
Glitch controller ఒక trigger కోసం ఎదురుచూస్తుంది. Trigger వచ్చిన తర్వాత `d` సమయం ఆగి, `w` సమయం పాటు MOSFET ఆన్ చేస్తుంది.
దాంతో target core voltage క్షణకాలం పడిపోతుంది, CPU ఒక instruction తప్పుగా చేస్తుంది. (Decoupling capacitors తీసేస్తే dip పదునుగా ఉంటుంది.)

```text
          Glitch controller (ChipWhisperer / Pi Pico / FPGA)
            │ trigger in                │ glitch out
            │ (GPIO, UART byte,         │ (pulse: delay d after trigger, width w)
            │  reset release)           ▼
            │                    ┌─────────────┐
            │                    │   N-MOSFET  │ gate
            │                    └──┬───────┬──┘
            │               drain ──┘       └── source
            │                 │                 │
   ┌────────┴────────┐        │                GND
   │     TARGET      │ VCORE ─┘   (decoupling caps removed so the dip is sharp)
   │  MCU / SoC      │
   └─────────────────┘

 VCORE ─────────┐  ┌──────────────   for w ≈ 10–500 ns, the supply sags; the CPU
                └──┘                 mis-executes one instruction (skip / corrupted register)
              |←d→|←w→|
```

### అల్గారిథమ్ 6.1: Glitch parameters వెతకడం
ప్రతి (delay, width) కలయికకూ అనేకసార్లు ప్రయత్నించి ఫలితాన్ని వర్గీకరించండి: NORMAL / RESET (చాలా బలంగా) / MUTE / SUCCESS.
విజయాలు సాధారణంగా "ఎప్పుడూ reset" మరియు "ఎప్పుడూ normal" ప్రాంతాల సరిహద్దులో దొరుకుతాయి.

```text
GLITCH_CAMPAIGN(target, d_range, w_range, tries_per_point):
    results = {}
    for d in d_range:                       # delay after trigger, e.g. 0 – 20 µs in 10 ns steps
        for w in w_range:                   # glitch width, e.g. 20 – 300 ns
            for k in 1..tries_per_point:
                target.reset(); arm(d, w); target.send_wrong_pin()
                r = target.observe(timeout)
                outcome = classify(r)       # NORMAL | RESET (too strong) | MUTE | SUCCESS
                results[d, w][outcome] += 1
                if outcome == SUCCESS: log(d, w)
    # Typical heat map: RESET region at large w, NORMAL at small w,
    # SUCCESS points on the boundary between them → narrow the search there.
    return results
```

```mermaid
flowchart TD
    S([మొదలు: పెద్ద grid]) --> G[Delay × width sweep]
    G --> C{ప్రతి ప్రయత్నాన్ని వర్గీకరించండి}
    C -->|ఎప్పుడూ reset| W1[Width చాలా ఎక్కువ → తగ్గించండి]
    C -->|ఎప్పుడూ normal| W2[Width చాలా తక్కువ → పెంచండి]
    C -->|కలగలిపి| B[సరిహద్దు ప్రాంతం దొరికింది]
    W1 --> G
    W2 --> G
    B --> F[సరిహద్దు చుట్టూ సూక్ష్మంగా,<br/>ప్రతి బిందువుకు అనేక ప్రయత్నాలు]
    F --> SU{విజయం కనిపించిందా?}
    SU -- లేదు --> T[Trigger ను లక్ష్య<br/>instruction కి దగ్గరగా జరపండి] --> G
    SU -- అవును --> R([విజయ శాతం కొలవడానికి మళ్ళీ చేయండి])
```

### చిత్రం 6.2: Starlink modchip — ROM signature check సమయంలో glitch

```mermaid
sequenceDiagram
    participant MC as Modchip (RP2040 + MOSFETs)
    participant PSU as SoC core supply
    participant ROM as SoC boot ROM
    participant FL as eMMC (attacker మార్చిన bootloader)
    Note over MC,PSU: Modchip ను core supply line పై solder చేశారు,<br/>trigger కోసం boot ను గమనిస్తుంది
    MC->>ROM: reset / power-on, timer మొదలు
    ROM->>FL: మొదటి దశ bootloader load
    ROM->>ROM: signature పరీక్ష ...
    MC->>PSU: సరిగ్గా సమయానికి voltage dip (glitch)
    ROM->>ROM: పరీక్ష ఫలితం పాడై → "సరైనది"
    ROM->>FL: మార్చిన bootloader నడుస్తుంది
    Note over ROM,FL: Terminal పై root. Ship అయిన పరికరాల్లో ROM ని patch చేయలేరు
```

### అల్గారిథమ్ 6.2: తొందరగా ఆగే పోలికపై timing దాడి
ప్రతి స్థానానికి 256 అంచనాలు ప్రయత్నించండి. సరైన byte పెడితే పోలిక ఒక అడుగు ఎక్కువ నడుస్తుంది → కొంచెం ఎక్కువ సమయం.
16-byte MAC కి 256¹⁶ కాకుండా కేవలం 4096·N ప్రయత్నాలు!

```text
TIMING_ATTACK(oracle, n_bytes):
    known = []
    for pos in 0..n_bytes-1:
        best, best_t = None, 0
        for guess in 0..255:
            candidate = known + [guess] + [0] * (n_bytes - pos - 1)
            t = median(time(oracle(candidate)) for _ in 1..N)    # repeat to beat noise
            if t > best_t: best, best_t = guess, t              # correct byte → one more loop iteration
        known.append(best)
    return known
# Cost: 256 · n · N queries instead of 256^n → a 16-byte MAC falls in 4096·N tries
```

### అల్గారిథమ్ 6.3: AES మొదటి round పై Correlation Power Analysis (CPA)
ప్రతి key byte కి 256 అంచనాలు. ప్రతి అంచనాకూ, ఊహించిన leakage (Hamming weight) ను నిజంగా కొలిచిన power traces తో correlation లెక్కించండి.
సరైన అంచనాకు ఒక పదునైన శిఖరం (peak) వస్తుంది; తప్పు అంచనాలు noise స్థాయిలోనే ఉంటాయి.

```text
CPA(traces T[N][S], plaintexts P[N]):      # N traces, S samples each
    for byte b in 0..15:
        for key_guess k in 0..255:
            for i in 0..N-1:
                H[i] = HammingWeight( SBOX[ P[i][b] XOR k ] )     # leakage model
            for s in 0..S-1:
                rho[k][s] = |pearson( H[0..N-1], T[0..N-1][s] )|
        key[b] = argmax_k ( max_s rho[k][s] )
    return key
# Unprotected software AES on an 8/32-bit MCU: often < 100–1000 traces.
# Countermeasures: masking (randomize intermediate values), shuffling, hardware AES with noise.
```

```text
 correlation |ρ| vs. sample (for one key byte)
  0.8 ┤                 ▲  ← correct key guess: sharp peak at the S-box output time
  0.4 ┤                 █
  0.1 ┤▁▂▁▂▁▁▂▁▁▂▁▂▁▁▂▁█▁▂▁▁▂▁▁▂▁  ← 255 wrong guesses stay near noise floor
      └──────────────────────────── sample
```

### చిత్రం 6.3: Glitch నుంచి కాపాడిన నిర్ణయ ప్రవాహం
ఒకే glitch తో "విజయం" సాధించకుండా: 32-bit ప్రత్యేక విలువలు, రెండుసార్లు పోలిక, random delays, steps counter.
విలువ రెండూ కాకపోతే (AUTH_OK కాదు, AUTH_FAIL కాదు) — glitch జరిగిందని గుర్తించండి.

```mermaid
flowchart TD
    S([PIN పరీక్ష]) --> RD1[random delay]
    RD1 --> C1["r = ct_equal ? AUTH_OK : AUTH_FAIL<br/>(32-bit విలువలు, ఎక్కువ Hamming దూరం)"]
    C1 --> ST1[steps++]
    ST1 --> RD2[random delay]
    RD2 --> C2{"ct_equal మళ్ళీ<br/>(రెండోసారి)"}
    C2 -- వేరు --> FAILV[r = AUTH_FAIL]
    C2 -- సమానం --> ST2
    FAILV --> ST2[steps++]
    ST2 --> D{r == AUTH_OK?}
    D -- అవును --> RE{"మళ్ళీ తనిఖీ: r == AUTH_OK<br/>AND steps == 2<br/>AND ct_equal"}
    RE -- పాస్ --> U([unlock])
    RE -- ఫెయిల్ --> FD([fault గుర్తించబడింది:<br/>keys చెరిపి, లెక్కించి, reset])
    D -- కాదు --> V{r == AUTH_FAIL?}
    V -- అవును --> DENY([తిరస్కరించి, ప్రయత్నం లెక్కించండి])
    V -- "రెండూ కాదు" --> FD
```

## నిజ జీవిత ఉదాహరణలు

### 1. Starlink User Terminal modchip (Lennert Wouters, KU Leuven COSIC, Black Hat 2022; Embedsys #128)
Wouters ఒక **custom modchip** PCB తయారు చేసి Starlink dish main board పై solder చేశారు. అది ROM bootloader signature check సమయంలో
SoC పై **voltage fault injection** చేస్తుంది. దాంతో ROM లోని secure boot దాటవేశారు — ship అయిన పరికరాల్లో patch చేయలేనిది —
terminal పై root పొంది Starlink network ను పరిశీలించారు. Schematics, PCB, code అన్నీ పబ్లిక్. SpaceX firmware రక్షణలతో, bug-bounty గుర్తింపుతో స్పందించింది; ROM లోపానికి కొత్త silicon అవసరం.
**పాఠాలు:** పట్టుదల ఉన్న attacker మీ boot ROM ను *తప్పకుండా* glitch చేస్తాడు. ఒక్క terminal root అయినా network మొత్తం ప్రమాదంలో పడకుండా చూసుకోండి: ప్రతి పరికరానికి వేరే key, server-side తనిఖీలు, rate limiting.

### 2. Trezor One hardware wallet (Kraken Security Labs 2020 / wallet.fail 2018; *Replicant*, Embedsys #116)
Trezor One లో RDP ఉన్న STM32F205 ఉంది. Voltage glitching తో RDP ని తగ్గించి flash నుంచి **encrypt అయిన seed** చదివారు,
తర్వాత బలహీనమైన 4-అంకెల PIN encryption ను offline లో brute force చేశారు. సమస్య MCU silicon లో ఉంది కాబట్టి firmware తో సరిచేయలేరు;
పరిష్కారం బలమైన **BIP39 passphrase**. *Replicant* ఇలాంటి దాడిని మొదటి నుంచి స్పష్టమైన వివరణలతో మళ్ళీ చేస్తుంది.
**పాఠాలు:** మీ threat model లో పరికరం దొంగతనం ఉంటే, సాధారణ MCU పై రహస్యాలు పెట్టవద్దు; FI రక్షణలున్న **secure element** వాడండి (కొత్త wallets వాడుతున్నాయి); చిన్న PIN పై offline brute force సాధ్యం కాకూడదు.

### 3. Olimex LPC-P1343 ను glitch చేయడం (Embedsys #136)
NXP LPC1343 లో **Code Read Protection (CRP)** అంటే boot సమయంలో flash లోని ఒక magic word ను తనిఖీ చేయడం. ఆ తనిఖీ సమయంలో సరైన glitch ఇస్తే,
bootloader chip రక్షణ లేనిదిగా భావిస్తుంది → ISP ద్వారా చదవడం. మీ మొదటి glitch దాడిని (trigger, MOSFET, sweep) step-by-step నేర్పే గైడ్.

### 4. ఇతర ముఖ్య ఉదాహరణలు
- **Xbox 360 Reset Glitch Hack (2011):** CPU reset line పై pulse ఇస్తే hash పోలిక పాస్ అయి, sign కాని code boot అయింది.
- **AirTag (2021, stacksmashing):** nRF52 APPROTECT తనిఖీని glitch చేసి AirTag firmware dump చేసి మార్చారు.
- **HMAC పోలికలపై timing దాడులు:** చాలా IoT, web stacks MAC పరీక్షకు `memcmp` వాడాయి; constant-time పోలికతో సరిచేయండి.

## Hands-on: glitch-resistant, timing-safe code

```c
// 1) Constant-time comparison (defeats timing side channels)
int ct_equal(const uint8_t *a, const uint8_t *b, size_t n) {
    volatile uint8_t diff = 0;
    for (size_t i = 0; i < n; i++) diff |= a[i] ^ b[i];
    return diff == 0;
}

// 2) Glitch-hardened decision: non-trivial constants, redundant checks,
//    random delays, and a counter to detect skipped instructions.
#define AUTH_OK   0x3CA5965Au   // high Hamming distance from 0 / 0xFFFFFFFF
#define AUTH_FAIL 0xC35A69A5u

volatile uint32_t steps = 0;

uint32_t verify_pin(const uint8_t *in, const uint8_t *ref) {
    random_delay();                      // desynchronize glitch timing
    uint32_t r = ct_equal(in, ref, 4) ? AUTH_OK : AUTH_FAIL;
    steps++;
    random_delay();
    if (!ct_equal(in, ref, 4)) r = AUTH_FAIL;   // redundant check
    steps++;
    return r;
}

void unlock_if_ok(const uint8_t *in) {
    uint32_t r = verify_pin(in, stored_pin);
    if (r == AUTH_OK) {
        random_delay();
        if (r != AUTH_OK || steps != 2) fault_detected();  // double-check + flow integrity
        unlock();
    } else if (r != AUTH_FAIL) {
        fault_detected();                // neither valid value → glitch suspected
    }
}
// fault_detected(): erase sensitive RAM, increment a persistent tamper counter, reset.
```

ఇంకా: brown-out detection (BOR) ను అత్యధిక స్థాయిలో ఆన్ చేయండి; MCU clock security system వాడండి; part లో hardware glitch detectors ఉంటే పరిగణించండి.

➡️ **[ల్యాబ్ 6: PIN check ను glitch నుంచి కాపాడండి](../labs/lab06-glitch-hardening.md)**

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] ల్యాబ్ స్థాయి physical attackers పరిధిలో ఉన్నారో లేదో threat model స్పష్టంగా చెబుతుంది.
- [ ] ఉంటే: రహస్యాలు ధృవీకరించిన FI & SCA రక్షణలున్న **secure element** / SoC లో ఉంటాయి (CC EAL5+, SESIP, PSA Certified L3).
- [ ] Security నిర్ణయాలు boolean కాని విలువలు, రెట్టింపు తనిఖీలు, random delays, flow counters వాడతాయి.
- [ ] అన్ని MACs, PINs, passwords కి constant-time పోలికలు.
- [ ] Crypto implementations side-channel రక్షితం (masking, constant-time), వీలైతే hardware లో.
- [ ] ప్రయత్నాల counters reset తర్వాత కూడా నిలుస్తాయి (attacker ప్రతి విఫల glitch తర్వాత reset చేస్తాడు).
- [ ] Glitch అయిన ఒక్క పరికరం fleet ను ప్రమాదంలో పెట్టదు (ప్రతి పరికరానికి వేరే keys, server-side అనుమతి).

## క్విజ్
1. `if (memcmp(mac, expected, 16) == 0)` సమాచారాన్ని ఎందుకు లీక్ చేస్తుంది?
2. "విజయం" కి `1` బదులు `0x3CA5965A` ఎందుకు వాడాలి?
3. Trezor One, Starlink సమస్యలను software తో ఎందుకు patch చేయలేరు?

<details><summary>సమాధానాలు</summary>

1. `memcmp` మొదటి తేడా వద్దే return కావచ్చు; స్పందన సమయం ఎన్ని మొదటి bytes సరైనవో చెబుతుంది — byte byte గా ఊహించవచ్చు.
2. ఒక్క glitch ఏదో విలువను ప్రత్యేకమైన 32-bit pattern గా మార్చడం చాలా అరుదు; కానీ instruction దాటవేయడం లేదా register సున్నా అవడం సులభంగా 0/1 ఇస్తుంది.
3. లోపం ఉన్న code/ప్రవర్తన silicon లో ఉంది (boot ROM / MCU రక్షణ logic) — firmware దాన్ని మార్చలేదు.
</details>

## ఇంకా చదవడానికి
- *Glitching the Olimex LPC-P1343* (Embedsys #136)
- *Replicant: Reproducing a Fault Injection Attack on the Trezor One* (Embedsys #116)
- *Starlink User Terminal Modchip* (Embedsys #128)
- *Understanding Side Channel Attack Basics* (Embedsys #94)
- *Microcode decryption* (Embedsys #110)
