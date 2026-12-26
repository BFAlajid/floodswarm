/* Flies many whole missions with random fleets, weather and bad luck. Every way of working gets the same luck.
 *
 * usage: batch <area.raw> <first seed> <missions> [name=value ...]
 *
 * Prints one CSV row per mission and way of working.
 */
#include <stdio.h>
#include <stdlib.h>
#include "lupad.c"
static const double flood[4][5] = {
    {.3, .3, .3, .3, .045}, {.7, .7, .7, .7, .105}, {1, 1, 1, 1, .15}, {1, 1, 1, 1, .15}};
/* What an office really owns. With film=0 every drone but the home-made one stops at each photo: speed / 2.5 + 1
 * seconds.
 *
 * speed up down | seconds a plan may use | batteries | seconds to change one | to charge one | points a file may hold |
 * seconds a good battery lasts at this speed | fastest through the air | chargers | most wind up there | most rain */
static const double kit[6][13] = {{12, 5, 4, 1380, 3, 240, 2520, 0, 2098, 16, 1, 11.3, 2.6}, /* DJI Matrice 30T */
                                  {12, 5, 4, 1680, 3, 240, 3600, 0, 2539, 16, 1, 11.3, .5}, /* DJI Matrice 4T */
                                  {12, 5, 4, 1500, 3, 240, 4200, 0, 2318, 16, 1, 11.3, .5}, /* DJI Mavic 3 Enterprise */
                                  {10, 4, 3, 1020, 3, 240, 3480, 110, 1601, 12, 1, 8, .5}, /* DJI Mini 4 Pro */
                                  {12, 5, 4, 1500, 3, 300, 3600, 0, 2263, 16, 1, 11.3, 2.6}, /* DJI Matrice 350 */
                                  /* a home-made ArduPilot quad */
                                  {9, 3, 2, 840, 2, 300, 3600, 0, 1270, 11, 1, 7, .5}};
static int opt(int n, char **v, const char *k, double *out) {
    size_t l = strlen(k);
    for (int i = 4; i < n; i++)
        if (!strncmp(v[i], k, l) && v[i][l] == '=') {
            *out = atof(v[i] + l + 1);
            return 1;
        }
    return 0;
}
static void rd(void *p, size_t s, size_t n, FILE *f) {
    if (fread(p, s, n, f) != n) exit(3);
}
int main(int argc, char **argv) {
    if (argc < 4) return 2;
    FILE *f = fopen(argv[1], "rb");
    int h[6];
    if (!f) return 3;
    rd(h, 4, 6, f);
    np = h[0];
    no = h[1];
    ns = h[2];
    rd(PC, 16, np, f);
    rd(PL, 1, np, f);
    rd(PK, 1, np, f);
    rd(MID, 2, GW * GH, f);
    rd(HI, 2, GW * GH, f);
    rd(LO, 2, GW * GH, f);
    rd(OB, 16, no, f);
    rd(SP, 8, ns, f);
    rd(SG, 4, ns, f);
    static u8 few[MAXS]; /* not used any more */
    rd(few, 1, ns, f);
    rd(&nr, 4, 1, f);
    rd(RC, 16, nr, f);
    rd(RK, 1, nr, f);
    rd(RO, 4, nr, f);
    rd(&nw, 4, 1, f);
    rd(WR, 24, nw, f);
    rd(FINE, 2, FW * FH, f);
    rd(RAW, 2, RW * RH, f);
    fclose(f);
    LINK = 1;
    RAWS = 1;
    for (int i = 0; i < 4; i++)
        for (int j = 0; j < 5; j++) WT[i][j] = (float)flood[i][j];
    double size = 0, fresh = .3, block = 250, film = 1, v, fix = -1, frange = -1, fsync = -1, flose = -1, base = -1,
           modes = 4, moves = 1, hours = 4;
    opt(argc, argv, "film", &film);
    opt(argc, argv, "size", &size);
    opt(argc, argv, "fresh", &fresh);
    opt(argc, argv, "block", &block);
    opt(argc, argv, "drones", &fix);
    opt(argc, argv, "range", &frange);
    opt(argc, argv, "sync", &fsync);
    opt(argc, argv, "lose", &flose);
    opt(argc, argv, "base", &base);
    opt(argc, argv, "modes", &modes);
    opt(argc, argv, "moves", &moves);
    opt(argc, argv, "hours", &hours);
    (void)v;
    double live = .9, call = 90, learn = 1, airport = 0; /* airport=1: with leave to fly near it */
    opt(argc, argv, "live", &live);
    opt(argc, argv, "call", &call);
    opt(argc, argv, "learn", &learn);
    opt(argc, argv, "airport", &airport);
    if (size <= 0) size = film > 0 ? 120 : 100;
    double s0[] = {size, 35, 120, 0, 0, airport, h[3], h[4], h[5] + 400, 3, block, 5, 420, 4, moves, 15, fresh, .01, 0};
    for (int i = 0; i < G_LAST; i++) G[i] = s0[i];
    squares();
    ready(105);
    if (roads() < 0) return 4;
    static int ok[MAXS];
    int nok = 0;
    for (int i = 0; i < ns; i++)
        if (spot_ok[i]) ok[nok++] = i;
    long first = atol(argv[2]), n = atol(argv[3]);
    for (long m = 0; m < n; m++) {
        double r[40];
        rs = (u64)(first + m) * 0x9E3779B97F4A7C15ull + 5;
        for (int i = 0; i < 40; i++) r[i] = rnd();
        /* in four of ten operations the weather changes by the hour and the night falls */
        nd = fix > 0 ? (int)fix : 1 + (int)(r[0] * 12);
        double range = frange > 0   ? frange
                       : r[1] < .4  ? 500
                       : r[1] < .6  ? 1000
                       : r[1] < .85 ? 2000
                                    : 4000,
               wind = r[2] * 8, dir = r[3] * 6.2831853;
        int hourly = r[38] < .4, leaves = 6 + (int)(r[39] * 10);
        double sync = fsync >= 0   ? fsync
                      : r[4] < .15 ? 0
                      : r[4] < .3  ? 1
                                   : r[5],
               lose = flose >= 0  ? flose
                      : r[6] < .5 ? 0
                                  : .08 * r[7];
        int home = ok[(int)(r[8] * nok)], mixed = r[9] < .4, type = (int)(r[10] * 6);
        double late = r[11] < .5 ? 0 : 1800 * r[12];
        /* crude sine and cosine, enough to point the wind */
        double c = 1, si = 0;
        {
            double a = dir / 1024;
            for (int i = 0; i < 1024; i++) {
                double t = c - si * a;
                si += c * a;
                c = t;
            }
            double l = hyp(c, si);
            c /= l;
            si /= l;
        }
        for (int i = 0; i < ns; i++) STOP[i] = 1;
        for (int mode = 0; mode < (int)modes; mode++) {
            /* the same made-up flood for every way of working */
            storm((int)((first + m) % 1000000007));
            G[G_WX] = wind * c;
            G[G_WY] = wind * si;
            if (hourly)
                for (int i = 0; i < 24; i++) {
                    double w = wind * (.6 + 1.2 * rnd());
                    int o = (leaves + i) % 24;
                    SKY[i][0] = (float)(w * c);
                    SKY[i][1] = (float)(w * si);
                    SKY[i][2] = o >= 6 && o < 17;
                    SKY[i][3] = rnd() < .15 ? (float)(3 * rnd()) : 0;
                }
            for (int k = 0; k < nd; k++) {
                const double *q = kit[mixed ? (int)(r[13 + k] * 6) : type], use = q[3] * (hourly ? 1 : 1 - .015 * wind);
                double row[D_LAST] = {q[0],
                                      q[1],
                                      q[2],
                                      use,
                                      range,
                                      95 + 10 * (k % 3),
                                      film <= 0 && q != kit[5] ? q[0] / 2.5 + 1 : 0,
                                      q[4],
                                      q[5],
                                      q[6],
                                      base >= 0 || (r[25] < .5 && base != -2) ? home : ok[(int)(r[26 + k] * nok)],
                                      0,
                                      q[7],
                                      q[8],
                                      q[9],
                                      film > 0,
                                      q[10],
                                      q[11],
                                      q[12]};
                for (int i = 0; i < D_LAST; i++) D[k][i] = row[i];
            }
            double set[M_LAST] = {(double)(first + m),
                                  hours,
                                  mode,
                                  sync,
                                  lose,
                                  1.5,
                                  .06,
                                  .05,
                                  .02,
                                  late,
                                  live,
                                  film,
                                  call,
                                  30,
                                  learn,
                                  15,
                                  .012,
                                  0,
                                  hourly ? 24 : 0};
            for (int i = 0; i < M_LAST; i++) M[i] = set[i];
            simulate();
            printf("%ld,%d,%d,%.0f,%.1f,%.2f,%.3f,%d", first + m, mode, nd, range, wind, sync, lose, mixed ? 9 : type);
            for (int i = 6; i <= 48; i += 6) printf(",%.4f", KNOWN[i]);
            for (int i = 12; i <= 48; i += 12) printf(",%.4f", POST[i]);
            for (int i = 0; i < O_LAST; i++) printf(",%.6g", OUT[i]);
            printf("\n");
        }
    }
    return 0;
}
