# Lab 6 — Glitch-Harden a PIN Check

**Module:** 6 · **Time:** 1–2 h (simulator) / 1 day (real glitching) · **Code:** [`lab06/glitch_sim.c`](lab06/glitch_sim.c)

## Part A: fault simulator (no hardware)
The simulator enters a **wrong PIN**, injects exactly one fault at every possible
point using four fault models (register=0, =1, =0xFFFFFFFF, branch flip), and counts
how often the door opens.

```bash
cd lab06
gcc -O0 -Wall glitch_sim.c -o glitch_sim && ./glitch_sim
```

Output:
```
  [naive] BYPASS: fault #1, model reg=1
  [naive] BYPASS: fault #1, model reg=0xFFFFFFFF
  [naive] BYPASS: fault #2, model branch flip
naive    :  44 single-fault attempts -> 3 bypasses, 0 detected

hardened :  92 single-fault attempts -> 0 bypasses, 2 detected
```

### Tasks
1. Explain each naive bypass in one sentence (which instruction did the "glitch" hit?).
2. Remove one countermeasure at a time from `hardened_unlock_if_ok` (the redundant check, the `steps` counter, the non-boolean constants, the final re-check) and re-run. Which removal brings bypasses back?
3. Extend the simulator to **two** faults per attempt (nested loops). Does the hardened version still hold? What does that tell you about the attacker cost you've bought?
4. Add a persistent attempt counter that survives "resets" and locks after 5 detected faults.

## Part B: real voltage glitching (optional, own hardware only)
Follow *Glitching the Olimex LPC-P1343* (Embedsys #136) or the ChipWhisperer
tutorials:
1. Target: your own STM32/LPC board running the **naive** PIN check, toggling a GPIO as a trigger right before the check.
2. Glitcher: ChipWhisperer, or a Raspberry Pi Pico driving a MOSFET across the core supply (remove decoupling capacitors on VCORE if needed).
3. Sweep delay × width; log outcomes (normal / reset / mute / **success**).
4. Flash the hardened version and repeat the same campaign. Compare success rates.

## Deliverable
Bypass counts before/after, the countermeasure ablation table, and a short
recommendation on when a secure element is required instead (see the Trezor One case study).
