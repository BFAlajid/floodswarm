/* Replays storms: a town, a hidden flood for each storm, the weather of every hour, a few crews with ordinary bad luck.
 * How long until the command post knows each flooded street?
 *
 * usage: century <town.raw> <floods.bin> <first seed> <runs> [name=value ...]
 *
 * town.raw: from tools/raw_area.py. The streets of the job first, then every street of the area, because the cars
 * drive on all of them.
 *
 * floods.bin: int storms, -street pieces of the area, hours. Then for each storm: int id, float ground wind m/s,
 * direction it blows to (degrees), hours of light left; for every hour float wind at flying height to the east and to
 * the north, daylight 0 or 1, rain mm; one byte per street piece (1 = under water).
 *
 * GROUPS=<file with one byte per street piece of the job> adds a line per storm: for each group the minutes, on
 * average, until the command post hears of the first flooded street in it, and the share of runs where it did.
 *
 * Prints for each storm: id, flooded pieces, share within reach, flights, share seen twice, broken safety rules, wind,
 * flights a run that came home because a hill cut the signal;
 * counts per 2 minutes of daylight for three clocks: over it, marked by a crew, known to the command post; the share
 * known by the first evening; and the same counts for every street of the town, wet or dry. The clock starts at the
 * first take-off and stands still at night.
 */
#include <stdio.h>
#include <stdlib.h>
#ifndef LUPAD
#define LUPAD "lupad.c"
#endif
#include LUPAD
#ifndef AFTER_RUN /* sim/metro/tale.c writes the story down here */
#define AFTER_RUN
#define BEFORE_ALL
#endif
/* What the makers publish, turned into what a day in the field gives, the same as in src/drones.ts.
 *
 * speed up down | seconds a plan may use | batteries | seconds to change one | to charge one | points a file may hold |
 * seconds a good battery lasts at this speed | fastest through the air | seconds lost at a photo | chargers, each fills
 * one battery after the other | most wind up there | most rain, mm an hour */
static const double kit[2][14] = {{12, 5, 4, 1380, 3, 240, 2520, 0, 2098, 16, 5.8, 1, 11.3, 2.6}, /* DJI Matrice 30T */
                                  {10, 4, 3, 1020, 3, 240, 3480, 110, 1601, 12, 5, 1, 8, .5}}; /* DJI Mini 4 Pro */
static int argc_;
static char **argv_;
static double opt(const char *k, double v) {
    size_t l = strlen(k);
    for (int i = 5; i < argc_; i++)
        if (!strncmp(argv_[i], k, l) && argv_[i][l] == '=') return atof(argv_[i] + l + 1);
    return v;
}
static void rd(void *p, size_t s, size_t n, FILE *f) {
    if (fread(p, s, n, f) != n) exit(3);
}
#ifndef H
#define H 361 /* 12 hours of daylight in steps of 2 minutes */
#endif
#define HOURS 72
static float sky_h[HOURS][4];
static int hours_;
/* seconds of daylight from the start to t, when every hour has its weather */
static double daylight(double t) {
    if (!hours_ || t >= BIG) return t;
    double s = 0;
    int h = 0;
    for (; h < hours_ && (h + 1) * 3600. <= t; h++) s += SKY[h][2] > 0 ? 3600 : 0;
    return h < hours_ && SKY[h][2] > 0 ? s + t - h * 3600. : s;
}
static int bin_(double t) {
    t = daylight(t);
    return t >= (H - 1) * 120 ? H : (int)(t / 120);
}
int main(int argc, char **argv) {
    if (argc < 5) return 2;
    argc_ = argc;
    argv_ = argv;
    BEFORE_ALL
    FILE *f = fopen(argv[1], "rb");
    int h[6];
    if (!f) return 3;
    rd(h, 4, 6, f);
    np = h[0];
    no = h[1];
    ns = h[2];
    static u8 few[MAXS]; /* not used any more */
    rd(PC, 16, np, f);
    rd(PL, 1, np, f);
    rd(PK, 1, np, f);
    rd(MID, 2, GW * GH, f);
    rd(HI, 2, GW * GH, f);
    rd(LO, 2, GW * GH, f);
    rd(OB, 16, no, f);
    rd(SP, 8, ns, f);
    rd(SG, 4, ns, f);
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
    LINK = opt("hills", 1) > 0; /* hills=0: the planner does not know that a hill cuts the signal */
    RAWS = opt("signal", 1) > 0; /* signal=0: and in this replay it does not */
    for (int j = 0; j < 5; j++)
        for (int i = 0; i < 4; i++)
            WT[i][j] = (float)((i > 1 ? 1 : i ? opt("w1", .7) : opt("w0", .3)) * (j < 4 ? 1 : .15));
    double range = opt("range", 2000), film = opt("film", 1), hours = opt("hours", 40), size = opt("size", 120);
    double s0[] = {size,
                   35,
                   120,
                   0,
                   0,
                   opt("airport", 0),
                   h[3],
                   h[4],
                   h[5] + 400,
                   3,
                   opt("block", 250),
                   opt("drive", 5),
                   opt("pack", 420),
                   4,
                   1,
                   15,
                   opt("fresh", .3),
                   opt("quiet", .01),
                   0};
    for (int i = 0; i < G_LAST; i++) G[i] = s0[i];
    for (int i = 0; i < ns; i++) STOP[i] = 1;
    LK[0] = (float)opt("near", LK[0]);
    if (squares() < 0) return 4;
    ready(105);
    if (roads() < 0) return 7;
    BLIND = opt("blind", 0) > 0;
    STAY = opt("stay", 0) > 0;
    TOLD = opt("told", 0) > 0;
    nd = (int)opt("drones", 4);
    double storm_ = opt("storm", 0), mix = opt("mix", 2);
    /* all crews start here, not where they are needed: hallx, hally. More bases: b1x, b1y to b7x, b7y */
    int from = 0;
    nbase = 0;
    for (int b = 0; b < 8; b++) {
        char kx[8] = "b0x", ky[8] = "b0y";
        kx[1] = ky[1] = (char)('0' + b);
        double x = opt(b ? kx : "hallx", 0), y = opt(b ? ky : "hally", 0), best = 1e18;
        if (x <= 0) continue;
        for (int p = 0; p < nr; p++) {
            double l = sq((RC[p][0] + RC[p][2]) / 2 - x) + sq((RC[p][1] + RC[p][3]) / 2 - y);
            if (RK[p] < 4 && l < best) {
                best = l;
                BASE[nbase] = p;
            }
        }
        if (!nbase) from = BASE[0] + 1;
        nbase++;
    }
    if (nbase < 2) nbase = 0;
    f = fopen(argv[2], "rb");
    int n2[3];
    if (!f) return 3;
    rd(n2, 4, 3, f);
    if (n2[1] != -nr || n2[2] > HOURS) return 5;
    static u8 fl[MAXP], group[MAXP];
    int groups = 0;
    if (getenv("GROUPS")) {
        FILE *g = fopen(getenv("GROUPS"), "rb");
        if (!g) return 6;
        rd(group, 1, np, g);
        fclose(g);
        for (int p = 0; p < np; p++)
            if (group[p] > groups) groups = group[p];
    }
    long first = atol(argv[3]), runs = atol(argv[4]);
    for (int s = 0; s < n2[0]; s++) {
        int id;
        float w[3];
        rd(&id, 4, 1, f);
        rd(w, 4, 3, f);
        rd(sky_h, 16, n2[2], f);
        rd(WP, 1, nr, f);
        memset(fl, 0, sizeof fl);
        for (int p = 0; p < nr; p++)
            if (RO[p] >= 0) fl[RO[p]] = WP[p];
        if (storm_ > 0 && id != (int)storm_) continue;
        double fixed = opt("wind", -1), wind = fixed >= 0 ? fixed : 1.4 * w[0], a = w[1] * 3.14159265 / 180, c = 1,
               si = 0;
        for (int i = 0; i < 1024; i++) {
            double t = c - si * a / 1024;
            si += c * a / 1024;
            c = t;
        }
        {
            double l = hyp(c, si);
            c /= l;
            si /= l;
        }
        /* wind=<m/s>: the same wind up there all day, and no night */
        hours_ = fixed >= 0 ? 0 : n2[2];
        memcpy(SKY, sky_h, sizeof(float) * 4 * (size_t)n2[2]);
        for (int h = 0; h < n2[2]; h++)
            for (int i = 0; i < 2; i++) SKY[h][i] *= (float)opt("calm", 1); /* calm=.7: 30% less wind than the record */
        for (int q = 0; q < nq; q++) {
            WET[q] = 0;
            WV[q] = 0;
        }
        int all = 0, near = 0;
        for (int p = 0; p < np; p++)
            if (fl[p] && PK[p] < 4) {
                all++;
                int q = PQ[p];
                if (q >= 0) {
                    WET[q] = 1;
                    WV[q] += 1;
                    near += !WHY[q];
                }
            }
        static double hist[4][H + 1];
        memset(hist, 0, sizeof hist);
        static double gs[256], gn[256];
        memset(gs, 0, sizeof gs);
        memset(gn, 0, sizeof gn);
        double known = 0, idle[3] = {0}, air = 0, cut = 0, fly = 0, twice = 0, sqs = 0, bad = 0, dusk = 0, quiet = 0;
        while (hours_ && dusk < hours_ && SKY[(int)dusk][2] > 0) dusk++;
        /* debris: the share of the streets that trees and poles close as well. badspot: the share of the take-off spots
         * that turn out to be of no use. Drawn anew for every run.
         * wetspot: take-off spots beside a flooded street are of no use. 1: a crew finds out when it stands there,
         * 2: everybody knows from the start */
        static u8 water[MAXP];
        double debris = opt("debris", 0), badspot = opt("badspot", 0), wetspot = opt("wetspot", 0);
        memcpy(water, WP, (size_t)nr);
        int in_water = 0;
        if (wetspot > 0)
            for (int i = 0; i < ns; i++) {
                int w = SR[i] >= 0 && water[SR[i]];
                in_water += w;
                if (wetspot > 1)
                    STOP[i] = !w;
                else
                    BADSPOT[i] = (u8)w;
            }
        if (wetspot > 0 && opt("info", 0) > 0)
            fprintf(stderr, "%d of %d take-off spots stand in the water\n", in_water, ns);
        for (long r = 0; r < runs; r++) {
            if (debris > 0 || badspot > 0) {
                u64 z = (u64)(first + r) * 0x9E3779B97F4A7C15ull + 12345;
#define DRAW ((z = z * 6364136223846793005ull + 1442695040888963407ull), (double)(z >> 40) / 16777216.)
                for (int p = 0; p < nr; p++) WP[p] = water[p] || (RK[p] < 4 && DRAW < debris);
                for (int i = 0; i < ns; i++)
                    BADSPOT[i] = DRAW < badspot || (wetspot == 1 && SR[i] >= 0 && water[SR[i]]);
            }
            G[G_WX] = wind * si;
            G[G_WY] = wind * c;
            for (int k = 0; k < nd; k++) {
                int m = mix > 1 ? k & 1 : mix > 0;
                const double *q = kit[m];
                double row[D_LAST] = {q[0],
                                      q[1],
                                      q[2],
                                      opt(m ? "use1" : "use0", q[3]) * (hours_ ? 1 : 1 - .015 * wind),
                                      range,
                                      95 + 10 * (k % 3),
                                      film > 0 ? 0 : q[10],
                                      opt(m ? "b1" : "b0", q[4]),
                                      q[5],
                                      q[6],
                                      -1,
                                      0,
                                      q[7],
                                      q[8],
                                      q[9],
                                      film > 0,
                                      opt(m ? "h1" : "h0", q[11]),
                                      opt(m ? "wind1" : "wind0", q[12]),
                                      opt(m ? "rain1" : "rain0", q[13])};
                for (int i = 0; i < D_LAST; i++) D[k][i] = row[i];
            }
            double set[M_LAST] = {(double)(first + r),
                                  hours,
                                  opt("mode", 0),
                                  opt("sync", .7),
                                  opt("lose", .02),
                                  1.5,
                                  .06,
                                  .05,
                                  .02,
                                  opt("late", 0),
                                  opt("live", .9),
                                  film,
                                  opt("call", 90),
                                  opt("out", 30),
                                  opt("learn", 1),
                                  opt("find", 15),
                                  .012,
                                  from,
                                  hours_,
                                  opt("early", 0)};
            for (int i = 0; i < M_LAST; i++) M[i] = set[i];
            simulate();
            AFTER_RUN
            fly += OUT[O_FLIGHTS];
            for (int i = 0; i < 3; i++) idle[i] += IDLE[i];
            air += OUT[O_AIR];
            cut += OUT[O_CUT];
            twice += OUT[O_TWICE];
            sqs += OUT[O_SQUARES];
            bad += OUT[O_BADAIR] + OUT[O_BADLOW] + OUT[O_BADTOWER] + OUT[O_FLAT] + OUT[O_BADLINK];
            quiet += OUT[O_NOLINK];
            if (groups) {
                double t[256];
                for (int i = 0; i < 256; i++) t[i] = BIG;
                for (int p = 0; p < np; p++)
                    if (fl[p] && PK[p] < 4 && PQ[p] >= 0) t[group[p]] = mind(t[group[p]], HEARD[PQ[p]]);
                for (int i = 1; i <= groups; i++)
                    if (t[i] < (H - 1) * 120) {
                        gs[i] += t[i] / 60;
                        gn[i]++;
                    }
            }
            for (int q = 0; q < nq; q++)
                if (!WHY[q]) {
                    hist[3][bin_(HEARD[q])] += QN[q];
                    if (!WET[q]) continue;
                    if (HEARD[q] < dusk * 3600) known += WV[q];
                    hist[0][bin_(PASSED[q])] += WV[q];
                    hist[1][bin_(SEENAT[q])] += WV[q];
                    hist[2][bin_(HEARD[q])] += WV[q];
                }
        }
        printf("%d,%d,%.4f,%.2f,%.4f,%.0f,%.0f,%.3f", id, all, all ? (double)near / all : 0, fly / runs,
               sqs > 0 ? twice / sqs : 0, bad, wind, quiet / runs);
        for (int k = 0; k < 3; k++)
            for (int i = 0; i <= H; i++) printf(",%.0f", hist[k][i]);
        printf(",%.4f", hours_ && near ? known / runs / near : -1);
        for (int i = 0; i <= H; i++) printf(",%.0f", hist[3][i]);
        printf("\n");
        if (opt("info", 0) > 0)
            fprintf(stderr,
                    "%d squares. A run: %.0f minutes in the air, %.0f driving, %.0f waiting for a battery or the "
                    "weather, %.1f spots given up, %.0f%% of the flights cut short\n",
                    nq, air / runs / 60, idle[0] / runs / 60, idle[1] / runs / 60, idle[2] / runs,
                    100 * cut / maxd(1, fly));
        for (int i = 1; i <= groups; i++)
            fprintf(stderr, "G %d %d %.1f %.3f\n", id, i, gn[i] ? gs[i] / gn[i] : -1, gn[i] / runs);
        fflush(stdout);
    }
    return 0;
}
