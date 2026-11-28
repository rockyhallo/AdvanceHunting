/* Fallback fuzzer for when libFuzzer isn't available (e.g. plain gcc):
 * feeds random packets to the harness. Build with -fsanitize=address. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

int main(int argc, char **argv) {
    unsigned long iters = argc > 1 ? strtoul(argv[1], NULL, 0) : 1000000UL;
    srand((unsigned)time(NULL));
    uint8_t buf[300];
    for (unsigned long i = 0; i < iters; i++) {
        size_t n = (size_t)(rand() % (int)sizeof buf);
        for (size_t j = 0; j < n; j++) buf[j] = (uint8_t)rand();
        if (n > 0 && rand() % 2) buf[0] = (uint8_t)(1 + rand() % 2); /* bias to valid types */
        LLVMFuzzerTestOneInput(buf, n);
    }
    printf("%lu iterations, no crash\n", iters);
    return 0;
}
