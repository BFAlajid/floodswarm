/* Lupad planning core.
 *
 * One C source with no library calls. It builds to WebAssembly for the app and to native code for the big test runs,
 * so the code that plans a real flight is the code that was tested.
 *
 * What it does
 *   ready()      heights, blocked squares and blocks, after the caller fills in the area, the squares and the settings
 *   plan_next()  the best next flight for one drone, from where its crew is, or from a better take-off spot nearby
 *   path()       that flight as 3D points: photo squares, detours round towers, steps that follow the ground
 *   simulate()   a whole mission with bad luck: wind, tired batteries, lost drones, crews who cannot reach each other
 *
 * Units: metres, seconds, metres per second. x is east and y is north inside the area box. z is height above sea level.
 */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef unsigned long long u64;
#ifdef __wasm__
#define API __attribute__((visibility("default")))
void *memset(void *d, int c, __SIZE_TYPE__ n) {
    u8 *p = d;
    while (n--) *p++ = (u8)c;
    return d;
}
void *memcpy(void *d, const void *s, __SIZE_TYPE__ n) {
    u8 *p = d;
    const u8 *q = s;
    while (n--) *p++ = *q++;
    return d;
}
#else
#define API
#include <string.h>
#endif

/* How much fits in. METRO: all of Metro Cebu as one map, only for the replays in sim/metro */
#ifdef METRO
#define GW 690
#define GH 640
#define MAXP 170000
#define MAXQ 45000
#define MAXO 6000
#define MAXWR 8000
#define MAXS 2400
#define MAXSH 6000
#define MAXD 60
#define MAXB 20000
#define MAXT 700
#define MAXN 9000000
#define MAXE 1600000
#define MAXNOT 8000
typedef u64 bits;
#else
#define GW 120 /* ground height grid, 100 m */
#define GH 140
#define MAXP 60000 /* street pieces */
#define MAXQ 24000 /* squares to photograph */
#define MAXO 1600 /* obstacles */
#define MAXWR 2000 /* spans of power lines */
#define MAXS 480 /* take-off spots */
#define MAXSH 1200 /* stretches of wire that nothing may cross */
#define MAXD 12 /* drones */
#define MAXB 1200 /* blocks of squares */
#define MAXT 300 /* cells across, for the smallest square */
#define MAXN 3200000 /* squares near a spot, all spots together */
#define MAXE 500000 /* joints between street pieces */
#define MAXNOT 1000
typedef u32 bits;
#endif
/* A replay that tells its story defines these before it includes this file: sim/metro/tale.c */
#ifndef ON_DRIVE
#define ON_DRIVE(crew, time, piece)
#define ON_WATER(crew, time, piece)
#define ON_FLIGHT(crew, start, seconds, lost, cut, last)
#define ON_SPOT(crew, time, spot, ok)
#endif
/* metres: the longer side of the map, and bins of 50 m along it */
#define SIDE ((GW > GH ? GW : GH) * 100)
#define BINS50 (SIDE / 50 + 1)
/* metres: a span counts as hanging between the tops of two towers of this height. Almost none has its height on the map
 */
#define WIRE 50
#define MAXR 420 /* squares in one flight */
#define MAXW 2600 /* points in one flight path */
#define BIG 1e9

/* ---------- filled in by the caller ---------- */
/* G_WX, G_WY: the wind at flying height. G_FRESH, G_QUIET: see away_for. G_LATEST: seconds until the last take-off
 * before dark or before the wind gets too strong, 0 for no limit */
enum {
    G_SIZE,
    G_CLEAR,
    G_MAXAGL,
    G_WX,
    G_WY,
    G_AIRPORT,
    G_AX,
    G_AY,
    G_AR,
    G_TURN,
    G_BLOCK,
    G_DRIVE,
    G_PACK,
    G_REVIEW,
    G_MOVES,
    G_STEEP,
    G_FRESH,
    G_QUIET,
    G_LATEST,
    G_LAST
};
/* D_SPEED: over the ground. D_AIR: fastest through the air, which limits it against the wind. D_USE: seconds we plan
 * with. D_FULL: seconds a good battery lasts. D_CAP: most points one flight may hold, a limit of some flight apps.
 * D_FILM: the camera films all the way, so the file needs a point only where the path bends or climbs. D_CHARGE:
 * seconds to charge one battery, D_HUBS: chargers in the car, each of which takes one battery after the other. D_WIND,
 * D_RAIN: the most wind up there and the most rain it flies in */
enum {
    D_SPEED,
    D_UP,
    D_DOWN,
    D_USE,
    D_RANGE,
    D_AGL,
    D_STOP,
    D_BATT,
    D_SWAP,
    D_CHARGE,
    D_SPOT,
    D_START,
    D_CAP,
    D_FULL,
    D_AIR,
    D_FILM,
    D_HUBS,
    D_WIND,
    D_RAIN,
    D_LAST
};
API double G[G_LAST]; /* settings for the whole mission */
API double D[MAXD][D_LAST]; /* one row per drone */
/* street pieces: ends, flood level 0-3, road class 0-4 */
API float PC[MAXP][4];
API u8 PL[MAXP], PK[MAXP];
API int PQ[MAXP];
API int np;
/* how much a piece of each level and class matters for this job */
API float WT[4][5];
/* ground: middle, highest and lowest value per 100 m */
API u16 MID[GH][GW], HI[GH][GW], LO[GH][GW];
/* obstacles: x, y, radius, height above ground */
API float OB[MAXO][4];
API int no;
/* power lines: the two ends of every span, and how high above the sea the wire hangs there */
API float WR[MAXWR][6];
API int nw;
/* ground every 40 m, in half metres. LINK: 1 when it is filled in, and then no drone goes where a hill stands between
 * it and its remote */
#define FW (GW * 5 / 2)
#define FH (GH * 5 / 2)
API u16 FINE[FH][FW];
API int LINK;
/* where a crew has lost the signal: from this spot, over this square */
API int NOTS[MAXNOT], NOTQ[MAXNOT], nnot;
/* Take-off spots, and the exact ground height there: every height in a flight file counts from it. STOP: 1 where the
 * planner may send a crew on its own, 0 for an empty place in the list */
API float SP[MAXS][2], SG[MAXS];
API int ns;
API u8 spot_ok[MAXS], STOP[MAXS];
/* squares: centre and value */
API float QX[MAXQ], QY[MAXQ], QW[MAXQ];
API int nq;
/* 1 = photographed, 2 = in another crew's flight now */
API u8 SKIP[MAXQ];
/* chance of water in a square from the flood map alone, how many street pieces it holds (driveways left out), and its
 * highest flood level */
API float P0[MAXQ], QN[MAXQ];
API u8 QL[MAXQ];
/* that chance for a square whose highest level is 0 to 3 */
API float PW[4] = {.08f, .3f, .4f, .5f};
API int nd;

/* ---------- worked out by ready() ---------- */
/* flying height, and why a square is blocked: 1 airport 2 tower 3 steep ground */
API float QZ[MAXQ];
API u8 WHY[MAXQ];
API u8 SLICE[MAXQ];
static u16 qb[MAXQ];
static int qg[MAXT * MAXT], tw, nb;
static float bx[MAXB], by[MAXB], bw[MAXB];
static int bn[MAXB];
static u16 bstart[MAXB + 1], blist[MAXQ];
/* everything over 20 m, and how high its top is above the sea */
static int tall[MAXO], ntall;
static float otop[MAXO];
/* no-fly circles: buildings too tall to pass over, joined where they stand close together */
static double HX[MAXO], HY[MAXO], HR[MAXO];
static int nh;
/* lowest height for passing over the lower towers and the power lines in each 100 m square */
static u16 over[GH][GW];
/* metres to the edge of the airport circle */
static float qa[MAXQ], sa[MAXS];
/* stretches of wire that a drone can pass neither over nor far below, and the metres to the nearest one */
static double SHX[MAXSH][4];
static int nsh;
static float qw_[MAXQ], sw_[MAXS];
/* metres looked at round a take-off spot when choosing where to go next */
#define REACH 2500
/* squares near each spot, and how far in steps of 10 m */
static u16 nearq[MAXN];
static u8 neard[MAXN];
static int near0[MAXS + 1];

/* ---------- the last planned flight ---------- */
/* squares in order, and seconds after take-off */
API int R[MAXR], nR;
API float RT[MAXR];
/* path points: x, y, z, kind (0 pass, 1 photo square, 2 detour or ground step, 3 take-off spot) */
API float W3[MAXW][4];
API int nW;
/* the path points that the file of a film flight needs */
API u8 KEEP[MAXW];
API double plan_time, plan_value, plan_home, plan_far, plan_dist, plan_rate;
API int plan_spot;

/* ---------- the roads, for the car ---------- */
/* every street piece of the area, also outside the job: the car drives on all of them */
API float RC[MAXP][4];
API u8 RK[MAXP];
API int nr;
/* which piece of the job (PC) it is, or -1. Filled in by the caller */
API int RO[MAXP];
/* the square of the job that a piece lies in, or -1 */
API int RQ[MAXP];
/* the pieces next to a piece and the metres to them, which net it belongs to, the pieces of a square, the piece beside
 * each take-off spot */
static int e0[MAXP + 1], et[MAXE], net[MAXP], q0p[MAXQ + 1], qpl[MAXP];
static float el[MAXE];
API int SR[MAXS];
/* 1 for a spot beside a street that no road of this map joins to the big net. The planner sends nobody there */
static u8 alone[MAXS];
/* seconds by car from where the crew stands, the piece before, water that closes a piece (1: a crew stood before it, 2:
 * there is water somewhere in its square), spots that this crew could not reach */
API float CAR[MAXP];
static int via[MAXP];
API u8 SHUT[MAXP], NOGO[MAXS];
/* only for the replay: plan as 0.2 did, as if every road were straight and dry */
API int BLIND;
/* only for the replay: a crew that waits for a battery stands still, as before 0.3 */
API int STAY;
/* the piece where the car stands, -1 when it does not matter yet */
API int car_at = -1;

static double sq(double v) { return v * v; }
static double root(double v) { return v > 0 ? __builtin_sqrt(v) : 0; }
static double hyp(double x, double y) { return root(x * x + y * y); }
static double absd(double v) { return v < 0 ? -v : v; }
static double mind(double a, double b) { return a < b ? a : b; }
static double maxd(double a, double b) { return a > b ? a : b; }
static int clampi(int v, int a, int b) { return v < a ? a : v > b ? b : v; }

static int gx(double x) { return clampi((int)(x / 100), 0, GW - 1); }
static int gy(double y) { return clampi((int)(y / 100), 0, GH - 1); }
/* ground height, smooth between the middles of the 100 m squares */
API double ground(double x, double y) {
    double u = x / 100 - .5, v = y / 100 - .5;
    int i = clampi((int)u, 0, GW - 2), j = clampi((int)v, 0, GH - 2);
    double a = u - i, b = v - j;
    a = a < 0 ? 0 : a > 1 ? 1 : a;
    b = b < 0 ? 0 : b > 1 ? 1 : b;
    return (MID[j][i] * (1 - a) + MID[j][i + 1] * a) * (1 - b) + (MID[j + 1][i] * (1 - a) + MID[j + 1][i + 1] * a) * b;
}
/* highest ground or roof within r metres */
static double highest(double x, double y, double r) {
    int a = gx(x - r), b = gx(x + r), c = gy(y - r), d = gy(y + r), h = 0;
    for (int j = c; j <= d; j++)
        for (int i = a; i <= b; i++)
            if (HI[j][i] > h) h = HI[j][i];
    return h;
}

static double lowest(double x, double y, double r) {
    int a = gx(x - r), b = gx(x + r), c = gy(y - r), d = gy(y + r), h = 65535;
    for (int j = c; j <= d; j++)
        for (int i = a; i <= b; i++)
            if (LO[j][i] < h) h = LO[j][i];
    return h;
}

/* ---------- set-up ---------- */
/* group the street pieces into squares of G_SIZE. Area jobs fill QX, QY, QW themselves and skip this. */
static void reach(void) {
    int c = 0;
    for (int s = 0; s < ns; s++) {
        near0[s] = c;
        for (int q = 0; q < nq && c < MAXN; q++) {
            double l2 = sq(QX[q] - SP[s][0]) + sq(QY[q] - SP[s][1]);
            if (l2 <= REACH * (double)REACH) {
                nearq[c] = (u16)q;
                neard[c++] = (u8)(root(l2) / 10);
            }
        }
    }
    near0[ns] = c;
}
API int squares(void) {
    static float w[MAXT * MAXT], many[MAXT * MAXT], bb[MAXT * MAXT][4];
    static u8 lv[MAXT * MAXT];
    static int id[MAXT * MAXT];
    double s = G[G_SIZE];
    int n = (int)(SIDE / s) + 1;
    if (n > MAXT) return -1;
    memset(w, 0, sizeof w);
    memset(lv, 0, sizeof lv);
    memset(many, 0, sizeof many);
    nq = 0;
    for (int i = 0; i < n * n; i++) {
        bb[i][0] = bb[i][1] = (float)BIG;
        bb[i][2] = bb[i][3] = -(float)BIG;
        id[i] = -1;
    }
    for (int p = 0; p < np; p++) {
        double x = (PC[p][0] + PC[p][2]) / 2, y = (PC[p][1] + PC[p][3]) / 2;
        int i = (int)(x / s), j = (int)(y / s), c = j * n + i;
        PQ[p] = -1;
        if (i >= 0 && j >= 0 && i < n && j < n) {
            w[c] += WT[PL[p]][PK[p]];
            if (PL[p] > lv[c]) lv[c] = PL[p];
            if (PK[p] > 3 && many[c] > 0) continue;
            /* driveways only count where there is nothing else */
            if (PK[p] < 4) {
                if (many[c] == 0) {
                    bb[c][0] = bb[c][1] = (float)BIG;
                    bb[c][2] = bb[c][3] = -(float)BIG;
                }
                many[c]++;
            }
            if (x < bb[c][0]) bb[c][0] = (float)x;
            if (y < bb[c][1]) bb[c][1] = (float)y;
            if (x > bb[c][2]) bb[c][2] = (float)x;
            if (y > bb[c][3]) bb[c][3] = (float)y;
        }
    }
    for (int j = 0; j < n; j++)
        for (int i = 0; i < n; i++) {
            int c = j * n + i;
            if (w[c] <= 0) continue;
            if (nq == MAXQ) return -1;
            double x = (i + .5) * s, y = (j + .5) * s;
            QX[nq] = (float)(x + ((bb[c][0] + bb[c][2]) / 2 - x));
            QY[nq] = (float)(y + ((bb[c][1] + bb[c][3]) / 2 - y));
            QL[nq] = lv[c];
            QN[nq] = many[c];
            P0[nq] = PW[QL[nq]];
            id[c] = nq;
            QW[nq++] = w[c];
        }
    for (int p = 0; p < np; p++) {
        int i = (int)((PC[p][0] + PC[p][2]) / 2 / s), j = (int)((PC[p][1] + PC[p][3]) / 2 / s);
        PQ[p] = i >= 0 && j >= 0 && i < n && j < n ? id[j * n + i] : -1;
    }
    /* drop a point when its neighbours have all its streets in the picture. The points with the fewest streets go first
     */
    {
        static int first[MAXQ], nxt[MAXP], to[MAXP], now[MAXQ];
        static u8 off[MAXQ];
        double r2 = sq(s / 2);
        for (int q = 0; q < nq; q++) {
            first[q] = -1;
            off[q] = 0;
        }
        for (int p = 0; p < np; p++)
            if (PQ[p] >= 0) {
                nxt[p] = first[PQ[p]];
                first[PQ[p]] = p;
            }
        for (int most = 0; most <= 8; most++)
            for (int q = 0; q < nq; q++) {
                if (off[q] || QN[q] > most) continue;
                int ci = (int)(QX[q] / s), cj = (int)(QY[q] / s), ok = 1;
                for (int p = first[q]; p >= 0 && ok; p = nxt[p]) {
                    double x = (PC[p][0] + PC[p][2]) / 2, y = (PC[p][1] + PC[p][3]) / 2, best = r2;
                    to[p] = -1;
                    for (int j = cj - 1; j <= cj + 1; j++)
                        for (int i = ci - 1; i <= ci + 1; i++) {
                            if (i < 0 || j < 0 || i >= n || j >= n) continue;
                            int o = id[j * n + i];
                            if (o < 0 || o == q || off[o]) continue;
                            double l = sq(QX[o] - x) + sq(QY[o] - y);
                            if (l <= best) {
                                best = l;
                                to[p] = o;
                            }
                        }
                    if (to[p] < 0 && (PK[p] < 4 || QN[q] == 0)) ok = 0;
                }
                if (!ok) continue;
                off[q] = 1;
                for (int p = first[q], e; p >= 0; p = e) {
                    e = nxt[p];
                    int o = to[p];
                    if (o < 0) {
                        PQ[p] = -1;
                        continue;
                    }
                    PQ[p] = o;
                    nxt[p] = first[o];
                    first[o] = p;
                    QN[o] += PK[p] < 4;
                    QW[o] += WT[PL[p]][PK[p]];
                    if (PL[p] > QL[o]) {
                        QL[o] = PL[p];
                        P0[o] = PW[QL[o]];
                    }
                }
            }
        int m = 0;
        for (int q = 0; q < nq; q++) {
            now[q] = off[q] ? -1 : m;
            if (off[q]) continue;
            QX[m] = QX[q];
            QY[m] = QY[q];
            QW[m] = QW[q];
            QN[m] = QN[q];
            QL[m] = QL[q];
            P0[m] = P0[q];
            m++;
        }
        nq = m;
        for (int p = 0; p < np; p++)
            if (PQ[p] >= 0) PQ[p] = now[PQ[p]];
    }
    reach();
    return nq;
}
/* for area jobs, after the caller filled QX, QY and QW */
API void area_squares(void) { reach(); }
/* height of span s above the sea, t of the way along it */
static double wire_at(int s, double t) { return WR[s][4] + (WR[s][5] - WR[s][4]) * t; }
/* How far below the straight line between two tower tops a drone must stay: 20 m for towers lower than the 50 m that
 * are counted, 20 m to spare, and the sag of a long span */
static double below(int s) { return 40 + (sq(WR[s][2] - WR[s][0]) + sq(WR[s][3] - WR[s][1])) / 11000; }
/* does the straight line cross a stretch of wire that nothing may cross? */
static int walled(double ax, double ay, double bx_, double by_) {
    double x0 = mind(ax, bx_), x1 = maxd(ax, bx_), y0 = mind(ay, by_), y1 = maxd(ay, by_), dx = bx_ - ax, dy = by_ - ay;
    for (int i = 0; i < nsh; i++) {
        const double *b = SHX[i];
        if (x1 < mind(b[0], b[2]) || x0 > maxd(b[0], b[2]) || y1 < mind(b[1], b[3]) || y0 > maxd(b[1], b[3])) continue;
        double ex = b[2] - b[0], ey = b[3] - b[1], det = dx * ey - dy * ex;
        if (absd(det) < 1e-6) continue;
        double t = ((b[0] - ax) * ey - (b[1] - ay) * ex) / det, u = ((b[0] - ax) * dy - (b[1] - ay) * dx) / det;
        if (t >= 0 && t <= 1 && u >= 0 && u <= 1) return 1;
    }
    return 0;
}
static double to_shut(double x, double y) {
    double m = BIG;
    for (int i = 0; i < nsh; i++) {
        const double *b = SHX[i];
        double dx = b[2] - b[0], dy = b[3] - b[1], l2 = dx * dx + dy * dy,
               t = l2 > 0 ? ((x - b[0]) * dx + (y - b[1]) * dy) / l2 : 0;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        m = mind(m, sq(b[0] + t * dx - x) + sq(b[1] + t * dy - y));
    }
    return m < BIG ? root(m) : BIG;
}
static int in_tower(double x, double y) {
    for (int i = 0; i < nh; i++)
        if (sq(x - HX[i]) + sq(y - HY[i]) < sq(HR[i] + 40)) return 1;
    return 0;
}
/* A drone goes straight up from its take-off spot: 45 m from every wire on the map, 15 m from everything tall */
static int sky_free(double x, double y) {
    for (int s = 0; s < nw; s++) {
        double dx = WR[s][2] - WR[s][0], dy = WR[s][3] - WR[s][1], px = x - WR[s][0], py = y - WR[s][1],
               l2 = dx * dx + dy * dy, t = l2 > 0 ? (px * dx + py * dy) / l2 : 0;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        if (sq(px - dx * t) + sq(py - dy * t) < 45 * 45) return 0;
    }
    for (int k = 0; k < ntall; k++)
        if (sq(x - OB[tall[k]][0]) + sq(y - OB[tall[k]][1]) < sq(OB[tall[k]][2] + 15)) return 0;
    return 1;
}
static int in_airport(double x, double y) { return !G[G_AIRPORT] && sq(x - G[G_AX]) + sq(y - G[G_AY]) < sq(G[G_AR]); }

/* answers for up to four height layers */
static float zz[4][MAXQ];
static u8 yy[4][MAXQ];
static double za[4];
static int nz;
static void ready1(double agl) {
    double s = G[G_SIZE], clear = G[G_CLEAR];
    tw = (int)(SIDE / s) + 1;
    for (int i = 0; i < tw * tw; i++) qg[i] = -1;
    ntall = nh = 0;
    memset(over, 0, sizeof over);
    for (int o = 0; o < no; o++) {
        double x = OB[o][0], y = OB[o][1], r = OB[o][2];
        otop[o] = (float)(ground(x, y) + OB[o][3]);
        if (OB[o][3] <= 20) continue;
        tall[ntall++] = o;
        /* too tall to pass over, or on a ridge where passing over would break the height cap: go round */
        if (OB[o][3] > G[G_MAXAGL] - 20 || otop[o] + 20 > lowest(x, y, r + 30) + G[G_MAXAGL] + 5) {
            HX[nh] = x;
            HY[nh] = y;
            HR[nh++] = r;
        } else if (x > -r && y > -r && x < GW * 100 + r && y < GH * 100 + r)
            for (int j = gy(y - r - 30); j <= gy(y + r + 30); j++)
                for (int i = gx(x - r - 30); i <= gx(x + r + 30); i++)
                    if (otop[o] + 20 > over[j][i]) over[j][i] = (u16)(otop[o] + 21);
    }
    /* Wires go straight from tower to tower. Where the drone can pass over one and stay near the legal height, it does.
     * Where the wire hangs high over a valley, it passes far below. Nothing may cross the stretches in between. */
    nsh = 0;
    for (int pass = 0; pass < 2; pass++)
        for (int s = 0; s < nw; s++) {
            double ax = WR[s][0], ay = WR[s][1], dx = WR[s][2] - ax, dy = WR[s][3] - ay;
            int n = (int)(hyp(dx, dy) / 25) + 1, from = -1;
            for (int k = 0; k <= n + 1; k++) {
                double t = (double)k / n, x = ax + dx * t, y = ay + dy * t;
                int out = k > n || x < -30 || y < -30 || x > GW * 100 + 30 || y > GH * 100 + 30, shut = 0;
                if (!out) {
                    double z = maxd(wire_at(s, t), ground(x, y) + WIRE);
                    if (z + 20 <= lowest(x, y, 30) + G[G_MAXAGL] + G[G_STEEP]) {
                        for (int j = gy(y - 30); !pass && j <= gy(y + 30); j++)
                            for (int i = gx(x - 30); i <= gx(x + 30); i++)
                                if (z + 20 > over[j][i]) over[j][i] = (u16)(z + 21);
                    } else if (pass) { /* the highest that a route can be here */
                        double top = highest(x, y, 50) + 25;
                        for (int j = gy(y - 50); j <= gy(y + 50); j++)
                            for (int i = gx(x - 50); i <= gx(x + 50); i++)
                                top = maxd(top, maxd(LO[j][i] + G[G_MAXAGL], over[j][i]));
                        shut = wire_at(s, t) - below(s) < top + 5;
                    }
                }
                if (shut && from < 0) from = k;
                if (!shut && from >= 0) {
                    double a = maxd(0, from - .6) / n, b = mind(n, k - .4) / n;
                    if (nsh < MAXSH) {
                        SHX[nsh][0] = ax + dx * a;
                        SHX[nsh][1] = ay + dy * a;
                        SHX[nsh][2] = ax + dx * b;
                        SHX[nsh++][3] = ay + dy * b;
                    }
                    from = -1;
                }
            }
        }
    /* two circles with no safe gap between them become one */
    for (int i = 0; i < nh; i++)
        for (int j = i + 1; j < nh; j++) {
            double dx = HX[j] - HX[i], dy = HY[j] - HY[i], l = hyp(dx, dy);
            if (l > HR[i] + HR[j] + 100) continue;
            if (l + HR[j] > HR[i]) {
                if (l + HR[i] <= HR[j]) {
                    HX[i] = HX[j];
                    HY[i] = HY[j];
                    HR[i] = HR[j];
                } else {
                    double r = (l + HR[i] + HR[j]) / 2, f = (r - HR[i]) / l;
                    HX[i] += dx * f;
                    HY[i] += dy * f;
                    HR[i] = r;
                }
            }
            nh--;
            HX[j] = HX[nh];
            HY[j] = HY[nh];
            HR[j] = HR[nh];
            i = -1;
            break;
        }
    for (int q = 0; q < nq; q++) {
        double x = QX[q], y = QY[q], g = ground(x, y), low = lowest(x, y, 25), top = highest(x, y, 45) + clear,
               z = maxd(g + agl, top), cap = low + G[G_MAXAGL];
        WHY[q] = in_airport(x, y) ? 1 : 0;
        if (z > cap) {
            if (!WHY[q] && top - clear + 20 > cap + G[G_STEEP]) WHY[q] = 3;
            z = maxd(cap, top - clear + 20);
        }
        if (over[gy(y)][gx(x)] > z) z = over[gy(y)][gx(x)];
        qw_[q] = (float)to_shut(x, y);
        if ((in_tower(x, y) || qw_[q] < 60) && !WHY[q]) WHY[q] = 2;
        QZ[q] = (float)z;
        qg[clampi((int)(y / s), 0, tw - 1) * tw + clampi((int)(x / s), 0, tw - 1)] = q;
    }
    for (int i = 0; i < ns; i++) {
        sw_[i] = (float)to_shut(SP[i][0], SP[i][1]);
        spot_ok[i] = !in_airport(SP[i][0], SP[i][1]) && !in_tower(SP[i][0], SP[i][1]) && sw_[i] >= 60 &&
                     sky_free(SP[i][0], SP[i][1]);
        sa[i] = (float)(hyp(SP[i][0] - G[G_AX], SP[i][1] - G[G_AY]) - G[G_AR]);
    }
    for (int q = 0; q < nq; q++) qa[q] = (float)(hyp(QX[q] - G[G_AX], QY[q] - G[G_AY]) - G[G_AR]);
    /* blocks: the unit in which a flight picks its next neighbourhood */
    static short id[MAXB * 4];
    double b = G[G_BLOCK];
    int n = (int)(SIDE / b) + 1;
    nb = 0;
    if (n * n > MAXB * 4) n = 69;
    for (int i = 0; i < n * n; i++) id[i] = -1;
    for (int q = 0; q < nq; q++) {
        int k = (int)(QY[q] / b) * n + (int)(QX[q] / b);
        if (id[k] < 0 && nb < MAXB) {
            id[k] = (short)nb;
            bn[nb] = 0;
            nb++;
        }
        qb[q] = (u16)(id[k] < 0 ? 0 : id[k]);
        bn[qb[q]]++;
    }
    int c = 0;
    for (int i = 0; i < nb; i++) {
        bstart[i] = (u16)c;
        c += bn[i];
        bn[i] = 0;
    }
    bstart[nb] = (u16)c;
    for (int q = 0; q < nq; q++) blist[bstart[qb[q]] + bn[qb[q]]++] = (u16)q;
}

API void ready(double agl) {
    nz = 0;
    ready1(agl);
}
/* switch to another height layer without working it out again */
static void layer(double agl) {
    for (int i = 0; i < nz; i++)
        if (za[i] == agl) {
            memcpy(QZ, zz[i], sizeof(float) * (u32)nq);
            memcpy(WHY, yy[i], (u32)nq);
            return;
        }
    ready1(agl);
    if (nz < 4) {
        memcpy(zz[nz], QZ, sizeof(float) * (u32)nq);
        memcpy(yy[nz], WHY, (u32)nq);
        za[nz++] = agl;
    }
}

/* ---------- where the signal reaches ---------- */
/* Behind a hill a drone loses its remote and comes home. VZ: for each take-off spot the lowest height above the sea at
 * which a drone over the middle of each 100 m square round about is in sight of a remote in a person's hands, 2 m up.
 * The line of sight keeps 5 m above the ground of the 40 m map, which includes roofs and woods. It leaves out the first
 * 60 m, where the pilot can step aside, and the last 60 m. Worked out when a spot is first looked at */
#define VR 42
static u16 VZ[MAXS][2 * VR][2 * VR];
static float vx_[MAXS], vy_[MAXS], vg_[MAXS];
static u8 vr_[MAXS];
static double fine(double x, double y) {
    double u = x / 40 - .5, v = y / 40 - .5;
    int i = clampi((int)u, 0, FW - 2), j = clampi((int)v, 0, FH - 2);
    double a = u - i, b = v - j;
    a = a < 0 ? 0 : a > 1 ? 1 : a;
    b = b < 0 ? 0 : b > 1 ? 1 : b;
    return ((FINE[j][i] * (1 - a) + FINE[j][i + 1] * a) * (1 - b) +
            (FINE[j + 1][i] * (1 - a) + FINE[j + 1][i + 1] * a) * b) /
           2;
}
static void horizon(int s, double range) {
    int r = clampi((int)(range / 100) + 2, 3, VR - 1);
    if (!LINK || (vr_[s] >= r && vx_[s] == SP[s][0] && vy_[s] == SP[s][1] && vg_[s] == SG[s])) return;
    double sx = vx_[s] = SP[s][0], sy = vy_[s] = SP[s][1], eye = (vg_[s] = SG[s]) + 2;
    int ci = (int)(sx / 100), cj = (int)(sy / 100);
    vr_[s] = (u8)r;
    for (int j = -r; j <= r; j++)
        for (int i = -r; i <= r; i++) {
            double dx = (ci + i + .5) * 100 - sx, dy = (cj + j + .5) * 100 - sy, l = hyp(dx, dy), up = 0;
            int n = l > (r + 1) * 100 ? 0 : (int)(l / 40);
            for (int k = 1; k <= n; k++) {
                double d = l * k / (n + 1);
                if (d < 60) continue;
                if (l - d < 60) break;
                up = maxd(up, (fine(sx + dx * d / l, sy + dy * d / l) + 5 - eye) / d);
            }
            VZ[s][j + VR][i + VR] = (u16)mind(65535, maxd(0, eye + up * l + 1));
        }
}
/* the lowest height in sight of spot s over a place. Beyond 4 km nothing is */
static double sight(int s, double x, double y) {
    double u = x / 100 - .5 - (int)(SP[s][0] / 100) + VR, v = y / 100 - .5 - (int)(SP[s][1] / 100) + VR;
    if (u < 0 || v < 0 || u >= 2 * VR - 1 || v >= 2 * VR - 1) return BIG;
    int i = (int)u, j = (int)v;
    double a = u - i, b = v - j;
    const u16 *z = VZ[s][j], *w = VZ[s][j + 1];
    return (z[i] * (1 - a) + z[i + 1] * a) * (1 - b) + (w[i] * (1 - a) + w[i + 1] * a) * b;
}
static int hidden(int q, int s) { return LINK && QZ[q] < sight(s, QX[q], QY[q]); }
/* metres of a straight leg that are out of sight in one stretch */
static double dark(int s, double ax, double ay, double az, double bx_, double by_, double bz) {
    if (!LINK) return 0;
    double dx = bx_ - ax, dy = by_ - ay, l = hyp(dx, dy), run = 0, most = 0;
    int n = (int)(l / 30) + 1;
    for (int k = 0; k <= n; k++) {
        double t = (double)k / n;
        run = az + (bz - az) * t < sight(s, ax + dx * t, ay + dy * t) ? run + l / n : 0;
        most = maxd(most, run);
    }
    return most;
}
/* the signal may be gone for so many metres, two seconds */
#define GAP 25
/* a leg between two squares side by side hardly ever leaves the light. The finished path is looked at anyway */
static int shaded(int s, double ax, double ay, double az, double bx_, double by_, double bz) {
    return LINK && sq(bx_ - ax) + sq(by_ - ay) > 180 * 180 && dark(s, ax, ay, az, bx_, by_, bz) > GAP;
}

/* ---------- how long things take ---------- */
/* seconds to fly a straight leg. The drone holds its speed over the ground, unless the wind asks for more speed through
 * the air than it has. */
static double leg(const double *d, double ax, double ay, double az, double bx_, double by_, double bz) {
    double dx = bx_ - ax, dy = by_ - ay, l = hyp(dx, dy), dz = bz - az, tz = dz > 0 ? dz / d[D_UP] : -dz / d[D_DOWN];
    if (l < 1) return tz;
    double along = (G[G_WX] * dx + G[G_WY] * dy) / l, across2 = sq(G[G_WX]) + sq(G[G_WY]) - sq(along), v = d[D_SPEED];
    if (sq(v - along) + across2 > sq(d[D_AIR])) {
        double a = sq(d[D_AIR]) - across2;
        if (a < 1) return BIG;
        v = mind(v, root(a) + along);
        if (v < 1.5) return BIG;
    }
    return maxd(l / v, tz);
}
/* slowing down and speeding up again at a corner. A drone that stops for photos: nothing straight on, G_TURN at a right
   angle, double for turning back. A drone that films: fitted to 71 flights of ArduPilot in the simulator, 0.5 s at 15
   degrees, 2.5 s at a right angle, 2.8 s at most (the same rule as clockOfPath in flight.ts) */
static double turn(const double *d, double ux, double uy, double vx, double vy) {
    double a = hyp(ux, uy), b = hyp(vx, vy);
    if (a < 1 || b < 1) return 0;
    double c = 1 - (ux * vx + uy * vy) / (a * b);
    return d[D_FILM] > 0 ? mind(2.8, 2.475 * root(maxd(0, c))) : G[G_TURN] * c;
}
/* height at which a flight starts and ends, right above the take-off spot */
static double above(const double *d, int s) {
    double x = SP[s][0], y = SP[s][1], h = highest(x, y, 40);
    return maxd(maxd(mind(maxd(SG[s] + d[D_AGL], h + G[G_CLEAR]), lowest(x, y, 25) + G[G_MAXAGL]), h + 20),
                over[gy(y)][gx(x)]);
}
static double lift(const double *d, int s, double z) { return 12 + maxd(0, z - SG[s]) / d[D_UP]; }
static double drop(const double *d, int s, double z) { return 25 + maxd(0, z - SG[s]) / d[D_DOWN]; }
/* does the straight line cut the airport circle, made smaller by so many metres? */
static int cuts_by(double ax, double ay, double bx_, double by_, double spare) {
    if (G[G_AIRPORT] || G[G_AR] <= spare) return 0;
    double dx = bx_ - ax, dy = by_ - ay, l2 = dx * dx + dy * dy,
           t = l2 > 0 ? ((G[G_AX] - ax) * dx + (G[G_AY] - ay) * dy) / l2 : 0;
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    return sq(ax + t * dx - G[G_AX]) + sq(ay + t * dy - G[G_AY]) < sq(G[G_AR] - spare) - 1;
}
static int cuts(double ax, double ay, double bx_, double by_) { return cuts_by(ax, ay, bx_, by_, 0); }
/* no leg of a route may go there: the airport circle, or a wire that cannot be passed */
static int barred(double ax, double ay, double bx_, double by_) {
    return cuts(ax, ay, bx_, by_) || walled(ax, ay, bx_, by_);
}

/* ---------- a flight as 3D points ---------- */
static int put(double x, double y, double z, int k) {
    if (nW < MAXW) {
        W3[nW][0] = (float)x;
        W3[nW][1] = (float)y;
        W3[nW][2] = (float)z;
        W3[nW][3] = (float)k;
        nW++;
    }
    return nW;
}
/* how far along a leg, 0 to 1, the next 100 m square starts */
static double edge(double a, double d, double t) {
    if (absd(d) < 1e-6) return 1;
    double v = (a + d * t) / 100, k = (double)(int)v;
    return ((d > 0 ? k + 1 : k == v ? k - 1 : k) * 100 - a) / d;
}
/* follow the ground: split a leg where it would come too close to the ground or climb above the legal height. Looks
 * into every 100 m square on the way, and at least every 10 m */
static void follow(double ax, double ay, double az, double bx_, double by_, double bz, int deep) {
    double dx = bx_ - ax, dy = by_ - ay, l = hyp(dx, dy), worst = 0, wt = 0, wz = 0;
    if (l < 5) return;
    for (double a = 0, b; a < 1; a = b) {
        b = mind(mind(a + 10 / l, 1), mind(maxd(edge(ax, dx, a), a + .5 / l), maxd(edge(ay, dy, a), a + .5 / l)));
        double t = (a + b) / 2, x = ax + dx * t, y = ay + dy * t, z = az + (bz - az) * t, hi = highest(x, y, 25),
               top = lowest(x, y, 25) + G[G_MAXAGL];
        double must = maxd(hi + 22, over[gy(y)][gx(x)]), want = maxd(mind(hi + G[G_CLEAR], top), must),
               cap = maxd(top, want), e = 0, to = want;
        /* clearance first, then the height cap */
        if (z < must - .5)
            e = 1000 + must - z;
        else if (z < want - 6)
            e = 100 + want - z;
        else if (z > cap + 3) {
            e = z - cap;
            to = cap;
        }
        if (e > worst) {
            worst = e;
            wt = t;
            wz = to;
        }
    }
    if (wt <= 0) return;
    /* a long leg over many ridges: from here on cut it in half, so that every piece gets short enough to be right */
    if (deep >= 9) {
        double x, y, z, hi, top, must, want;
        wt = .5;
        x = ax + dx * wt;
        y = ay + dy * wt;
        z = az + (bz - az) * wt;
        hi = highest(x, y, 25);
        top = lowest(x, y, 25) + G[G_MAXAGL];
        must = maxd(hi + 22, over[gy(y)][gx(x)]);
        want = maxd(mind(hi + G[G_CLEAR], top), must);
        wz = z < want ? want : mind(z, maxd(top, want));
    }
    double x = ax + dx * wt, y = ay + dy * wt;
    follow(ax, ay, az, x, y, wz, deep + 1);
    put(x, y, wz, 2);
    follow(x, y, wz, bx_, by_, bz, deep + 1);
}
/* go round the no-fly circles */
static void round_towers(double ax, double ay, double az, double bx_, double by_, double bz, int deep) {
    double dx = bx_ - ax, dy = by_ - ay, l2 = dx * dx + dy * dy, bt = 2;
    int o = -1;
    if (deep < 9 && l2 > 100)
        for (int k = 0; k < nh; k++) {
            double r = HR[k] + 30, t = ((HX[k] - ax) * dx + (HY[k] - ay) * dy) / l2;
            if (t <= 0 || t >= 1) continue;
            if (sq(ax + t * dx - HX[k]) + sq(ay + t * dy - HY[k]) < r * r && t < bt) {
                bt = t;
                o = k;
            }
        }
    if (o < 0) {
        follow(ax, ay, az, bx_, by_, bz, 0);
        return;
    }
    double l = root(l2), r = HR[o] + 45, side = (HX[o] - ax) * dy - (HY[o] - ay) * dx > 0 ? -1 : 1,
           x = HX[o] + side * r * dy / l, y = HY[o] - side * r * dx / l;
    if (in_airport(x, y) || walled(ax, ay, x, y) || walled(x, y, bx_, by_)) {
        x = HX[o] - side * r * dy / l;
        y = HY[o] + side * r * dx / l;
    }
    double hi = highest(x, y, 25),
           z = maxd(maxd(mind(maxd(az + (bz - az) * bt, hi + G[G_CLEAR]), lowest(x, y, 25) + G[G_MAXAGL]), hi + 20),
                    over[gy(y)][gx(x)]);
    round_towers(ax, ay, az, x, y, z, deep + 1);
    put(x, y, z, 2);
    round_towers(x, y, z, bx_, by_, bz, deep + 1);
}
/* never below the take-off height plus 5 m: DJI Fly's own height slider stops at zero, and an autopilot may take the
 * height of the take-off spot for the ground */
static double LEAST = 5;
/* the first square whose leg clips the airport circle (a detour can push it there), from where the straight way home
 * would use more than 90 of the 400 m to spare round that circle, whose leg sinks below the take-off height on its way
 * over a valley, or whose leg leaves the signal. nR for the way home, -1 if all is well */
static int clips(int s) {
    double gone = 0;
    for (int i = 1, k = 0; i < nW; i++) {
        if (W3[i][2] < SG[s] + LEAST) return k;
        double dx = W3[i][0] - W3[i - 1][0], dy = W3[i][1] - W3[i - 1][1];
        int n = G[G_AIRPORT] ? -1 : (int)(hyp(dx, dy) / 15) + 1;
        for (int j = 0; j <= n; j++)
            if (in_airport(W3[i - 1][0] + dx * j / n, W3[i - 1][1] + dy * j / n)) return k;
        if (cuts_by(W3[i][0], W3[i][1], SP[s][0], SP[s][1], 90)) return k;
        if (walled(W3[i - 1][0], W3[i - 1][1], W3[i][0], W3[i][1])) return k;
        if (LINK && k < nR) { /* on its way home a drone needs no signal */
            double l = hyp(dx, dy), dz = W3[i][2] - W3[i - 1][2];
            int m = (int)(l / 25) + 1;
            for (int j = 1; j <= m; j++) {
                double f = (double)j / m;
                gone =
                    W3[i - 1][2] + dz * f < sight(s, W3[i - 1][0] + dx * f, W3[i - 1][1] + dy * f) ? gone + l / m : 0;
                if (gone > GAP) return k;
            }
        }
        if (W3[i][3] == 1) k++;
    }
    return -1;
}
/* lowest safe height above sea level for flying straight home from anywhere on the path, the middle of a long leg
 * included */
static double home_height(int s) {
    static float P[MAXW * 2][3];
    int n = 0;
    double m = 0, X = SP[s][0], Y = SP[s][1], top = 0;
    for (int i = 0; i < nW; i++) {
        double ax = W3[i ? i - 1 : 0][0], ay = W3[i ? i - 1 : 0][1], az = W3[i ? i - 1 : 0][2], dx = W3[i][0] - ax,
               dy = W3[i][1] - ay, dz = W3[i][2] - az;
        int c = (int)(hyp(dx, dy) / 80) + 1;
        top = maxd(top, W3[i][2]);
        for (int k = 1; k <= c && n < MAXW * 2; k++) {
            P[n][0] = (float)(ax + dx * k / c);
            P[n][1] = (float)(ay + dy * k / c);
            P[n++][2] = (float)(az + dz * k / c);
        }
    }
    for (int i = 0; i < n; i++) {
        double dx = X - P[i][0], dy = Y - P[i][1];
        int c = (int)(hyp(dx, dy) / 80) + 1;
        for (int k = 0; k <= c; k++) {
            double x = P[i][0] + dx * k / c, y = P[i][1] + dy * k / c,
                   h = maxd(highest(x, y, 50), over[gy(y)][gx(x)] - G[G_CLEAR]);
            if (h > m) m = h;
        }
    }
    double best = m + G[G_CLEAR];
    for (int k = 0; k < ntall; k++) { /* towers near any straight line home */
        int o = tall[k];
        if (otop[o] + 20 <= best) continue;
        double dx, dy, l2, t;
        int near = 0;
        for (int i = 0; i < n && !near; i++) {
            dx = X - P[i][0];
            dy = Y - P[i][1];
            l2 = dx * dx + dy * dy;
            if (l2 < 1) continue;
            t = ((OB[o][0] - P[i][0]) * dx + (OB[o][1] - P[i][1]) * dy) / l2;
            t = t < 0 ? 0 : t > 1 ? 1 : t;
            near = sq(P[i][0] + t * dx - OB[o][0]) + sq(P[i][1] + t * dy - OB[o][1]) < sq(OB[o][2] + 60);
        }
        if (near) best = otop[o] + 20;
    }
    /* wires across any straight line home: over them, or far below. A drone that is higher than the return height flies
     * home at the height it has */
    for (int again = 1, g = 0; again && g < 60; g++) {
        again = 0;
        for (int w = 0; w < nw; w++) {
            double far_ = below(w) - 10;
            if (best >= maxd(WR[w][4], WR[w][5]) + 20 || maxd(best, top) <= mind(WR[w][4], WR[w][5]) - far_) continue;
            double ex = WR[w][2] - WR[w][0], ey = WR[w][3] - WR[w][1];
            for (int i = 0; i < n; i++) {
                double dx = X - P[i][0], dy = Y - P[i][1], det = dx * ey - dy * ex;
                if (absd(det) < 1e-6) continue;
                double t = ((WR[w][0] - P[i][0]) * ey - (WR[w][1] - P[i][1]) * ex) / det,
                       u = ((WR[w][0] - P[i][0]) * dy - (WR[w][1] - P[i][1]) * dx) / det;
                if (t < -.02 || t > 1.02 || u < -.02 || u > 1.02) continue;
                double z = wire_at(w, u), at = maxd(best, P[i][2]);
                if (at < z + 20 && at > z - far_) {
                    best = z + 20.5;
                    again = 1;
                }
            }
        }
    }
    return best;
}
/* Film flights: drop every point that lies within 4 m sideways and 1.5 m of height of a straight line between the
 * points that stay. Returns how many stay. */
static int bends(void) {
    int n = 0;
    memset(KEEP, 0, sizeof KEEP);
    if (!nW) return 0;
    for (int a = 0;;) {
        KEEP[a] = 1;
        n++;
        if (a >= nW - 1) return n;
        int b = a + 1;
        for (int e = a + 2; e < nW; e++) {
            double dx = W3[e][0] - W3[a][0], dy = W3[e][1] - W3[a][1], l = hyp(dx, dy), was = 0;
            int ok = l > 1 && l < 1800;
            for (int i = a + 1; i < e && ok; i++) {
                double px = W3[i][0] - W3[a][0], py = W3[i][1] - W3[a][1], t = (px * dx + py * dy) / (l * l);
                ok = t >= was && t <= 1 && absd(px * dy - py * dx) / l <= 4 &&
                     absd(W3[a][2] + (W3[e][2] - W3[a][2]) * t - W3[i][2]) <= 1.5;
                was = t;
            }
            if (!ok) break;
            b = e;
        }
        a = b;
    }
}

/* film flights: the seconds that bends cost, charged at the end of the straight stretch behind them. A short stretch
 * between two bends is never flown at full speed. */
static float EXTRA[MAXW];
static void extras(const double *d) {
    double ux = 0, uy = 0;
    bends();
    memset(EXTRA, 0, sizeof(float) * (u32)nW);
    for (int e = 0, b = 1; b < nW; b++) {
        if (!KEEP[b]) continue;
        double vx = W3[b][0] - W3[e][0], vy = W3[b][1] - W3[e][1], l = hyp(vx, vy);
        EXTRA[b] = (float)(turn(d, ux, uy, vx, vy) + 6 * maxd(0, 1 - l / 60));
        if (l >= 1) {
            ux = vx;
            uy = vy;
        }
        e = b;
    }
}
/* the flight in R from spot s, as points in W3. Returns its time in seconds and fills RT. */
API double path(int dr, int s) {
    const double *d = D[dr];
    double x = SP[s][0], y = SP[s][1], t, ux = 0, uy = 0;
    nW = 0;
    plan_far = plan_dist = 0;
    if (!nR) return 0;
    double z = above(d, s), z0 = z;
    put(x, y, z, 3);
    for (int i = 0; i < nR; i++) {
        int q = R[i];
        round_towers(x, y, z, QX[q], QY[q], QZ[q], 0);
        x = QX[q];
        y = QY[q];
        z = QZ[q];
        put(x, y, z, 1);
        plan_far = maxd(plan_far, hyp(x - SP[s][0], y - SP[s][1]));
    }
    round_towers(x, y, z, SP[s][0], SP[s][1], z0, 0);
    put(SP[s][0], SP[s][1], z0, 3);
    int film = d[D_FILM] > 0;
    if (film) extras(d);
    t = lift(d, s, W3[0][2]);
    for (int i = 1, k = 0; i < nW; i++) {
        double vx = W3[i][0] - W3[i - 1][0], vy = W3[i][1] - W3[i - 1][1];
        t += leg(d, W3[i - 1][0], W3[i - 1][1], W3[i - 1][2], W3[i][0], W3[i][1], W3[i][2]) +
             (film ? EXTRA[i] : turn(d, ux, uy, vx, vy));
        plan_dist += hyp(vx, vy);
        if (hyp(vx, vy) >= 1) {
            ux = vx;
            uy = vy;
        }
        if (W3[i][3] == 1) {
            t += d[D_STOP];
            if (k < nR) RT[k++] = (float)t;
        }
    }
    return t + drop(d, s, z0);
}

/* ---------- driving ---------- */
/* Bits of street that the open map never joined to the rest: a school yard, a lane behind a wall. In truth a car gets
 * there, so each bit gets a joint to the nearest street of the big net, up to LOOSE metres long. What lies farther off,
 * an island without a bridge for example, or a lane whose junction is beyond the edge of the map, stays alone. */
#define LOOSE 250
static int head_(int *up, int p) {
    while (up[p] != p) p = up[p] = up[up[p]];
    return p;
}
static int join(int m, const int *bin, const int *nxt, int *pa, int *pb, float *pl) {
    static int up[MAXP], size[MAXP], to[MAXP], at[MAXP];
    static float gap[MAXP], len[MAXP];
    for (int p = 0; p < nr; p++) up[p] = p;
    for (int i = 0; i < m; i++) up[head_(up, pa[i])] = head_(up, pb[i]);
    for (int turn = 0; turn < 6; turn++) {
        int big = 0, more = 0;
        for (int p = 0; p < nr; p++) size[p] = 0;
        for (int p = 0; p < nr; p++) {
            int h = head_(up, p);
            if (++size[h] > size[big]) big = h;
        }
        for (int p = 0; p < nr; p++) gap[p] = LOOSE;
        for (int p = 0; p < nr; p++) {
            int h = head_(up, p);
            if (h == big) continue;
            double half = hyp(RC[p][2] - RC[p][0], RC[p][3] - RC[p][1]) / 2;
            for (int k = 0; k < 4; k += 2) {
                double x = RC[p][k], y = RC[p][k + 1];
                int i = (int)(x / 50), j = (int)(y / 50), r = LOOSE / 50 + 1;
                for (int jj = j - r; jj <= j + r; jj++)
                    for (int ii = i - r; ii <= i + r; ii++) {
                        if (ii < 0 || jj < 0 || ii >= BINS50 || jj >= BINS50) continue;
                        for (int q = bin[jj * BINS50 + ii]; q >= 0; q = nxt[q]) {
                            if (head_(up, q) != big) continue;
                            double dx = RC[q][2] - RC[q][0], dy = RC[q][3] - RC[q][1], l2 = dx * dx + dy * dy,
                                   t = l2 > 0 ? ((x - RC[q][0]) * dx + (y - RC[q][1]) * dy) / l2 : 0;
                            t = t < 0 ? 0 : t > 1 ? 1 : t;
                            double d = hyp(RC[q][0] + t * dx - x, RC[q][1] + t * dy - y);
                            if (d < gap[h]) {
                                gap[h] = (float)d;
                                at[h] = p;
                                to[h] = q;
                                len[h] = (float)(half + d + absd(t - .5) * root(l2));
                            }
                        }
                    }
            }
        }
        for (int h = 0; h < nr; h++)
            if (up[h] == h && h != big && gap[h] < LOOSE && m < MAXE) {
                pa[m] = at[h];
                pb[m] = to[h];
                pl[m++] = len[h];
                up[h] = big;
                more = 1;
            }
        if (!more) break;
    }
    return m;
}
/* join the pieces: two hang together where an end of one lies within 8 m of the other */
API int roads(void) {
    static int bin[BINS50 * BINS50], nxt[MAXP], pa[MAXE], pb[MAXE], fill[MAXP];
    static float pl[MAXE];
    int m = 0;
    for (int i = 0; i < BINS50 * BINS50; i++) bin[i] = -1;
    for (int p = 0; p < nr; p++) {
        double x = (RC[p][0] + RC[p][2]) / 2, y = (RC[p][1] + RC[p][3]) / 2;
        int b = clampi((int)(y / 50), 0, BINS50 - 1) * BINS50 + clampi((int)(x / 50), 0, BINS50 - 1);
        nxt[p] = bin[b];
        bin[b] = p;
        RQ[p] = RO[p] >= 0 ? PQ[RO[p]] : -1;
    }
    for (int p = 0; p < nr; p++)
        for (int k = 0; k < 4; k += 2) {
            double x = RC[p][k], y = RC[p][k + 1], half = hyp(RC[p][2] - RC[p][0], RC[p][3] - RC[p][1]) / 2;
            int i = (int)(x / 50), j = (int)(y / 50);
            for (int jj = j - 1; jj <= j + 1; jj++)
                for (int ii = i - 1; ii <= i + 1; ii++) {
                    if (ii < 0 || jj < 0 || ii >= BINS50 || jj >= BINS50) continue;
                    for (int q = bin[jj * BINS50 + ii]; q >= 0; q = nxt[q]) {
                        if (q == p) continue;
                        double dx = RC[q][2] - RC[q][0], dy = RC[q][3] - RC[q][1], l2 = dx * dx + dy * dy,
                               t = l2 > 0 ? ((x - RC[q][0]) * dx + (y - RC[q][1]) * dy) / l2 : 0;
                        t = t < 0 ? 0 : t > 1 ? 1 : t;
                        if (sq(RC[q][0] + t * dx - x) + sq(RC[q][1] + t * dy - y) <= 64 && m < MAXE) {
                            pa[m] = p;
                            pb[m] = q;
                            pl[m++] = (float)(half + absd(t - .5) * root(l2));
                        }
                    }
                }
        }
    m = join(m, bin, nxt, pa, pb, pl);
    if (m * 2 > MAXE) return -1;
    for (int p = 0; p <= nr; p++) e0[p] = 0;
    for (int i = 0; i < m; i++) {
        e0[pa[i]]++;
        e0[pb[i]]++;
    }
    {
        int t = 0;
        for (int p = 0; p <= nr; p++) {
            int v = p < nr ? e0[p] : 0;
            e0[p] = t;
            t += v;
        }
    }
    for (int p = 0; p < nr; p++) fill[p] = e0[p];
    for (int i = 0; i < m; i++) {
        et[fill[pa[i]]] = pb[i];
        el[fill[pa[i]]++] = pl[i];
        et[fill[pb[i]]] = pa[i];
        el[fill[pb[i]]++] = pl[i];
    }
    /* each neighbour once */
    {
        int w = 0;
        for (int p = 0; p < nr; p++) {
            int w0 = w;
            for (int i = e0[p]; i < fill[p]; i++) {
                int j = w0;
                while (j < w && et[j] != et[i]) j++;
                if (j < w) {
                    if (el[i] < el[j]) el[j] = el[i];
                } else {
                    et[w] = et[i];
                    el[w++] = el[i];
                }
            }
            e0[p] = w0;
        }
        e0[nr] = w;
    }
    for (int p = 0; p < nr; p++) net[p] = -1;
    {
        int parts = 0;
        for (int a = 0; a < nr; a++)
            if (net[a] < 0) {
                int k = 0;
                fill[k++] = a;
                net[a] = parts;
                while (k) {
                    int p = fill[--k];
                    for (int i = e0[p]; i < e0[p + 1]; i++)
                        if (net[et[i]] < 0) {
                            net[et[i]] = parts;
                            fill[k++] = et[i];
                        }
                }
                parts++;
            }
    }
    for (int q = 0; q <= nq; q++) q0p[q] = 0;
    for (int p = 0; p < nr; p++)
        if (RQ[p] >= 0 && RK[p] < 4) q0p[RQ[p]]++;
    {
        int t = 0;
        for (int q = 0; q <= nq; q++) {
            int v = q < nq ? q0p[q] : 0;
            q0p[q] = t;
            t += v;
        }
    }
    {
        static int f2[MAXQ];
        for (int q = 0; q < nq; q++) f2[q] = q0p[q];
        for (int p = 0; p < nr; p++)
            if (RQ[p] >= 0 && RK[p] < 4) qpl[f2[RQ[p]]++] = p;
    }
    for (int i = 0; i < ns; i++) {
        double best = 200 * 200;
        SR[i] = -1;
        int b = clampi((int)(SP[i][0] / 50), 0, BINS50 - 1), d = clampi((int)(SP[i][1] / 50), 0, BINS50 - 1);
        for (int jj = d - 4; jj <= d + 4; jj++)
            for (int ii = b - 4; ii <= b + 4; ii++)
                if (ii >= 0 && jj >= 0 && ii < BINS50 && jj < BINS50)
                    for (int q = bin[jj * BINS50 + ii]; q >= 0; q = nxt[q]) {
                        double l = sq((RC[q][0] + RC[q][2]) / 2 - SP[i][0]) + sq((RC[q][1] + RC[q][3]) / 2 - SP[i][1]);
                        if (l < best) {
                            best = l;
                            SR[i] = q;
                        }
                    }
    }
    {
        int big = 0;
        for (int p = 0; p < nr; p++) fill[p] = 0;
        for (int p = 0; p < nr; p++)
            if (++fill[net[p]] > fill[big]) big = net[p];
        for (int i = 0; i < ns; i++) alone[i] = SR[i] >= 0 && net[SR[i]] != big;
    }
    memset(SHUT, 0, sizeof SHUT);
    memset(NOGO, 0, sizeof NOGO);
    car_at = -1;
    return nr;
}
/* order_: pieces in the order in which the car reaches them */
static int heap_[MAXP], in_heap[MAXP], hn, order_[MAXP], no_;
/* so that a short drive does not have to clear 40,000 entries */
static u32 mark_[MAXP], round_;
static void heap_up(int i) {
    int c = heap_[i];
    while (i > 0) {
        int p = (i - 1) / 2;
        if (CAR[heap_[p]] <= CAR[c]) break;
        heap_[i] = heap_[p];
        in_heap[heap_[i]] = i;
        i = p;
    }
    heap_[i] = c;
    in_heap[c] = i;
}
static void heap_down(int i) {
    int c = heap_[i];
    for (;;) {
        int k = 2 * i + 1;
        if (k >= hn) break;
        if (k + 1 < hn && CAR[heap_[k + 1]] < CAR[heap_[k]]) k++;
        if (CAR[heap_[k]] >= CAR[c]) break;
        heap_[i] = heap_[k];
        in_heap[heap_[i]] = i;
        i = k;
    }
    heap_[i] = c;
    in_heap[c] = i;
}
/* seconds by road from one piece to all others, not over water that the crew has stood before, and four times as long
 * through squares where water was seen */
API void by_road(int from, double limit) {
    round_++;
    hn = no_ = 0;
    if (from < 0) return;
    CAR[from] = 0;
    via[from] = -1;
    mark_[from] = round_;
    heap_[hn++] = from;
    in_heap[from] = 0;
    while (hn) {
        int c = heap_[0];
        in_heap[c] = -2;
        if (--hn) {
            heap_[0] = heap_[hn];
            heap_down(0);
        }
        order_[no_++] = c;
        if (CAR[c] > limit) break;
        for (int i = e0[c]; i < e0[c + 1]; i++) {
            int b = et[i];
            if (SHUT[b] == 1 || (mark_[b] == round_ && in_heap[b] == -2)) continue;
            float t = CAR[c] + el[i] * (SHUT[b] ? 4 : 1) / (float)G[G_DRIVE];
            if (mark_[b] != round_) {
                mark_[b] = round_;
                CAR[b] = t;
                via[b] = c;
                heap_[hn] = b;
                in_heap[b] = hn++;
                heap_up(in_heap[b]);
            } else if (t < CAR[b]) {
                CAR[b] = t;
                via[b] = c;
                heap_up(in_heap[b]);
            }
        }
    }
}
static double car_to(int p) { return mark_[p] == round_ && in_heap[p] == -2 ? CAR[p] : BIG; }
/* seconds from where the car stands to a piece. Two nets that do not touch are a gap in the map: count the straight
 * line two and a half times. That is for a crew that chose such a place itself. BIG when water closes every road. */
static double mid_to_mid(int a, int b) {
    return hyp((RC[a][0] + RC[a][2] - RC[b][0] - RC[b][2]) / 2, (RC[a][1] + RC[a][3] - RC[b][1] - RC[b][3]) / 2);
}
API double by_car(int p) {
    if (p < 0 || car_at < 0) return 0;
    double t = car_to(p);
    return t < BIG ? t : net[p] != net[car_at] ? 2.5 * mid_to_mid(p, car_at) / G[G_DRIVE] : BIG;
}

/* the pieces from there back to where the car stands, after by_road. Returns how many, 0 when there is no way */
API int WAY[MAXP];
API int way(int p) {
    int n = 0;
    if (p < 0 || car_to(p) >= BIG) return 0;
    for (; p >= 0 && n < MAXP; p = via[p]) WAY[n++] = p;
    return n;
}

/* ---------- choosing the squares of one flight ---------- */
static int pos_of[MAXQ];
static u32 tag[MAXQ], tick;
/* time of R without detours, quick enough to call often */
static double tour(const double *d, int s) {
    double x = SP[s][0], y = SP[s][1], z0 = above(d, s), z = z0, t = lift(d, s, z), ux = 0, uy = 0;
    for (int i = 0; i <= nR; i++) {
        double X = i < nR ? QX[R[i]] : SP[s][0], Y = i < nR ? QY[R[i]] : SP[s][1], Z = i < nR ? QZ[R[i]] : z0;
        t += leg(d, x, y, z, X, Y, Z) + turn(d, ux, uy, X - x, Y - y) + (i < nR ? d[D_STOP] : 0);
        if (hyp(X - x, Y - y) >= 1) {
            ux = X - x;
            uy = Y - y;
        }
        x = X;
        y = Y;
        z = Z;
    }
    return nR ? t + drop(d, s, z0) : 0;
}
/* A round trip flies as far against the wind as with it. So the price of a line depends on its direction: across the
 * wind is cheap, along it dear for a small drone. Worked out once per flight, by how much of the wind lies along the
 * line. */
static float windy[65];
static double w_x, w_y;
static void wind_table(const double *d) {
    double w = hyp(G[G_WX], G[G_WY]), v = d[D_SPEED];
    w_x = w > .5 ? G[G_WX] / w : 0;
    w_y = w > .5 ? G[G_WY] / w : 0;
    for (int i = 0; i <= 64; i++) {
        double al = w * i / 64, a = root(maxd(0, sq(d[D_AIR]) - w * w + al * al)), f = maxd(1.5, mind(v, a + al)),
               b = maxd(1.5, mind(v, a - al));
        windy[i] = w > .5 ? (float)(v * (1 / f + 1 / b) / 2) : 1;
    }
}
static double far(double dx, double dy) {
    double l = hyp(dx, dy);
    return l < 1 ? l : l * windy[(int)(64 * mind(1, absd(dx * w_x + dy * w_y) / l))];
}
/* straight distance between squares, or the take-off spot if -1, with a heavy price for cutting the airport circle */
static double qd(int a, int b, int s) {
    double x = a < 0 ? SP[s][0] : QX[a], y = a < 0 ? SP[s][1] : QY[a], X = b < 0 ? SP[s][0] : QX[b],
           Y = b < 0 ? SP[s][1] : QY[b], l = hyp(X - x, Y - y), l0 = l;
    l = l < 1 ? l : l * windy[(int)(64 * mind(1, absd((X - x) * w_x + (Y - y) * w_y) / l))];
    if (!G[G_AIRPORT] && (a < 0 ? sa[s] : qa[a]) + (b < 0 ? sa[s] : qa[b]) < l0 && cuts(x, y, X, Y)) l += 1e5;
    if ((a < 0 ? sw_[s] : qw_[a]) + (b < 0 ? sw_[s] : qw_[b]) < l0 && walled(x, y, X, Y)) l += 1e5;
    return l;
}
/* Shorten the round trip: turn stretches of it round, and move one, two or three squares to a better place. The price
 * of every bend counts, and so does the wind. */
static double TX[MAXR + 4], TY[MAXR + 4], TZ[MAXR + 4];
static float TA[MAXR + 4], TW[MAXR + 4];
static double tleg(int a, int b) {
    double dx = TX[b] - TX[a], dy = TY[b] - TY[a], l = hyp(dx, dy),
           p = l < 1 ? l : l * windy[(int)(64 * mind(1, absd(dx * w_x + dy * w_y) / l))];
    if (!G[G_AIRPORT] && TA[a] + TA[b] < l && cuts(TX[a], TY[a], TX[b], TY[b])) p += 1e5;
    return TW[a] + TW[b] < l && walled(TX[a], TY[a], TX[b], TY[b]) ? p + 1e5 : p;
}
static double tturn(const double *d, int a, int b, int c) {
    return a < 0 || c < 0 ? 0 : turn(d, TX[b] - TX[a], TY[b] - TY[a], TX[c] - TX[b], TY[c] - TY[b]) * d[D_SPEED];
}
static int tdark(int s, int a, int b) { return shaded(s, TX[a], TY[a], TZ[a], TX[b], TY[b], TZ[b]); }
static void tidy(const double *d, int s) {
    /* 1..n: the squares, 0 and n + 1: the take-off spot */
    int n = nR, T[MAXR + 4];
    if (n < 3) return;
    TX[0] = TX[n + 1] = SP[s][0];
    TY[0] = TY[n + 1] = SP[s][1];
    TZ[0] = TZ[n + 1] = above(d, s);
    TA[0] = TA[n + 1] = sa[s];
    TW[0] = TW[n + 1] = sw_[s];
    for (int i = 1; i <= n; i++) {
        int q = R[i - 1];
        TX[i] = QX[q];
        TY[i] = QY[q];
        TZ[i] = QZ[q];
        TA[i] = qa[q];
        TW[i] = qw_[q];
    }
    for (int i = 0; i <= n + 1; i++) T[i] = i;
#define AT(i) ((i) < 0 || (i) > n + 1 ? -1 : T[i])
    for (int pass = 0, moved = 1; moved && pass < 14; pass++) {
        moved = 0;
        /* turn a stretch round */
        for (int i = 1; i < n; i++) {
            for (int j = i + 1; j <= n; j++) {
                int a = T[i - 1], b = T[i], e = T[j], f = T[j + 1];
                double gain = tleg(a, b) + tleg(e, f) - tleg(a, e) - tleg(b, f);
                if (gain < -45) continue;
                gain += tturn(d, AT(i - 2), a, b) + tturn(d, a, b, T[i + 1]) + tturn(d, T[j - 1], e, f) +
                        tturn(d, e, f, AT(j + 2)) - tturn(d, AT(i - 2), a, e) - tturn(d, a, e, T[j - 1]) -
                        tturn(d, T[i + 1], b, f) - tturn(d, b, f, AT(j + 2));
                if (gain < 2 || tdark(s, a, e) || (j < n && tdark(s, b, f))) continue;
                for (int l = i, r = j; l < r; l++, r--) {
                    int t = T[l];
                    T[l] = T[r];
                    T[r] = t;
                }
                moved = 1;
            }
        }
        /* move one, two or three squares to another place */
        for (int k = 1; k <= 3; k++)
            for (int i = 1; i + k - 1 <= n; i++) {
                int a = T[i - 1], b = T[i], e = T[i + k - 1], f = T[i + k];
                double out = tleg(a, b) + tleg(e, f) - tleg(a, f);
                if (out < 5) continue;
                double bg = 2;
                int bj = -1, br = 0;
                if (i + k <= n && tdark(s, a, f)) continue;
                double o1 = out + tturn(d, AT(i - 2), a, b) + tturn(d, a, b, k > 1 ? T[i + 1] : f) +
                            (k > 1 ? tturn(d, T[i + k - 2], e, f) : 0) + tturn(d, e, f, AT(i + k + 1)) -
                            tturn(d, AT(i - 2), a, f) - tturn(d, a, f, AT(i + k + 1));
                for (int j = 0; j <= n; j++) {
                    if (j >= i - 1 && j <= i + k - 1) continue;
                    int x = T[j], y = T[j + 1];
                    double xy = tleg(x, y);
                    for (int r = 0; r < 2; r++) {
                        int g = r ? e : b, h = r ? b : e;
                        double in = tleg(x, g) + tleg(h, y) - xy;
                        if (o1 - in < bg - 20) continue;
                        int g2 = k > 1 ? (r ? T[i + k - 2] : T[i + 1]) : y,
                            h2 = k > 1 ? (r ? T[i + 1] : T[i + k - 2]) : x, px = j - 1 == i + k - 1 ? a : AT(j - 1),
                            ny = j + 2 == i ? f : AT(j + 2);
                        if (j - 1 >= i && j - 1 <= i + k - 1) px = a;
                        if (j + 2 >= i && j + 2 <= i + k - 1) ny = f;
                        double t = in + tturn(d, px, x, g) + tturn(d, x, g, g2) + (k > 1 ? tturn(d, h2, h, y) : 0) +
                                   tturn(d, h, y, ny) - tturn(d, px, x, y) - tturn(d, x, y, ny);
                        if (o1 - t > bg && !tdark(s, x, g) && (j == n || !tdark(s, h, y))) {
                            bg = o1 - t;
                            bj = j;
                            br = r;
                        }
                        if (k == 1) break;
                    }
                }
                if (bj < 0) continue;
                int seg[3];
                for (int z = 0; z < k; z++) seg[z] = T[i + z];
                if (bj > i) {
                    for (int z = i; z + k <= bj; z++) T[z] = T[z + k];
                    bj -= k;
                } else
                    for (int z = i + k - 1; z - k > bj; z--) T[z] = T[z - k];
                for (int z = 0; z < k; z++) T[bj + 1 + z] = br ? seg[k - 1 - z] : seg[z];
                moved = 1;
            }
    }
    static int old[MAXR];
    memcpy(old, R, sizeof(int) * (u32)n);
    for (int i = 1; i <= n; i++) R[i - 1] = old[T[i] - 1];
}
static int full(const double *d) { return nR >= MAXR || (d[D_CAP] > 0 && d[D_FILM] <= 0 && nR >= d[D_CAP]); }
static int low(int q, int s) { return QZ[q] < SG[s] + LEAST; }
/* the squares that the flight in hand may take: those with the number of this round */
static u32 can[MAXQ];
static int usable(int q) { return can[q] == tick && tag[q] != tick; }

/* Fill one battery from spot s. away: how much a square outside this crew's own slice counts, 0 to 1. simple: nearest
 * street first, no planning. */
static double choose(int dr, int s, double away, int simple) {
    const double *d = D[dr];
    double use = d[D_USE], range = d[D_RANGE], v = d[D_SPEED], size = G[G_SIZE], sx = SP[s][0], sy = SP[s][1];
    double x = sx, y = sy, z0 = above(d, s), z = z0, t = lift(d, s, z), end = drop(d, s, z0), ux = 0, uy = 0;
    int b = -1;
    nR = 0;
    tick++;
    wind_table(d);
    memset(bw, 0, sizeof bw);
    memset(bn, 0, sizeof bn);
    memset(bx, 0, sizeof bx);
    memset(by, 0, sizeof by);
    /* the squares this flight may take, once, so that the loops below stay short */
    static int pick[MAXQ];
    int np_ = 0;
    horizon(s, range);
    for (int q = 0; q < nq; q++)
        if (!SKIP[q] && !WHY[q] && !low(q, s) && sq(QX[q] - sx) + sq(QY[q] - sy) <= range * range &&
            (away > 0 || SLICE[q] == dr) && !hidden(q, s))
            can[q] = tick;
    for (int i = 0; i < nnot; i++)
        if (NOTS[i] == s) can[NOTQ[i]] = 0;
    for (int q = 0; q < nq; q++)
        if (can[q] == tick) pick[np_++] = q;
    for (int i = 0; i < np_ && !simple; i++) {
        int q = pick[i];
        double w = QW[q] * (SLICE[q] == dr || away >= 1 ? 1 : away);
        if (w <= 0) continue;
        int k = qb[q];
        bw[k] += (float)w;
        bn[k]++;
        bx[k] += QX[q];
        by[k] += QY[q];
    }
    for (;;) {
        /* nearest first, as a pilot would without a plan */
        if (simple) {
            int c = -1;
            double best = BIG;
            for (int i = 0; i < np_; i++) {
                int q = pick[i];
                if (tag[q] == tick) continue;
                double l = sq(QX[q] - x) + sq(QY[q] - y);
                if (l < best && !barred(x, y, QX[q], QY[q]) && !cuts(QX[q], QY[q], sx, sy) &&
                    !shaded(s, x, y, z, QX[q], QY[q], QZ[q])) {
                    best = l;
                    c = q;
                }
            }
            if (c < 0 || full(d)) break;
            double n = t + leg(d, x, y, z, QX[c], QY[c], QZ[c]) + turn(d, ux, uy, QX[c] - x, QY[c] - y) + d[D_STOP];
            if (n + leg(d, QX[c], QY[c], QZ[c], sx, sy, z0) + 2 * G[G_TURN] + end > use) break;
            t = n;
            ux = QX[c] - x;
            uy = QY[c] - y;
            x = QX[c];
            y = QY[c];
            z = QZ[c];
            R[nR++] = c;
            tag[c] = tick;
            continue;
        }
        /* carry on inside the block in hand */
        if (b >= 0) {
            int c = -1;
            double best = BIG, tc = 0;
            for (int i = bstart[b]; i < bstart[b + 1]; i++) {
                int q = blist[i];
                if (!usable(q)) continue;
                double tl = leg(d, x, y, z, QX[q], QY[q], QZ[q]), tt = turn(d, ux, uy, QX[q] - x, QY[q] - y),
                       l = maxd(far(QX[q] - x, QY[q] - y) / v, absd(QZ[q] - z) / d[D_UP]) + tt;
                if (l < best && !barred(x, y, QX[q], QY[q]) && !cuts(QX[q], QY[q], sx, sy) &&
                    !shaded(s, x, y, z, QX[q], QY[q], QZ[q])) {
                    best = l;
                    c = q;
                    tc = tl + tt;
                }
            }
            if (c >= 0 && !full(d) &&
                t + tc + d[D_STOP] + leg(d, QX[c], QY[c], QZ[c], sx, sy, z0) + 2 * G[G_TURN] + end <= use) {
                t += tc + d[D_STOP];
                ux = QX[c] - x;
                uy = QY[c] - y;
                x = QX[c];
                y = QY[c];
                z = QZ[c];
                R[nR++] = c;
                tag[c] = tick;
                continue;
            }
            bn[b] = 0;
            b = -1;
        }
        double best = 0, left = use - t - end, home = hyp(x - sx, y - sy);
        for (int k = 0; k < nb; k++)
            if (bn[k] > 0) {
                double cx = bx[k] / bn[k], cy = by[k] / bn[k], go = hyp(cx - x, cy - y), back = hyp(cx - sx, cy - sy),
                       work = bn[k] * (size / v + d[D_STOP] + .8), f = (left - (go + back) / v) / work;
                if (f <= .04) continue;
                if (f > 1) f = 1;
                double g = bw[k] * f / (go / v + work * f + .6 * maxd(0, back - home) / v);
                if (g > best) {
                    best = g;
                    b = k;
                }
            }
        if (b < 0 || full(d)) break;
    }
    if (simple || nR < 2) return nR ? tour(d, s) : 0;
    /* tidy the round trip, then spend the time saved on squares beside it */
    for (int round = 0; round < 3; round++) {
        static int keep[MAXR];
        double t0 = tour(d, s);
        int n0 = nR;
        memcpy(keep, R, sizeof(int) * (u32)nR);
        tidy(d, s);
        t = tour(d, s);
        if (t > t0 + .5) {
            memcpy(R, keep, sizeof(int) * (u32)n0);
            t = t0;
        }
        /* share of the spare time handed out in one go */
        int added = 0;
        double part = 1;
        for (int pass = 0; pass < 9 && !full(d) && use - t > 12; pass++) {
            static int cq[MAXQ], ce[MAXQ], ins[MAXR + 1];
            static float cr[MAXQ], cm[MAXQ];
            static u32 seen[MAXQ], look;
            int nc = 0;
            look++;
            for (int i = 0; i < nR; i++) pos_of[R[i]] = i;
            for (int i = 0; i < nR; i++) {
                int ci = (int)(QX[R[i]] / size), cj = (int)(QY[R[i]] / size);
                for (int j = cj - 2; j <= cj + 2; j++)
                    for (int k = ci - 2; k <= ci + 2; k++) {
                        if (j < 0 || k < 0 || j >= tw || k >= tw) continue;
                        int q = qg[j * tw + k];
                        if (q < 0 || seen[q] == look || !usable(q)) continue;
                        /* cheapest place in the tour, before or after a square close by */
                        seen[q] = look;
                        double m = BIG;
                        int e = -1;
                        for (int jj = j - 1; jj <= j + 1; jj++)
                            for (int kk = k - 1; kk <= k + 1; kk++) {
                                if (jj < 0 || kk < 0 || jj >= tw || kk >= tw) continue;
                                int o = qg[jj * tw + kk];
                                if (o < 0 || tag[o] != tick) continue;
                                int p = pos_of[o];
                                double before = qd(p ? R[p - 1] : -1, q, s) + qd(q, o, s) - qd(p ? R[p - 1] : -1, o, s),
                                       after = qd(o, q, s) + qd(q, p + 1 < nR ? R[p + 1] : -1, s) -
                                               qd(o, p + 1 < nR ? R[p + 1] : -1, s);
                                if (before < m) {
                                    m = before;
                                    e = p;
                                }
                                if (after < m) {
                                    m = after;
                                    e = p + 1;
                                }
                            }
                        if (e < 0) continue;
                        double more = m / v + d[D_STOP] + 1.2;
                        if (t + more > use - 4) continue;
                        cq[nc] = q;
                        ce[nc] = e;
                        cm[nc] = (float)more;
                        cr[nc++] = (float)(QW[q] * (SLICE[q] == dr || away >= 1 ? 1 : away) / more);
                    }
            }
            if (!nc) break;
            for (int i = 0; i <= nR; i++) ins[i] = -1;
            double t1 = t, lim = t + (use - 4 - t) * part;
            int put_in = 0;
            /* best value per second first, one new square per leg */
            for (;;) {
                int b2 = -1;
                for (int i = 0; i < nc; i++)
                    if (cr[i] > 0 && (b2 < 0 || cr[i] > cr[b2])) b2 = i;
                if (b2 < 0) break;
                cr[b2] = 0;
                if (ins[ce[b2]] >= 0 || t1 + cm[b2] > lim) continue;
                ins[ce[b2]] = cq[b2];
                t1 += cm[b2];
                if (nR + ++put_in >= MAXR || (d[D_CAP] > 0 && d[D_FILM] <= 0 && nR + put_in >= d[D_CAP])) break;
            }
            if (!put_in) break;
            static int old[MAXR];
            int n1 = nR;
            memcpy(old, R, sizeof(int) * (u32)nR);
            nR = 0;
            for (int i = 0; i <= n1; i++) {
                if (ins[i] >= 0) {
                    R[nR++] = ins[i];
                    tag[ins[i]] = tick;
                }
                if (i < n1) R[nR++] = old[i];
            }
            t1 = tour(d, s);
            if (t1 > use) {
                for (int i = 0; i <= n1; i++)
                    if (ins[i] >= 0) tag[ins[i]] = 0;
                memcpy(R, old, sizeof(int) * (u32)n1);
                nR = n1;
                part *= .55;
                continue;
            }
            t = t1;
            added += put_in;
        }
        if (!added) break;
    }
    return t;
}

/* Best next flight for a drone whose crew stands at a spot. Tries nearby spots too when the crew may move. Returns
 * seconds in the air, 0 if nothing is left. */
static double worth(int q, int dr, double away) { return SLICE[q] == dr || away >= 1 ? QW[q] : QW[q] * away; }
/* seconds from the landing at spot a until the drone can leave from spot b: pack up, drive, unpack. -1: the crew is on
 * the road already, or it waits where it is needed */
static double drive(int a, int b) {
    if (a == b) return 0;
    if (nr > 0 && !BLIND) return car_at < 0 ? 0 : (a < 0 ? G[G_PACK] * .57 : G[G_PACK]) + by_car(SR[b]);
    return a < 0 ? 0 : G[G_PACK] + 1.4 * hyp(SP[b][0] - SP[a][0], SP[b][1] - SP[a][1]) / G[G_DRIVE];
}
/* the same with the battery, which is changed while the car is moving */
static double rest_and_drive(int dr, int a, int b) { return maxd(D[dr][D_SWAP], drive(a, b)); }
/* rough value of one flight from a spot */
static double promise(int dr, int s, double away, double cap) {
    int r = (int)(mind(D[dr][D_RANGE], REACH) / 10), n = 0;
    double w = 0;
    horizon(s, r * 10);
    for (int i = near0[s]; i < near0[s + 1]; i++) {
        int q = nearq[i];
        if (neard[i] > r || SKIP[q] || WHY[q] || low(q, s) || hidden(q, s)) continue;
        w += worth(q, dr, away) * 150 / (150 + neard[i]);
        n++;
    }
    return n ? w * mind(1, cap / n) : 0;
}
API double plan_next(int dr, int from, double away, int simple) {
    static int bestR[MAXR];
    int bestn = 0, cand[MAXS], nc = 0;
    plan_rate = 0;
    double score = 0;
    plan_spot = -1;
    double cap = D[dr][D_USE] / (G[G_SIZE] / D[dr][D_SPEED] + D[dr][D_STOP] + .8), rest = D[dr][D_USE] + D[dr][D_SWAP];
    if (D[dr][D_CAP] > 0 && D[dr][D_FILM] <= 0) cap = mind(cap, D[dr][D_CAP]);
    if (from >= 0) cand[nc++] = from;
    /* rank other spots by the value within reach per minute lost driving */
    if (from < 0 || G[G_MOVES]) {
        static float pot[MAXS];
        if (nr > 0 && !BLIND && car_at >= 0) by_road(car_at, BIG);
        for (int s = 0; s < ns; s++) {
            double go = drive(from, s);
            pot[s] = !spot_ok[s] || !STOP[s] || NOGO[s] || alone[s] || s == from || (G[G_LATEST] > 0 && go > G[G_LATEST])
                         ? 0
                         : (float)(promise(dr, s, away, cap) / (rest + go));
        }
        for (int k = 0; k < 8; k++) {
            int b = -1;
            for (int s = 0; s < ns; s++)
                if (pot[s] > 0 && (b < 0 || pot[s] > pot[b])) b = s;
            if (b < 0) break;
            pot[b] = 0;
            cand[nc++] = b;
        }
    }
    for (int i = 0; i < nc; i++) {
        int s = cand[i];
        if (!spot_ok[s]) continue;
        double t = choose(dr, s, away, simple);
        if (!nR) continue;
        /* the exact path, with detours. Drop squares off the end until it fits the battery. */
        for (;;) {
            t = path(dr, s);
            int c = nR ? clips(s) : -1;
            if (c >= 0) {
                if (c >= nR) c = nR - 1;
                for (int k = c; k < nR - 1; k++) R[k] = R[k + 1];
                nR--;
                continue;
            }
            int much = D[dr][D_CAP] > 0 ? (D[dr][D_FILM] > 0 ? bends() : nW) - (int)D[dr][D_CAP] : 0;
            if (!nR || (t <= D[dr][D_USE] && much <= 0)) break;
            nR -= much > 1 ? much / 2 : 1 + (t > D[dr][D_USE] * 1.05 ? nR / 30 : 0);
            if (nR < 0) nR = 0;
        }
        if (nR < 1) continue;
        double w = 0;
        for (int k = 0; k < nR; k++) w += worth(R[k], dr, away);
        double took = t + rest_and_drive(dr, from, s), r = w / took;
        if (took >= BIG) continue;
        if (r > score) {
            score = r;
            bestn = nR;
            memcpy(bestR, R, sizeof(int) * (u32)nR);
            plan_spot = s;
        }
        if (simple) break;
    }
    plan_rate = score;
    nR = bestn;
    memcpy(R, bestR, sizeof(int) * (u32)bestn);
    if (!nR) {
        nW = 0;
        return plan_time = 0;
    }
    plan_time = path(dr, plan_spot);
    plan_home = home_height(plan_spot);
    bends();
    plan_value = 0;
    for (int k = 0; k < nR; k++) plan_value += QW[R[k]];
    return plan_time;
}

/* Rebuild a flight from its squares, as another phone does after a crew told it which squares it takes. */
API double route(int dr, int s) {
    plan_spot = s;
    plan_time = path(dr, s);
    plan_home = home_height(s);
    bends();
    plan_value = 0;
    for (int k = 0; k < nR; k++) plan_value += QW[R[k]];
    return plan_time;
}

/* How much a square in another crew's part counts, from the minutes since this crew last heard from the others. Fresh
   news: help out where the most water is likely. No news for ten minutes: own part first, others only when it is empty.
   After two hours stay in it, so that two drones do not meet over the same street.
   Two drones in touch choose freely: with only two parts, one of them can be the dry half of the town. */
API double away_for(double quiet, int drones) {
    return drones < 2 ? 1 : quiet < 10 ? drones < 3 ? 1 : G[G_FRESH] : quiet > 120 ? 0 : G[G_QUIET];
}

/* The town in parts, one per drone, around where the crews stand. A drone that films more squares an hour gets more of
 * them. */
static double cx[MAXD], cy[MAXD], bias[MAXD], part[MAXD];
static u8 first_cut[MAXQ];
API void slices(void) {
    static double w[MAXD], mx[MAXD], my[MAXD];
    double tot = 0;
    for (int k = 0; k < nd; k++) {
        int s = (int)D[k][D_SPOT], same = 0, before = 0;
        for (int j = 0; j < nd; j++)
            if ((int)D[j][D_SPOT] == s) {
                same++;
                before += j < k;
            }
        static const double c8[8] = {1, .707, 0, -.707, -1, -.707, 0, .707};
        int a = same > 1 ? before * 8 / same : 0;
        cx[k] = (s >= 0 ? SP[s][0] : GW * 50) + (same > 1 ? 900 * c8[a & 7] : 0);
        cy[k] = (s >= 0 ? SP[s][1] : GH * 50) + (same > 1 ? 900 * c8[(a + 6) & 7] : 0);
        bias[k] = 0;
    }
    for (int q = 0; q < nq; q++) {
        SLICE[q] = first_cut[q] = 0;
        if (!WHY[q]) tot += 1;
    }
    {
        double all = 0;
        for (int k = 0; k < nd; k++) {
            part[k] = D[k][D_USE] > 0
                          ? D[k][D_USE] / (G[G_SIZE] / D[k][D_SPEED] + D[k][D_STOP] + .8) / (D[k][D_USE] + D[k][D_SWAP])
                          : 1;
            all += part[k];
        }
        for (int k = 0; k < nd; k++) part[k] = 1 + (part[k] * nd / all - 1);
    }
    if (nd < 2 || tot <= 0) return;
    for (int it = 0; it < 70; it++) {
        for (int k = 0; k < nd; k++) w[k] = mx[k] = my[k] = 0;
        for (int q = 0; q < nq; q++) {
            if (WHY[q]) continue;
            int b = 0;
            double bd = BIG;
            for (int k = 0; k < nd; k++) {
                double l = hyp(QX[q] - cx[k], QY[q] - cy[k]) + bias[k];
                if (l < bd) {
                    bd = l;
                    b = k;
                }
            }
            SLICE[q] = (u8)b;
            w[b] += 1;
            mx[b] += QX[q];
            my[b] += QY[q];
        }
        for (int k = 0; k < nd; k++) {
            bias[k] += 900 * (w[k] * nd / tot / part[k] - 1) * (it < 40 ? 1 : .4);
            if (it < 30 && w[k] > 0) {
                cx[k] += .3 * (mx[k] / w[k] - cx[k]);
                cy[k] += .3 * (my[k] / w[k] - cy[k]);
            }
        }
    }
    memcpy(first_cut, SLICE, (u32)nq);
}
/* A drone that is out gives its part away: every square goes to the drone that is next in line for it. gone: one bit
 * per drone. */
API void take_over(bits gone) {
    memcpy(SLICE, first_cut, (u32)nq);
    if (!gone) return;
    for (int q = 0; q < nq; q++)
        if (gone >> first_cut[q] & 1) {
            int b = -1;
            double bd = BIG;
            for (int k = 0; k < nd; k++)
                if (!(gone >> k & 1)) {
                    double l = hyp(QX[q] - cx[k], QY[q] - cy[k]) + bias[k];
                    if (l < bd) {
                        bd = l;
                        b = k;
                    }
                }
            if (b >= 0) SLICE[q] = (u8)b;
        }
}

/* ---------- what the marks so far say about the streets nobody has seen ---------- */
API u8 SEEN[MAXQ]; /* 0 not seen, 1 dry, 2 water */
API float QB[MAXQ]; /* value of a square before any mark came in */
/* reach in metres, height step in metres, weight of the map in marks, weight of the map in wet squares over the whole
 * town, highest chance */
API float LK[5] = {250, 3, 2, 4, .9};
/* Water keeps together. A wet square makes its neighbours likelier, the low ones most. A dry one makes them less
   likely, the high ones most. And when the 25-year areas of a town turn out wet, the rest of them gets likelier
   everywhere. Writes QW from QB. */
API void learn(void) {
    static float a[MAXQ], b[MAXQ], z[MAXQ];
    double s = G[G_SIZE], l2 = sq(LK[0]), w[4] = {0}, up[4];
    int r = (int)(2.2 * LK[0] / s) + 1, any = 0;
    double e[4] = {0};
    for (int q = 0; q < nq; q++) {
        a[q] = b[q] = 0;
        if (!SEEN[q]) continue;
        any = 1;
        e[QL[q]] += P0[q];
        w[QL[q]] += SEEN[q] == 2;
    }
    if (!any) {
        memcpy(QW, QB, sizeof(float) * (u32)nq);
        return;
    }
    for (int l = 0; l < 4; l++) up[l] = (w[l] + LK[3]) / (e[l] + LK[3]);
    for (int q = 0; q < nq; q++) z[q] = (float)ground(QX[q], QY[q]);
    for (int q = 0; q < nq; q++)
        if (SEEN[q]) {
            int ci = (int)(QX[q] / s), cj = (int)(QY[q] / s), wet = SEEN[q] == 2;
            for (int j = cj - r; j <= cj + r; j++)
                for (int i = ci - r; i <= ci + r; i++) {
                    if (i < 0 || j < 0 || i >= tw || j >= tw) continue;
                    int o = qg[j * tw + i];
                    if (o < 0 || SEEN[o]) continue;
                    double d2 = sq(QX[o] - QX[q]) + sq(QY[o] - QY[q]), dz = z[o] - z[q],
                           h = maxd(0, wet ? dz : -dz) / LK[1], k = 1 / (sq(1 + d2 / l2) * (1 + h * h));
                    a[o] += (float)k;
                    if (wet) b[o] += (float)k;
                }
        }
    for (int q = 0; q < nq; q++) {
        double p = mind(LK[4], P0[q] * up[QL[q]]);
        p = (LK[2] * p + b[q]) / (LK[2] + a[q]);
        QW[q] = (float)(QB[q] * p / P0[q]);
    }
}

/* ---------- whole missions, for the forecast in the app and for the big test runs ---------- */
enum {
    M_SEED,
    M_HOURS,
    M_MODE,
    M_SYNC,
    M_LOSE,
    M_WINDERR,
    M_TIRED,
    M_SLOW,
    M_BLUR,
    M_LATE,
    M_LIVE,
    M_FILM,
    M_CALL,
    M_OUT,
    M_LEARN,
    M_FIND,
    M_DRAIN,
    M_FROM,
    M_SKY,
    M_EARLY,
    M_LAST
};
API double
    M[M_LAST]; /* mode: 0 this planner, 1 the same slices and routes but no sharing, 2 every pilot alone, nearest first,
                  3 slices on paper, flown nearest first. sync: share of the time a crew can reach the command post.
                  out: how long it cannot, minutes on average. live: share of the water that is marked while the drone
                  is over it, 0 when all marks wait for the landing. film: the marks left over come from the film, not
                  from photos. call: seconds until a mark of water is with the command post, 0 when crews only report
                  after landing. learn: plan the next flight with what was found. find: minutes without contact after
                  which a crew with water to report drives to where the phone last had a signal. early: share of the
                  flights that lose the remote somewhere on the way, for no reason that a map knows, and come home */
#define SKYH 72
/* the weather of a rehearsal, hour by hour from its start, when M_SKY says how many hours there are: wind at flying
 * height to the east and to the north in m/s, 1 for daylight, rain in mm an hour */
API float SKY[SKYH][4];
#define BINS 97 /* one every 5 minutes, up to 8 hours */
/* the flood of a rehearsal: 1 where a street of the square is under water. The planner never looks at it */
API u8 WET[MAXQ];
API float WV[MAXQ]; /* and how much street that is */
/* share marked by at least one crew: of the flooded streets, or of the value of all squares when WET is empty */
API float KNOWN[BINS];
API float POST[BINS]; /* the same for the command post */
/* when a crew first had a square marked, when the command post had it, and when a drone was first over it */
API float SEENAT[MAXQ], HEARD[MAXQ], PASSED[MAXQ];
/* O_NEAR: flights that came within 50 m and 8 m of height of another drone in the air. O_FLATNEAR: the same without
 * looking at height. O_BADSKY: flights that left at night or in more wind or rain than the drone may have. O_BADLINK:
 * flights planned out of sight of their remote. O_NOLINK: flights that came home because the signal was gone */
enum {
    O_FLIGHTS,
    O_SQUARES,
    O_TWICE,
    O_CUT,
    O_MINLEFT,
    O_LOW,
    O_FLAT,
    O_LOST,
    O_DONE,
    O_AIR,
    O_KM,
    O_BADAIR,
    O_BADLOW,
    O_BADHIGH,
    O_BADTOWER,
    O_MOVED,
    O_NEAR,
    O_FLATNEAR,
    O_BADHOME,
    O_BADSKY,
    O_BADLINK,
    O_NOLINK,
    O_LAST
};
API double OUT[O_LAST];
static u64 rs;
static double rnd(void) {
    rs += 0x9E3779B97F4A7C15ull;
    u64 z = rs;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return (double)((z ^ (z >> 31)) >> 11) * (1.0 / 9007199254740992.0);
}
static double bell(void) {
    double s = 0;
    for (int i = 0; i < 12; i++) s += rnd();
    return s - 6;
}
static double ln(double x) {
    int e = 0;
    if (x < 1e-12) x = 1e-12;
    while (x < .70710678) {
        x *= 2;
        e--;
    }
    double y = (x - 1) / (x + 1), z = y * y;
    return 2 * y * (1 + z * (1 / 3. + z * (.2 + z * (1 / 7. + z / 9)))) + e * .69314718056;
}
/* when each crew had a square on camera, and when it had it marked */
static float shot[MAXD][MAXQ], own[MAXD][MAXQ];
/* what the command post was told about flights: by whom, when, until when. And the news after landing: when, and
 * whether the square is open again */
static float told[MAXQ], until[MAXQ], undo[MAXQ];
static u8 whose[MAXQ], undone[MAXQ];
/* radio or phone between a crew and the command post: it comes and goes */
#define LINKS 40
static double lk[MAXD][LINKS], went[MAXD];
static int lk0[MAXD];
static void links(int k) {
    double p = M[M_SYNC], off = M[M_OUT] > 0 ? M[M_OUT] * 60 : 1800, t = 0;
    int on = rnd() < p;
    lk0[k] = on;
    went[k] = 0;
    for (int i = 0; i < LINKS; i++) {
        double u = rnd();
        t += p >= 1 || p <= 0 ? BIG : -(on ? off * p / (1 - p) : off) * ln(u);
        lk[k][i] = t;
        on = !on;
    }
}
static int changes(int k, double t) {
    int i = 0;
    while (i < LINKS && lk[k][i] <= t) i++;
    return i;
}
static double next_on(int k, double t) {
    int i = changes(k, t);
    return (i & 1) ^ lk0[k] ? t : i < LINKS ? lk[k][i] : BIG;
}
/* at the start all crews have the same plan */
static double last_on(int k, double t) {
    int i = changes(k, t);
    double l = (i & 1) ^ lk0[k] ? t : i > 0 ? lk[k][i - 1] : 0;
    return went[k] <= t ? maxd(l, went[k]) : l;
}

/* does a straight flight from a to b at these heights cross a power line with less than 10 m to spare above it, or too
 * little below it? */
static int hits_wire(double ax, double ay, double az, double bx_, double by_, double bz) {
    double dx = bx_ - ax, dy = by_ - ay;
    if (absd(dx) + absd(dy) < 1) return 0;
    for (int s = 0; s < nw; s++) {
        double ex = WR[s][2] - WR[s][0], ey = WR[s][3] - WR[s][1], det = dx * ey - dy * ex;
        if (absd(det) < 1e-6) continue;
        double t = ((WR[s][0] - ax) * ey - (WR[s][1] - ay) * ex) / det,
               u = ((WR[s][0] - ax) * dy - (WR[s][1] - ay) * dx) / det;
        if (t < 0 || t > 1 || u < 0 || u > 1) continue;
        double z = az + (bz - az) * t - wire_at(s, u);
        if (z < 10 && z > 15 - below(s)) return 1;
    }
    return 0;
}
/* check a finished path against the rules, every 8 m along each leg */
API void check(int s) {
    for (int i = 1; i < nW; i++) {
        double dx = W3[i][0] - W3[i - 1][0], dy = W3[i][1] - W3[i - 1][1], dz = W3[i][2] - W3[i - 1][2];
        int n = (int)(hyp(dx, dy) / 8) + 1;
        for (int k = 0; k <= n; k++) {
            double x = W3[i - 1][0] + dx * k / n, y = W3[i - 1][1] + dy * k / n, z = W3[i - 1][2] + dz * k / n;
            if (in_airport(x, y)) OUT[O_BADAIR]++;
            double cap = highest(x, y, 45) + 25; /* a step down lies on the edge of a square: 3 m either way is fine */
            for (int e = 0; e < 4; e++) {
                int i_ = gx(x + (e & 1 ? 3 : -3)), j_ = gy(y + (e & 2 ? 3 : -3));
                cap = maxd(cap, maxd(LO[j_][i_] + G[G_MAXAGL], over[j_][i_]) + 5);
            }
            if (z > cap) OUT[O_BADHIGH]++;
            if (z < highest(x, y, 0) + 20) OUT[O_BADLOW]++;
            for (int j = 0; j < ntall; j++) {
                int o = tall[j];
                if (sq(x - OB[o][0]) + sq(y - OB[o][1]) < sq(OB[o][2] + 5) && z < otop[o]) OUT[O_BADTOWER]++;
            }
        }
        OUT[O_BADTOWER] += hits_wire(W3[i - 1][0], W3[i - 1][1], W3[i - 1][2], W3[i][0], W3[i][1], W3[i][2]);
    }
    /* out of sight of the remote, up to the last square */
    if (LINK) {
        double gone = 0;
        int bad = 0, end = nW - 1;
        while (end > 0 && W3[end][3] != 1) end--;
        for (int i = 1; i <= end && !bad; i++) {
            double dx = W3[i][0] - W3[i - 1][0], dy = W3[i][1] - W3[i - 1][1], dz = W3[i][2] - W3[i - 1][2];
            int n = (int)(hyp(dx, dy) / 8) + 1;
            for (int k = 1; k <= n; k++) {
                double x = W3[i - 1][0] + dx * k / n, y = W3[i - 1][1] + dy * k / n;
                gone = W3[i - 1][2] + dz * k / n < sight(s, x, y) ? gone + hyp(dx, dy) / n : 0;
                bad |= gone > GAP + 40;
            }
        }
        OUT[O_BADLINK] += bad;
    }
    /* straight home from every 60 m of the path at the return height, as after a lost signal or a low battery. G_AR
     * holds 400 m to spare: the way home may use 100 m of them */
    int up[MAXO], nu = 0;
    for (int j = 0; j < ntall; j++)
        if (otop[tall[j]] > plan_home) up[nu++] = tall[j];
    for (int i = 1; i < nW; i++) {
        double dx = W3[i][0] - W3[i - 1][0], dy = W3[i][1] - W3[i - 1][1];
        int n = (int)(hyp(dx, dy) / 60) + 1, bad = 0;
        for (int k = 0; k < n && !bad; k++) {
            double x = W3[i - 1][0] + dx * k / n, y = W3[i - 1][1] + dy * k / n, hx = SP[s][0] - x, hy = SP[s][1] - y,
                   l2 = sq(hx) + sq(hy);
            int c = (int)(root(l2) / 45) + 1;
            for (int j = 0; j <= c && !bad; j++)
                bad = HI[gy(y + hy * j / c)][gx(x + hx * j / c)] + 20 > plan_home + .01;
            double t = l2 > 0 ? ((G[G_AX] - x) * hx + (G[G_AY] - y) * hy) / l2 : 0;
            t = t < 0 ? 0 : t > 1 ? 1 : t;
            if (!G[G_AIRPORT] && G[G_AR] > 100 &&
                sq(x + t * hx - G[G_AX]) + sq(y + t * hy - G[G_AY]) < sq(G[G_AR] - 100))
                bad = 1;
            for (int j = 0; j < nu && !bad; j++) {
                const float *o = OB[up[j]];
                t = l2 > 0 ? ((o[0] - x) * hx + (o[1] - y) * hy) / l2 : 0;
                t = t < 0 ? 0 : t > 1 ? 1 : t;
                bad = sq(x + t * hx - o[0]) + sq(y + t * hy - o[1]) < sq(o[2] + 5);
            }
            double z = maxd(plan_home, W3[i - 1][2] + (W3[i][2] - W3[i - 1][2]) * k / n);
            if (!bad) bad = hits_wire(x, y, z, SP[s][0], SP[s][1], z);
        }
        if (bad) {
            OUT[O_BADHOME]++;
            break;
        }
    }
}

/* where each drone was, every 2 seconds of its last flight */
#define TICKS 2400
static float track[MAXD][TICKS][3];
static double t_up[MAXD];
static int tn_[MAXD];
static void log_point(int k, double t, double x, double y, double z) {
    int i = (int)((t - t_up[k]) / 2);
    if (i >= TICKS) i = TICKS - 1;
    if (i < 0) i = 0;
    int a = tn_[k];
    for (int j = a; j <= i; j++) {
        double f = i >= a && a > 0 ? (double)(j - a + 1) / (i - a + 1) : 1;
        const float *p = track[k][a > 0 ? a - 1 : 0];
        float q[3] = {(float)(a > 0 ? p[0] + (x - p[0]) * f : x), (float)(a > 0 ? p[1] + (y - p[1]) * f : y),
                      (float)(a > 0 ? p[2] + (z - p[2]) * f : z)};
        track[k][j][0] = q[0];
        track[k][j][1] = q[1];
        track[k][j][2] = q[2];
    }
    if (i >= tn_[k]) tn_[k] = i + 1;
}
/* pilots at one take-off spot see each other */
static int by_spot(int k, int i) {
    return sq(track[k][i][0] - track[k][0][0]) + sq(track[k][i][1] - track[k][0][1]) < 120 * 120;
}
static void near_misses(int k) {
    int flat = 0, both = 0;
    for (int j = 0; j < nd; j++)
        if (j != k && tn_[j] > 0) {
            int off = (int)((t_up[k] - t_up[j]) / 2);
            for (int i = 0; i < tn_[k]; i++) {
                int m = i + off;
                if (m < 0 || m >= tn_[j]) continue;
                double dx = track[k][i][0] - track[j][m][0], dy = track[k][i][1] - track[j][m][1];
                if (dx * dx + dy * dy < 2500 && !by_spot(k, i) && !by_spot(j, m)) {
                    flat = 1;
                    if (absd(track[k][i][2] - track[j][m][2]) < 8) both = 1;
                }
            }
        }
    OUT[O_FLATNEAR] += flat;
    OUT[O_NEAR] += both;
}

API u8 WP[MAXP]; /* truth for the car: 1 where a piece is under water */
/* only for the replay: 1 when every crew knows from the start which streets are under water */
API int TOLD;
/* replay only: streets where the cars start, when there is more than one base */
API int BASE[8], nbase;
API u8 BADSPOT[MAXS]; /* truth for the crew: 1 where nobody can take off after all. They see it when they get there */
/* when the command post heard that a street is closed, what each crew has stood before, spots it gave up, and the piece
 * where its car is */
static float closed_at[MAXP];
static u8 closed[MAXD][MAXP], nogo[MAXD][MAXS];
static int pos_[MAXD];
/* seconds that all crews together spent driving to a spot, waiting for a battery or the weather, and how often one gave
 * up on a spot */
API double IDLE[3];
static void known_water(int k, double now, double news) {
    for (int p = 0; p < nr; p++) {
        int q = RQ[p];
        SHUT[p] = closed[k][p] || closed_at[p] <= news                         ? 1
                  : q >= 0 && WET[q] && (own[k][q] <= now || HEARD[q] <= news) ? 2
                                                                               : 0;
    }
}
/* The car of crew k drives to a piece, starting at time t. Water stops it: it turns round and looks for another way.
 * Returns the time it arrives. ok = 0 when it gave up: no road left, or more than twice as far as it thought. */
static double ride(int k, double t, int to, int *ok) {
    *ok = 1;
    if (to < 0 || pos_[k] < 0) {
        pos_[k] = to;
        return t;
    }
    static int road[MAXP];
    double first = -1, t0 = t;
    for (int tries = 0; tries < 60; tries++) {
        by_road(pos_[k], BIG);
        double far = car_to(to);
        if (far >= BIG) {
            if (net[to] != net[pos_[k]]) {
                t += 2.5 * mid_to_mid(to, pos_[k]) / G[G_DRIVE];
                pos_[k] = to;
                return t;
            }
            *ok = 0;
            return t;
        }
        if (first < 0)
            first = far;
        else if (t - t0 + far > 2 * first + 600) {
            *ok = 0;
            return t;
        }
        int n = 0, at = pos_[k], hit = 0;
        for (int p = to; p != at; p = via[p]) road[n++] = p;
        for (int i = n - 1; i >= 0; i--) {
            int p = road[i];
            if (WP[p]) {
                closed[k][p] = SHUT[p] = 1;
                closed_at[p] = (float)mind(closed_at[p], next_on(k, t) + 90);
                t += 45;
                ON_WATER(k, t, p);
                hit = 1;
                break;
            }
            int was = pos_[k];
            for (int j = e0[was]; j < e0[was + 1]; j++)
                if (et[j] == p) {
                    t += el[j] / G[G_DRIVE];
                    break;
                }
            pos_[k] = p;
            ON_DRIVE(k, t, p);
        }
        if (!hit) return t;
    }
    *ok = 0;
    return t;
}
/* May drone k fly in the hour of time t? The wind up there, the rain and the light decide. */
/* The ground of the replay: every 30 m, in quarter metres, closer to the truth than the map of the planner. RAWS: 1
 * when it is filled in. Then a hill in the way costs signal, as an edge does at 2.4 GHz, for a remote that reaches 8 km
 * in the open, and a drone that hears nothing for three seconds comes home */
#define RW (GW * 10 / 3)
#define RH ((GH * 10 + 2) / 3)
API u16 RAW[RH][RW];
API int RAWS;
static double raw_at(double x, double y) {
    double u = x / 30 - .5, v = y / 30 - .5;
    int i = clampi((int)u, 0, RW - 2), j = clampi((int)v, 0, RH - 2);
    double a = u - i, b = v - j;
    a = a < 0 ? 0 : a > 1 ? 1 : a;
    b = b < 0 ? 0 : b > 1 ? 1 : b;
    return ((RAW[j][i] * (1 - a) + RAW[j][i + 1] * a) * (1 - b) +
            (RAW[j + 1][i] * (1 - a) + RAW[j + 1][i + 1] * a) * b) /
           4;
}
static int silent(double ax, double ay, double eye, double x, double y, double z) {
    double dx = x - ax, dy = y - ay, l = hyp(dx, dy), v = -9;
    int n = (int)(l / 30);
    for (int k = 1; k <= n; k++) {
        double d = l * k / (n + 1), e = l - d;
        if (d < 60) continue;
        if (e < 30) break;
        v = maxd(v, (raw_at(ax + dx * d / l, ay + dy * d / l) - eye - (z - eye) * d / l) * root(16 * l / (d * e)));
    }
    return v > -.78 && 2.213 * (root(sq(v - .1) + 1) + v - .1) > 8000 / l;
}
/* squares where a crew has lost the signal: from which spot, and when */
#define DEAF 300
static int deaf_s[MAXD][DEAF], deaf_q[MAXD][DEAF], deaf_n[MAXD];
static float deaf_t[MAXD][DEAF];
static double calm_use[MAXD];
static int sky_(double t) { return clampi((int)(t / 3600), 0, (int)M[M_SKY] - 1); }
static int may_fly(int k, double t) {
    if (M[M_SKY] <= 0) return 1;
    const float *s = SKY[sky_(t)];
    return s[2] > 0 && hyp(s[0], s[1]) <= D[k][D_WIND] + 1e-6 && s[3] <= D[k][D_RAIN] + 1e-6;
}
static double when_fly(int k, double t) {
    if (M[M_SKY] <= 0 || may_fly(k, t)) return t;
    for (int h = (int)(t / 3600) + 1; h < (int)M[M_SKY]; h++)
        if (may_fly(k, h * 3600. + 1)) return h * 3600. + 1;
    return BIG;
}
static void sky(int k, double t) {
    if (M[M_SKY] <= 0) return;
    const float *s = SKY[sky_(t)];
    G[G_WX] = s[0];
    G[G_WY] = s[1];
    for (int j = 0; j < nd; j++) D[j][D_USE] = calm_use[j] * (1 - .015 * hyp(s[0], s[1]));
    (void)k;
}
API double simulate(void) {
    double end = M[M_HOURS] * 3600, wx = G[G_WX], wy = G[G_WY], freeAt[MAXD], pack[MAXD][8], gone_t[MAXD],
           hub[MAXD][4] = {{0}};
    int spot[MAXD], alive[MAXD], nbatt[MAXD], mode = (int)M[M_MODE], live = mode == 0 && M[M_LIVE] > 0,
                                              call = mode == 0 && M[M_CALL] > 0, teach = mode == 0 && M[M_LEARN] > 0;
    rs = (u64)M[M_SEED] * 0x2545F4914F6CDD1Dull + 77;
    for (int i = 0; i < O_LAST; i++) OUT[i] = 0;
    OUT[O_MINLEFT] = 1;
    for (int q = 0; q < nq; q++) {
        SEENAT[q] = HEARD[q] = PASSED[q] = told[q] = undo[q] = (float)BIG;
        until[q] = 0;
        whose[q] = 255;
        undone[q] = 0;
    }
    for (int k = 0; k < nd; k++)
        for (int q = 0; q < nq; q++) shot[k][q] = own[k][q] = (float)BIG;
    memcpy(QB, QW, sizeof(float) * (u32)nq);
    double wind = hyp(wx, wy);
    nz = 0;
    layer(D[0][D_AGL]);
    for (int k = 0; k < nd; k++) {
        spot[k] = (int)D[k][D_SPOT];
        alive[k] = 1;
        gone_t[k] = BIG;
        freeAt[k] = D[k][D_START] + (M[M_LATE] > 0 ? M[M_LATE] * rnd() : 0);
        links(k);
        nbatt[k] = clampi((int)D[k][D_BATT], 1, 8);
        for (int b = 0; b < 8; b++) pack[k][b] = 0;
    }
    for (int k = 0; k < MAXD; k++) tn_[k] = deaf_n[k] = 0;
    int roads_ = nr > 0;
    for (int k = 0; k < MAXD; k++) pos_[k] = roads_ && M[M_FROM] > 0 ? (int)M[M_FROM] - 1 : -1;
    for (int i = 0; i < 3; i++) IDLE[i] = 0;
    double used[MAXD];
    for (int k = 0; k < MAXD; k++) used[k] = -1;
    if (roads_) {
        memset(closed, 0, sizeof closed);
        for (int p = 0; p < nr; p++) closed_at[p] = TOLD && WP[p] ? 0 : (float)BIG;
        memset(nogo, 0, sizeof nogo);
    }
    for (int k = 0; k < nd; k++) calm_use[k] = D[k][D_USE];
    sky(0, 0);
    slices();
    /* several bases: the crew of a part starts from the base nearest to it */
    for (int k = 0; k < nd && roads_ && nbase > 0; k++) {
        double best = BIG;
        for (int b = 0; b < nbase; b++) {
            double l = hyp((RC[BASE[b]][0] + RC[BASE[b]][2]) / 2 - cx[k], (RC[BASE[b]][1] + RC[BASE[b]][3]) / 2 - cy[k]);
            if (l < best) {
                best = l;
                pos_[k] = BASE[b];
            }
        }
    }
    for (int guard = 0; guard < 4000; guard++) {
        int k = -1;
        for (int i = 0; i < nd; i++)
            if (alive[i] && freeAt[i] < end && (k < 0 || freeAt[i] < freeAt[k])) k = i;
        if (k < 0) break;
        /* a charged battery must be ready */
        int b = 0;
        for (int i = 1; i < nbatt[k]; i++)
            if (pack[k][i] < pack[k][b]) b = i;
        double full_ = maxd(pack[k][b], when_fly(k, freeAt[k])), now = maxd(freeAt[k], full_);
        if (now >= end) {
            freeAt[k] = end;
            continue;
        }
        /* A crew that has to wait, for a battery, for daylight or for the wind, first drives to where its next flight
         * is best, and waits there. until_: when the wait is over, 0 when the drone can go now */
        double until_ = 0;
        if (now > freeAt[k] + 1) {
            if (roads_ && !STAY && spot[k] >= 0 && used[k] != now && now > freeAt[k] + 60) {
                used[k] = until_ = now;
                now = freeAt[k];
            } else {
                IDLE[1] += now - freeAt[k];
                freeAt[k] = now;
                continue;
            }
        }
        double when = until_ > 0 ? until_ : now;
        /* what this crew knows right now: its own marks, and what the command post knew when they last had contact */
        /* a drone that the wind or the rain keeps down gives its part away as long as that lasts */
        double news = mode ? -1 : last_on(k, now);
        bits gone = 0;
        for (int j = 0; j < nd; j++)
            if (j != k && (gone_t[j] <= news || (mode == 0 && !may_fly(j, when)))) gone |= (bits)1 << j;
        sky(k, when);
        wind = hyp(G[G_WX], G[G_WY]);
        int dark = M[M_SKY] > 0 && SKY[sky_(when)][2] <= 0;
        if (mode == 0) take_over(gone);
        for (int q = 0; q < nq; q++) {
            int mine = own[k][q] <= now, theirs = HEARD[q] <= news,
                busy = told[q] <= news && whose[q] != k && (undo[q] <= news ? !undone[q] : until[q] > now);
            SKIP[q] = shot[k][q] <= now || theirs ? 1 : busy ? 2 : 0;
            SEEN[q] = mine || theirs ? WET[q] ? 2 : 1 : 0;
        }
        if (teach) learn();
        if (roads_) {
            known_water(k, now, news);
            car_at = pos_[k];
            memcpy(NOGO, nogo[k], (u32)ns);
        }
        /* the crew knows when the sun sets, and the forecast */
        {
            double lim = 0;
            if (M[M_SKY] > 0) {
                int h = sky_(when);
                while (h < (int)M[M_SKY] && may_fly(k, h * 3600. + 1)) h++;
                lim = maxd(1, h * 3600. - now);
            }
            G[G_LATEST] = lim;
        }
        double away = mode & 1 ? 0 : mode == 2 ? 1 : away_for((now - news) / 60, nd - __builtin_popcountll(gone));
        layer(D[k][D_AGL]);
        nnot = 0;
        for (int j = 0; j < nd; j++)
            for (int i = 0; i < deaf_n[j] && nnot < MAXNOT; i++)
                if (j == k || deaf_t[j][i] <= news) {
                    NOTS[nnot] = deaf_s[j][i];
                    NOTQ[nnot++] = deaf_q[j][i];
                }
        double change = D[k][D_SWAP];
        if (until_ > 0) D[k][D_SWAP] += until_ - now; /* what can be driven in the meantime costs nothing */
        double t = plan_next(k, spot[k], away, mode >= 2);
        D[k][D_SWAP] = change;
        if (until_ > 0 && (t <= 0 || !nR || plan_spot == spot[k])) { /* nothing to gain by moving */
            IDLE[1] += until_ - now;
            freeAt[k] = until_;
            continue;
        }
        /* night: everybody rests and charges */
        if (dark) {
            double h = now;
            while (h < end && SKY[sky_(h)][2] <= 0 && (int)(h / 3600) < (int)M[M_SKY] - 1)
                h = ((int)(h / 3600) + 1) * 3600. + 1;
            if (SKY[sky_(h)][2] <= 0) h = end;
            for (int i = 0; i < nbatt[k]; i++) pack[k][i] = mind(pack[k][i], h);
            for (int i = 0; i < 4; i++) hub[k][i] = mind(hub[k][i], h);
            freeAt[k] = h;
            continue;
        }
        /* nothing left to do: hand over what the command post has not heard, and look again in ten minutes */
        if (t <= 0 || !nR) {
            double at = mind(next_on(k, now), now + 1200);
            for (int q = 0; q < nq; q++)
                if (own[k][q] < BIG && HEARD[q] > maxd(own[k][q], at)) HEARD[q] = (float)maxd(own[k][q], at);
            freeAt[k] = now + 600;
            int any = 0;
            for (int i = 0; i < nd; i++) any |= i != k && alive[i] && freeAt[i] < end && freeAt[i] < now + 599;
            if (!any && (nd == 1 || mode || call)) freeAt[k] = end;
            continue;
        }
        double go = drive(spot[k], plan_spot), here = now;
        if (roads_ && spot[k] != plan_spot) { /* the roads as they are */
            int ok, first_ = pos_[k] < 0;
            double packed = first_ ? 0 : spot[k] >= 0 ? G[G_PACK] * .43 : 0, lead = spot[k] >= 0 ? D[k][D_SWAP] : 0, t1;
            static int keepR[MAXR];
            int kn = nR, ks = plan_spot;
            memcpy(keepR, R, sizeof(int) * (u32)nR);
            t1 = ride(k, now - lead + packed, SR[ks], &ok);
            car_at = pos_[k];
            IDLE[0] += t1 - (now - lead + packed);
            if (ok && BADSPOT[ks]) {
                ok = 0;
                t1 += 180;
            }
            ON_SPOT(k, t1, ks, ok);
            if (!ok) {
                IDLE[2]++;
                nogo[k][ks] = 1;
                spot[k] = -1;
                freeAt[k] = maxd(now + 60, t1);
                continue;
            }
            if (until_ > 0) {
                spot[k] = ks;
                freeAt[k] = maxd(now, t1 + G[G_PACK] * .57);
                continue;
            }
            nR = kn;
            memcpy(R, keepR, sizeof(int) * (u32)nR);
            plan_spot = ks;
            here = first_ ? now : maxd(now, t1 + G[G_PACK] * .57);
            go = 0;
        }
        /* dark or too windy by the time the crew gets there: it waits, and plans again */
        double start = here + maxd(0, go - D[k][D_SWAP]);
        if (start > now + 1 && when_fly(k, start) > start + 1) {
            spot[k] = plan_spot;
            freeAt[k] = start;
            continue;
        }
        OUT[O_FLIGHTS]++;
        OUT[O_BADSKY] += !may_fly(k, start);
        check(plan_spot);
        if (spot[k] >= 0 && plan_spot != spot[k]) OUT[O_MOVED]++;
        spot[k] = plan_spot;
        /* the real flight: other wind than forecast, slower corners, a battery that is not new. The drone turns home
         * when it must. */
        double w2 = wind + M[M_WINDERR] * bell(), slow = 1 + absd(M[M_SLOW] * bell()),
               cell = D[k][D_FULL] * (1 - absd(M[M_TIRED] * bell())), t2 = 0, ux = 0, uy = 0;
        if (w2 < 0) w2 = 0;
        cell *= 1 - M[M_DRAIN] * w2;
        double ox = G[G_WX], oy = G[G_WY], tn = bell() * .25;
        if (wind > .1) {
            G[G_WX] = (ox - oy * tn) / wind * w2;
            G[G_WY] = (oy + ox * tn) / wind * w2;
        } else {
            G[G_WX] = w2 * .7;
            G[G_WY] = w2 * .7;
        }
        int lost = rnd() < M[M_LOSE], cut = 0, done = 0, lastw = nW - 1;
        double lostAt = rnd() * t, sx = SP[plan_spot][0], sy = SP[plan_spot][1];
        double eye = RAWS ? raw_at(sx, sy) + 1.8 : 0, gone_ = 0,
               early = M[M_EARLY] > 0 && rnd() < M[M_EARLY] ? rnd() * t : BIG;
        t2 = lift(D[k], plan_spot, W3[0][2]);
        static int got[MAXR];
        static float at[MAXR];
        t_up[k] = start;
        tn_[k] = 0;
        log_point(k, start, sx, sy, SG[plan_spot]);
        log_point(k, start + t2, sx, sy, W3[0][2]);
        for (int i = 1, r = 0; i < nW; i++) {
            double vx = W3[i][0] - W3[i - 1][0], vy = W3[i][1] - W3[i - 1][1],
                   step = leg(D[k], W3[i - 1][0], W3[i - 1][1], W3[i - 1][2], W3[i][0], W3[i][1], W3[i][2]) * slow +
                          (D[k][D_FILM] > 0 ? EXTRA[i] : turn(D[k], ux, uy, vx, vy)) * slow;
            double hl = leg(D[k], W3[i][0], W3[i][1], W3[i][2], SP[plan_spot][0], SP[plan_spot][1], W3[i][2]) * slow +
                        drop(D[k], plan_spot, W3[i][2]);
            /* the drone itself turns back with 18% plus the way home left */
            if (i < nW - 1 && t2 + step + hl > cell * .82) {
                cut = 1;
                lastw = i - 1;
                break;
            }
            /* the remote is gone: behind a hill, or for no reason that a map knows */
            if ((RAWS || early < BIG) && r < nR) {
                int m = RAWS ? (int)(hyp(vx, vy) / 24) + 1 : 0;
                for (int j = 1; j <= m && gone_ <= 3; j++) {
                    double f = (double)j / m;
                    gone_ = silent(sx, sy, eye, W3[i - 1][0] + vx * f, W3[i - 1][1] + vy * f,
                                   W3[i - 1][2] + (W3[i][2] - W3[i - 1][2]) * f)
                                ? gone_ + step / m
                                : 0;
                }
                if (gone_ > 3 || t2 > early) {
                    cut = 2;
                    lastw = i - 1;
                    for (int j = r; j < nR; j++) /* the crew will not try that from here again */
                        if (deaf_n[k] < DEAF && sq(QX[R[j]] - QX[R[r]]) + sq(QY[R[j]] - QY[R[r]]) < 250 * 250) {
                            int a = deaf_n[k]++;
                            deaf_s[k][a] = plan_spot;
                            deaf_q[k][a] = R[j];
                            deaf_t[k][a] = (float)(start + t2);
                        }
                    break;
                }
            }
            t2 += step;
            if (hyp(vx, vy) >= 1) {
                ux = vx;
                uy = vy;
            }
            if (lost && t2 > lostAt) {
                lastw = i;
                break;
            }
            if (W3[i][3] == 1) {
                t2 += D[k][D_STOP];
                if (r < nR) {
                    if (rnd() >= M[M_BLUR]) {
                        at[done] = (float)t2;
                        got[done++] = R[r];
                    }
                    r++;
                }
            }
            OUT[O_KM] += hyp(vx, vy) / 1000;
            log_point(k, start + t2, W3[i][0], W3[i][1], W3[i][2]);
        }
        if (cut)
            t2 +=
                leg(D[k], W3[lastw][0], W3[lastw][1], W3[lastw][2], SP[plan_spot][0], SP[plan_spot][1], W3[lastw][2]) *
                slow;
        log_point(k, start + t2, sx, sy, W3[lastw][2]);
        t2 += drop(D[k], plan_spot, W3[lastw][2]);
        log_point(k, start + t2, sx, sy, SG[plan_spot]);
        ON_FLIGHT(k, start, t2, lost, cut, lastw);
        near_misses(k);
        G[G_WX] = ox;
        G[G_WY] = oy;
        double land = start + t2, left = 1 - t2 / cell, news1 = mode ? BIG : next_on(k, now),
               news2 = mode ? BIG : next_on(k, land);
        if (!call) {
            if (news1 > now) news1 = BIG;
            if (news2 > land) news2 = BIG;
        }
        /* tell the others where this flight goes, and after it what is still open */
        for (int i = 0; i < nR; i++) {
            int q = R[i];
            if (mode) break;
            told[q] = (float)news1;
            whose[q] = (u8)k;
            until[q] = (float)(start + t + 1200);
            undo[q] = (float)news2;
            undone[q] = 1;
        }
        for (int i = 0; i < done; i++) {
            int q = got[i], now_marked = live && (!WET[q] || rnd() < M[M_LIVE]);
            double seen = start + at[i], mark = now_marked                   ? seen + 10
                                                : M[M_FILM] > 0 && mode == 0 ? land + 60 + at[i] / 4
                                                                             : land + 60 + G[G_REVIEW] * (i + 1);
            OUT[O_SQUARES]++;
            if (PASSED[q] < start) OUT[O_TWICE]++;
            if (seen < PASSED[q]) PASSED[q] = (float)seen;
            /* gone with the drone */
            if (lost && !now_marked) continue;
            undone[q] = 0;
            if (land < shot[k][q]) shot[k][q] = (float)land;
            if (mark < own[k][q]) own[k][q] = (float)mark;
            if (mark < SEENAT[q]) SEENAT[q] = (float)mark;
            if (call) {
                double h = WET[q] ? next_on(k, mark) + M[M_CALL] : next_on(k, maxd(mark, land + 30)) + 30;
                if (h < HEARD[q]) HEARD[q] = (float)h;
            }
        }
        if (!call && next_on(k, land) <= land)
            for (int q = 0; q < nq; q++)
                if (own[k][q] < BIG) {
                    double h = maxd(own[k][q], land);
                    if (h < HEARD[q]) HEARD[q] = (float)h;
                }
        if (lost) {
            OUT[O_LOST]++;
            alive[k] = 0;
            double h = next_on(k, start + t2 + 300);
            gone_t[k] = call || h <= start + t2 + 300 ? h : BIG;
            continue;
        }
        OUT[O_AIR] += t2;
        OUT[O_CUT] += cut == 1;
        OUT[O_NOLINK] += cut == 2;
        if (left < OUT[O_MINLEFT]) OUT[O_MINLEFT] = left;
        if (left < .15) OUT[O_LOW]++;
        if (left <= 0) OUT[O_FLAT]++;
        /* a charger takes one battery after the other */
        if (D[k][D_HUBS] > 0) {
            int h = 0;
            for (int i = 1; i < clampi((int)D[k][D_HUBS], 1, 4); i++)
                if (hub[k][i] < hub[k][h]) h = i;
            hub[k][h] = pack[k][b] = maxd(land, hub[k][h]) + D[k][D_CHARGE];
        } else
            pack[k][b] = land + D[k][D_CHARGE];
        freeAt[k] = land + D[k][D_SWAP];
        /* no contact for too long, and water to report: drive to where the phone last had it, ten minutes */
        if (call && M[M_FIND] > 0 && next_on(k, land) > land && land - last_on(k, land) > M[M_FIND] * 60) {
            double there = land + 600;
            int say = 0;
            for (int q = 0; q < nq; q++) say |= WET[q] && own[k][q] < BIG && HEARD[q] > there;
            if (say && next_on(k, land) > there) {
                went[k] = there;
                freeAt[k] = maxd(freeAt[k], there);
                for (int q = 0; q < nq; q++)
                    if (own[k][q] < BIG && HEARD[q] > maxd(own[k][q], there)) HEARD[q] = (float)maxd(own[k][q], there);
                for (int i = 0; i < nR; i++)
                    if (whose[R[i]] == k && undo[R[i]] > there) undo[R[i]] = (float)there;
            }
        }
    }
    for (int k = 0; k < nd; k++) D[k][D_USE] = calm_use[k];
    G[G_WX] = wx;
    G[G_WY] = wy;
    G[G_LATEST] = 0;
    memcpy(QW, QB, sizeof(float) * (u32)nq);
    car_at = -1;
    nnot = 0;
    memset(SHUT, 0, (u32)nr);
    memset(NOGO, 0, (u32)ns);
    double all = 0, reach_ = 0;
    int any = 0;
    for (int i = 0; i < BINS; i++) KNOWN[i] = POST[i] = 0;
    for (int q = 0; q < nq; q++) any |= WET[q];
    for (int q = 0; q < nq; q++) {
        double v = any ? WET[q] ? WV[q] : 0 : QW[q];
        all += v;
        if (WHY[q]) continue;
        reach_ += v;
        for (int i = 0; i < BINS; i++) {
            if (SEENAT[q] <= i * 300) KNOWN[i] += (float)v;
            if (HEARD[q] <= i * 300) POST[i] += (float)v;
        }
    }
    for (int i = 0; i < BINS; i++) {
        KNOWN[i] /= (float)(reach_ > 0 ? reach_ : 1);
        POST[i] /= (float)(reach_ > 0 ? reach_ : 1);
    }
    OUT[O_DONE] = all > 0 ? reach_ / all : 0;
    for (int q = 0; q < nq; q++) SKIP[q] = SEEN[q] = 0;
    take_over(0);
    return KNOWN[36];
}

/* A made-up flood for a rehearsal. How bad it is and where it sits change with the seed. How much of each flood level
   is wet and how the water clumps are fitted to the satellite map of Tino in four towns: a square next to a wet one is
   wet in 54 of 100 cases, one next to a dry one in 7. In a wet square 6 of 10 street pieces are under water, on the
   satellite map as here. */
API void storm(int seed) {
    static const double share[4] = {.04, .14, .18, .08};
    static double v[32][32];
    rs = (u64)seed * 0x9E3779B97F4A7C15ull + 99;
    double bad = .2 + 1.6 * rnd(), ox = rnd(), oy = rnd(), c = 520;
    for (int j = 0; j < 32; j++)
        for (int i = 0; i < 32; i++) v[j][i] = rnd();
#define CLUMP(px, py)                                                                                                  \
    double x = (px) / c + ox, y = (py) / c + oy;                                                                       \
    int i = clampi((int)x, 0, 30), j = clampi((int)y, 0, 30);                                                          \
    double a = x - i, b = y - j,                                                                                       \
           f = (v[j][i] * (1 - a) + v[j][i + 1] * a) * (1 - b) + (v[j + 1][i] * (1 - a) + v[j + 1][i + 1] * a) * b,    \
           m = bad * (f > .73   ? 15                                                                                   \
                      : f > .65 ? 5                                                                                    \
                                : .045)
    for (int q = 0; q < nq; q++) {
        CLUMP(QX[q], QY[q]);
        WET[q] = QN[q] > 0 && rnd() < mind(.9, share[QL[q]] * m);
        WV[q] = WET[q] ? QN[q] : 0;
    }
    if (!nr) return;
    for (int q = 0; q < nq; q++)
        if (WET[q]) WV[q] = 0;
    for (int p = 0; p < nr; p++) {
        int q = RQ[p];
        if (q >= 0) {
            WP[p] = WET[q] && rnd() < .6;
            if (WP[p] && RK[p] < 4) WV[q]++;
            continue;
        }
        CLUMP((RC[p][0] + RC[p][2]) / 2, (RC[p][1] + RC[p][3]) / 2);
        WP[p] = rnd() < mind(.6, .06 * m);
    }
    for (int q = 0; q < nq; q++)
        if (WET[q] && WV[q] < 1) WV[q] = 1;
}
/* One rehearsal: a made-up flood, then the whole mission. Returns the share of the flooded streets that the command
 * post knows after three hours. */
API double rehearse(void) {
    storm((int)M[M_SEED]);
    simulate();
    for (int q = 0; q < nq; q++) WET[q] = 0;
    memset(WP, 0, (u32)nr);
    return POST[36];
}

/* addresses, so the app can fill the arrays */
API void *at(int k) {
    void *p[] = {G,       D,          PC,          PL,         PK,        WT,         MID,        HI,    OB,     SP,
                 spot_ok, QX,         QY,          QW,         QZ,        WHY,        SKIP,       SLICE, R,      RT,
                 W3,      M,          KNOWN,       OUT,        &np,       &no,        &ns,        &nq,   &nd,    &nR,
                 &nW,     &plan_time, &plan_value, &plan_home, &plan_far, &plan_dist, &plan_spot, POST,  LO,     SG,
                 SEEN,    QB,         P0,          QL,         WET,       WV,         SEENAT,     HEARD, PASSED, LK,
                 PW,      STOP,       KEEP,        QN,         PQ,        RC,         RK,         RO,    &nr,    RQ,
                 SR,      SHUT,       NOGO,        &car_at,    WR,        &nw,        WP,         SKY,   IDLE,   WAY,
                 FINE,    &LINK,      NOTS,        NOTQ,       &nnot};
    return k >= 0 && k < (int)(sizeof p / sizeof *p) ? p[k] : 0;
}
