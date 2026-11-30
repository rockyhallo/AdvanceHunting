# Lab 3 — Raw Cortex-M Firmware in Ghidra

**Module:** 3 · **Time:** 3 h · **Input:** `fw.bin` from Lab 2 Part C, or build the target below

## Build a target with a "secret"
Create a small STM32 (or any Cortex-M) program that reads a password over UART and,
if it is correct, toggles an LED and prints `ACCESS GRANTED`. Add a hidden
"service" password that also unlocks it. Build it with `-O2`, strip it
(`arm-none-eabi-objcopy -O binary app.elf app.bin`), and give **only `app.bin`** to a lab partner.
Swap binaries.

## Diagram: the lab flow

```mermaid
flowchart LR
    A[Partner's app.bin] --> B[Identify MCU<br/>vector table + peripherals]
    B --> C[Ghidra raw import<br/>base, RAM, SVD]
    C --> D[Reset_Handler → main]
    D --> E[UART RX routine<br/>USARTx->DR reads]
    E --> F[Input buffer → compare]
    F --> G[Recover both passwords]
    F --> H[Patch branch<br/>bne ↔ beq]
    H --> I([Flash & prove bypass])
```

## Tasks (on your partner's binary)
1. **Identify the MCU** from the binary alone: initial SP value, vector table size, and peripheral addresses used (e.g. `0x40013800` = USART1 on STM32F1). Write down your reasoning.
2. **Load correctly:** Raw Binary, `ARM:LE:32:Cortex`, base `0x08000000`. Add RAM and peripheral memory blocks. Apply the SVD with SVD-Loader.
3. **Find `Reset_Handler`** via vector table entry 1 and follow it to `main`.
4. **Find the UART receive routine** (reads from `USARTx->DR`) and trace where the input buffer goes.
5. **Recover both passwords**, including the hidden one.
6. **Patch it:** invert the comparison branch (Ghidra: Patch Instruction, e.g. `bne` → `beq`), export the binary, flash it, and show that any password works.

## Reflection questions
- Which step would secure boot (Module 5) have stopped?
- Which step would RDP (Module 2) have stopped, and for how long against a glitching attacker (Module 6)?
- How is the hidden password like the PBX backdoor and TCP-32764?
