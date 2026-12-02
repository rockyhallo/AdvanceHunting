# ల్యాబ్ 5 — Verified Boot Chain తయారు చేయండి

**Module:** 5 · **సమయం:** 3–4 గంటలు · **Hardware:** Zephyr support ఉన్న board (Nucleo, nRF52 DK, ESP32…) లేదా QEMU

## డయాగ్రమ్: ఈ ల్యాబ్ లో వాడే MCUboot flash విభజన
మొదట MCUboot (దాన్ని కూడా write-protect చేసి, RDP ఆన్ చేయాలి), తర్వాత slot 0 (నడుస్తున్న image), slot 1 (OTA కొత్త image రాసే చోటు), swap కోసం scratch.
ప్రతి image చివర TLVs లో hash, public key hash, signature, security counter ఉంటాయి.

```text
 0x08000000 ┌────────────────────────┐
            │ MCUboot (32–64 KiB)    │ ← must itself be write-protected + RDP on
 0x08010000 ├────────────────────────┤
            │ Slot 0 (primary)       │ header │ app image │ TLVs: SHA-256, pubkey hash, ECDSA sig, sec-counter
            │ = the running image    │
 0x08080000 ├────────────────────────┤
            │ Slot 1 (secondary)     │ ← OTA writes the new image here
            ├────────────────────────┤
            │ Scratch (swap)         │ ← power-fail-safe swap
            └────────────────────────┘
```

Boot నిర్ణయం: **Module 5, అల్గారిథమ్ 5.1** చూడండి. దశలు 3–5 లోని ప్రతి దాడి ఆ flowchart లోని ఒక్కో తనిఖీని పరీక్షిస్తుంది.

## భాగం A: MCUboot + Zephyr
```bash
pip install west imgtool
west init zephyrproject && cd zephyrproject && west update && west zephyr-export
pip install -r zephyr/scripts/requirements.txt

# Build MCUboot + a signed app in one go (sysbuild)
west build -b nucleo_f429zi --sysbuild zephyr/samples/hello_world -- -DSB_CONFIG_BOOTLOADER_MCUBOOT=y
west flash
```
1. MCUboot image ను పరీక్షించి boot చేస్తుందని UART log లో నిర్ధారించండి.
2. **మీ సొంత key తయారు చేయండి** (`imgtool keygen -k my.pem -t ecdsa-p256`), MCUboot దాన్ని వాడేలా configure చేసి మళ్ళీ build చేయండి.
3. **దాడి చేయండి:** flash లో app యొక్క ఒక్క byte మార్చి (`openocd ... flash fillb <addr> 0x00 1`) reboot చేయండి. MCUboot దాన్ని boot చేయడానికి నిరాకరించాలి.
4. App ను **వేరే** key తో sign చేసి flash చేయండి. అది కూడా నిరాకరించబడాలి.
5. Security counter / downgrade నివారణ ఆన్ చేసి, v1.1 మరియు v1.0 sign చేసి, v1.1 తర్వాత v1.0 install కాదని చూపండి.

## భాగం B: U-Boot verified boot (QEMU, ఐచ్ఛికం)
`CONFIG_FIT_SIGNATURE=y` తో `qemu_arm64` కోసం U-Boot build చేసి, `mkimage -k keys -K u-boot.dtb -r` తో FIT image sign చేసి, తర్వాత:
- సాధారణంగా boot చేయండి,
- FIT లోని kernel మార్చి boot నిరాకరించబడుతుందని చూపండి,
- `setenv bootcmd`, sign కాని image తో `bootm` ప్రయత్నించండి. ఏది మిమ్మల్ని ఆపుతుంది, ఏది ఆపదు? (Environment కూడా రక్షితమేనా?)

## ఇవ్వాల్సింది
మీరు ప్రయత్నించిన ప్రతి దాడి, ఆశించిన ఫలితం, వచ్చిన ఫలితం, దాన్ని ఆపిన design అంశం (OTP లో key, signature, counter, required key, signed env) తో ఒక పట్టిక.
మీ setup పై ఇంకా **పనిచేసే** వాటిని కూడా రాయండి. ఉదాహరణకు: RDP ఆన్ లో ఉందా? Attacker SWD ద్వారా MCUboot నే చెరిపేయగలడా?
