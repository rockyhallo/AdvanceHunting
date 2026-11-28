# Module 3 — Firmware Reverse Engineering with Ghidra

## Why it matters
Firmware is rarely an ELF with symbols. It's often a **raw binary** with no headers:
you must tell Ghidra the architecture, base address and memory map yourself, then
find the interesting code (auth, crypto, network parsers) among thousands of functions.

## Concepts

### Loading a raw Cortex-M binary (Niall Cooling, Embedsys #132)
1. **Architecture:** `ARM:LE:32:Cortex` (Thumb).
2. **Base address:** flash is usually `0x08000000` (STM32), `0x00000000` (nRF, NXP LPC), `0x10000000` (RP2040 XIP).
3. **Vector table:** first word = initial SP (points into RAM, e.g. `0x20005000`); second word = reset handler address with bit 0 set (Thumb). If word 2 makes sense at your chosen base, the base is right.
4. **Memory map:** add RAM (`0x20000000`) and peripheral (`0x40000000`) blocks. Use an **SVD file** with the SVD-Loader script to name peripheral registers (`USART1->DR` instead of `*(0x40013804)`).

### Identifying the MCU from the image alone (Embedsys #131)
Peripheral addresses written by the code are a fingerprint: a write to `0x40021018`
(RCC_APB2ENR) screams STM32F1. Vector table length tells you the number of
interrupts, which narrows the family.

### Finding the interesting code fast
- **Strings:** `"password"`, `"admin"`, `"debug"`, `"%s:%d"`, URLs, `"/bin/sh"`, error messages → follow xrefs.
- **Crypto constants:** AES S-box `63 7c 77 7b`, SHA-256 `0x6a09e667` (FindCrypt plugin).
- **Dangerous functions (Linux firmware):** `system`, `popen`, `strcpy`, `sprintf` → check what reaches them.
- **Emulation:** run functions in Ghidra's emulator, Unicorn, Qiling, or a purpose-built emulator such as the *STM32 Emulator* (Embedsys #111) to observe behavior without hardware.

## Real-world case studies

### 1. TCP-32764 router backdoor (Eloi Vanderbeken, 2013; Embedsys #11)
Routers from Netgear, Linksys, Cisco and others (built by the same ODM, Sercomm)
listened on TCP port **32764** with an undocumented protocol that could dump the
config (including admin credentials) and run commands as root. Found by RE of the
firmware's `scfgmgr` binary. Worse: after the vendor "patched" it in 2014, a
follow-up analysis found the backdoor merely **hidden** — re-activated by a
specially crafted Ethernet packet.
**Lessons:** supply-chain/ODM code must be reviewed; "patches" must be verified by
diffing firmware; port scanning your own product is a cheap test.

### 2. Inside a PBX: discovering a firmware backdoor (Embedsys #85)
A commercial phone system's firmware is extracted, loaded into Ghidra and the login
routine examined: a hard-coded credential path bypasses the normal user database.
**Pattern to look for:** `if (strcmp(user, "<constant>") == 0) return AUTH_OK;`
before the real check.

### 3. Patching a 1996 embedded OS (Kurzweil K2500, Embedsys #98)
68000 firmware reversed and **patched** — then run on real hardware. This shows the
other half of RE: once you understand the code and there's no signature check, you
can **modify** it. That's exactly what an attacker installing persistent malware
does — and why Module 5 (secure boot) exists.

### 4. Ghidra itself — from leak to open source
Ghidra was revealed in the 2017 Vault 7 leak and open-sourced by the NSA in 2019. It
democratized firmware RE: what once needed an expensive IDA Pro + Hex-Rays license
is now free, so "nobody will bother to reverse it" is no longer a defensible assumption.

## Hands-on

```text
Ghidra: File → Import → fw.bin
  Format: Raw Binary
  Language: ARM:LE:32:Cortex:default
  Options → Block name: flash, Base address: 0x08000000
Window → Memory Map → add:
  ram   0x20000000  size 0x5000  (RW, uninitialized)
  periph 0x40000000 size 0x20000000 (volatile)
Script Manager → SVD-Loader.py → select STM32F103.svd
Analysis → Auto Analyze (enable "ARM Aggressive Instruction Finder")
At 0x08000004: right-click → Create pointer → follow → name it Reset_Handler
```

Then hunt: **Search → For Strings**, filter on `pass|key|admin|debug|secret`.

➡️ **[Lab 3: Raw Cortex-M in Ghidra](../labs/lab03-cortex-m-ghidra.md)**

## Defender's checklist
- [ ] Run binwalk/EMBA/strings on **your own** release images in CI — look for keys, passwords, debug endpoints.
- [ ] No hard-coded credentials or "service" backdoors (they *will* be found).
- [ ] Strip symbols and debug strings from release builds (reduces *effort*, not a defense on its own).
- [ ] Review third-party / ODM binaries; diff each release for unexpected listeners (`netstat -lntup` on a running unit).

## Quiz
1. How can the vector table confirm you chose the right base address?
2. Why was the TCP-32764 "fix" a cautionary tale?
3. Name two ways to quickly locate the authentication routine in unknown firmware.

<details><summary>Answers</summary>

1. Word 0 should point into RAM (initial SP) and word 1 (reset handler, odd address for Thumb) should land on valid code inside your flash range.
2. The backdoor wasn't removed, only hidden behind a magic packet — patches must be verified independently.
3. Follow xrefs from strings like "password"/"login failed"; look for calls to `strcmp`/`memcmp` near network or UART input handling.
</details>

## Further reading
- *Disassembling a Cortex-M raw binary file with Ghidra* (Embedsys #132)
- *Patching an Embedded OS from 1996 with Ghidra* (Embedsys #98)
- *STM32 Emulator* (Embedsys #111)
- *Inside a PBX: Discovering a Firmware Backdoor* (Embedsys #85)
- *Backdoor TCP-32764* (Embedsys #11)
