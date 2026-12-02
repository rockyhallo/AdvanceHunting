# Module 5 — Secure Boot & Boot Chain

## ఇది ఎందుకు ముఖ్యం
Secure boot ఒకే ప్రశ్నకు సమాధానం ఇస్తుంది: **"నేను నడపబోయే code నిజంగా vendor sign చేసినదేనా?"**
అది లేకపోతే, flash లో (లేదా OTA update ద్వారా) రాయగలిగిన ఎవరైనా పరికరాన్ని శాశ్వతంగా స్వాధీనం చేసుకోగలరు.
*Bug ఉన్న* secure boot ఉంటే — పరికరం రక్షితంగా కనిపిస్తుంది, కానీ కాదు.

## Concepts

### నమ్మకపు గొలుసు (Chain of trust)
ప్రతి దశ తర్వాతి దశను **నడిపే ముందు పరీక్షించాలి**. గొలుసు మొదలు (root of trust) **మార్చలేనిది** గా ఉండాలి.
ఏ ఒక్క లింక్ తెగినా, దాని తర్వాతి అన్నీ తెగుతాయి.

```
 Boot ROM (immutable, in silicon)
   │  verifies signature with public key hash burned in OTP/eFuses
   ▼
 1st-stage bootloader (SPL / MCUboot / vendor BL2)
   │  verifies
   ▼
 2nd stage (U-Boot / TF-A / OP-TEE)
   │  verifies (FIT image signature, dm-verity root hash)
   ▼
 Kernel + rootfs / application firmware
```

### Design లో అత్యవసరాలు
- **Asymmetric signatures** (ECDSA P-256, Ed25519, RSA-3072). అన్ని పరికరాల్లో ఉండే symmetric key ఎప్పుడూ వద్దు.
- **Public key hash OTP/eFuses లో** ఉండాలి, మళ్ళీ రాయగల flash లో కాదు.
- **Anti-rollback:** OTP లో ఒక పెరిగే counter — పాత, లోపం ఉన్న (కానీ sign అయిన) images ను మళ్ళీ flash చేయలేరు.
- **మీరు పరీక్షించినదే నడపండి:** signature పరీక్షించిన *అవే* bytes ను నడపాలి (బయటి flash నుంచి రెండుసార్లు load చేస్తే TOCTOU ప్రమాదం).
- **పరీక్షకు ముందు నడిచే code ను తగ్గించండి:** signature check కి ముందు నడిచే ప్రతి parser (USB, filesystem, network, image header) మీ root of trust లో భాగమే.
- **విఫలమైతే మూసివేయండి (fail closed)**, check ను glitch-resistant గా చేయండి (Module 6).

## డయాగ్రమ్స్ & అల్గారిథమ్స్

### చిత్రం 5.1: Keys, పరీక్షలతో నమ్మకపు గొలుసు

```mermaid
flowchart TD
    subgraph SILICON["మార్చలేనిది — silicon లోనే"]
        ROM[Boot ROM]
        OTP[("OTP / eFuses:<br/>root public key hash,<br/>anti-rollback counter,<br/>debug-lock fuse")]
    end
    ROM -- చదువుతుంది --> OTP
    ROM -- "root key తో BL2 sign పరీక్ష" --> BL2[BL2 / SPL / MCUboot]
    BL2 -- "BL31, OP-TEE, U-Boot sign పరీక్ష" --> UB[U-Boot / TF-A / OP-TEE]
    UB -- "FIT sign పరీక్ష: kernel, dtb, initramfs" --> K[Linux kernel]
    K -- "sign అయిన cmdline లో dm-verity root hash" --> FS[Root filesystem<br/>read-only, hash-tree తనిఖీ]
    FS -- "sign అయిన update bundles" --> APP[Applications / OTA]
    X1(("✗ ఏ దశ విఫలమైనా")) --> HALT[ఆపేయండి / recovery /<br/>రెండో A-B slot నుంచి boot]
    ROM -.-> X1
    BL2 -.-> X1
    UB -.-> X1
    classDef imm fill:#e3f2fd,stroke:#1565c0;
    class ROM,OTP imm;
```

### చిత్రం 5.2: Sign చేయడం (factory) vs. పరీక్షించడం (పరికరం)

```mermaid
sequenceDiagram
    participant DEV as Developer CI
    participant HSM as HSM (private key ఎప్పుడూ బయటకు రాదు)
    participant FAC as Factory
    participant D as పరికరం boot ROM
    Note over FAC,D: తయారీలో ఒక్కసారి
    FAC->>D: SHA-256(root public key) ను OTP లో కాల్చడం, debug lock
    Note over DEV,HSM: ప్రతి release కి
    DEV->>DEV: image build, h = SHA-256(header ‖ image)
    DEV->>HSM: sign(h)
    HSM-->>DEV: signature σ
    DEV->>D: image ‖ header{version, security_counter} ‖ pubkey ‖ σ
    Note over D: ప్రతి boot లో
    D->>D: SHA-256(pubkey) == OTP hash?
    D->>D: ECDSA_verify(pubkey, SHA-256(header ‖ image), σ)?
    D->>D: header.security_counter ≥ OTP counter?
    D->>D: అన్నీ అవును → jump, లేకపోతే ఆపేయండి
```

### అల్గారిథమ్ 5.1: MCUboot boot నిర్ణయం (A/B swap, revert తో)
కొత్త image slot 1 లో వస్తుంది. పరీక్ష పాసైతే slot 0 తో మార్చుకుంటారు (swap). కొత్త image తను బాగుందని "confirm" చేయకపోతే,
తర్వాతి boot లో పాత మంచి image కి తిరిగి వెళ్తుంది (revert).

```mermaid
flowchart TD
    S([Reset]) --> T{Swap pending?<br/>slot 1 లో కొత్త image}
    T -- లేదు --> V0
    T -- అవును --> V1{Slot 1 పరీక్ష:<br/>magic, hash, signature,<br/>security counter}
    V1 -- చెల్లదు --> E1[Slot 1 చెరిపేయండి] --> V0
    V1 -- చెల్లుతుంది --> SW[Slot 0 ↔ slot 1 swap<br/>sector వారీగా, power పోయినా సురక్షితం]
    SW --> TEST[TEST image గా గుర్తించండి] --> V0
    V0{Slot 0 పరీక్ష}
    V0 -- చెల్లుతుంది --> J[Slot 0 application కి jump]
    V0 -- చెల్లదు --> HALT([ఆపేయండి / serial recovery])
    J --> C{Application<br/>boot_write_img_confirmed పిలిచిందా?}
    C -- అవును --> P([Image శాశ్వతం])
    C -- "లేదు, reboot / watchdog" --> R[తర్వాతి boot: పాత<br/>మంచి image కి revert]
    R --> V0
```

### అల్గారిథమ్ 5.2: పరీక్షకు ముందు నడిచే code audit
Reset నుంచి "signature సరైనది" అని తేలే వరకు నడిచే ప్రతి భాగాన్నీ చూడండి. అది బయటి input ను parse చేస్తే (USB, filesystem, network, env, device tree) — గుర్తు పెట్టండి.

```text
AUDIT_BOOT_STAGE(stage):
    reachable = all code executed between reset and "signature verified"
    for each component in reachable:
        if component parses external input (USB descriptors, FAT/ext4, network packets,
                                             image headers, env variables, device tree):
            flag(component)        # e.g. Nest Hub: USB enumeration ran before verification
                                   #      checkm8 / Fusée Gelée: USB DFU / RCM in boot ROM
                                   #      U-Boot CVE-2022-30790: IP defragmentation
    recommend: remove, defer until after verification, or fuzz + harden
```

### చిత్రం 5.3: Nest Hub దాడి గొలుసు

```mermaid
flowchart LR
    A[Power-on సమయంలో<br/>దుర్మార్గపు USB పరికరం] --> B[Bootloader తర్వాతి దశను<br/>పరీక్షించక ముందే USB ను గుర్తిస్తుంది]
    B --> C[తయారుచేసిన descriptor →<br/>U-Boot USB code లో buffer overflow]
    C --> D[Bootloader లోపలే<br/>code execution]
    D --> E[Signature check దాటవేసి,<br/>sign కాని image load]
    E --> F(["'secure boot' పరికరంపై<br/>Ubuntu boot అయింది"])
    style C fill:#fdecea,stroke:#c62828
```

### చిత్రం 5.4: Qualcomm KeyMaster key దొంగిలించిన గొలుసు

```mermaid
flowchart LR
    A[Android app] -->|mediaserver bug| B[mediaserver అధికారాలు]
    B -->|CVE-2016-2431<br/>QSEE kernel bug| C[TrustZone లో<br/>code execution]
    C --> D[KeyMaster నుంచి వచ్చిన<br/>key material చదవడం]
    D --> E[Encrypt అయిన disk footer ను<br/>పరికరం బయటకు copy]
    E --> F[Offline లో PIN / password<br/>brute force]
    F --> G([Disk decrypt అయింది,<br/>hardware పరిమితి లేదు])
    style D fill:#fdecea,stroke:#c62828
```

## నిజ జీవిత ఉదాహరణలు

### 1. Google Nest Hub (2nd Gen) secure boot బ్రేక్ (Frédéric Basse, 2022; Embedsys #125)
Nest Hub యొక్క U-Boot ఆధారిత bootloader, secure-boot check **పూర్తికాక ముందే** USB పరికరాన్ని గుర్తించేలా చేయగలిగారు.
U-Boot USB code లో ఒక bug (దుర్మార్గపు పరికరం పంపే descriptors handling) → buffer overflow → bootloader లో code execution → sign కాని image load చేసి Ubuntu boot.
**పాఠం:** పరీక్షకు ముందు చేరగల *ప్రతి* driver నమ్మకపు base లో భాగమే. పూర్తిగా అవసరమైతే తప్ప boot దారిలో USB/network/filesystem ఆపేయండి.

### 2. U-Boot IP defrag లోపాలు (NCC Group, CVE-2022-30790/30552; Embedsys #104) & Depthcharge (Embedsys #94)
చెడు IP fragments తో U-Boot network stack ను దెబ్బతీయవచ్చని NCC Group చూపింది. **Depthcharge** అనే toolkit కూడా విడుదల చేసింది —
సాధారణ U-Boot features (`md`, `mm`, `i2c`, `crc32`, env variables) తో memory చదవడం/రాయడం, console "పరిమితం" చేసినా బయటపడడం.
సాధారణ U-Boot తప్పులు:
- `bootdelay` > 0 + password లేని console → `setenv bootargs init=/bin/sh`.
- Environment flash లో ఉండి sign **కాలేదు** → attacker `bootcmd` మారుస్తాడు.
- FIT images signatures *పరీక్షిస్తారు* కానీ key పై `required` పెట్టలేదు → sign కాని images కూడా boot అవుతాయి.

### 3. Qualcomm KeyMaster keys తీయడం (Gal Beniamini, 2016; Embedsys #61)
Qualcomm పరికరాల్లో Android full-disk encryption, disk key ని ఒక hardware key తో తయారు చేసేది… కానీ **TrustZone** లో నడిచే KeyMaster
trusted app ద్వారా, అక్కడ ఆ key material TrustZone software కి అందుబాటులో ఉండేది. ఒక mediaserver bug + QSEE TrustZone kernel bug
(CVE-2015-6639 / CVE-2016-2431) కలిపి TrustZone లో code execution పొంది, KeyMaster keys లీక్ చేశారు — దాంతో user PIN/password ను **పరికరం బయట** brute force చేయవచ్చు.
**పాఠాలు:** TEE దాని code అంత బలంగానే ఉంటుంది; keys hardware కి కట్టుబడి crypto engine నుంచి **ఎప్పుడూ బయటకు రాకూడదు**; brute-force రక్షణ hardware లో ఉండాలి, దాటవేయగల software లో కాదు.

### 4. Siemens S7-1500 — "patch చేయలేని" root of trust (Red Balloon Security, 2023, CVE-2022-38773; Embedsys #135)
ఈ PLC boot process లో చాలా భాగం firmware కి asymmetric signature పరీక్ష లేదు; product line మొత్తానికి ఒకే keys తో decrypt చేయడంపై ఆధారపడింది.
Physical access ఉన్న attackers firmware మార్చి boot చేయగలరు. లోపం hardware/ROM లో ఉంది కాబట్టి ఉన్న పరికరాలపై patch చేయలేరు — Siemens కొత్త hardware revisions ఇచ్చింది.
**పాఠం:** Root of trust *మొదటి రోజే* సరిగ్గా ఉండాలి. Encryption అంటే authentication కాదు.

### 5. Hyundai IVI custom firmware (greenluigi1, 2022; Embedsys #110)
Infotainment firmware updates ను కాపాడే key, ఒక **పబ్లిక్ ఉదాహరణ** (పబ్లిక్ documentation / tutorial code) నుంచి copy చేసినదని తేలింది.
దానితో researcher తన సొంత update ను sign/encrypt చేశాడు.
**పాఠం:** ఉదాహరణ keys ఎప్పుడూ ship చేయవద్దు; keys ను HSM లో తయారు చేయండి; తెలిసిన test keys కోసం images ను scan చేయండి.

### 6. సరైన పద్ధతి: Arduino MCUboot ను స్వీకరించింది (Embedsys #96)
MCUboot అనేది MCUs కోసం open-source secure bootloader (Zephyr, Mbed, Arduino, ESP-IDF). Signed images (ECDSA/Ed25519/RSA),
ఐచ్ఛిక encryption, swap-and-revert తో A/B slots, rollback రక్షణ ఇస్తుంది. మీ సొంతది రాయడం కంటే దీన్ని వాడండి.

## Hands-on

```bash
# MCUboot imgtool: generate a key and sign an application image
pip install imgtool
imgtool keygen -k root-ec-p256.pem -t ecdsa-p256
imgtool sign --key root-ec-p256.pem \
  --header-size 0x200 --align 4 --slot-size 0x60000 \
  --version 1.2.0 --security-counter 3 \
  app.bin app-signed.bin
imgtool verify -k root-ec-p256.pem app-signed.bin

# U-Boot verified boot: sign a FIT image and require the key
mkimage -f image.its -k keys/ -K u-boot.dtb -r image.fit   # -r marks key as 'required'
```

పరీక్షించి-తర్వాత-jump చేసే కనీస logic (ఉదాహరణ కోసం):

```c
void boot_next_stage(void) {
    const image_hdr_t *h = (const image_hdr_t *)SLOT0_ADDR;
    if (h->magic != IMG_MAGIC || h->size > SLOT_MAX) fail_closed();
    if (h->security_counter < otp_read_counter())    fail_closed(); // anti-rollback
    // Copy to internal RAM first, then verify the copy => no TOCTOU on external flash
    memcpy(ram_buf, (void *)(SLOT0_ADDR + HDR_SIZE), h->size);
    if (verify_ecdsa_p256(otp_pubkey_hash(), ram_buf, h->size, h->sig) != VERIFY_OK)
        fail_closed();
    if (verify_ecdsa_p256(otp_pubkey_hash(), ram_buf, h->size, h->sig) != VERIFY_OK)
        fail_closed();                                  // double check vs glitching (Module 6)
    jump_to(ram_buf);
}
```

➡️ **[ల్యాబ్ 5: Verified boot chain తయారు చేయండి](../labs/lab05-verified-boot.md)**

## డిఫెండర్ చెక్‌లిస్ట్
- [ ] మార్చలేని root of trust (boot ROM + OTP లో key hash), production line లో ఆన్ చేసి **fuse** చేశారు.
- [ ] ప్రతి దశ తర్వాతి దశను asymmetric crypto తో పరీక్షిస్తుంది; అందరికీ ఒకే symmetric "signing" key లేదు.
- [ ] Anti-rollback counters.
- [ ] Bootloader దాడి ఉపరితలం తగ్గించారు: పరీక్షకు ముందు USB/network/FS లేవు, password లేని console ఆఫ్, environment sign అయింది.
- [ ] Signing keys HSM లో; key మార్పు/రద్దు ప్రణాళిక రాసి ఉంది.
- [ ] Release builds లో test keys, ఉదాహరణ keys కోసం scan చేసి తిరస్కరిస్తారు.

## క్విజ్
1. Nest Hub బ్రేక్ ఎందుకు cryptography గురించి కాకుండా attack surface గురించిన పాఠం?
2. Anti-rollback దేని నుంచి కాపాడుతుంది?
3. "Firmware encrypt అయింది" అనేది secure boot తో సమానం ఎందుకు కాదు?

<details><summary>సమాధానాలు</summary>

1. Signature check ను ఎవరూ బ్రేక్ చేయలేదు — అది పూర్తికాక *ముందే* USB driver bug ద్వారా code నడిచింది.
2. తెలిసిన లోపాలున్న, కానీ సరిగ్గా sign అయిన పాత image ను మళ్ళీ flash చేయడం నుంచి.
3. Encryption రహస్యాన్ని కాపాడుతుంది; key అందరికీ ఒకటే / బయటకు తీయగలిగితే attacker సరైన ciphertext తయారు చేయగలడు. మార్చలేని public key తో signature పరీక్ష మాత్రమే అసలైనదని నిరూపిస్తుంది (Siemens S7-1500, Hyundai IVI చూడండి).
</details>

## ఇంకా చదవడానికి
- *Breaking Secure Boot on Google Nest Hub (2nd Gen) to run Ubuntu* (Embedsys #125)
- *Technical Advisory: Multiple Vulnerabilities in U-Boot* (Embedsys #104), *Depthcharge* (Embedsys #94)
- *Introducing the Arduino secure boot* (Embedsys #96)
- *Extracting Qualcomm's KeyMaster Keys* (Embedsys #61)
- *UEFI secure boot on embedded systems* (Embedsys #123)
