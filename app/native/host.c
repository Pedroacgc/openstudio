#include "host.h"
#include "plug.h"
#include <AudioToolbox/AudioToolbox.h>
#include <CoreAudio/CoreAudio.h>
#include <arpa/inet.h>
#include <ifaddrs.h>
#include <mach/mach_time.h>
#include <mach/thread_policy.h>
#include <mach/mach.h>
#include <math.h>
#include <net/if.h>
#include <netinet/in.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <unistd.h>

#define MAX_BLOCK 4096u
#define MAX_CH 64u
#define MAX_SLOTS 512u
#define METER_N (MAX_SLOTS * 3)
#define PAGE_FLOATS 4096u                  /* one page of 16 KiB */
#define TAPS 8u                            /* different mixes that can be heard at once */
#define PLAN_INTS 262144u
#define PLAN_FLOATS 262144u
#define MEDIA_FRAMES (1ull << 31)          /* 8 GiB of addresses; pages exist only once written */
#define CAP_FLOATS (1u << 24)              /* 87 s of two inputs, 5.4 s of 32 at 48 kHz */
#define CHUNKS (1u << 14)
#define TAP_FRAMES (1u << 17)              /* 2.7 s at 48 kHz */
#define BUCKETS 400u
#define T_LEN 16u                          /* words of transport, as engine/render.blood says */
#define COUNTING UINT64_MAX                /* position of what is recorded while the count sounds */

typedef struct { uint64_t ints_n, floats_n; uint64_t *ints; float *floats; } Plan;
typedef struct { uint64_t take, pos, frames, lost, channels; } Chunk;

/* With tracing on: blocks that ran long, started late or followed a hole. `cpu` against `wall` tells
 * our own work from time the system took away. */
typedef struct { uint64_t block, at, wall, cpu, wait; int64_t hole; } Incident;
enum { INCIDENTS = 256 };

static struct {
    int trace;
    uint64_t entered, due, cpu0, started;
    int64_t hole;
    Incident inc[INCIDENTS];
    _Atomic uint32_t inc_n;
    bdaw_render_fn render;
    uint64_t (*allocs)(void);
    /* Triple buffer. `mail` holds a plan index plus NEW when the audio thread has not seen it. */
    Plan plans[3];
    _Atomic uint32_t mail;
    uint32_t back, front;
    float *media;
    _Atomic uint64_t media_n;
    uint64_t transport[T_LEN];
    float *state, *scratch, *work, *meters, *in, *out, *taps;
    uint64_t state_n, work_ch;              /* as the Blood mixer asked for */
    uint8_t *wired;                         /* pages of the state kept in RAM */
    _Atomic uint32_t held[METER_N];        /* float bits, with decay, for any number of readers */
    _Atomic uint32_t in_peak[MAX_CH];
    float *cap;
    _Atomic uint64_t cap_w, cap_r;
    Chunk *chunks;
    _Atomic uint64_t ch_w, ch_r;
    uint64_t lost_run;
    float *tap_ring[TAPS];
    _Atomic uint64_t tap_w;
    _Atomic uint64_t st[ST_LEN];
    _Atomic uint64_t hist[BUCKETS];
    uint32_t rate, block, inputs, outputs;
    AudioDeviceID dev, aggregate;
    AudioDeviceID tuned;                    /* output whose rate this program changed, and the rate it had */
    double tuned_from, tuned_to;
    AudioDeviceIOProcID proc;
    double next_sample;
    uint32_t beyond;                        /* frames the hardware adds outside the driver's timestamps */
    pthread_t sim;
    _Atomic int sim_on, audio_thread_known;
    uint64_t sim_at, sim_silent;
    _Atomic uint64_t sim_hole;
    pthread_t audio_thread;
    float decay;
    int running;
    uint32_t skip_in;                       /* inputs of the output device, listed first in the aggregate */
    _Atomic uint64_t unlocked;
} H;

#define NEW 4u
static double g_ns;

static uint64_t now_ns(void) { return (uint64_t)((double)mach_absolute_time() * g_ns); }

/* libmalloc calls this for every allocation in the process while it is set. */
extern void (*malloc_logger)(uint32_t, uintptr_t, uintptr_t, uintptr_t, uintptr_t, uint32_t);
static void count_malloc(uint32_t t, uintptr_t a, uintptr_t b, uintptr_t c, uintptr_t r, uint32_t s) {
    (void)t; (void)a; (void)b; (void)c; (void)r; (void)s;
    if (atomic_load_explicit(&H.audio_thread_known, memory_order_acquire) && pthread_equal(pthread_self(), H.audio_thread))
        atomic_fetch_add_explicit(&H.st[ST_MALLOCS], 1, memory_order_relaxed);
}

static void flush_denormals(void) {
#if defined(__aarch64__)
    uint64_t r;
    __asm__ volatile("mrs %0, fpcr" : "=r"(r));
    __asm__ volatile("msr fpcr, %0" : : "r"(r | (1ull << 24)));
#endif
}

static void hold(_Atomic uint32_t *at, float x, float decay) {
    uint32_t bits = atomic_load_explicit(at, memory_order_relaxed);
    float old;
    memcpy(&old, &bits, 4);
    old *= decay;
    if (old < 1e-7f) old = 0;
    if (x > old) old = x;
    memcpy(&bits, &old, 4);
    atomic_store_explicit(at, bits, memory_order_relaxed);
}

/* Copies the driver's samples untouched. The dry take never goes through the mixer. */
static void capture(uint64_t take, uint64_t pos, uint32_t n) {
    uint32_t ch = H.inputs;
    uint64_t w = atomic_load_explicit(&H.cap_w, memory_order_relaxed);
    uint64_t r = atomic_load_explicit(&H.cap_r, memory_order_acquire);
    uint64_t cw = atomic_load_explicit(&H.ch_w, memory_order_relaxed);
    uint64_t cr = atomic_load_explicit(&H.ch_r, memory_order_acquire);
    uint64_t need = (uint64_t)n * ch;
    if (w - r + need > CAP_FLOATS || cw - cr >= CHUNKS) {
        if (H.lost_run == 0) atomic_store_explicit(&H.st[ST_LOST_AT], pos, memory_order_relaxed);
        H.lost_run += n;
        atomic_fetch_add_explicit(&H.st[ST_CAPTURE_LOST], n, memory_order_relaxed);
        return;
    }
    for (uint32_t i = 0; i < n; i++)
        for (uint32_t c = 0; c < ch; c++) H.cap[(w++) & (CAP_FLOATS - 1)] = H.in[c * n + i];
    atomic_store_explicit(&H.cap_w, w, memory_order_release);
    H.chunks[cw & (CHUNKS - 1)] = (Chunk){take, pos, n, H.lost_run, ch};
    H.lost_run = 0;
    atomic_store_explicit(&H.ch_w, cw + 1, memory_order_release);
}

/* One block. H.in holds planar input; H.out gets planar output. */
static void block(uint32_t n) {
    uint64_t t0 = now_ns();
    flush_denormals();
    if (atomic_load_explicit(&H.mail, memory_order_relaxed) & NEW)
        H.front = atomic_exchange_explicit(&H.mail, H.front, memory_order_acq_rel) & 3u;
    Plan *p = &H.plans[H.front];
    uint64_t counting = 0, from = H.transport[0];
    if (p->ints_n) plug_before(p->ints, H.state, H.state_n, n, 0);
    uint32_t err = H.render(p->ints, p->ints_n, p->floats, p->floats_n,
        H.media, atomic_load_explicit(&H.media_n, memory_order_acquire),
        H.in, (size_t)H.inputs * n, n, H.transport, T_LEN, H.state, H.state_n,
        H.scratch, (size_t)MAX_SLOTS * 2 * n, H.work, H.work_ch * n, H.meters, METER_N,
        H.out, (size_t)H.outputs * n, H.taps, (size_t)TAPS * 2 * n);
    if (p->ints_n) plug_after(p->ints, p->floats[3], H.state, H.state_n, n, from, H.transport[2] != 0);
    if (H.transport[3]) {
        /* A locate in this block moves the position before the block is recorded. In a cycle the
         * position went back, but only the first one of a take says where it is. */
        if (!H.transport[2]) counting = 1;
        capture(H.transport[3], counting ? COUNTING : H.transport[0] >= n ? H.transport[0] - n : 0, n);
    }
    for (uint32_t i = 0; i < METER_N; i++) hold(&H.held[i], H.meters[i], H.decay);
    for (uint32_t c = 0; c < H.inputs; c++) {
        float pk = 0;
        for (uint32_t i = 0; i < n; i++) { float a = fabsf(H.in[c * n + i]); if (a > pk) pk = a; }
        hold(&H.in_peak[c], pk, H.decay);
    }
    uint64_t w = atomic_load_explicit(&H.tap_w, memory_order_relaxed);
    for (uint32_t t = 0; t < TAPS; t++)
        for (uint32_t i = 0; i < n; i++) {
            uint64_t k = ((w + i) & (TAP_FRAMES - 1)) * 2;
            H.tap_ring[t][k] = H.taps[t * 2 * n + i];
            H.tap_ring[t][k + 1] = H.taps[(t * 2 + 1) * n + i];
        }
    atomic_store_explicit(&H.tap_w, w + n, memory_order_release);

#define SET(k, v) atomic_store_explicit(&H.st[k], (v), memory_order_relaxed)
    SET(ST_POS, H.transport[0]); SET(ST_PLAYING, H.transport[2]);
    SET(ST_REC, H.transport[3]); SET(ST_REC_START, H.transport[4]); SET(ST_WAIT, H.transport[6]);
    if (err) SET(ST_RENDER_ERR, err);
    if (H.allocs) SET(ST_BLOOD_ALLOCS, H.allocs());
    uint64_t dt = now_ns() - t0;
    uint64_t budget = (uint64_t)n * 1000000000ull / H.rate;
    uint64_t blocks = atomic_fetch_add_explicit(&H.st[ST_BLOCKS], 1, memory_order_relaxed);
    if (blocks == 0) { SET(ST_FIRST_NS, dt); return; }   /* the first call sets the thread up */
    uint64_t b = dt * 200 / budget;                       /* half-percent buckets, up to 200% */
    atomic_fetch_add_explicit(&H.hist[b < BUCKETS ? b : BUCKETS - 1], 1, memory_order_relaxed);
    if (dt > atomic_load_explicit(&H.st[ST_MAX_NS], memory_order_relaxed)) SET(ST_MAX_NS, dt);
    if (dt > budget) atomic_fetch_add_explicit(&H.st[ST_LATE], 1, memory_order_relaxed);
#undef SET
}

/* The device skipped `d` frames of input. The timeline and the take skip the same amount, so what
 * comes later stays in time and the take says where the hole is. */
static void skipped(uint64_t d) {
    atomic_fetch_add_explicit(&H.st[ST_GAPS], 1, memory_order_relaxed);
    if (d > H.rate * 10ull) return;   /* a clock restart, not a hole */
    if (H.transport[2]) {
        const uint64_t *p = H.plans[H.front].ints, was = H.transport[0];
        H.transport[0] += d;
        /* Words 23 and 24 of a plan: the stretch that repeats. */
        if (p[24] && was < p[24] && H.transport[0] >= p[24]) H.transport[0] = p[23] + (H.transport[0] - p[24]) % (p[24] - p[23]);
    }
    if (H.transport[3]) {
        H.lost_run += d;
        atomic_fetch_add_explicit(&H.st[ST_CAPTURE_LOST], d, memory_order_relaxed);
    }
}

static void note(uint32_t n) {
    uint64_t wall = now_ns() - H.entered, cpu = clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID) - H.cpu0;
    uint64_t budget = (uint64_t)n * 1000000000ull / H.rate, wait = H.entered > H.due ? H.entered - H.due : 0;
    uint32_t k = atomic_load_explicit(&H.inc_n, memory_order_relaxed);
    if (k < INCIDENTS && (wall > budget / 5 || wait > budget / 2 || H.hole)) {
        H.inc[k] = (Incident){atomic_load_explicit(&H.st[ST_BLOCKS], memory_order_relaxed), H.entered - H.started, wall, cpu, wait, H.hole};
        atomic_store_explicit(&H.inc_n, k + 1, memory_order_release);
    }
    H.hole = 0;
}

static void know_thread(void) {
    if (!atomic_load_explicit(&H.audio_thread_known, memory_order_relaxed)) {
        H.audio_thread = pthread_self();
        atomic_store_explicit(&H.audio_thread_known, 1, memory_order_release);
    }
}

static OSStatus io_proc(AudioDeviceID d, const AudioTimeStamp *now, const AudioBufferList *in,
                        const AudioTimeStamp *in_t, AudioBufferList *out, const AudioTimeStamp *out_t, void *ctx) {
    (void)d; (void)ctx;
    know_thread();
    if (H.trace) {
        H.entered = now_ns();
        H.due = now && (now->mFlags & kAudioTimeStampHostTimeValid) ? (uint64_t)((double)now->mHostTime * g_ns) : H.entered;
        if (!H.started) H.started = H.entered;
        H.cpu0 = clock_gettime_nsec_np(CLOCK_THREAD_CPUTIME_ID);
    }
    uint32_t n = 0;
    for (uint32_t b = 0; out && b < out->mNumberBuffers && !n; b++)
        if (out->mBuffers[b].mNumberChannels) n = out->mBuffers[b].mDataByteSize / 4 / out->mBuffers[b].mNumberChannels;
    for (uint32_t b = 0; in && b < in->mNumberBuffers && !n; b++)
        if (in->mBuffers[b].mNumberChannels) n = in->mBuffers[b].mDataByteSize / 4 / in->mBuffers[b].mNumberChannels;
    if (n == 0 || n > MAX_BLOCK) return 0;
    if (in_t && (in_t->mFlags & kAudioTimeStampSampleTimeValid)) {
        double d = H.next_sample >= 0 ? in_t->mSampleTime - H.next_sample : 0;
        H.hole = (int64_t)d;
        if (d > 0.5) skipped((uint64_t)(d + 0.5));
        else if (d < -0.5) atomic_fetch_add_explicit(&H.st[ST_GAPS], 1, memory_order_relaxed);
        H.next_sample = in_t->mSampleTime + n;
        /* What leaves now is heard this much after what comes in now was played. */
        if (out_t && (out_t->mFlags & kAudioTimeStampSampleTimeValid) && out_t->mSampleTime > in_t->mSampleTime) {
            double r = out_t->mSampleTime - in_t->mSampleTime + H.beyond;
            if (r < H.rate) atomic_store_explicit(&H.st[ST_ROUND], (uint64_t)(r + 0.5), memory_order_relaxed);
        }
    }
    uint32_t c = 0, skip = H.skip_in;
    for (uint32_t b = 0; in && b < in->mNumberBuffers; b++) {
        uint32_t k = in->mBuffers[b].mNumberChannels;
        const float *x = in->mBuffers[b].mData;
        uint32_t j = skip < k ? skip : k;
        skip -= j;
        for (; j < k && c < H.inputs; j++, c++)
            for (uint32_t i = 0; i < n; i++) H.in[c * n + i] = x ? x[i * k + j] : 0;
    }
    for (; c < H.inputs; c++) memset(H.in + c * n, 0, n * 4);
    block(n);
    c = 0;
    for (uint32_t b = 0; out && b < out->mNumberBuffers; b++) {
        uint32_t k = out->mBuffers[b].mNumberChannels;
        float *y = out->mBuffers[b].mData;
        for (uint32_t j = 0; j < k; j++, c++)
            for (uint32_t i = 0; y && i < n; i++) y[i * k + j] = c < H.outputs ? H.out[c * n + i] : 0;
    }
    if (H.trace) note(n);
    return 0;
}

static OSStatus overloaded(AudioObjectID o, UInt32 n, const AudioObjectPropertyAddress *a, void *ctx) {
    (void)o; (void)n; (void)a; (void)ctx;
    atomic_fetch_add_explicit(&H.st[ST_OVERLOADS], 1, memory_order_relaxed);
    return 0;
}

static AudioObjectPropertyAddress addr(uint32_t sel, uint32_t scope) {
    return (AudioObjectPropertyAddress){sel, scope, kAudioObjectPropertyElementMain};
}
static uint32_t get_u32(AudioObjectID o, uint32_t sel, uint32_t scope) {
    UInt32 v = 0, sz = 4;
    AudioObjectPropertyAddress a = addr(sel, scope);
    return AudioObjectGetPropertyData(o, &a, 0, NULL, &sz, &v) ? 0 : v;
}
static uint32_t channels(AudioDeviceID d, uint32_t scope) {
    AudioObjectPropertyAddress a = addr(kAudioDevicePropertyStreamConfiguration, scope);
    UInt32 sz = 0;
    if (AudioObjectGetPropertyDataSize(d, &a, 0, NULL, &sz) || !sz) return 0;
    AudioBufferList *l = malloc(sz);
    uint32_t n = 0;
    if (!AudioObjectGetPropertyData(d, &a, 0, NULL, &sz, l))
        for (uint32_t i = 0; i < l->mNumberBuffers; i++) n += l->mBuffers[i].mNumberChannels;
    free(l);
    return n;
}
static int get_str(AudioObjectID o, uint32_t sel, char *out, size_t cap) {
    CFStringRef s = NULL;
    UInt32 sz = sizeof s;
    AudioObjectPropertyAddress a = addr(sel, kAudioObjectPropertyScopeGlobal);
    out[0] = 0;
    if (AudioObjectGetPropertyData(o, &a, 0, NULL, &sz, &s) || !s) return 0;
    int ok = CFStringGetCString(s, out, (CFIndex)cap, kCFStringEncodingUTF8);
    CFRelease(s);
    return ok;
}
static uint32_t latency(AudioDeviceID d, uint32_t scope) {
    return get_u32(d, kAudioDevicePropertyLatency, scope) + get_u32(d, kAudioDevicePropertySafetyOffset, scope);
}
/* What the driver says happens before its input timestamps or after its output ones. */
static uint32_t beyond(AudioDeviceID d, uint32_t scope) {
    uint32_t n = get_u32(d, kAudioDevicePropertyLatency, scope);
    AudioObjectPropertyAddress a = addr(kAudioDevicePropertyStreams, scope);
    AudioStreamID s[MAX_CH];
    UInt32 sz = sizeof s;
    if (!AudioObjectGetPropertyData(d, &a, 0, NULL, &sz, s) && sz >= sizeof s[0])
        n += get_u32(s[0], kAudioStreamPropertyLatency, kAudioObjectPropertyScopeGlobal);
    return n;
}
static AudioDeviceID find_device(const char *uid) {
    CFStringRef s = CFStringCreateWithCString(NULL, uid, kCFStringEncodingUTF8);
    AudioDeviceID d = 0;
    UInt32 sz = sizeof d;
    AudioObjectPropertyAddress a = addr(kAudioHardwarePropertyTranslateUIDToDevice, kAudioObjectPropertyScopeGlobal);
    AudioObjectGetPropertyData(kAudioObjectSystemObject, &a, sizeof s, &s, &sz, &d);
    CFRelease(s);
    return d;
}

/* One line per device: uid, name, inputs, outputs, rate, minimum and maximum block, latencies, and
 * whether the system uses it for input (1), output (2) or both (3). */
uint64_t bdawn_devices(uint8_t *out, size_t cap) {
    AudioObjectPropertyAddress a = addr(kAudioHardwarePropertyDevices, kAudioObjectPropertyScopeGlobal);
    UInt32 sz = 0;
    AudioDeviceID ids[128];
    if (AudioObjectGetPropertyDataSize(kAudioObjectSystemObject, &a, 0, NULL, &sz)) return 0;
    if (sz > sizeof ids) sz = sizeof ids;
    if (AudioObjectGetPropertyData(kAudioObjectSystemObject, &a, 0, NULL, &sz, ids)) return 0;
    size_t at = 0;
    uint32_t din = get_u32(kAudioObjectSystemObject, kAudioHardwarePropertyDefaultInputDevice, kAudioObjectPropertyScopeGlobal);
    uint32_t dout = get_u32(kAudioObjectSystemObject, kAudioHardwarePropertyDefaultOutputDevice, kAudioObjectPropertyScopeGlobal);
    for (uint32_t i = 0; i < sz / sizeof ids[0]; i++) {
        char uid[256], name[256];
        if (!get_str(ids[i], kAudioDevicePropertyDeviceUID, uid, sizeof uid)) continue;
        get_str(ids[i], kAudioObjectPropertyName, name, sizeof name);
        for (char *c = name; *c; c++) if (*c == '\t' || *c == '\n') *c = ' ';
        double rate = 0;
        UInt32 rs = sizeof rate;
        AudioObjectPropertyAddress ra = addr(kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal);
        AudioObjectGetPropertyData(ids[i], &ra, 0, NULL, &rs, &rate);
        AudioValueRange br = {0, 0};
        UInt32 bs = sizeof br;
        AudioObjectPropertyAddress ba = addr(kAudioDevicePropertyBufferFrameSizeRange, kAudioObjectPropertyScopeGlobal);
        AudioObjectGetPropertyData(ids[i], &ba, 0, NULL, &bs, &br);
        int k = snprintf((char *)out + at, cap - at, "%s\t%s\t%u\t%u\t%.0f\t%.0f\t%.0f\t%u\t%u\t%u\n", uid, name,
            channels(ids[i], kAudioObjectPropertyScopeInput), channels(ids[i], kAudioObjectPropertyScopeOutput),
            rate, br.mMinimum, br.mMaximum, latency(ids[i], kAudioObjectPropertyScopeInput),
            latency(ids[i], kAudioObjectPropertyScopeOutput), (ids[i] == din) + 2 * (ids[i] == dout));
        if (k < 0 || (size_t)k >= cap - at) break;
        at += (size_t)k;
    }
    return at;
}

static void *zeros(size_t bytes) {
    void *p = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_ANON | MAP_PRIVATE | MAP_NORESERVE, -1, 0);
    return p == MAP_FAILED ? NULL : p;
}

/* Allocates everything the audio thread will ever touch. */
int32_t bdawn_init(uint32_t trace_mallocs) {
    if (H.render) return 0;
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    g_ns = (double)tb.numer / tb.denom;
    H.allocs = bdaw_thread_allocs;
    for (int i = 0; i < 3; i++) {
        H.plans[i].ints = zeros(PLAN_INTS * 8);
        H.plans[i].floats = zeros(PLAN_FLOATS * 4);
        if (!H.plans[i].ints || !H.plans[i].floats) return -1;
    }
    H.front = 0; H.back = 1;
    atomic_store(&H.mail, 2);
    H.media = zeros(MEDIA_FRAMES * 4);
    H.state_n = bdaw_size(0); H.work_ch = bdaw_size(2);
    if (bdaw_size(1) != METER_N) return -1;
    H.state = zeros(H.state_n * 4);
    H.wired = zeros(H.state_n / PAGE_FLOATS + 1);
    H.scratch = zeros((size_t)MAX_SLOTS * 2 * MAX_BLOCK * 4);
    H.work = zeros(H.work_ch * MAX_BLOCK * 4);
    H.meters = zeros(METER_N * 4);
    H.in = zeros((size_t)MAX_CH * MAX_BLOCK * 4);
    H.out = zeros((size_t)MAX_CH * MAX_BLOCK * 4);
    H.taps = zeros((size_t)TAPS * 2 * MAX_BLOCK * 4);
    H.cap = zeros((size_t)CAP_FLOATS * 4);
    H.chunks = zeros((size_t)CHUNKS * sizeof(Chunk));
    for (uint32_t t = 0; t < TAPS; t++) H.tap_ring[t] = zeros((size_t)TAP_FRAMES * 2 * 4);
    if (!H.media || !H.state || !H.wired || !H.work || !H.scratch || !H.cap || !H.chunks || !H.tap_ring[TAPS - 1]) return -1;
    /* Touch the buffers now so the first recorded block does not fault them in. */
    memset(H.cap, 0, (size_t)CAP_FLOATS * 4);
    memset(H.chunks, 0, (size_t)CHUNKS * sizeof(Chunk));
    for (uint32_t t = 0; t < TAPS; t++) memset(H.tap_ring[t], 0, (size_t)TAP_FRAMES * 8);
    H.render = bdaw_render;
    if (trace_mallocs & 1) malloc_logger = count_malloc;
    H.trace = (trace_mallocs & 2) != 0;
    return 0;
}

static void reset_stats(void) {
    for (uint32_t i = 0; i < ST_LEN; i++) atomic_store(&H.st[i], 0);
    for (uint32_t i = 0; i < BUCKETS; i++) atomic_store(&H.hist[i], 0);
    atomic_store(&H.audio_thread_known, 0);
    H.next_sample = -1;
    H.decay = powf(10.0f, -20.0f * (float)H.block / (float)H.rate / 20.0f);   /* 20 dB per second */
    atomic_store(&H.st[ST_BLOCK], H.block);
    atomic_store(&H.st[ST_RATE], H.rate);
    atomic_store(&H.st[ST_INPUTS], H.inputs);
    atomic_store(&H.st[ST_OUTPUTS], H.outputs);
}

/* Simulated input: input k plays (k + 1) * 220 Hz with a slow swell, so each channel can be told apart.
 * Inputs whose bit is set in `sim_silent` stay silent. A normal thread keeps the pace, so its timing
 * says nothing about a real device. */
static void *sim_main(void *ctx) {
    (void)ctx;
    know_thread();
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
    uint64_t start = now_ns(), done = 0;
    while (atomic_load(&H.sim_on)) {
        uint32_t n = H.block;
        uint64_t hole = atomic_exchange(&H.sim_hole, 0);
        if (hole) { H.sim_at += hole; skipped(hole); }
        for (uint32_t c = 0; c < H.inputs; c++)
            for (uint32_t i = 0; i < n; i++) {
                uint64_t s = H.sim_at + i;
                double ph = (double)((s * 220 * (c + 1)) % H.rate) / H.rate;
                double sw = 0.6 + 0.4 * sin(2 * M_PI * (double)(s % (2 * H.rate)) / (2 * H.rate) + c);
                H.in[c * n + i] = (H.sim_silent >> c) & 1 ? 0.0f : (float)(0.35 * sw * sin(2 * M_PI * ph));
            }
        H.sim_at += n;
        block(n);
        done += n;
        uint64_t due = start + done * 1000000000ull / H.rate, t = now_ns();
        if (due > t) usleep((useconds_t)((due - t) / 1000));
    }
    return NULL;
}

/* Control side only: brings floats of the state into RAM before a plan uses them, and keeps them there. */
void bdawn_wire(uint64_t from, uint64_t n) {
    if (from >= H.state_n || n == 0) return;
    if (n > H.state_n - from) n = H.state_n - from;
    for (uint64_t p = from / PAGE_FLOATS; p <= (from + n - 1) / PAGE_FLOATS; p++) {
        if (H.wired[p]) continue;
        H.wired[p] = 1;
        uint64_t at = p * PAGE_FLOATS, len = H.state_n - at < PAGE_FLOATS ? H.state_n - at : PAGE_FLOATS;
        if (mlock(H.state + at, len * 4)) atomic_fetch_add(&H.unlocked, 1);
    }
}

/* Copies part of the state for drawing while the audio thread writes it: a value may be from this block
 * or from the last, never anything else. */
void bdawn_peek(uint64_t at, float *out, size_t n) {
    volatile const float *s = H.state;
    for (size_t i = 0; i < n; i++) out[i] = at + i < H.state_n ? s[at + i] : 0;
}

/* Under memory pressure macOS compresses or swaps pages that sat idle, and the audio thread then waits
 * for them: blocks with 30 us of work took up to 1.5 ms. Everything it touches stays in RAM. */
static void lock_memory(void) {
    uint64_t bad = 0;
#define LOCK(p, bytes) (bad += mlock((p), (bytes)) != 0)
    for (int i = 0; i < 3; i++) { LOCK(H.plans[i].ints, PLAN_INTS * 8); LOCK(H.plans[i].floats, PLAN_FLOATS * 4); }
    /* The state has room for every effect; `bdawn_wire` keeps the part in use. */
    bdawn_wire(0, MAX_SLOTS * 4 + 2048 * 2);
    LOCK(H.scratch, (size_t)MAX_SLOTS * 2 * H.block * 4);
    LOCK(H.work, (size_t)H.work_ch * H.block * 4);
    LOCK(H.meters, METER_N * 4);
    LOCK(H.in, (size_t)MAX_CH * H.block * 4);
    LOCK(H.out, (size_t)MAX_CH * H.block * 4);
    LOCK(H.taps, (size_t)TAPS * 2 * H.block * 4);
    LOCK(H.cap, (size_t)CAP_FLOATS * 4);
    LOCK(H.chunks, (size_t)CHUNKS * sizeof(Chunk));
    for (uint32_t t = 0; t < TAPS; t++) LOCK(H.tap_ring[t], (size_t)TAP_FRAMES * 8);
    LOCK(&H, sizeof H);
#undef LOCK
    atomic_fetch_add(&H.unlocked, bad);
}
uint64_t bdawn_unlocked(void) { return atomic_load(&H.unlocked); }

/* Brings recorded audio that is about to play back into RAM. Never called by the audio thread. */
void bdawn_prefetch(uint64_t at, uint64_t n) {
    uint64_t end = atomic_load(&H.media_n);
    if (at >= end) return;
    if (n > end - at) n = end - at;
    volatile const float *m = H.media;
    for (uint64_t i = at; i < at + n; i += 4096) (void)m[i];
    if (n) (void)m[at + n - 1];
}

int32_t bdawn_start_sim(uint32_t inputs, uint32_t blk, uint32_t rate, uint64_t silent) {
    if (!H.render || H.running || blk == 0 || blk > MAX_BLOCK || inputs > MAX_CH) return -1;
    H.inputs = inputs; H.outputs = 2; H.block = blk; H.rate = rate; H.sim_silent = silent; H.sim_at = 0;
    lock_memory();
    reset_stats();
    atomic_store(&H.sim_on, 1);
    if (pthread_create(&H.sim, NULL, sim_main, NULL)) return -2;
    H.running = 1;
    return 0;
}
/* Makes the simulated input lose `frames` once, to test what a device cut does to a take. */
void bdawn_sim_hole(uint64_t frames) { atomic_store(&H.sim_hole, frames); }

void bdawn_sim_silence(uint64_t mask) { H.sim_silent = mask; }

/* Two devices run as one private aggregate; the output is the clock and the input is resampled. */
static AudioDeviceID make_aggregate(const char *in_uid, const char *out_uid) {
    CFStringRef i = CFStringCreateWithCString(NULL, in_uid, kCFStringEncodingUTF8);
    CFStringRef o = CFStringCreateWithCString(NULL, out_uid, kCFStringEncodingUTF8);
    char uid[64];
    snprintf(uid, sizeof uid, "dev.fronios.openstudio.mix.%d", getpid());
    CFStringRef u = CFStringCreateWithCString(NULL, uid, kCFStringEncodingUTF8);
    int one = 1, zero = 0;
    CFNumberRef yes = CFNumberCreate(NULL, kCFNumberIntType, &one), nope = CFNumberCreate(NULL, kCFNumberIntType, &zero);
    const void *sk[] = {CFSTR(kAudioSubDeviceUIDKey), CFSTR(kAudioSubDeviceDriftCompensationKey)};
    const void *sv1[] = {o, nope}, *sv2[] = {i, yes};
    CFDictionaryRef d1 = CFDictionaryCreate(NULL, sk, sv1, 2, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    CFDictionaryRef d2 = CFDictionaryCreate(NULL, sk, sv2, 2, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    const void *subs[] = {d1, d2};
    CFArrayRef list = CFArrayCreate(NULL, subs, 2, &kCFTypeArrayCallBacks);
    const void *k[] = {CFSTR(kAudioAggregateDeviceUIDKey), CFSTR(kAudioAggregateDeviceNameKey), CFSTR(kAudioAggregateDeviceIsPrivateKey),
                       CFSTR(kAudioAggregateDeviceSubDeviceListKey), CFSTR(kAudioAggregateDeviceMainSubDeviceKey)};
    const void *v[] = {u, CFSTR("OpenStudio"), yes, list, o};
    CFDictionaryRef desc = CFDictionaryCreate(NULL, k, v, 5, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    AudioDeviceID d = 0;
    if (AudioHardwareCreateAggregateDevice(desc, &d)) d = 0;
    CFRelease(desc); CFRelease(list); CFRelease(d1); CFRelease(d2);
    CFRelease(yes); CFRelease(nope); CFRelease(u); CFRelease(i); CFRelease(o);
    return d;
}

static double rate_of(AudioDeviceID d) {
    double r = 0;
    UInt32 sz = sizeof r;
    AudioObjectPropertyAddress a = addr(kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal);
    AudioObjectGetPropertyData(d, &a, 0, NULL, &sz, &r);
    return r;
}

/* Asks for a rate and waits until the device really has it. */
static int set_rate(AudioDeviceID d, double r) {
    AudioObjectPropertyAddress a = addr(kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal);
    if (AudioObjectSetPropertyData(d, &a, 0, NULL, sizeof r, &r)) return 0;
    for (int i = 0; i < 100 && rate_of(d) != r; i++) usleep(20000);
    return rate_of(d) == r;
}

/* Gives the output the rate of the session. `bdawn_stop` gives it back what it had. */
int32_t bdawn_match_rate(const char *out_uid, uint32_t rate) {
    AudioDeviceID d = find_device(out_uid);
    if (!d || H.running) return -2;
    double was = rate_of(d);
    if (was == rate) return 0;
    if (!set_rate(d, rate)) { set_rate(d, was); return -4; }
    H.tuned = d; H.tuned_from = was; H.tuned_to = rate;
    return 0;
}

void bdawn_stop(void) {
    if (atomic_exchange(&H.sim_on, 0)) pthread_join(H.sim, NULL);
    if (H.proc) {
        AudioObjectPropertyAddress a = addr(kAudioDeviceProcessorOverload, kAudioObjectPropertyScopeGlobal);
        AudioObjectRemovePropertyListener(H.dev, &a, overloaded, NULL);
        AudioDeviceStop(H.dev, H.proc);
        AudioDeviceDestroyIOProcID(H.dev, H.proc);
        H.proc = NULL;
    }
    if (H.aggregate) { AudioHardwareDestroyAggregateDevice(H.aggregate); H.aggregate = 0; }
    H.running = 0;
    /* Unless someone else chose another rate meanwhile. */
    if (H.tuned && rate_of(H.tuned) == H.tuned_to) set_rate(H.tuned, H.tuned_from);
    H.tuned = 0;
}

/* Opens real devices by UID. A sample rate that is not the session's is an error to show. */
int32_t bdawn_start_device(const char *in_uid, const char *out_uid, uint32_t blk, uint32_t rate) {
    if (!H.render || H.running) return -1;
    /* Without an input only the output opens, so the system never asks for the microphone. */
    int deaf = !in_uid[0];
    AudioDeviceID out = find_device(out_uid), in = deaf ? out : find_device(in_uid);
    if (!out || !in) return -2;
    H.skip_in = 0;
    if (in == out) H.dev = out;
    else {
        H.dev = H.aggregate = make_aggregate(in_uid, out_uid);
        if (!H.dev) return -3;
        H.skip_in = channels(out, kAudioObjectPropertyScopeInput);
        uint32_t all = H.skip_in + channels(in, kAudioObjectPropertyScopeInput);
        for (int i = 0; i < 100 && channels(H.dev, kAudioObjectPropertyScopeInput) < all; i++) usleep(20000);
    }
    double real = 0;
    UInt32 sz = sizeof real;
    AudioObjectPropertyAddress ra = addr(kAudioDevicePropertyNominalSampleRate, kAudioObjectPropertyScopeGlobal);
    AudioObjectGetPropertyData(H.dev, &ra, 0, NULL, &sz, &real);
    if ((uint32_t)real != rate) { bdawn_stop(); return -4; }
    AudioObjectPropertyAddress ba = addr(kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);
    UInt32 want = blk;
    AudioObjectSetPropertyData(H.dev, &ba, 0, NULL, sizeof want, &want);
    H.block = get_u32(H.dev, kAudioDevicePropertyBufferFrameSize, kAudioObjectPropertyScopeGlobal);
    H.rate = rate;
    uint32_t have = channels(H.dev, kAudioObjectPropertyScopeInput);
    H.inputs = have > H.skip_in ? have - H.skip_in : 0;
    if (deaf) H.inputs = 0;
    H.outputs = channels(H.dev, kAudioObjectPropertyScopeOutput);
    if (H.inputs > MAX_CH) H.inputs = MAX_CH;
    if (H.outputs > MAX_CH) H.outputs = MAX_CH;
    if (H.block == 0 || H.block > MAX_BLOCK) { bdawn_stop(); return -5; }
    lock_memory();
    reset_stats();
    atomic_store(&H.st[ST_KIND], 1);
    H.beyond = beyond(H.dev, kAudioObjectPropertyScopeInput) + beyond(H.dev, kAudioObjectPropertyScopeOutput);
    atomic_store(&H.st[ST_LAT_IN], latency(H.dev, kAudioObjectPropertyScopeInput));
    atomic_store(&H.st[ST_LAT_OUT], latency(H.dev, kAudioObjectPropertyScopeOutput));
    AudioObjectPropertyAddress oa = addr(kAudioDeviceProcessorOverload, kAudioObjectPropertyScopeGlobal);
    AudioObjectAddPropertyListener(H.dev, &oa, overloaded, NULL);
    if (AudioDeviceCreateIOProcID(H.dev, io_proc, NULL, &H.proc) || AudioDeviceStart(H.dev, H.proc)) { bdawn_stop(); return -6; }
    H.running = 1;
    return 0;
}

/* Control side only, one caller at a time. */
int32_t bdawn_publish(const uint64_t *ints, size_t ints_n, const float *floats, size_t floats_n) {
    if (ints_n > PLAN_INTS || floats_n > PLAN_FLOATS) return -1;
    Plan *p = &H.plans[H.back];
    memcpy(p->ints, ints, ints_n * 8);
    memcpy(p->floats, floats, floats_n * 4);
    p->ints_n = ints_n; p->floats_n = floats_n;
    H.back = atomic_exchange_explicit(&H.mail, H.back | NEW, memory_order_acq_rel) & 3u;
    return 0;
}

/* Appends to the pool and returns where the samples start. Existing samples never move. */
int64_t bdawn_media_add(const float *xs, size_t n) {
    uint64_t at = atomic_load(&H.media_n);
    if (at + n > MEDIA_FRAMES) return -1;
    memcpy(H.media + at, xs, n * 4);
    atomic_store_explicit(&H.media_n, at + n, memory_order_release);
    return (int64_t)at;
}

void bdawn_status(uint64_t *out, size_t n) {
    uint64_t total = 0, seen = 0;
    for (uint32_t i = 0; i < BUCKETS; i++) total += atomic_load_explicit(&H.hist[i], memory_order_relaxed);
    uint64_t p50 = 0, p99 = 0, p999 = 0;                  /* tenths of a percent of the block */
    for (uint32_t i = 0; i < BUCKETS && total; i++) {
        seen += atomic_load_explicit(&H.hist[i], memory_order_relaxed);
        if (!p50 && seen * 2 >= total) p50 = (i + 1) * 5;
        if (!p99 && seen * 100 >= total * 99) p99 = (i + 1) * 5;
        if (!p999 && seen * 1000 >= total * 999) p999 = (i + 1) * 5;
    }
    for (size_t i = 0; i < n && i < ST_LEN; i++) out[i] = atomic_load_explicit(&H.st[i], memory_order_relaxed);
    if (n > ST_P999) { out[ST_P50] = p50; out[ST_P99] = p99; out[ST_P999] = p999; }
}

static void floats_out(float *out, size_t n, _Atomic uint32_t *from, size_t have) {
    for (size_t i = 0; i < n; i++) {
        uint32_t b = i < have ? atomic_load_explicit(&from[i], memory_order_relaxed) : 0;
        memcpy(&out[i], &b, 4);
    }
}
void bdawn_meters(float *out, size_t n) { floats_out(out, n, H.held, METER_N); }
void bdawn_inputs(float *out, size_t n) { floats_out(out, n, H.in_peak, MAX_CH); }

/* Takes the next recorded chunk: info = take, position, frames, frames lost before it, channels.
 * Returns the samples copied (interleaved), 0 when there is nothing, -1 when `out` is too small. */
int64_t bdawn_capture(float *out, size_t cap, uint64_t *info, size_t info_n) {
    uint64_t r = atomic_load_explicit(&H.ch_r, memory_order_relaxed);
    if (info_n < 5 || r == atomic_load_explicit(&H.ch_w, memory_order_acquire)) return 0;
    Chunk c = H.chunks[r & (CHUNKS - 1)];
    uint64_t n = c.frames * c.channels, at = atomic_load_explicit(&H.cap_r, memory_order_relaxed);
    if (n > cap) return -1;
    for (uint64_t i = 0; i < n; i++) out[i] = H.cap[(at + i) & (CAP_FLOATS - 1)];
    info[0] = c.take; info[1] = c.pos; info[2] = c.frames; info[3] = c.lost; info[4] = c.channels;
    atomic_store_explicit(&H.cap_r, at + n, memory_order_release);
    atomic_store_explicit(&H.ch_r, r + 1, memory_order_release);
    return (int64_t)n;
}

/* Reads interleaved stereo from a monitor tap. Each listener keeps its own cursor (zero to start).
 * A listener that falls behind skips ahead; it can never hold up the audio thread. */
uint64_t bdawn_tap(uint32_t tap, uint64_t *cursor, float *out, size_t cap) {
    if (tap >= TAPS) return 0;
    uint64_t w = atomic_load_explicit(&H.tap_w, memory_order_acquire);
    if (*cursor == 0 || *cursor > w || w - *cursor > TAP_FRAMES / 2) *cursor = w;
    uint64_t n = w - *cursor;
    if (n > cap / 2) n = cap / 2;
    for (uint64_t i = 0; i < n; i++) {
        uint64_t k = ((*cursor + i) & (TAP_FRAMES - 1)) * 2;
        out[i * 2] = H.tap_ring[tap][k];
        out[i * 2 + 1] = H.tap_ring[tap][k + 1];
    }
    *cursor += n;
    return n;
}

uint64_t bdawn_now(void) { return now_ns(); }

#include <sys/statvfs.h>
uint64_t bdawn_disk_free(const char *path) {
    struct statvfs v;
    return statvfs(path, &v) ? 0 : (uint64_t)v.f_bavail * v.f_frsize;
}

/* Address of this computer that a phone on the same network can reach, as text, or 0 bytes. Only private
   ranges of Wi-Fi and Ethernet (en*), so a public address, a VPN or a virtual machine never opens. */
uint64_t bdawn_lan(uint8_t *out, size_t cap) {
    struct in_addr main = {0}, best = {0};
    struct sockaddr_in far = {.sin_len = sizeof far, .sin_family = AF_INET, .sin_port = htons(9)}, near;
    /* Connecting a datagram socket sends nothing: it only asks which address the default route uses. */
    inet_pton(AF_INET, "192.0.2.1", &far.sin_addr);
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    socklen_t len = sizeof near;
    if (fd >= 0) {
        if (!connect(fd, (struct sockaddr *)&far, sizeof far) && !getsockname(fd, (struct sockaddr *)&near, &len)) main = near.sin_addr;
        close(fd);
    }
    struct ifaddrs *all;
    if (getifaddrs(&all)) return 0;
    for (struct ifaddrs *a = all; a; a = a->ifa_next) {
        if (!a->ifa_addr || a->ifa_addr->sa_family != AF_INET || strncmp(a->ifa_name, "en", 2)) continue;
        if ((a->ifa_flags & (IFF_UP | IFF_RUNNING)) != (IFF_UP | IFF_RUNNING)) continue;
        struct in_addr x = ((struct sockaddr_in *)(void *)a->ifa_addr)->sin_addr;
        uint32_t h = ntohl(x.s_addr);
        if (h >> 24 != 10 && h >> 20 != 0xAC1 && h >> 16 != 0xC0A8) continue;
        if (!best.s_addr || x.s_addr == main.s_addr) best = x;
    }
    freeifaddrs(all);
    char text[INET_ADDRSTRLEN];
    if (!best.s_addr || !inet_ntop(AF_INET, &best, text, sizeof text)) return 0;
    size_t n = strlen(text);
    if (n > cap) return 0;
    memcpy(out, text, n);
    return n;
}

/* Incident `i` as six words: block, ns since start, wall, cpu, start delay, hole in frames. */
uint32_t bdawn_incident(uint32_t i, uint64_t *out, size_t n) {
    if (n < 6 || i >= atomic_load_explicit(&H.inc_n, memory_order_acquire)) return 0;
    Incident x = H.inc[i];
    out[0] = x.block; out[1] = x.at; out[2] = x.wall; out[3] = x.cpu; out[4] = x.wait; out[5] = (uint64_t)x.hole;
    return 1;
}

/* ---- Work away from the audio thread ---- */

/* Renders a plan as fast as it can, with memory of its own. One bounce at a time. */
static struct { uint64_t transport[T_LEN]; float *state, *scratch, *work, *meters, *out, *in; } B;
enum { BOUNCE = 1024 };

int32_t bdawn_bounce_open(uint64_t pos) {
    if (B.state) return -1;
    memset(&B, 0, sizeof B);
    B.state = zeros(H.state_n * 4);
    B.scratch = zeros((size_t)MAX_SLOTS * 2 * BOUNCE * 4);
    B.work = zeros(H.work_ch * BOUNCE * 4);
    B.meters = zeros(METER_N * 4);
    B.out = zeros((size_t)MAX_CH * BOUNCE * 4);
    B.in = zeros(BOUNCE * 4);
    B.transport[0] = pos;
    return B.state && B.scratch && B.work && B.meters && B.out && B.in ? 0 : -1;
}
/* `media` empty reads the recorded audio. `taps` gets eight planar stereo mixes of `n` samples. */
uint32_t bdawn_bounce(const uint64_t *ints, size_t ints_n, const float *floats, size_t floats_n,
                      const float *media, size_t media_n, float *taps, size_t taps_n) {
    size_t n = taps_n / (TAPS * 2);
    if (!B.state || n == 0 || n > BOUNCE) return 99;
    int pool = media_n == 0;
#if defined(__aarch64__)
    uint64_t was;
    __asm__ volatile("mrs %0, fpcr" : "=r"(was));
    flush_denormals();
#endif
    uint64_t from = B.transport[0];
    int well = plug_before(ints, B.state, H.state_n, (uint32_t)n, 1);
    uint32_t err = H.render(ints, ints_n, floats, floats_n, pool ? H.media : media, pool ? atomic_load(&H.media_n) : media_n,
        B.in, 0, n, B.transport, T_LEN, B.state, H.state_n, B.scratch, (size_t)MAX_SLOTS * 2 * n, B.work, H.work_ch * n,
        B.meters, METER_N, B.out, (size_t)MAX_CH * n, taps, taps_n);
    plug_after(ints, floats[3], B.state, H.state_n, (uint32_t)n, from, 1);
    if (!err && !well) err = 98;           /* a plugin did not answer */
#if defined(__aarch64__)
    __asm__ volatile("msr fpcr, %0" : : "r"(was));
#endif
    return err;
}
void bdawn_bounce_close(void) {
    if (B.state) munmap(B.state, H.state_n * 4);
    if (B.scratch) munmap(B.scratch, (size_t)MAX_SLOTS * 2 * BOUNCE * 4);
    if (B.work) munmap(B.work, H.work_ch * BOUNCE * 4);
    if (B.meters) munmap(B.meters, METER_N * 4);
    if (B.out) munmap(B.out, (size_t)MAX_CH * BOUNCE * 4);
    if (B.in) munmap(B.in, BOUNCE * 4);
    memset(&B, 0, sizeof B);
}

/* Any audio file the system reads, as interleaved stereo at `rate`. Without room in `out` it only says
 * how long it may be. info = channels of the file, its rate. Returns frames, or -1. */
int64_t bdawn_decode(const char *path, uint32_t rate, float *out, size_t cap, uint64_t *info, size_t info_n) {
    CFURLRef url = CFURLCreateFromFileSystemRepresentation(NULL, (const UInt8 *)path, (CFIndex)strlen(path), 0);
    ExtAudioFileRef f = NULL;
    if (!url || ExtAudioFileOpenURL(url, &f)) { if (url) CFRelease(url); return -1; }
    CFRelease(url);
    AudioStreamBasicDescription from = {0};
    UInt32 sz = sizeof from;
    SInt64 frames = 0;
    ExtAudioFileGetProperty(f, kExtAudioFileProperty_FileDataFormat, &sz, &from);
    sz = sizeof frames;
    ExtAudioFileGetProperty(f, kExtAudioFileProperty_FileLengthFrames, &sz, &frames);
    if (info_n > 1) { info[0] = from.mChannelsPerFrame; info[1] = (uint64_t)from.mSampleRate; }
    int64_t got = -1;
    if (from.mSampleRate > 0 && cap == 0) got = (int64_t)((double)frames * rate / from.mSampleRate) + 4096;
    else if (from.mSampleRate > 0) {
        AudioStreamBasicDescription to = {rate, kAudioFormatLinearPCM, kAudioFormatFlagsNativeFloatPacked, 8, 1, 8, 2, 32, 0};
        if (!ExtAudioFileSetProperty(f, kExtAudioFileProperty_ClientDataFormat, sizeof to, &to)) {
            got = 0;
            while ((size_t)got < cap / 2) {
                UInt32 n = cap / 2 - got > 65536 ? 65536 : (UInt32)(cap / 2 - got);
                AudioBufferList l = {1, {{2, n * 8, out + got * 2}}};
                if (ExtAudioFileRead(f, &n, &l) || n == 0) break;
                got += n;
            }
        }
    }
    ExtAudioFileDispose(f);
    return got;
}

/* Asks for a file with the system's own panel. It runs as another process, so nothing here waits on it
 * but the caller. Returns the bytes of the path, or zero when the person cancels. */
uint64_t bdawn_choose(uint8_t *out, size_t cap) {
    FILE *p = popen("/usr/bin/osascript -e 'POSIX path of (choose file with prompt \"Elige un archivo de audio\" of type {\"public.audio\"})' 2>/dev/null", "r");
    if (!p) return 0;
    size_t n = fread(out, 1, cap, p);
    pclose(p);
    while (n && (out[n - 1] == '\n' || out[n - 1] == '\r')) n--;
    return n;
}

/* Writes two interleaved sides as FLAC of 24 bits (kind 0) or AAC (kind 1), through a file aside. */
int32_t bdawn_encode(const char *path, uint32_t kind, uint32_t rate, const float *xs, size_t len) {
    char aside[1200];
    if (snprintf(aside, sizeof aside, "%s.parte", path) >= (int)sizeof aside) return -1;
    CFURLRef url = CFURLCreateFromFileSystemRepresentation(NULL, (const UInt8 *)aside, (CFIndex)strlen(aside), false);
    if (!url) return -1;
    AudioStreamBasicDescription to = { .mSampleRate = rate, .mFormatID = kAudioFormatFLAC, .mFormatFlags = kAppleLosslessFormatFlag_24BitSourceData, .mChannelsPerFrame = 2 };
    if (kind == 1) { to.mFormatID = kAudioFormatMPEG4AAC; to.mFormatFlags = 0; if (rate > 48000) to.mSampleRate = rate % 44100 ? 48000 : 44100; }
    ExtAudioFileRef f = NULL;
    OSStatus e = ExtAudioFileCreateWithURL(url, kind == 1 ? kAudioFileM4AType : kAudioFileFLACType, &to, NULL, kAudioFileFlags_EraseFile, &f);
    CFRelease(url);
    if (e) { unlink(aside); return e; }
    AudioStreamBasicDescription from = { .mSampleRate = rate, .mFormatID = kAudioFormatLinearPCM,
        .mFormatFlags = kAudioFormatFlagIsFloat | kAudioFormatFlagIsPacked, .mBytesPerPacket = 8, .mFramesPerPacket = 1,
        .mBytesPerFrame = 8, .mChannelsPerFrame = 2, .mBitsPerChannel = 32 };
    e = ExtAudioFileSetProperty(f, kExtAudioFileProperty_ClientDataFormat, sizeof from, &from);
    if (!e && kind == 1) {
        AudioConverterRef c = NULL; UInt32 sz = sizeof c, bits = 256000; CFArrayRef none = NULL;
        if (!ExtAudioFileGetProperty(f, kExtAudioFileProperty_AudioConverter, &sz, &c) && c) {
            AudioConverterSetProperty(c, kAudioConverterEncodeBitRate, sizeof bits, &bits);
            ExtAudioFileSetProperty(f, kExtAudioFileProperty_ConverterConfig, sizeof none, &none);
        }
    }
    for (size_t at = 0; !e && at < len / 2;) {
        UInt32 n = len / 2 - at > 65536 ? 65536 : (UInt32)(len / 2 - at);
        AudioBufferList l = { .mNumberBuffers = 1, .mBuffers = { { 2, n * 8, (void *)(xs + 2 * at) } } };
        e = ExtAudioFileWrite(f, n, &l);
        at += n;
    }
    OSStatus end = ExtAudioFileDispose(f);
    if (!e) e = end;
    if (!e && rename(aside, path)) e = -1;
    if (e) unlink(aside);
    return e;
}
