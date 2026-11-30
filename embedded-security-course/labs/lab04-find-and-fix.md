# Lab 4 — Find & Fix the Overflow (with Fuzzing)

**Module:** 4 · **Time:** 1–2 h · **Code:** [`lab04/`](lab04/)

The parser in `lab04/tlv.c` is the BLE TLV handler from Module 4. Embedded code
like this can be fuzzed **on your laptop**. Compile the parser for the host and let
a fuzzer plus AddressSanitizer find the bugs, before an attacker finds them on the device.

## Run it
```bash
cd lab04
# Option A: libFuzzer (needs clang + compiler-rt, e.g. apt install libclang-rt-18-dev)
make fuzz_vuln && ./fuzz_vuln -max_total_time=60
make fuzz_fixed && ./fuzz_fixed -max_total_time=60

# Option B: plain gcc, random inputs + ASan
make rand_vuln && ./rand_vuln
make rand_fixed && ./rand_fixed 1000000
```

Expected: the vulnerable build stops within seconds with
`AddressSanitizer: heap-buffer-overflow ... in memcpy`. The fixed build (`-DFIXED`) runs clean.

## Diagram: what the harness does

```mermaid
flowchart LR
    F["Fuzzer<br/>(libFuzzer or random_fuzz.c)"] -->|bytes| H["LLVMFuzzerTestOneInput<br/>copies into exact-size heap buffer"]
    H --> P["handle_tlv(dev, pkt, len)<br/>same C code as firmware"]
    P --> A{"ASan / UBSan<br/>violation?"}
    A -- yes --> R["Report + crash file<br/>file:line, read/write, size"]
    A -- no --> F
```

The exact-size copy matters: if the parser reads even one byte past `pkt_len`, ASan sees it.

## Tasks
1. Run the vulnerable fuzzer. Read the ASan report: which line, read or write, how many bytes?
2. Save the crashing input (libFuzzer writes a `crash-*` file) and replay it: `./fuzz_vuln crash-…`.
3. Without looking at the `#ifdef FIXED` branch, fix the bugs yourself. Re-fuzz until it's clean.
4. Compare your fix with the `FIXED` version. Did you catch the off-by-one and the short-packet over-read?
5. **Exploitability discussion:** on a Cortex-M with no MPU, `struct dev` sits on a task stack next to a saved LR. What could an attacker achieve with bug (1)? (See *Exploiting Memory Corruption on FreeRTOS*, Embedsys #39.)

## Stretch
- Add a third TLV type that parses a nested length (a "string list"). Fuzz it.
- Add the harness to CI (GitHub Actions) so every commit is fuzzed for 60 s.
- Enable `-fstack-protector-strong` in your firmware build and observe the canary check in Ghidra.
