/* Lab 6: a software fault-injection simulator.
 *
 * Real glitches skip instructions or corrupt registers. We model that with
 * "fault points": FI_VAL(x) may corrupt a value, FI_BR(c) may flip a branch.
 * A campaign enters the WRONG PIN and injects exactly one fault at every
 * possible point with every fault model, then counts how often the door
 * opens (bypass) vs. how often the fault is detected.
 *
 * Build: gcc -O0 -Wall glitch_sim.c -o glitch_sim && ./glitch_sim
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* ---------------- fault model ---------------- */
enum { F_ZERO, F_ONE, F_ONES, F_FLIPBR, N_MODELS };
static const char *model_name[] = {"reg=0", "reg=1", "reg=0xFFFFFFFF", "branch flip"};
static int fi_counter, fi_target = -1, fi_model;

static uint32_t FI_VAL(uint32_t v) {
    if (fi_counter++ != fi_target) return v;
    switch (fi_model) {
    case F_ZERO: return 0;
    case F_ONE:  return 1;
    case F_ONES: return 0xFFFFFFFFu;
    default:     return v;
    }
}
static int FI_BR(int c) {
    if (fi_counter++ != fi_target) return c;
    return fi_model == F_FLIPBR ? !c : c;
}

/* ---------------- device state ---------------- */
static const uint8_t stored_pin[4] = {4, 8, 2, 1};
static int unlocked, detected;
static void unlock(void)         { unlocked = 1; }
static void fault_detected(void) { detected = 1; /* real device: wipe secrets, count, reset */ }

/* ---------------- naive implementation ---------------- */
static void naive_unlock_if_ok(const uint8_t *in) {
    uint32_t ok = 1;
    for (int i = 0; i < 4; i++)
        if (FI_BR(in[i] != stored_pin[i])) { ok = 0; break; }
    ok = FI_VAL(ok);
    if (FI_BR(ok)) unlock();
}

/* ---------------- hardened implementation ---------------- */
#define AUTH_OK   0x3CA5965Au
#define AUTH_FAIL 0xC35A69A5u

static uint32_t ct_diff(const uint8_t *a, const uint8_t *b) {
    uint32_t d = 0;
    for (int i = 0; i < 4; i++) d |= FI_VAL((uint32_t)(a[i] ^ b[i]));
    return d;
}

static void hardened_unlock_if_ok(const uint8_t *in) {
    uint32_t steps = 0;
    uint32_t r = AUTH_FAIL;
    if (FI_BR(ct_diff(in, stored_pin) == 0)) r = AUTH_OK;
    steps = FI_VAL(steps + 1);
    r = FI_VAL(r);
    if (FI_BR(ct_diff(in, stored_pin) != 0)) r = AUTH_FAIL;   /* redundant check */
    steps = FI_VAL(steps + 1);

    if (FI_BR(r == AUTH_OK)) {
        if (FI_BR(r != AUTH_OK) || FI_BR(steps != 2) ||
            FI_BR(ct_diff(in, stored_pin) != 0)) { fault_detected(); return; }
        unlock();
    } else if (FI_BR(r != AUTH_FAIL)) {
        fault_detected();
    }
}

/* ---------------- campaign ---------------- */
static void campaign(const char *name, void (*fn)(const uint8_t *)) {
    const uint8_t wrong[4] = {1, 2, 3, 4};
    fi_target = -1; fi_counter = 0; fn(wrong);       /* count fault points */
    int points = fi_counter;
    int bypass = 0, det = 0, total = 0;
    for (int t = 0; t < points + 8; t++)             /* +8: points reached only after a fault */
        for (int m = 0; m < N_MODELS; m++) {
            unlocked = detected = 0; fi_counter = 0; fi_target = t; fi_model = m;
            fn(wrong); total++;
            if (unlocked && !detected) {
                bypass++;
                printf("  [%s] BYPASS: fault #%d, model %s\n", name, t, model_name[m]);
            }
            if (detected) det++;
        }
    printf("%-9s: %3d single-fault attempts -> %d bypasses, %d detected\n\n",
           name, total, bypass, det);
}

int main(void) {
    campaign("naive", naive_unlock_if_ok);
    campaign("hardened", hardened_unlock_if_ok);
    return 0;
}
