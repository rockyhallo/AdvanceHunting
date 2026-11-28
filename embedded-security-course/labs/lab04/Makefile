CC ?= clang
FLAGS = -g -O1 -fsanitize=fuzzer,address,undefined

all: fuzz_vuln fuzz_fixed

fuzz_vuln: fuzz_tlv.c tlv.c tlv.h
	$(CC) $(FLAGS) fuzz_tlv.c tlv.c -o $@

fuzz_fixed: fuzz_tlv.c tlv.c tlv.h
	$(CC) $(FLAGS) -DFIXED fuzz_tlv.c tlv.c -o $@

clean:
	rm -f fuzz_vuln fuzz_fixed rand_vuln rand_fixed crash-* leak-* timeout-*

# Fallback without libFuzzer (works with gcc): make rand_vuln rand_fixed
rand_vuln: random_fuzz.c fuzz_tlv.c tlv.c tlv.h
	gcc -g -O1 -fsanitize=address,undefined random_fuzz.c fuzz_tlv.c tlv.c -o $@

rand_fixed: random_fuzz.c fuzz_tlv.c tlv.c tlv.h
	gcc -g -O1 -fsanitize=address,undefined -DFIXED random_fuzz.c fuzz_tlv.c tlv.c -o $@
