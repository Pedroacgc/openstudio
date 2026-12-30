/* What the studio and the process of one plugin share: two rings of stereo sound and a few words.
 * The studio never waits for a plugin while somebody listens. */
#ifndef DOOR_H
#define DOOR_H
#include <stdatomic.h>
#include <stdint.h>

#define DOOR_MAGIC 0xB100D002u
#define DOOR_RING 32768u                   /* samples per side, a power of two */
#define DOOR_BLOCK 4096u                   /* most samples worked at once */
enum { DOOR_LOADING = 1, DOOR_READY = 2, DOOR_DEAD = 3, DOOR_FAILED = 4, DOOR_HUNG = 5 };

typedef struct {
    uint32_t magic, rate, offline;         /* offline: nobody listens, so the studio waits */
    _Atomic uint32_t status, latency;
    /* The studio adds one to ask for something; the plugin answers in `saved` and `window`. */
    _Atomic uint32_t show, save, saved, quit, window;
    _Atomic uint64_t in_w, out_w;          /* samples given by the studio, samples worked by the plugin */
    _Atomic uint64_t bad;                  /* results before this place are not to be used */
    _Atomic uint32_t broken;               /* blocks with numbers that are not numbers */
    _Atomic uint64_t pos, pos_at, beat;    /* place in the song and in the ring of the last block; samples of a beat by 65536 */
    _Atomic uint32_t playing;
    char error[256];
    float in[2][DOOR_RING], out[2][DOOR_RING];
} Door;
#endif
