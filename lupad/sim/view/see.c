/* What a camera that looks straight down really sees of the streets between houses.
 *
 * roofs: height of the house over every half metre of ground, in tenths of a metre, 0 where there is none.
 * For every moment of a flight and every point of a street inside the picture, a straight line runs from the street up to the camera. A roof that reaches above the line hides the point. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static int clear_line(const uint8_t *roof, int W, int H, float k, float px, float py, float cx, float cy, float h, float eye, float top) {
    float dx = cx - px, dy = cy - py, d = sqrtf(dx * dx + dy * dy);
    if (d < .01f) return 1;
    float up = (h - eye) / d, far = (top - eye) / up; /* above the highest roof nothing can be in the way */
    if (far > d) far = d;
    float ux = dx / d, uy = dy / d, s = k * .5f;
    for (float r = s; r < far; r += s) {
        int i = (int)((px + ux * r) / k), j = (int)((py + uy * r) / k);
        if (i < 0 || j < 0 || i >= W || j >= H) return 1;
        uint8_t z = roof[(size_t)j * W + i];
        if (z && z * .1f > eye + up * r) return 0;
    }
    return 1;
}

/* track: n x 5 (seconds, x, y, height above the ground, heading in radians from x). pts: m x 2, points on streets.
 * long_, short_: half the picture's sides per metre of height. The long side lies across the direction of flight.
 * out: m x 3: seconds in the picture, seconds really visible, flattest tangent (metres aside per metre of height) at which it was visible */
void look(const uint8_t *roof, int W, int H, float k, const float *track, int n, const float *pts, int m, float long_, float short_, float eye, float top, float *out) {
    const float C = 20;
    int gw = (int)(W * k / C) + 1, gh = (int)(H * k / C) + 1;
    int *first = malloc(sizeof(int) * (size_t)gw * gh), *next = malloc(sizeof(int) * m);
    memset(first, -1, sizeof(int) * (size_t)gw * gh);
    for (int i = 0; i < m; i++) {
        int a = (int)(pts[2 * i] / C), b = (int)(pts[2 * i + 1] / C);
        next[i] = -1;
        out[3 * i] = out[3 * i + 1] = 0;
        out[3 * i + 2] = 9;
        if (a < 0 || b < 0 || a >= gw || b >= gh) continue;
        next[i] = first[b * gw + a];
        first[b * gw + a] = i;
    }
    for (int q = 1; q < n; q++) {
        const float *t = track + 5 * q;
        float dt = t[0] - t[-5], h = t[3], R = h * sqrtf(long_ * long_ + short_ * short_), c = cosf(t[4]), s = sinf(t[4]);
        if (h < 20 || dt <= 0) continue;
        for (int b = (int)((t[2] - R) / C); b <= (int)((t[2] + R) / C); b++)
            for (int a = (int)((t[1] - R) / C); a <= (int)((t[1] + R) / C); a++) {
                if (a < 0 || b < 0 || a >= gw || b >= gh) continue;
                for (int i = first[b * gw + a]; i >= 0; i = next[i]) {
                    float x = pts[2 * i] - t[1], y = pts[2 * i + 1] - t[2], on = x * c + y * s, side = -x * s + y * c;
                    if (fabsf(on) > short_ * h || fabsf(side) > long_ * h) continue;
                    out[3 * i] += dt;
                    if (!clear_line(roof, W, H, k, pts[2 * i], pts[2 * i + 1], t[1], t[2], h, eye, top)) continue;
                    out[3 * i + 1] += dt;
                    float g = sqrtf(x * x + y * y) / h;
                    if (g < out[3 * i + 2]) out[3 * i + 2] = g;
                }
            }
    }
    free(first);
    free(next);
}
