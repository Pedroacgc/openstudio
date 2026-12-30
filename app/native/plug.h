#pragma once
#include <stdint.h>
int plug_before(const uint64_t *ints, float *state, uint64_t state_n, uint32_t n, int offline);
void plug_after(const uint64_t *ints, float beat, float *state, uint64_t state_n, uint32_t n, uint64_t pos, uint32_t playing);
