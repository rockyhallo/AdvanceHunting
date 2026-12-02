# ల్యాబ్ 4 — Overflow కనుగొని సరిచేయండి (Fuzzing తో)

**Module:** 4 · **సమయం:** 1–2 గంటలు · **Code:** [`../../labs/lab04/`](../../labs/lab04/) (English folder లోనే ఉంది, code ఒక్కటే)

`lab04/tlv.c` లోని parser, Module 4 లోని BLE TLV handler. ఇలాంటి embedded code ను **మీ laptop పైనే** fuzz చేయవచ్చు.
Parser ను host కోసం compile చేసి, fuzzer + AddressSanitizer bugs కనుగొనేలా చేయండి — attacker పరికరంపై కనుగొనక ముందే.

## డయాగ్రమ్: harness ఏమి చేస్తుంది

```mermaid
flowchart LR
    F["Fuzzer<br/>(libFuzzer లేదా random_fuzz.c)"] -->|bytes| H["LLVMFuzzerTestOneInput<br/>సరిగ్గా అంతే పరిమాణం heap buffer లోకి copy"]
    H --> P["handle_tlv(dev, pkt, len)<br/>firmware లోని అదే C code"]
    P --> A{"ASan / UBSan<br/>ఉల్లంఘన?"}
    A -- అవును --> R["Report + crash ఫైల్<br/>file:line, read/write, size"]
    A -- లేదు --> F
```

సరిగ్గా అంతే పరిమాణం copy ఎందుకు ముఖ్యం: parser `pkt_len` దాటి ఒక్క byte చదివినా, ASan దాన్ని పట్టుకుంటుంది.

## నడపండి
`embedded-security-course/labs/` folder నుంచి:
```bash
cd lab04
# Option A: libFuzzer (needs clang + compiler-rt, e.g. apt install libclang-rt-18-dev)
make fuzz_vuln && ./fuzz_vuln -max_total_time=60
make fuzz_fixed && ./fuzz_fixed -max_total_time=60

# Option B: plain gcc, random inputs + ASan
make rand_vuln && ./rand_vuln
make rand_fixed && ./rand_fixed 1000000
```

ఆశించిన ఫలితం: లోపమున్న build కొన్ని సెకన్లలోనే `AddressSanitizer: heap-buffer-overflow ... in memcpy` తో ఆగుతుంది. సరిచేసిన build (`-DFIXED`) శుభ్రంగా నడుస్తుంది.

## పనులు
1. లోపమున్న fuzzer నడపండి. ASan report చదవండి: ఏ line, read ఆ write ఆ, ఎన్ని bytes?
2. Crash అయిన input ను సేవ్ చేసి (libFuzzer `crash-*` ఫైల్ రాస్తుంది) మళ్ళీ నడపండి: `./fuzz_vuln crash-…`.
3. `#ifdef FIXED` భాగం చూడకుండా, bugs ను మీరే సరిచేయండి. శుభ్రంగా వచ్చే వరకు మళ్ళీ fuzz చేయండి.
4. మీ fix ని `FIXED` version తో పోల్చండి. Off-by-one, చిన్న packet over-read పట్టుకున్నారా?
5. **Exploit చేయగలమా అనే చర్చ:** MPU లేని Cortex-M పై, `struct dev` task stack పై saved LR పక్కనే ఉంది. Bug (1) తో attacker ఏమి సాధించగలడు? (*Exploiting Memory Corruption on FreeRTOS*, Embedsys #39 చూడండి.)

## అదనపు సవాలు
- లోపల మరో length ఉండే మూడో TLV రకం ("string list") జోడించి fuzz చేయండి.
- ప్రతి commit 60 సెకన్లు fuzz అయ్యేలా harness ను CI (GitHub Actions) కి జోడించండి.
- మీ firmware build లో `-fstack-protector-strong` ఆన్ చేసి, Ghidra లో canary తనిఖీ చూడండి.
