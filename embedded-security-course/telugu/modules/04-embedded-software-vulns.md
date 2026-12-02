# Module 4 — Embedded Software లోని లోపాలు (Vulnerabilities)

## ఇది ఎందుకు ముఖ్యం
చాలా embedded code C/C++ లో రాసి ఉంటుంది — తరచుగా MMU, ASLR, stack canaries, DEP లాంటి రక్షణలు లేకుండా.
Desktop లో "crash" మాత్రమే అయ్యే bug, MCU లో తరచుగా **నమ్మకమైన code execution** అవుతుంది —
అది కూడా లక్షలాది ఒకేలాంటి పరికరాలపై.

## Concepts

### మళ్ళీ మళ్ళీ కనిపించే bug రకాలు
| రకం | Embedded లో సాధారణ రూపం |
|---|---|
| Stack/heap buffer overflow | Network/BLE/CAN నుంచి వచ్చిన field ను స్థిర పరిమాణం buffer లోకి copy చేయడం |
| Integer overflow / truncation | `uint16_t len = hdr->len + 4;` చుట్టి తిరగడం (wrap); timer counters overflow |
| పొడవు తనిఖీ లేకపోవడం | Packet header లోని length field ను గుడ్డిగా నమ్మడం |
| Command injection | Web UI లో `sprintf(cmd, "ping %s", user); system(cmd);` |
| Use-after-free / double free | Connection మూసేటప్పుడు network stacks లో races |
| Logic/state bugs | Messages ను క్రమం తప్పి పంపి authentication దాటవేయడం |
| API ను తప్పుగా వాడడం | Crypto/TLS library ని తప్పుగా వాడడం |

### MCUs ఎందుకు exploit చేయడం సులభం
- MMU లేదు → memory వేరుచేయడం లేదు; ఒక్క bug తో అంతా చేతిలోకి.
- తరచుగా **MPU** configure చేయరు → stack, RAM, peripherals అన్నీ execute/write చేయగలవు.
- స్థిర చిరునామాలు → ASLR లేదు; exploit అన్ని పరికరాలపై ఒకేలా పనిచేస్తుంది.
- `-fstack-protector` తరచుగా ఆన్ చేయరు; `newlib` `memcpy` కి హద్దులు లేవు.

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 4.1: Cortex-M task stack పై buffer overflow (MPU లేదు, canary లేదు)
32 bytes buffer లోకి 255 bytes copy చేస్తే, అవి పైకి పాకి saved registers, **return address (LR)** ను తుడిచేస్తాయి.
Function తిరిగి వెళ్ళేటప్పుడు CPU attacker ఇచ్చిన చిరునామాకు వెళ్తుంది → code execution.
ASLR లేదు కాబట్టి అదే exploit అన్ని పరికరాలపై పనిచేస్తుంది.

```text
   higher addresses
 ┌──────────────────────┐
 │ caller's frame       │
 ├──────────────────────┤
 │ saved LR (return)    │ ◄── overwritten with attacker address (| 1 for Thumb)
 │ saved R4–R7          │ ◄── overwritten
 ├──────────────────────┤
 │ char name[32]        │ ◄── memcpy(name, val, len) with len = 255
 │                      │     writes upward past the end ▲
 └──────────────────────┘
   lower addresses (SP)

 On function return: POP {R4-R7, PC} → PC = attacker value → code execution.
 Same address on every unit (no ASLR) → one exploit works on the whole fleet.
```

### చిత్రం 4.2: సురక్షితంగా TLV parse చేసే అల్గారిథమ్

```mermaid
flowchart TD
    S([packet, pkt_len]) --> A{pkt_len ≥ 2?}
    A -- కాదు --> X([వదిలేయండి])
    A -- అవును --> B[type = pkt 0, len = pkt 1]
    B --> C{len ≤ pkt_len − 2?}
    C -- కాదు --> X
    C -- అవును --> D{type}
    D -- "0x01 పేరు పెట్టడం" --> E{len < MAX_NAME?}
    E -- కాదు --> X
    E -- అవును --> F[memcpy name, len<br/>name len = 0] --> OK([పూర్తి])
    D -- "0x02 level పెట్టడం" --> G{len == 1?}
    G -- కాదు --> X
    G -- అవును --> H[level = val 0] --> OK
    D -- తెలియనిది --> X
```

సులభ సూత్రం: **ముందు బయటి పొడవును మీకు వచ్చిన buffer తో పోల్చండి, తర్వాత లోపలి ప్రతి పొడవును బయటి పొడవుతో,
తర్వాత గమ్యస్థానం (destination) పరిమాణంతో.** కింది వ్యాయామంలోని ప్రతి bug, ఇందులో ఏదో ఒక తనిఖీ లేకపోవడమే.

### చిత్రం 4.3: Coverage-guided fuzzing loop (libFuzzer / AFL++)
Fuzzer యాదృచ్ఛికంగా inputs మార్చి మార్చి పంపుతుంది. కొత్త code భాగం నడిచిన input ను దాచుకుంటుంది. Crash వస్తే సేవ్ చేస్తుంది.

```mermaid
flowchart LR
    C[(Corpus)] --> P[ఒక input ఎంచుకోండి]
    P --> M["మార్చండి (mutate):<br/>bit flips, byte చొప్పించడం,<br/>splice, magic విలువలు"]
    M --> R[ASan + UBSan తో<br/>target నడపండి]
    R --> Q{Crash?}
    Q -- అవును --> SV[crash-* ఫైల్ సేవ్,<br/>చిన్నది చేసి విశ్లేషించండి]
    Q -- లేదు --> N{కొత్త code<br/>coverage?}
    N -- అవును --> C
    N -- లేదు --> P
```

### చిత్రం 4.4: `now > deadline` ఎందుకు విఫలమవుతుంది (32-bit tick counter)
Counter గరిష్ట విలువకు చేరి సున్నాకు తిరిగి వస్తుంది (wrap). Deadline wrap అయి చిన్న సంఖ్య అయితే, `now > deadline` వెంటనే నిజం అవుతుంది — తప్పు.
తేడాను signed గా చూస్తే (`(int32_t)(now - deadline) >= 0`) wrap ఉన్నా సరిగ్గా పనిచేస్తుంది.

```text
 counter value
 0xFFFFFFFF ┤            ╱│              deadline = now + 100 computed here ↓ wraps to a small value
            │          ╱  │
            │        ╱    │
            │      ╱      │  ╱
         0  ┼────╱────────┼╱──────────── time
                         wrap (49.7 days at 1 kHz; 497 days at 100 Hz)

 now = 0xFFFFFFF0, deadline = now + 0x100 = 0x000000F0 (wrapped)
   now > deadline   → TRUE immediately   ✗ (timeout fires 256 ticks early)
   (int32_t)(now - deadline) >= 0  → (int32_t)0xFFFFFF00 = -256 → FALSE  ✓
```

### అల్గారిథమ్ 4.1: Parser లో దొరికిన లోపం తీవ్రత నిర్ణయించడం
Write అయితే, bytes attacker నియంత్రణలో ఉంటే, login లేకుండా network/radio నుంచి చేరగలిగితే → **CRITICAL** (MCU పై RCE అవకాశం).

```text
TRIAGE(crash):
    kind  = asan_report.kind            # heap/stack overflow, UAF, OOB read
    write = asan_report.is_write
    ctrl  = are overflowing bytes attacker-controlled?
    reach = pre-auth? over radio/network? (CVSS AV:N / AV:A)
    if write and ctrl and reach:  severity = CRITICAL (likely RCE on MCU)
    elif write:                   severity = HIGH
    elif kind == OOB read:        severity = MEDIUM (info leak / crash = DoS)
    add regression test with the minimized crash input
```

## నిజ జీవిత ఉదాహరణలు

### 1. TLStorm 2.0 — network switches లో NanoSSL తప్పు వాడకం (Armis, 2022; Embedsys #99)
అనేక vendors (Aruba, Avaya/Extreme) switches తమ captive-portal / web management కోసం Mocana **NanoSSL** library వాడాయి.
Vendors రాసిన *glue code* ఆ API ని తప్పుగా వాడింది (ఉదా: TLS connection మూసేటప్పుడు memory నిర్వహణ),
దాంతో heap overflows, login లేకుండానే **remote code execution** — ఉదా: CVE-2022-23676, CVE-2022-23677.
**పాఠాలు:** library బాగా రాసినా, మీరు తప్పుగా వాడితే అది కాపాడదు; library చెప్పే ownership/lifetime నియమాలు చదవండి; library ఒక్కటే కాదు, మీ integration ను fuzz చేయండి.

### 2. Boeing 787 "51 రోజులు" (FAA AD 2020-06-14; Embedsys #124)
787 విమానాలను **కనీసం ప్రతి 51 రోజులకు ఒకసారి power off చేసి ఆన్ చేయాలి** అని FAA ఆదేశించింది — ఎందుకంటే ఆ సమయం తర్వాత
Common Core System లోని counters కారణంగా పాత data ను సరైనదిగా అంగీకరించేది. (అంతకుముందు 2015 లో, ఒక generator control unit
counter overflow వల్ల ప్రతి 248 రోజులకు reboot అవసరమైంది — 2³¹ centiseconds ≈ 248.5 రోజులు.)
IOActive వారు firmware ను reverse చేసి ఈ విధానం వివరించారు.
**పాఠం:** time counters integer overflow ఒక పాత safety *మరియు* security bug. వెడల్పైన counters, wrap-safe పోలికలు వాడండి; simulation లో దీర్ఘకాల uptime పరీక్షించండి.

```c
// WRONG: breaks when 'now' wraps around
if (now > deadline) timeout();
// RIGHT: wrap-safe for unsigned 32-bit tick counters
if ((int32_t)(now - deadline) >= 0) timeout();
```

### 3. Ripple20 (JSOF, 2020) & URGENT/11 (Armis, 2019) — పంచుకున్న network stacks
**Ripple20:** Treck TCP/IP stack లో 19 లోపాలు. ఈ stack వందల మిలియన్ల పరికరాల్లో ఉంది (printers, infusion pumps, UPS లు, industrial controllers).
వాటిలో కొన్ని IP/DNS parsing లో memory corruption bugs (ఉదా: CVE-2020-11896, CVSS 10).
**URGENT/11:** VxWorks IPnet stack లో 11 bugs, TCP Urgent Pointer handling లోపం సహా — RCE కి దారి.
**పాఠాలు:** మీ stack bugs మీకూ వారసత్వంగా వస్తాయి; **SBOM** (మీ software లో ఏ భాగాలు ఉన్నాయో జాబితా) ఉంచుకోండి — "మనపై ప్రభావం ఉందా?" కి నెలల్లో కాదు, గంటల్లో సమాధానం చెప్పడానికి; network కి బహిర్గతమైన ప్రతి parser ను fuzz చేయండి.

### 4. FreeRTOS పై memory corruption (Embedsys #39)
RTOS పరికరాలను 1990ల desktops లాగే exploit చేయవచ్చని చూపిస్తుంది: task stack పై saved return address ను తుడిచి, చొప్పించిన code కి jump చేయడం.
2018 లో Zimperium కనుగొన్న **FreeRTOS+TCP** bugs కూడా చూడండి (CVE-2018-16522..16528) — AWS FreeRTOS TCP/IP stack లో 13 లోపాలు, RCE సహా.
**రక్షణలు:** Cortex-M **MPU** ఆన్ చేయండి (FreeRTOS-MPU port), stacks ను non-executable చేయండి, `configCHECK_FOR_STACK_OVERFLOW`, stack canaries.

### 5. U-Boot IP defragmentation bugs (NCC Group, CVE-2022-30790 / 30552; Embedsys #104)
Bootloader యొక్క సొంత network stack (TFTP/netboot కోసం) లో IP fragments తిరిగి కలిపే చోట overflow లు ఉన్నాయి.
Bootloader bug ఇంకా ప్రమాదకరం: అది OS రక్షణల **ముందే** నడుస్తుంది, secure-boot chain లో భాగం కూడా కావచ్చు.

## Hands-on: bugs కనుగొనండి

కింది code BLE ద్వారా వచ్చిన TLV ని parse చేస్తుంది. ఎన్ని bugs కనుగొనగలరు?

```c
// Parses a TLV received over BLE. How many bugs can you find?
#define MAX_NAME 32
struct dev { char name[MAX_NAME]; uint8_t level; };

void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len) {
    uint8_t type = pkt[0];
    uint8_t len  = pkt[1];
    const uint8_t *val = &pkt[2];

    switch (type) {
    case 0x01:                         // set name
        memcpy(d->name, val, len);     // (1)
        d->name[len] = '\0';           // (2)
        break;
    case 0x02:                         // set level
        d->level = val[0];             // (3)
        break;
    }
}
```

<details><summary>సమాధానాలు</summary>

0. `pkt_len` ను అసలు తనిఖీ చేయలేదు: packet చిన్నదైతే `pkt[0]`, `pkt[1]`, `val[...]` హద్దులు దాటి చదువుతాయి (`len` విలువ `pkt_len - 2` కంటే పెద్దది కావచ్చు).
1. 255 వరకు ఉండే `len` ను 32-byte buffer లోకి copy → stack/struct overflow.
2. ఒకటి ఎక్కువ (off-by-one): `len <= MAX_NAME` అయినా `name[32]` హద్దు దాటుతుంది. `len < MAX_NAME` కావాలి.
3. `len >= 1` / `pkt_len >= 3` తనిఖీ లేకుండా `val[0]` చదువుతుంది.

సరిచేసిన version:
```c
void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len) {
    if (pkt_len < 2) return;
    uint8_t type = pkt[0], len = pkt[1];
    if (len > pkt_len - 2) return;
    const uint8_t *val = &pkt[2];
    switch (type) {
    case 0x01:
        if (len >= MAX_NAME) return;
        memcpy(d->name, val, len);
        d->name[len] = '\0';
        break;
    case 0x02:
        if (len != 1) return;
        d->level = val[0];
        break;
    }
}
```
</details>

➡️ **[ల్యాబ్ 4: Overflow కనుగొని సరిచేయండి (fuzzing తో)](../labs/lab04-find-and-fix.md)**

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] Coding standard పాటిస్తున్నారు (CERT C / MISRA C, *JPL Power of Ten*), CI లో static analysis (cppcheck, clang-tidy, CodeQL).
- [ ] బయటి input ను parse చేసే ప్రతి parser **fuzz** అవుతోంది (host builds పై libFuzzer/AFL++).
- [ ] `-fstack-protector-strong -D_FORTIFY_SOURCE=2 -Wall -Wextra -Wconversion` తో compile.
- [ ] MPU configure చేశారు: RAM execute కాదు, stacks కి కాపలా.
- [ ] SBOM ఉంది; మీ RTOS, TCP/IP, TLS, bootloader advisories కి subscribe అయ్యారు.
- [ ] కొత్త భాగాలకు memory-safe భాషలు పరిగణించండి (Rust/Embassy, Ada/SPARK — రెండూ Embedsys issues లో తరచుగా వస్తాయి).
- [ ] Wrap-safe time లెక్కలు, దీర్ఘకాల uptime పరీక్షలు.

## ఇంకా చదవడానికి
- *Vulnerabilities 1001: C-Family Software Implementation Vulnerabilities* (OpenSecurityTraining2, Embedsys #103)
- *Modern Memory Safety: C/C++ Vulnerability Discovery, Exploitation, Hardening* (Embedsys #63)
- *TLStorm 2* (Embedsys #99), *Exploiting Memory Corruption on FreeRTOS* (Embedsys #39)
- *A Reverse Engineer's Perspective on the Boeing 787 "51 days" AD* (Embedsys #124)
