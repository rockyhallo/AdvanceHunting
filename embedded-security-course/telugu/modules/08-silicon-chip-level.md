# Module 8 — Silicon & Chip స్థాయి Reverse Engineering

## ఇది ఎందుకు ముఖ్యం
Mask ROMs, microcode, దాచిన CPU features — ఇవి మీ software రక్షణలన్నింటికంటే కింద ఉంటాయి.
Chip స్థాయి RE అర్థమైతే, "మార్చలేనిది (immutable)" మరియు "hardware root of trust" అనేవి నిజంగా ఏమి హామీ ఇస్తాయో — ఏమి ఇవ్వవో — తెలుస్తుంది.

## Concepts
- **Decapsulation:** package తీసేసి die ను బయటపెట్టడం (fuming nitric acid, లేదా mechanical/laser).
- **పొరలు తీయడం & చిత్రీకరణ:** పాత nodes కి optical microscope, కొత్త వాటికి SEM.
- **Mask ROM చదవడం:** bits భౌతికంగా కనిపిస్తాయి (transistor, contact లేదా implant ఉండడం/లేకపోవడం). ఫోటో → bits గుర్తించడం (ఉదా: `rompar`, `bitract`) → bit క్రమం కనుగొనడం → disassemble.
- **Microcode:** చాలా CPUs లోపలి microcode ద్వారా instructions ను అనువదిస్తాయి, కొన్నిసార్లు encrypt/sign చేసి (Intel, AMD) — కొన్నిసార్లు పత్రాల్లో లేని ప్రవర్తనను దాచి.

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 8.1: Mask ROM తీసే ప్రక్రియ

```mermaid
flowchart LR
    A[Decapsulate<br/>acid / laser] --> B[ROM programming పొర<br/>వరకు పొరలు తీయడం]
    B --> C[Array ఫోటో<br/>optical లేదా SEM, కలపడం]
    C --> D[Grid + threshold<br/>rompar / bitract]
    D --> E[ముడి bit matrix]
    E --> F[Bit/word క్రమం కనుగొనడం<br/>అల్గారిథమ్ 8.1]
    F --> G[Binary image]
    G --> H[Disassemble<br/>తెలిసిన లేదా తెలియని ISA]
```

### చిత్రం 8.2: Contact/via ప్రోగ్రామ్ చేసిన ROM లో ఒక bit ఎలా కనిపిస్తుంది
ROM ఒక grid. ప్రతి కూడలి వద్ద transistor/contact ఉంటే ఒక విలువ, లేకపోతే మరో విలువ. ఫోటోలో ఒక చుక్క = ఒక bit.

```text
 column lines (bit lines) →   B0    B1    B2    B3
 row (word line) W0  ────────●─────┼─────●─────●────     ● = transistor/contact present → reads 0 (or 1)
 row (word line) W1  ────────┼─────●─────┼─────●────     ┼ = absent                     → reads the opposite
 row (word line) W2  ────────●─────●─────┼─────┼────
 Photograph: dots visible/invisible on a regular grid → 1 pixel cluster = 1 bit
```

### అల్గారిథమ్ 8.1: ముడి bit matrix నుంచి bit క్రమం, ISA కనుగొనడం
అన్ని అవకాశాలనూ ప్రయత్నించండి: చుక్క 0 లేదా 1? word వెడల్పు? row/column క్రమం? ప్రతి దానికీ —
చదవగలిగే strings వచ్చాయా, code లాంటి entropy ఉందా, సరైన opcodes ఉన్నాయా — score ఇచ్చి అత్యుత్తమమైనది ఎంచుకోండి.

```text
DESCRAMBLE(M[rows][cols]):
    best = None
    for invert in [False, True]:                    # does a dot mean 0 or 1?
      for word_width in [8, 12, 16, 32]:
        for layout in [row_major, col_major, interleaved(k) for k in 2,4,8]:
          for bit_order in [msb_first, lsb_first, column_groups]:
            img = assemble(M, invert, word_width, layout, bit_order)
            score = max( ascii_string_score(img),             # readable strings?
                         entropy_score(img),                  # code-like, not random
                         known_isa_score(img) )               # valid opcodes, plausible branches
            best = max(best, (score, params))
    return best
# Unknown ISA: histogram opcodes; the most frequent ones are usually loads, moves, branches;
# branch targets should land on instruction boundaries; reset vector at 0 or top of ROM.
```

### చిత్రం 8.3: Rosenbridge (VIA C3) — దాచిన core ద్వారా user mode నుంచి kernel వరకు

```mermaid
sequenceDiagram
    participant U as Ring 3 process
    participant X as x86 core
    participant DEC as లోతుగా దాచిన RISC core
    participant M as Kernel memory
    Note over X: పత్రాల్లో లేని MSR bit "launch" instruction ను ఆన్ చేస్తుంది<br/>(కొన్ని వ్యవస్థల్లో default గా ఆన్)
    U->>X: launch instruction నడపడం (0F 3F)
    X->>DEC: తర్వాతి instructions దాచిన core కి
    U->>DEC: x86 "bound" instructions లో దాచిన RISC instructions
    DEC->>M: ఏ memory నైనా చదవడం/రాయడం, అధికార తనిఖీ లేదు
    M-->>U: kernel స్వాధీనం → root
```

## నిజ జీవిత ఉదాహరణలు

### 1. x86 CPUs లో hardware backdoors — VIA C3 "Rosenbridge" (Christopher Domas, Black Hat 2018; Embedsys #82)
Embedded systems, thin clients, ATMs లో వాడే VIA C3 processors లోపల Domas ఒక దాచిన RISC co-processor కనుగొన్నారు.
ఒక ప్రత్యేక instruction క్రమం (పత్రాల్లో లేని model-specific register bit తో ఆన్ అవుతుంది — కొన్ని వ్యవస్థల్లో **default గా ఆన్**)
సాధారణ ring-3 code ను దాచిన core కి instructions పంపనిచ్చింది, దానికి memory పై అపరిమిత యాక్సెస్ —
**hardware లోనే user-mode నుంచి kernel అధికారాల పెంపు.**
**పాఠాలు:** పత్రాల్లో లేని silicon features కూడా దాడి ఉపరితలమే; vendor default MSR/fuse settings తనిఖీ చేయండి; అత్యున్నత భద్రత వ్యవస్థల్లో silicon మూలం తెలుసుకోండి.

### 2. ROM silicon die images నుంచి bits తీయడం — తెలియని architecture (Embedsys #94)
మొదటి IC-RE project కి step-by-step: mask ROM ఫోటో తీసి, bit matrix తీసి, bit/word క్రమం కనుగొని, data గణాంకాల నుంచి తెలియని instruction set ను ఊహించడం.

### 3. HP-35 calculator reverse engineering (Embedsys #6)
1972 HP-35 algorithms (ఉదా: CORDIC లాంటి trig) దాని ROM **macro ఫోటోల** నుంచి తిరిగి పొందారు.
ROM లోని విషయాలను camera తో చదవవచ్చని చూపే ఒక క్లాసిక్.

### 4. ఆధునిక security లో Microcode & ROM
- **Intel Atom microcode decryption (2020–2022, Ermolov/Goryachy/Sklyarov; Embedsys #110):** red-unlock debug mode వాడి, కొన్ని Atom/Goldmont parts కి Intel microcode updates decrypt చేసే key తీశారు.
- **checkm8 (2019, axi0mX):** Apple **boot ROM** (A5–A11) USB DFU code లో use-after-free. వందల మిలియన్ల iPhones పై patch చేయలేనిది — "మార్చలేని root of trust లో bug" కి అంతిమ ఉదాహరణ.
- **Nintendo Switch Fusée Gelée (2018, CVE-2018-6242):** Tegra X1 boot ROM USB recovery mode లో length తనిఖీ లేదు → secure boot కి ముందే code execution. కొత్త silicon తోనే సరిచేశారు.

ఇవి Nest Hub పాఠాన్నే (Module 5) ప్రతిధ్వనిస్తాయి: **boot ROM లోని USB మళ్ళీ మళ్ళీ patch చేయలేని bugs కి మూలం.**

## Hands-on
1. ఒక mask ROM పబ్లిక్ die image dataset download చేయండి (ఉదా: `siliconpr0n` archive నుంచి).
2. `rompar` తో grid పెట్టి bits తీయండి.
3. Output లో అర్థవంతమైన opcodes లేదా ASCII strings వచ్చే వరకు వేర్వేరు bit క్రమాలు ప్రయత్నించండి.
4. చిన్న report రాయండి: "ROM రహస్యం" గురించిన ఏ ఊహలను ఇది తప్పని నిరూపిస్తుంది?

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] Boot ROM విషయాలు **పబ్లిక్** అనుకోండి; security కోసం ROM రహస్యంపై ఎప్పుడూ ఆధారపడవద్దు.
- [ ] Boot ROM features కనిష్టంగా ఉంచండి (USB/recovery modes తరచుగా patch చేయలేని bugs కి మూలం); అవసరం లేకపోతే fuses తో recovery దారులు ఆపేయండి.
- [ ] Security certification, ప్రచురించిన errata ఉన్న silicon వాడండి; ROM స్థాయి advisories గమనించండి.
- [ ] Production పరికరాలపై vendor default debug/MSR/fuse configurations తనిఖీ చేయండి.

## క్విజ్
1. Boot ROM bugs (checkm8, Fusée Gelée) ఎందుకు అంత తీవ్రమైనవి?
2. Rosenbridge ను user mode నుంచి ఎలా exploit చేయగలిగారు?

<details><summary>సమాధానాలు</summary>

1. ROM ను మార్చలేము — ship అయిన పరికరాలను ఎప్పటికీ సరిచేయలేరు, bug ప్రతి signature check కి *ముందే* ఉంటుంది.
2. దాచిన core ని ఆన్ చేసే పత్రాల్లో లేని control bit కొన్ని వ్యవస్థల్లో default గా ఆన్ ఉంది, trigger instruction ring 3 నుంచి నడపవచ్చు.
</details>

## ఇంకా చదవడానికి
- *Hardware backdoors in x86 CPUs* (Embedsys #82)
- *Pulling Bits From ROM Silicon Die Images: Unknown Architecture* (Embedsys #94)
- *Reverse-engineering the HP-35* (Embedsys #6)
- *How the 8086 microcode engine works* (Embedsys #131)
