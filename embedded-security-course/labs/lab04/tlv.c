/* Lab 4 target: a BLE-style TLV command parser with deliberate bugs.
 * Build with -DFIXED to get the corrected version. */
#include <stdint.h>
#include <string.h>
#include "tlv.h"

#ifndef FIXED
void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len) {
    (void)pkt_len;                       /* BUG: length never checked */
    uint8_t type = pkt[0];
    uint8_t len  = pkt[1];
    const uint8_t *val = &pkt[2];
    switch (type) {
    case 0x01:
        memcpy(d->name, val, len);       /* BUG: len up to 255 into 32 bytes */
        d->name[len] = '\0';             /* BUG: off-by-one */
        break;
    case 0x02:
        d->level = val[0];               /* BUG: no len check */
        break;
    }
}
#else
void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len) {
    if (pkt_len < 2) return;
    uint8_t type = pkt[0], len = pkt[1];
    if (len > pkt_len - 2) return;
    const uint8_t *val = &pkt[2];
    switch (type) {
    case 0x01:
        if (len >= MAX_NAME) return;
        memcpy(d->name, val, len);
        d->name[len] = '\0';
        break;
    case 0x02:
        if (len != 1) return;
        d->level = val[0];
        break;
    }
}
#endif
