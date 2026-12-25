/* Water on the ground, hour by hour: rain falls on every 30 m square and runs downhill (local inertial flow, Bates et
   al. 2010). usage: flood <box 0|1> <rain.txt: mm per hour, one number per line> <out.bin> [rain factor] [loss mm/h]
   [first loss mm] [n] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#define G 9.81f
static float *rd(const char *p, long n) {
    float *a = malloc(n * 4);
    FILE *f = fopen(p, "rb");
    if (!f || fread(a, 4, n, f) != (size_t)n) exit(1);
    fclose(f);
    return a;
}
static unsigned char *rb(const char *p, long n) {
    unsigned char *a = malloc(n);
    FILE *f = fopen(p, "rb");
    if (!f || fread(a, 1, n, f) != (size_t)n) exit(1);
    fclose(f);
    return a;
}
static inline float p73(float h) {
    union {
        float f;
        int i;
    } u = {h};
    u.i = u.i / 3 + 709921077;
    float y = u.f;
    y = y - (y * y * y - h) / (3 * y * y);
    return h * h * y;
}
int main(int c, char **v) {
    int W0, H0;
    FILE *f = fopen("size.txt", "r");
    if (fscanf(f, "%d %d", &W0, &H0) != 2) return 1;
    fclose(f);
    long N0 = (long)W0 * H0;
    float *g0 = rd("g.raw", N0);
    unsigned char *ch0 = rb("chan.raw", N0), *sea0 = rb("sea.raw", N0), *up0 = rb("up.raw", N0);
    int b = atoi(v[1]);
    double fac = c > 4 ? atof(v[4]) : 1, loss = c > 5 ? atof(v[5]) : 3, first = c > 6 ? atof(v[6]) : 15,
           nm = c > 7 ? atof(v[7]) : .06;
    float rain[400];
    int nh = 0;
    f = fopen(v[2], "r");
    while (nh < 400 && fscanf(f, "%f", rain + nh) == 1) nh++;
    fclose(f);
    int a0 = W0, a1 = 0, b0 = H0, b1 = 0;
    for (long i = 0; i < N0; i++)
        if (up0[i] >> b & 1) {
            int x = i % W0, y = i / W0;
            if (x < a0) a0 = x;
            if (x > a1) a1 = x;
            if (y < b0) b0 = y;
            if (y > b1) b1 = y;
        }
    a0 -= 4;
    b0 -= 4;
    a1 += 4;
    b1 += 4;
    int W = a1 - a0 + 1, H = b1 - b0 + 1;
    long N = (long)W * H;
    W = (W + 7) & ~7;
    N = (long)W * H;
    float *z = aligned_alloc(64, N * 4), *h = aligned_alloc(64, N * 4), *e = aligned_alloc(64, N * 4),
          *qx = aligned_alloc(64, N * 4), *qy = aligned_alloc(64, N * 4), *n2 = aligned_alloc(64, N * 4),
          *mx = aligned_alloc(64, N * 4), *wet = aligned_alloc(64, N * 4), *px = aligned_alloc(64, N * 4),
          *py = aligned_alloc(64, N * 4);
    unsigned char *sea = calloc(N, 1), *act = calloc(N, 1);
    int *s0 = malloc(H * 4), *s1 = malloc(H * 4);
    long na = 0;
    for (int y = 0; y < H; y++) {
        s0[y] = W;
        s1[y] = 0;
        for (int x = 0; x < W; x++) {
            long i = (long)y * W + x;
            int X = x + a0, Y = y + b0;
            int ok = X >= 0 && Y >= 0 && X < W0 && Y < H0;
            long j = ok ? (long)Y * W0 + X : 0;
            sea[i] = ok ? sea0[j] : 0;
            act[i] = ok && (up0[j] >> b & 1);
            z[i] = ok ? (sea[i] ? -3 : act[i] ? g0[j] : 9999) : 9999;
            float nn = ok && ch0[j] == 3 ? .035f : ok && ch0[j] == 2 ? .045f : (float)nm;
            n2[i] = nn * nn;
            h[i] = sea[i] ? 3.3f : 0;
            qx[i] = qy[i] = px[i] = py[i] = mx[i] = 0;
            wet[i] = act[i];
            na += act[i];
            if (act[i]) {
                if (x - 1 < s0[y]) s0[y] = x - 1;
                if (x + 2 > s1[y]) s1[y] = x + 2;
            }
        }
    }
    for (int y = 0; y < H; y++) {
        if (s0[y] < 1) s0[y] = 1;
        if (s1[y] > W - 1) s1[y] = W - 1;
    }
    /* rows also need the spans of the row above and below for the flow between rows */
    int *t0 = malloc(H * 4), *t1 = malloc(H * 4);
    for (int y = 0; y < H; y++) {
        t0[y] = s0[y];
        t1[y] = s1[y];
        for (int d = -1; d <= 1; d += 2)
            if (y + d >= 0 && y + d < H) {
                if (s0[y + d] < t0[y]) t0[y] = s0[y + d];
                if (s1[y + d] > t1[y]) t1[y] = s1[y + d];
            }
    }
    fprintf(stderr, "box %d: %d x %d, %ld land squares, %d hours\n", b, W, H, na, nh);
    FILE *o = fopen(v[3], "wb");
    int hd[6] = {W, H, a0, b0, nh, 0};
    fwrite(hd, 4, 6, o);
    double t = 0, end = nh * 3600.0, soak = first / 1000;
    float hmax = .5f;
    long steps = 0;
    int hour = 0;
    clock_t c0 = clock();
    double fell = 0;
    unsigned short *w16 = malloc(N * 2);
    double qpeak = 0;
    float in_soak = 0;
    while (t < end) {
        float dt = .7f * 30 / sqrtf(G * (hmax < 6 ? hmax : 6));
        if (dt > 12) dt = 12;
        int hr = (int)(t / 3600);
        if (t + dt > (hr + 1) * 3600.0) dt = (float)((hr + 1) * 3600.0 - t);
        if (dt < .01f) dt = .01f;
        double r = rain[hr] * fac / 3.6e6 * dt;
        if (in_soak < soak) {
            double k = soak - in_soak < r ? soak - in_soak : r;
            in_soak += k;
            r -= k;
        }
        double ls = loss / 3.6e6 * dt;
        double net = r > ls ? r - ls : 0;
        float add = (float)net, pond = (float)(r > ls ? 0 : (ls - r) * .5);
        fell += net;
#define ROWS for (int y = 1; y < H - 1; y++)
        ROWS {
            float *restrict E = e + (long)y * W;
            const float *restrict Z = z + (long)y * W, *restrict A = h + (long)y * W;
            for (int x = t0[y]; x < t1[y]; x++) E[x] = Z[x] + A[x];
        }
        const float th = .85f, dx = 30;
        ROWS {
            long k = (long)y * W;
            const float *restrict E = e + k, *restrict Z = z + k, *restrict n = n2 + k;
            float *restrict q = qx + k;
            float *restrict p = px + k; /* flow to the east */
            for (int x = s0[y]; x < s1[y] - 1; x++) {
                float hi = E[x] > E[x + 1] ? E[x] : E[x + 1], zz = Z[x] > Z[x + 1] ? Z[x] : Z[x + 1], hf = hi - zz,
                      a = hf > .002f ? hf : .002f;
                a = a < 6 ? a : 6;
                float qb = th * q[x] + (1 - th) * .5f * (q[x - 1] + q[x + 1]);
                float m = n[x] > n[x + 1] ? n[x + 1] : n[x];
                if (a < .1f) m = .01f;
                float u = (qb - G * a * dt * (E[x + 1] - E[x]) / dx) / (1 + G * dt * m * fabsf(q[x]) / p73(a));
                float cap = a * sqrtf(G * a);
                u = u > cap ? cap : u < -cap ? -cap : u;
                p[x] = hf > .002f ? u : 0;
            }
        }
        for (int y = 1; y < H - 2; y++) {
            long k = (long)y * W;
            const float *restrict E = e + k, *restrict F = E + W, *restrict Z = z + k, *restrict Y = Z + W,
                                  *restrict n = n2 + k;
            const float *restrict q = qy + k, *restrict qa = qy + k - W, *restrict qc = qy + k + W;
            float *restrict p = py + k; /* flow to the south */
            for (int x = t0[y]; x < t1[y]; x++) {
                float hi = E[x] > F[x] ? E[x] : F[x], zz = Z[x] > Y[x] ? Z[x] : Y[x], hf = hi - zz,
                      a = hf > .002f ? hf : .002f;
                a = a < 6 ? a : 6;
                float qb = th * q[x] + (1 - th) * .5f * (qa[x] + qc[x]);
                float m = n[x] > n[x + W] ? n[x + W] : n[x];
                if (a < .1f) m = .01f;
                float u = (qb - G * a * dt * (F[x] - E[x]) / dx) / (1 + G * dt * m * fabsf(q[x]) / p73(a));
                float cap = a * sqrtf(G * a);
                u = u > cap ? cap : u < -cap ? -cap : u;
                p[x] = hf > .002f ? u : 0;
            }
        }
        {
            float *s = qx;
            qx = px;
            px = s;
            s = qy;
            qy = py;
            py = s;
        }
        /* no square may give away more water than it holds */
        ROWS {
            long k = (long)y * W;
            const float *restrict A = h + k, *restrict q = qx + k, *restrict u = qy + k, *restrict ua = qy + k - W;
            float *restrict m = e + k;
            float s = dt / dx;
            for (int x = s0[y]; x < s1[y]; x++) {
                float o = (q[x] > 0 ? q[x] : 0) + (q[x - 1] < 0 ? -q[x - 1] : 0) + (u[x] > 0 ? u[x] : 0) +
                          (ua[x] < 0 ? -ua[x] : 0);
                float give = o * s;
                m[x] = give > A[x] ? A[x] / give : 1;
            }
        }
        ROWS {
            long k = (long)y * W;
            float *restrict q = qx + k;
            const float *restrict m = e + k;
            for (int x = s0[y]; x < s1[y] - 1; x++) q[x] *= q[x] > 0 ? m[x] : m[x + 1];
        }
        for (int y = 1; y < H - 2; y++) {
            long k = (long)y * W;
            float *restrict q = qy + k;
            const float *restrict m = e + k, *restrict mb = e + k + W;
            for (int x = s0[y] < s0[y + 1] ? s0[y] : s0[y + 1]; x < (s1[y] > s1[y + 1] ? s1[y] : s1[y + 1]); x++)
                q[x] *= q[x] > 0 ? (x >= s0[y] && x < s1[y] ? m[x] : 1) : (x >= s0[y + 1] && x < s1[y + 1] ? mb[x] : 1);
        }
        float hm = .3f;
        ROWS {
            long k = (long)y * W;
            float *restrict A = h + k, *restrict B = mx + k;
            const float *restrict q = qx + k, *restrict u = qy + k, *restrict ua = qy + k - W, *restrict w = wet + k;
            float s = dt / dx, big = 0;
#pragma GCC ivdep
            for (int x = s0[y]; x < s1[y]; x++) {
                float a = A[x] + w[x] * ((q[x - 1] - q[x] + ua[x] - u[x]) * s + add);
                a = a > pond ? a - w[x] * pond : w[x] > 0 ? 0 : a;
                a = a > 0 ? a : 0;
                A[x] = a;
                float y2 = w[x] * a;
                B[x] = B[x] > y2 ? B[x] : y2;
                big = big > y2 ? big : y2;
            }
            if (big > hm) hm = big;
        }
        hmax = hm;
        t += dt;
        steps++;
        if (t >= (hour + 1) * 3600.0 - 1e-3) {
            for (long i = 0; i < N; i++) {
                float a = act[i] ? h[i] * 100 : 0;
                w16[i] = a > 65000 ? 65000 : (unsigned short)(a + .5f);
            }
            fwrite(w16, 2, N, o);
            hour++;
            if (!(hmax < 100)) {
                fprintf(stderr, "blew up at hour %d\n", hour);
                return 2;
            }
        }
        if (steps > 3000000) return 3;
    }
    for (long i = 0; i < N; i++) {
        float a = act[i] ? mx[i] * 100 : 0;
        w16[i] = a > 65000 ? 65000 : (unsigned short)(a + .5f);
    }
    fwrite(w16, 2, N, o);
    fclose(o);
    double left = 0;
    for (long i = 0; i < N; i++)
        if (act[i]) left += h[i];
    (void)qpeak;
    fprintf(stderr, "%ld steps, %.0f s, net rain %.0f mm, left on the ground %.0f mm, deepest %.1f m\n", steps,
            (double)(clock() - c0) / CLOCKS_PER_SEC, fell * 1000, left / na * 1000, hmax);
    return 0;
}
