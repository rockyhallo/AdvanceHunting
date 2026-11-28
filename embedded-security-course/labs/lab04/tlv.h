#pragma once
#include <stdint.h>
#define MAX_NAME 32
struct dev { char name[MAX_NAME]; uint8_t level; };
void handle_tlv(struct dev *d, const uint8_t *pkt, uint16_t pkt_len);
