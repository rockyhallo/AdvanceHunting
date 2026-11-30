# Lab 5 — Build a Verified Boot Chain

**Module:** 5 · **Time:** 3–4 h · **Hardware:** a Zephyr-supported board (Nucleo, nRF52 DK, ESP32…) or QEMU

## Diagram: MCUboot flash layout used in this lab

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

Boot decision: see **Module 5, Algorithm 5.1**. The attacks in steps 3–5 each break one check in that flowchart.

## Part A: MCUboot + Zephyr
```bash
pip install west imgtool
west init zephyrproject && cd zephyrproject && west update && west zephyr-export
pip install -r zephyr/scripts/requirements.txt

# Build MCUboot + a signed app in one go (sysbuild)
west build -b nucleo_f429zi --sysbuild zephyr/samples/hello_world -- -DSB_CONFIG_BOOTLOADER_MCUBOOT=y
west flash
```
1. Confirm in the UART log that MCUboot validates the image and boots it.
2. **Generate your own key** (`imgtool keygen -k my.pem -t ecdsa-p256`), configure MCUboot to use it, and rebuild.
3. **Attack it:** flip one byte of the app in flash (`openocd ... flash fillb <addr> 0x00 1`) and reboot. MCUboot should refuse to boot it.
4. Sign the app with a **different** key and flash it. It should be refused.
5. Enable a security counter / downgrade prevention, sign v1.1 and v1.0, and show that v1.0 can't be installed after v1.1.

## Part B: U-Boot verified boot (QEMU, optional)
Build U-Boot for `qemu_arm64` with `CONFIG_FIT_SIGNATURE=y`, sign a FIT image with
`mkimage -k keys -K u-boot.dtb -r`, then:
- boot it normally,
- modify the kernel inside the FIT and show the boot is refused,
- try `setenv bootcmd` and `bootm` with an unsigned image. What stops you, and what doesn't? (Is the environment itself protected?)

## Deliverable
A table with each attack you tried, the expected result, the observed result, and
which design element (key in OTP, signature, counter, required key, signed env) stopped it.
Also list anything that **would** still work against your setup. For example: is RDP on? Can
an attacker just erase MCUboot itself via SWD?
