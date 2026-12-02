# ల్యాబ్ 2 — Firmware Dump & Unpack

**Module:** 2 · **సమయం:** 2–4 గంటలు · **Hardware:** CH341A + SOIC-8 clip *లేదా* ST-Link · **Software:** flashrom, binwalk, EMBA

## డయాగ్రమ్స్

### SOIC-8 SPI NOR pinout (పై నుంచి చూస్తే), clip వైరింగ్
Chip పై చుక్క (●) = pin 1. Clip ఎరుపు వైర్ pin 1 కి వెళ్ళాలి.

```text
                 ┌───∪───┐
   CS#  (→ CS)  1│●      │8  VCC  (→ 3.3 V)
   DO   (→ MISO)2│       │7  HOLD#/RESET#  (tie high)
   WP#  (high)  3│       │6  CLK  (→ SCK)
   GND  (→ GND) 4│       │5  DI   (→ MOSI)
                 └───────┘
   ● = pin 1 dot. Clip's red wire goes to pin 1.
```

### మీరు తిరిగి పొందాల్సిన సాధారణ embedded-Linux flash విభజన
Bootloader, దాని settings (env), kernel, rootfs (squashfs), మార్చగల config, Wi-Fi calibration — ఈ క్రమంలో ఉంటాయి.
ప్రతి పరికరానికి ప్రత్యేకమైన రహస్యాలు తరచుగా config భాగంలో ఉంటాయి.

```text
 0x000000 ┌──────────────┐ bootloader (U-Boot)        ← binwalk: "uImage header" nearby
 0x040000 ├──────────────┤ U-Boot env (CRC + text)    ← strings: bootcmd=, bootargs=
 0x050000 ├──────────────┤ kernel (uImage, LZMA)
 0x200000 ├──────────────┤ rootfs (squashfs, xz)      ← binwalk -Me extracts this
 0xE00000 ├──────────────┤ config / jffs2 (writable)  ← device-unique secrets often here
 0xFF0000 ├──────────────┤ ART / calibration (Wi-Fi)  ← MAC addresses, radio cal
 0x1000000└──────────────┘ (16 MiB)
```

## భాగం A: SPI NOR dump (ల్యాబ్ 1 లోని router/camera)
1. 8-pin SPI flash కనుగొనండి (ఉదా: `W25Q128`, `MX25L…`). Pin 1 (చుక్క) గుర్తించండి.
2. పరికరం **power ఆఫ్** లో ఉండగా clip పెట్టండి (pin 1 కి ఎరుపు వైర్).
3. `flashrom -p ch341a_spi -r d1.bin && flashrom -p ch341a_spi -r d2.bin && sha256sum d*.bin`
   - చదివినవి తేడాగా ఉంటే లేదా chip గుర్తించకపోతే, SoC clip ద్వారా power పొందుతూ ఉండవచ్చు. SoC ని reset లో ఉంచండి, లేదా flash VCC pin ఎత్తండి.
4. ప్రత్యామ్నాయంగా, అదే firmware version ను vendor site నుంచి download చేసి పోల్చండి.

## భాగం B: unpack చేసి పరిశీలించడం
```bash
binwalk d1.bin              # partition layout
binwalk -E d1.bin           # entropy plot: is anything encrypted?
binwalk -Me d1.bin          # extract recursively
cd _d1.bin.extracted/squashfs-root
grep -rniE "passw|secret|api_key|BEGIN (RSA|EC|OPENSSH) PRIVATE" etc/ usr/ 2>/dev/null | head
cat etc/passwd etc/shadow 2>/dev/null
find . -name "*.pem" -o -name "*.key" -o -name "*.crt"
ls etc/init.d/ ; cat etc/inittab        # which services start? telnetd? dropbear?
```
తర్వాత image పై EMBA నడిపి, తెలిసిన లోపాలున్న భాగాల (BusyBox, OpenSSL, kernel versions) కోసం దాని report చూడండి.

## భాగం C: SWD తో Cortex-M (మీ సొంత Blue Pill/Nucleo)
1. Board కి ఏదైనా example firmware flash చేయండి.
2. Dump చేయండి: `openocd -f interface/stlink.cfg -f target/stm32f1x.cfg -c "init; reset halt; dump_image fw.bin 0x08000000 0x10000; exit"`
3. **ఇప్పుడు RDP Level 1 ఆన్ చేయండి** (STM32CubeProgrammer → Option bytes → RDP = 0xBB) మళ్ళీ ప్రయత్నించండి. OpenOCD ఏమి చెబుతుందో రాసుకోండి.
4. RDP 0 కి తిరిగి మార్చండి. ఇది chip ను **పూర్తిగా చెరిపేస్తుంది** — protection ఉద్దేశం అదే.

## ఇవ్వాల్సింది
- Partition map, findings జాబితా (passwords, keys, పాత భాగాలు) తీవ్రత క్రమంలో.
- ప్రతి finding కి: అది **ఈ పరికరానికి మాత్రమే** నా, లేక **fleet మొత్తానికీ** నా?
- RDP ముందు/తర్వాత సాక్ష్యం.
