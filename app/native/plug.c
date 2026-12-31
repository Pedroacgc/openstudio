/* The studio's side of plugins that run in a process of their own. `plug_before` and `plug_after` run
 * on the audio thread around the mixer: they copy sound and never wait, lock or allocate. The rest
 * belongs to the control side, one call at a time. */
#include "plug.h"
#include "door.h"
#include <fcntl.h>
#include <limits.h>
#include <mach-o/dyld.h>
#include <math.h>
#include <os/os_sync_wait_on_address.h>
#include <poll.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define DOORS 128u
/* Words of a mailbox, as engine/plug.blood says. */
enum { X_GOOD = 0, X_SENT = 1, BOX_HEAD = 64, BOX = 4096, P_LEN = 3 };

static struct Slot {
    _Atomic(Door *) door;                   /* what the audio thread sees; empty once closed */
    Door *kept;                             /* unmapped a while after closing */
    pid_t pid;                              /* zero once the process has ended */
    int used;
    uint64_t opened, closed, moved, seen;   /* times of the control side, and the last work it saw */
    _Atomic uint64_t late;                  /* blocks that did not come back in time */
} S[DOORS];
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
extern char **environ;

static uint64_t ms_now(void) { return clock_gettime_nsec_np(CLOCK_UPTIME_RAW) / 1000000; }

/* ---- Audio thread ---- */

static int take(Door *d, uint64_t p, uint32_t n, float *l, float *r) {
    float odd = 0;                          /* stays zero unless some sample is not a number */
    for (uint32_t i = 0; i < n; i++) {
        uint32_t k = (uint32_t)(p + i) & (DOOR_RING - 1);
        l[i] = d->out[0][k]; r[i] = d->out[1][k];
        odd += (l[i] - l[i]) + (r[i] - r[i]);
    }
    return odd == 0;
}

/* Without a listener it waits for the plugin, up to ten seconds. Returns 0 when a plugin did not answer. */
int plug_before(const uint64_t *ints, float *state, uint64_t state_n, uint32_t n, int offline) {
    const uint64_t *p = ints + ints[27];
    int well = 1;
    for (uint64_t i = 0; i < ints[26]; i++, p += P_LEN) {
        if (p[1] + BOX_HEAD + 4 * BOX > state_n) continue;
        float *x = state + p[1], good = 0;
        Door *d = p[0] && p[0] <= DOORS ? atomic_load_explicit(&S[p[0] - 1].door, memory_order_acquire) : NULL;
        if (d && n <= BOX && atomic_load_explicit(&d->status, memory_order_acquire) == DOOR_READY) {
            uint64_t w = atomic_load_explicit(&d->in_w, memory_order_relaxed), trip = p[2];
            if (trip < n) { if (offline) well = 0; }
            else if (w < trip) {
                if (offline) { memset(x + BOX_HEAD + 2 * BOX, 0, 2 * BOX * sizeof(float)); good = 1; }
            } else {
                uint64_t from = w - trip, need = from + n;
                if (offline)
                    for (uint32_t k = 0; atomic_load_explicit(&d->out_w, memory_order_acquire) < need && k < 500000; k++) {
                        if (atomic_load(&d->status) != DOOR_READY) break;
                        usleep(20);
                    }
                if (atomic_load_explicit(&d->out_w, memory_order_acquire) < need) atomic_fetch_add_explicit(&S[p[0] - 1].late, 1, memory_order_relaxed);
                else if (from >= atomic_load_explicit(&d->bad, memory_order_relaxed)
                         && (offline || from >= atomic_load_explicit(&d->latency, memory_order_relaxed)))
                    good = (float)take(d, from, n, x + BOX_HEAD + 2 * BOX, x + BOX_HEAD + 3 * BOX);
                if (offline && !good) well = 0;
            }
        } else if (offline && p[0]) well = 0;
        x[X_GOOD] = good;
        x[X_SENT] = 0;
    }
    return well;
}

void plug_after(const uint64_t *ints, float beat, float *state, uint64_t state_n, uint32_t n, uint64_t pos, uint32_t playing) {
    const uint64_t *p = ints + ints[27];
    for (uint64_t i = 0; i < ints[26]; i++, p += P_LEN) {
        if (p[1] + BOX_HEAD + 4 * BOX > state_n || n > BOX) continue;
        float *x = state + p[1];
        Door *d = p[0] && p[0] <= DOORS ? atomic_load_explicit(&S[p[0] - 1].door, memory_order_acquire) : NULL;
        if (!d || atomic_load_explicit(&d->status, memory_order_acquire) != DOOR_READY) continue;
        uint64_t w = atomic_load_explicit(&d->in_w, memory_order_relaxed);
        int sent = x[X_SENT] == (float)n;    /* a strip that sleeps sends silence, so the clock goes on */
        for (uint32_t k = 0; k < n; k++) {
            uint32_t at = (uint32_t)(w + k) & (DOOR_RING - 1);
            d->in[0][at] = sent ? x[BOX_HEAD + k] : 0;
            d->in[1][at] = sent ? x[BOX_HEAD + BOX + k] : 0;
        }
        atomic_store_explicit(&d->pos, pos, memory_order_relaxed);
        atomic_store_explicit(&d->pos_at, w, memory_order_relaxed);
        atomic_store_explicit(&d->beat, (uint64_t)(beat * 65536.0f), memory_order_relaxed);
        atomic_store_explicit(&d->playing, playing, memory_order_relaxed);
        atomic_store_explicit(&d->in_w, w + n, memory_order_release);
        /* Wakes the plugin's thread, if it sleeps, without waiting for it. Older systems look by themselves. */
        if (__builtin_available(macOS 14.4, *)) os_sync_wake_by_address_any(&d->in_w, 8, OS_SYNC_WAKE_BY_ADDRESS_SHARED);
    }
}

/* ---- Control side ---- */

static int helper(char *out, size_t cap) {
    char self[1024];
    uint32_t n = sizeof self;
    if (_NSGetExecutablePath(self, &n)) return 0;
    char *cut = strrchr(self, '/');
    if (!cut) return 0;
    *cut = 0;
    return snprintf(out, cap, "%s/au_host", self) < (int)cap && access(out, X_OK) == 0;
}

/* Folder of this program, without the last bar. Gives its length, or 0. */
size_t bdawn_own_dir(uint8_t *out, size_t cap) {
    char self[1024], real[PATH_MAX];
    uint32_t n = sizeof self;
    if (_NSGetExecutablePath(self, &n) || !realpath(self, real)) return 0;
    char *cut = strrchr(real, '/');
    if (!cut || (size_t)(cut - real) > cap) return 0;
    memcpy(out, real, (size_t)(cut - real));
    return (size_t)(cut - real);
}

/* Starts the program of plugins. It gets nothing of ours but the shared memory, as file 3, or `out` as its output. */
static pid_t start(char *const argv[], int door, int out) {
    posix_spawn_file_actions_t a;
    posix_spawnattr_t at;
    posix_spawn_file_actions_init(&a);
    posix_spawnattr_init(&at);
    posix_spawnattr_setflags(&at, POSIX_SPAWN_CLOEXEC_DEFAULT);
    posix_spawn_file_actions_addopen(&a, 0, "/dev/null", O_RDONLY, 0);
    if (out >= 0) posix_spawn_file_actions_adddup2(&a, out, 1); else posix_spawn_file_actions_addopen(&a, 1, "/dev/null", O_WRONLY, 0);
    posix_spawn_file_actions_addopen(&a, 2, "/dev/null", O_WRONLY, 0);
    if (door >= 0) posix_spawn_file_actions_adddup2(&a, door, 3);
    pid_t pid = 0;
    int e = posix_spawn(&pid, argv[0], &a, &at, argv, environ);
    posix_spawn_file_actions_destroy(&a);
    posix_spawnattr_destroy(&at);
    return e ? 0 : pid;
}

/* Opens plugin `id` in its own process. `state` is the file of its settings, `title` what its window
 * says. Returns its place, -1 without room or memory, -2 when the program of plugins is missing. */
int32_t bdawn_plug_open(const char *id, const char *state, const char *title, uint32_t rate, uint32_t offline) {
    char path[1100], name[40];
    if (!helper(path, sizeof path)) return -2;
    pthread_mutex_lock(&lock);
    int32_t k = -1;
    for (uint32_t i = 0; i < DOORS && k < 0; i++) if (!S[i].used) k = (int32_t)i;
    int fd = -1;
    Door *d = MAP_FAILED;
    if (k >= 0) {
        snprintf(name, sizeof name, "/bdaw-%d-%d", getpid(), k);
        shm_unlink(name);
        fd = shm_open(name, O_RDWR | O_CREAT | O_EXCL, 0600);
        shm_unlink(name);                   /* nobody else finds it: the process gets the open file */
        if (fd >= 0 && !ftruncate(fd, sizeof(Door))) d = mmap(NULL, sizeof(Door), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        if (d == MAP_FAILED) k = -1;
    }
    if (k >= 0) {
        mlock(d, sizeof(Door));
        d->magic = DOOR_MAGIC; d->rate = rate; d->offline = offline;
        atomic_store(&d->status, DOOR_LOADING);
        char *argv[] = {path, "door", (char *)id, (char *)state, (char *)title, NULL};
        pid_t pid = start(argv, fd, -1);
        if (!pid) { munmap(d, sizeof(Door)); k = -1; }
        else {
            uint64_t t = ms_now();
            S[k].kept = d; S[k].pid = pid; S[k].used = 1; S[k].opened = S[k].moved = t; S[k].closed = 0; S[k].seen = 0;
            atomic_store(&S[k].late, 0);
            atomic_store_explicit(&S[k].door, d, memory_order_release);
        }
    }
    if (fd >= 0) close(fd);
    pthread_mutex_unlock(&lock);
    return k;
}

/* The audio thread stops seeing it now. The process saves its settings and ends by itself. */
void bdawn_plug_close(uint32_t k) {
    pthread_mutex_lock(&lock);
    if (k < DOORS && S[k].used && !S[k].closed) {
        atomic_store_explicit(&S[k].door, NULL, memory_order_release);
        atomic_store(&S[k].kept->quit, 1);
        S[k].closed = ms_now();
    }
    pthread_mutex_unlock(&lock);
}

/* Looks after the processes: collects the ones that ended, ends the ones that hang and frees the closed ones. */
void bdawn_plug_tend(void) {
    pthread_mutex_lock(&lock);
    uint64_t t = ms_now();
    for (uint32_t k = 0; k < DOORS; k++) {
        struct Slot *s = &S[k];
        if (!s->used) continue;
        Door *d = s->kept;
        if (s->pid && waitpid(s->pid, NULL, WNOHANG) == s->pid) {
            s->pid = 0;
            uint32_t was = atomic_load(&d->status);
            if (was == DOOR_READY || was == DOOR_LOADING) atomic_store(&d->status, DOOR_DEAD);
        }
        uint32_t st = atomic_load(&d->status);
        uint64_t done = atomic_load(&d->out_w);
        if (done != s->seen || atomic_load(&d->in_w) == done) { s->seen = done; s->moved = t; }
        int hung = !s->closed && ((st == DOOR_READY && t - s->moved > 3000) || (st == DOOR_LOADING && t - s->opened > 40000));
        if (hung) atomic_store(&d->status, DOOR_HUNG);
        if (s->pid && (hung || (s->closed && t - s->closed > 4000))) kill(s->pid, SIGKILL);
        if (s->closed && !s->pid && t - s->closed > 500) { munmap(d, sizeof(Door)); s->kept = NULL; s->used = 0; }
    }
    pthread_mutex_unlock(&lock);
}

/* status, latency, late blocks, broken blocks, process, window open, times saved */
uint32_t bdawn_plug_info(uint32_t k, uint64_t *out, size_t n) {
    uint32_t ok = 0;
    pthread_mutex_lock(&lock);
    if (k < DOORS && n >= 7 && S[k].used && !S[k].closed) {
        Door *d = S[k].kept;
        out[0] = atomic_load(&d->status); out[1] = atomic_load(&d->latency); out[2] = atomic_load(&S[k].late);
        out[3] = atomic_load(&d->broken); out[4] = (uint64_t)S[k].pid; out[5] = atomic_load(&d->window); out[6] = atomic_load(&d->saved);
        ok = 1;
    }
    pthread_mutex_unlock(&lock);
    return ok;
}
/* 0 shows its window, 1 writes its settings to its file. */
void bdawn_plug_ask(uint32_t k, uint32_t what) {
    pthread_mutex_lock(&lock);
    if (k < DOORS && S[k].used && !S[k].closed) atomic_fetch_add(what ? &S[k].kept->save : &S[k].kept->show, 1);
    pthread_mutex_unlock(&lock);
}
/* Why it could not open, in its own words. */
uint64_t bdawn_plug_error(uint32_t k, uint8_t *out, size_t cap) {
    size_t n = 0;
    pthread_mutex_lock(&lock);
    if (k < DOORS && S[k].used) { n = strnlen(S[k].kept->error, sizeof S[k].kept->error); if (n > cap) n = cap; memcpy(out, S[k].kept->error, n); }
    pthread_mutex_unlock(&lock);
    return n;
}

/* The plugins this computer has, one per line: id, name, maker, version. Another process reads the list. */
uint64_t bdawn_plug_list(uint8_t *out, size_t cap) {
    char path[1100];
    int p[2];
    if (!helper(path, sizeof path) || pipe(p)) return 0;
    char *argv[] = {path, "plugins", NULL};
    pid_t pid = start(argv, -1, p[1]);
    close(p[1]);
    size_t n = 0;
    uint64_t end = ms_now() + 20000;
    while (pid && n < cap) {
        struct pollfd f = {p[0], POLLIN, 0};
        uint64_t t = ms_now();
        if (t >= end || poll(&f, 1, (int)(end - t)) <= 0) { kill(pid, SIGKILL); n = 0; break; }
        ssize_t g = read(p[0], out + n, cap - n);
        if (g <= 0) break;
        n += (size_t)g;
    }
    close(p[0]);
    if (pid) waitpid(pid, NULL, 0);
    return n;
}
