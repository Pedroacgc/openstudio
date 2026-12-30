/* Audio adapter. It owns the device, the realtime buffers and nothing about the music: every
 * mixing decision is in the Blood function `bdaw_render`, which the audio thread calls. */
#pragma once
#include <stddef.h>
#include <stdint.h>

typedef uint32_t (*bdaw_render_fn)(
    const uint64_t *ints, size_t ints_n, const float *floats, size_t floats_n,
    const float *media, size_t media_n, const float *input, size_t input_n, uint64_t n,
    uint64_t *transport, size_t transport_n, float *state, size_t state_n,
    float *scratch, size_t scratch_n, float *work, size_t work_n,
    float *meters, size_t meters_n, float *hw_out, size_t hw_out_n, float *taps, size_t taps_n);

/* Exported by engine/render.blood. */
extern uint32_t bdaw_render(
    const uint64_t *, size_t, const float *, size_t, const float *, size_t, const float *, size_t, uint64_t,
    uint64_t *, size_t, float *, size_t, float *, size_t, float *, size_t, float *, size_t, float *, size_t, float *, size_t);
extern uint64_t bdaw_thread_allocs(void);
/* 0: floats of state. 1: meters. 2: channels of the work buffer. */
extern uint64_t bdaw_size(uint64_t what);

/* Words of `bdawn_status`. */
enum {
    ST_POS, ST_PLAYING, ST_REC, ST_REC_START, ST_BLOCKS, ST_LATE, ST_OVERLOADS, ST_GAPS,
    ST_CAPTURE_LOST, ST_LOST_AT, ST_MAX_NS, ST_BLOCK, ST_RATE, ST_INPUTS, ST_OUTPUTS,
    ST_BLOOD_ALLOCS, ST_MALLOCS, ST_RENDER_ERR, ST_P50, ST_P99, ST_P999, ST_KIND,
    ST_LAT_IN, ST_LAT_OUT, ST_FIRST_NS, ST_WAIT, ST_ROUND, ST_LEN
};
