/* libFuzzer harness: the parser runs on the host, exactly as it would on the MCU. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "tlv.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size) {
    if (size > 0xFFFF) return 0;
    /* Copy into an exact-size heap buffer so ASan catches any over-read. */
    uint8_t *pkt = malloc(size ? size : 1);
    memcpy(pkt, data, size);
    struct dev *d = malloc(sizeof *d);
    memset(d, 0, sizeof *d);
    handle_tlv(d, pkt, (uint16_t)size);
    free(d);
    free(pkt);
    return 0;
}
