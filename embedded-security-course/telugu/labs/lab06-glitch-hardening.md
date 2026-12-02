# ల్యాబ్ 6 — PIN Check ను Glitch నుంచి కాపాడండి

**Module:** 6 · **సమయం:** 1–2 గంటలు (simulator) / 1 రోజు (నిజమైన glitching) · **Code:** [`../../labs/lab06/glitch_sim.c`](../../labs/lab06/glitch_sim.c)

## భాగం A: fault simulator (hardware అవసరం లేదు)
Simulator **తప్పు PIN** ఇచ్చి, సాధ్యమైన ప్రతి బిందువు వద్ద నాలుగు fault models (register=0, =1, =0xFFFFFFFF, branch flip) తో
సరిగ్గా ఒక్క fault చొప్పిస్తుంది. తలుపు ఎన్నిసార్లు తెరుచుకుందో లెక్కిస్తుంది.

`embedded-security-course/labs/` folder నుంచి:
```bash
cd lab06
gcc -O0 -Wall glitch_sim.c -o glitch_sim && ./glitch_sim
```

ఫలితం:
```
  [naive] BYPASS: fault #1, model reg=1
  [naive] BYPASS: fault #1, model reg=0xFFFFFFFF
  [naive] BYPASS: fault #2, model branch flip
naive    :  44 single-fault attempts -> 3 bypasses, 0 detected

hardened :  92 single-fault attempts -> 0 bypasses, 2 detected
```

### Simulator ఎలా పనిచేస్తుంది

```mermaid
flowchart TD
    S([campaign]) --> C0["తప్పు PIN తో ఒకసారి నడిపి:<br/>fault బిందువులు N లెక్కించండి"]
    C0 --> L1{{"t = 0..N+7 కి"}}
    L1 --> L2{{"ప్రతి model కి:<br/>reg=0, reg=1, reg=0xFFFFFFFF, branch flip"}}
    L2 --> RUN["తప్పు PIN తో పరీక్ష,<br/>బిందువు t వద్ద fault"]
    RUN --> O{ఫలితం}
    O -- "తెరుచుకుంది, గుర్తించలేదు" --> BY[BYPASS లెక్కించండి]
    O -- "fault_detected()" --> DE[DETECTED లెక్కించండి]
    O -- "తిరస్కరించింది" --> OK[OK లెక్కించండి]
    BY --> L2
    DE --> L2
    OK --> L2
```

`FI_VAL(x)`, `FI_BR(c)` లు "fault బిందువులు". ప్రతి ఒక్కటీ ఒక global counter ను పెంచుతుంది; ఆ సంఖ్య `fi_target` కి సమానమైన బిందువు మాత్రమే పాడవుతుంది.
ఒక క్షణంలో ఒక glitch ను ఇలా model చేస్తాము.

### పనులు
1. Naive version లోని ప్రతి bypass ను ఒక వాక్యంలో వివరించండి ("glitch" ఏ instruction ను తాకింది?).
2. `hardened_unlock_if_ok` నుంచి ఒక్కో రక్షణను తీసేసి (రెండో పోలిక, `steps` counter, boolean కాని విలువలు, చివరి తనిఖీ) మళ్ళీ నడపండి. ఏది తీసేస్తే bypasses తిరిగి వస్తాయి?
3. ప్రతి ప్రయత్నానికి **రెండు** faults ఉండేలా simulator ను విస్తరించండి (nested loops). Hardened version ఇంకా నిలుస్తుందా? మీరు attacker కి ఎంత ఖర్చు పెంచారో దీని నుంచి ఏమి తెలుస్తుంది?
4. "Reset" తర్వాత కూడా నిలిచే, 5 గుర్తించిన faults తర్వాత lock అయ్యే ప్రయత్నాల counter జోడించండి.

## భాగం B: నిజమైన voltage glitching (ఐచ్ఛికం, సొంత hardware మాత్రమే)
*Glitching the Olimex LPC-P1343* (Embedsys #136) లేదా ChipWhisperer tutorials అనుసరించండి:
1. Target: **naive** PIN check నడిపే మీ సొంత STM32/LPC board, పోలికకు ముందు trigger గా ఒక GPIO toggle.
2. Glitcher: ChipWhisperer, లేదా core supply కి అడ్డంగా MOSFET నడిపే Raspberry Pi Pico (అవసరమైతే VCORE పై decoupling capacitors తీసేయండి).
3. Delay × width sweep చేసి ఫలితాలు రాసుకోండి (normal / reset / mute / **success**).
4. Hardened version flash చేసి అదే campaign మళ్ళీ చేయండి. విజయ శాతాలు పోల్చండి.

## ఇవ్వాల్సింది
ముందు/తర్వాత bypass సంఖ్యలు, రక్షణలు తీసేసినప్పుడు వచ్చిన ఫలితాల పట్టిక, మరియు ఎప్పుడు secure element తప్పనిసరో ఒక చిన్న సిఫార్సు (Trezor One case study చూడండి).
