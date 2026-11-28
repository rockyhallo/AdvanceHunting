# Module 5 — Secure Boot & the Boot Chain

## Why it matters
Secure boot answers one question: **"Is the code I'm about to run the code the
vendor signed?"** Without it, anyone who can write flash (or an OTA update) owns the
device permanently. With a *buggy* secure boot, the device looks protected but isn't.

## Concepts

### Chain of trust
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
Each stage must **verify before executing** the next, and the root of trust must be
**immutable**. A break at any link breaks everything after it.

### Design essentials
- **Asymmetric signatures** (ECDSA P-256, Ed25519, RSA-3072). Never a symmetric key that's on every device.
- **Public key hash in OTP/eFuses**, not in rewritable flash.
- **Anti-rollback:** monotonic counter in OTP so old, vulnerable-but-signed images can't be re-flashed.
- **Measure what you verify:** check the signature on *exactly* the bytes you then execute (beware TOCTOU when loading from external flash twice).
- **Minimize the pre-verification attack surface:** every parser (USB, filesystem, network, image header) that runs *before* the signature check is part of your root of trust.
- **Fail closed** and make the check glitch-resistant (Module 6).

## Real-world case studies

### 1. Breaking secure boot on Google Nest Hub (2nd Gen) (Frédéric Basse, 2022; Embedsys #125)
The Nest Hub's U-Boot-based bootloader could be made to enumerate a **USB device
before** the secure-boot check completed. A bug in U-Boot's USB code (handling of a
malicious device's descriptors) gave a buffer overflow → code execution in the
bootloader → load an unsigned image and boot Ubuntu.
**Lesson:** *every* driver reachable before verification is part of the trusted
computing base. Disable USB/network/filesystem features in the boot path unless absolutely required.

### 2. U-Boot IP defrag vulnerabilities (NCC Group, CVE-2022-30790/30552; Embedsys #104) & Depthcharge (Embedsys #94)
NCC Group showed U-Boot's network stack can be hit by malformed IP fragments, and
released **Depthcharge**, a toolkit that abuses common U-Boot features (`md`, `mm`,
`i2c`, `crc32`, env variables) to read/write memory and break out even when the
console is "restricted". Typical U-Boot pitfalls:
- `bootdelay` > 0 with an unauthenticated console → `setenv bootargs init=/bin/sh`.
- Environment stored in flash and **not** signed → attacker changes `bootcmd`.
- FIT images with signatures *verified* but `required` not set on the key, so unsigned images still boot.

### 3. Extracting Qualcomm's KeyMaster keys (Gal Beniamini, 2016; Embedsys #61)
Android full-disk encryption on Qualcomm devices derived the disk key using a
hardware key... but via the KeyMaster trusted app running in **TrustZone**, where
the derived key material was accessible to TrustZone software. Chaining a
mediaserver bug (CVE-2015-6639 / CVE-2016-2431 in the QSEE TrustZone kernel) gave
TrustZone code execution, leaking the KeyMaster keys, which allowed **off-device
brute-forcing** of the user's PIN/password.
**Lessons:** a TEE is only as strong as its code; keys should be *bound to hardware
and never leave* the crypto engine; brute-force protection must be enforced in
hardware, not in software that an attacker can bypass.

### 4. Siemens S7-1500 — the "unpatchable" root of trust (Red Balloon Security, 2023, CVE-2022-38773; Embedsys #135)
The PLC's boot process lacked asymmetric signature verification for much of the
firmware, relying on decryption with keys shared across the product line. Attackers
with physical access could modify firmware and boot it. Because the flaw lives in
hardware/ROM, it couldn't be patched on existing units — Siemens issued new
hardware revisions.
**Lesson:** the root of trust must be right *on day one*. Encryption is not authentication.

### 5. Hyundai IVI custom firmware (greenluigi1, 2022; Embedsys #110)
The in-vehicle infotainment's firmware updates were protected by a key that turned
out to be copied from a **public example** (a key found in public documentation/
tutorial code). With it the researcher signed/encrypted their own update.
**Lesson:** never ship example keys; generate keys in an HSM; scan images for well-known test keys.

### 6. Doing it right: Arduino adopts MCUboot (Embedsys #96)
MCUboot is an open-source secure bootloader for MCUs (Zephyr, Mbed, Arduino,
ESP-IDF). It provides signed images (ECDSA/Ed25519/RSA), optional encryption,
A/B slots with swap-and-revert, and rollback protection. Reuse it instead of
writing your own.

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

Minimal verify-then-jump logic (illustrative):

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

➡️ **[Lab 5: Build a verified boot chain](../labs/lab05-verified-boot.md)**

## Defender's checklist
- [ ] Immutable root of trust (boot ROM + key hash in OTP), enabled and **fused** on the production line.
- [ ] Every stage verifies the next with asymmetric crypto; no shared symmetric "signing" keys.
- [ ] Anti-rollback counters.
- [ ] Bootloader attack surface minimized: no USB/network/FS before verification unless required, unauthenticated console off, signed environment.
- [ ] Signing keys in an HSM, with a documented key-rotation/revocation plan.
- [ ] Test keys and example keys scanned for and rejected in release builds.

## Quiz
1. Why is the Nest Hub break a lesson about attack surface rather than cryptography?
2. What does anti-rollback protect against?
3. Why is "the firmware is encrypted" not the same as secure boot?

<details><summary>Answers</summary>

1. The signature check was never broken — code ran *before* it completed via a USB driver bug.
2. Re-flashing an older, validly signed image that has known vulnerabilities.
3. Encryption provides confidentiality; if the key is shared/extractable, an attacker can produce valid ciphertext. Only signature verification against an immutable public key provides authenticity (cf. Siemens S7-1500, Hyundai IVI).
</details>

## Further reading
- *Breaking Secure Boot on Google Nest Hub (2nd Gen) to run Ubuntu* (Embedsys #125)
- *Technical Advisory: Multiple Vulnerabilities in U-Boot* (Embedsys #104), *Depthcharge* (Embedsys #94)
- *Introducing the Arduino secure boot* (Embedsys #96)
- *Extracting Qualcomm's KeyMaster Keys* (Embedsys #61)
- *UEFI secure boot on embedded systems* (Embedsys #123)
