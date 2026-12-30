/* Minimal reference for the benchmark: the same mix from the same flat plan as engine/render.blood,
 * written the plain C way. It is not used by the studio. */
#include <math.h>
#include <string.h>
#include "host.h"
enum { HL = 28, SL = 18, NL = 4, CL = 7, ML = 3, SLOTS = 512 };

static float glide(float *restrict d, const float *restrict s, float a, float b, float k, size_t n) {
    if (fabsf(a - b) <= 1e-6f) { if (b != 0) for (size_t i = 0; i < n; i++) d[i] += s[i] * b; return b; }
    for (size_t i = 0; i < n; i++) { a += (b - a) * k; d[i] += s[i] * a; }
    return a;
}
static float scale(float *d, float a, float b, float k, size_t n) {
    if (fabsf(a - b) <= 1e-6f) { if (b != 1) for (size_t i = 0; i < n; i++) d[i] *= b; return b; }
    for (size_t i = 0; i < n; i++) { a += (b - a) * k; d[i] *= a; }
    return a;
}
static float peak(const float *x, size_t n) { float p = 0; for (size_t i = 0; i < n; i++) p = fmaxf(p, fabsf(x[i])); return p; }
static void sends(const uint64_t *I, const float *F, size_t base, size_t fb, uint64_t first, uint64_t cnt, uint64_t post,
                  size_t n, float k, float *st, float *sc, const float *w) {
    for (uint64_t e = first; e < first + cnt; e++) {
        const uint64_t *q = I + base + e * NL;
        if (q[1] != post) continue;
        float *d = sc + q[0] * 2 * n, *z = st + SLOTS * 4 + q[2] * 2, to = F[fb + e];
        if (z[1] == 0) { z[0] = to; z[1] = 1; }
        float g = z[0];
        z[0] = glide(d, w, g, to, k, n);
        glide(d + n, w + n, g, to, k, n);
    }
}
uint32_t bdawn_ref(const uint64_t *I, size_t in_, const float *F, size_t fn, const float *media, size_t mn,
    const float *input, size_t inn, uint64_t n, uint64_t *T, size_t tn, float *st, size_t stn, float *sc, size_t scn,
    float *w, size_t wn, float *m, size_t mtn, float *hw, size_t hn, float *tap, size_t tapn) {
    (void)in_; (void)fn; (void)tn; (void)stn; (void)scn; (void)wn; (void)mtn;
    memset(hw, 0, hn * 4); memset(tap, 0, tapn * 4);
    uint64_t slots = I[1], on = I[2]; size_t sb = HL + on, nb = sb + slots * SL, cb = nb + I[7] * NL, fb = 4 + slots * 4;
    float k = F[0]; int play = I[3] != 0; uint64_t pos = T[0];
    for (uint64_t s = 0; s < slots; s++) if (I[sb + s * SL]) memset(sc + s * 2 * n, 0, 2 * n * 4); else st[s * 4 + 3] = 0;
    for (uint64_t o = 0; o < on; o++) {
        uint64_t s = I[HL + o]; const uint64_t *r = I + sb + s * SL; const float *f = F + 4 + s * 4; float *z = st + s * 4;
        memcpy(w, sc + s * 2 * n, 2 * n * 4);
        if (r[1] == 0) {
            if (r[3] && r[2] && r[2] * n <= inn) for (size_t i = 0; i < n; i++) w[i] += input[(r[2] - 1) * n + i];
            if (play) for (uint64_t c = r[8]; c < r[8] + r[9]; c++) {
                const uint64_t *q = I + cb + c * CL; uint64_t a = q[0], b = a + q[2];
                if (a >= pos + n || b <= pos) continue;
                uint64_t x = a > pos ? a : pos, y = b < pos + n ? b : pos + n, at = q[1] + x - a;
                uint32_t gb = (uint32_t)q[3]; float g; memcpy(&g, &gb, 4);
                if (at + y - x <= mn) for (uint64_t i = 0; i < y - x; i++) w[x - pos + i] += media[at + i] * g;
            }
            memcpy(w + n, w, n * 4);
        }
        m[s * ML] = fmaxf(peak(w, n), peak(w + n, n));
        if (z[3] == 0) { z[0] = f[0]; z[1] = f[1]; z[2] = f[2]; z[3] = 1; }
        sends(I, F, nb, fb, r[6], r[7], 0, n, k, st, sc, w);
        float g = z[0]; z[0] = scale(w, g, f[0], k, n); scale(w + n, g, f[0], k, n);
        sends(I, F, nb, fb, r[6], r[7], 1, n, k, st, sc, w);
        z[1] = scale(w, z[1], f[1], k, n); z[2] = scale(w + n, z[2], f[2], k, n);
        m[s * ML + 1] = fmaxf(peak(w, n), peak(w + n, n));
        if (r[4]) { float *d = sc + (r[4] - 1) * 2 * n; for (size_t i = 0; i < 2 * n; i++) d[i] += w[i]; }
        if (r[5] && (r[5] + 1) * n <= hn) { float *d = hw + (r[5] - 1) * n; for (size_t i = 0; i < 2 * n; i++) d[i] += w[i]; }
        for (int t = 0; t < 8; t++) if (I[9 + t] == s + 1 && tapn >= (t + 1) * 2 * n) memcpy(tap + t * 2 * n, w, 2 * n * 4);
    }
    if (play) T[0] = pos + n;
    return 0;
}
