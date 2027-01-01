/* A brain on every drone. Each drone spots the water itself, keeps its own map, talks to the others by radio and
 * changes its route in the air. Nobody is in charge. A replay only: nothing of this is in the app.
 *
 * The town, the storm, the cars, the batteries, the rules of flight and the bad luck are those of lupad.c. New is what
 * happens between take-off and landing. The ideas, and who had them:
 *
 * - a map per drone, passed on from drone to drone whenever two of them meet, so that a gap in the radio costs time and
 *   no news (exploration with bad radio: RACER, Zhou and others, IEEE T-RO 2023)
 * - every drone tells which squares it is going to take, the others leave them alone (bundles and bids: Choi, Brunet
 * and How, IEEE T-RO 2009)
 * - a look can be wrong. Every look moves a chance, and a place that stays in doubt gets a second look when that is
 * worth more than flying on (active search with doubt: Tabib and others, ISER 2025)
 * - the route is worked out again in the air, from where the drone is and with what its battery really has left
 *
 * Compile with -DLUPAD='"brain.c"' core/century.c. Settings: see BRAIN_OPTIONS. brain=0 is the plain Lupad. */
#include "lupad.c"
#ifndef TELL /* sim/brain/tale.c writes the story down here */
#define TELL(...)
#endif

enum {
    B_ON, /* 0: Lupad as it is */
    B_AIR, /* change the route in the air */
    B_FREE, /* fly on where the remote has no signal */
    B_HIT, /* chance that the camera of the drone sees the water in a square */
    B_FALSE, /* and that it sees water where there is none */
    B_SAME, /* how much a second look at a place repeats the first */
    B_HIT2, /* the same three, as the drone believes them to be */
    B_FALSE2,
    B_SAME2,
    B_SURE, /* chance from which on a square counts as flooded */
    B_RADIO, /* metres in the open at which half of the messages get through. 0: a drone talks to its own crew only */
    B_WAVE, /* metres, the length of the radio wave */
    B_PERSON, /* 1: the crew looks at the picture of every hit, as soon as the remote has a signal. 2: and at the film
               * after the landing */
    B_PAUSE, /* seconds that the drone stands still for a new route, when that comes from a phone on the ground */
    B_EVERY, /* and the least seconds between two of them */
    B_WEIGHT, /* share of the flying time that is left with the computer and the radio on board */
    B_SPARE, /* share of the battery it wants to land with */
    B_LOOP, /* seconds for a second look from the other side */
    B_LEAST, /* chances below this are not worth a visit */
    B_POST, /* 1: the command post has a radio of its own */
    B_NEAR, /* 1: the parts of the town follow the crews: a square belongs to the crew that stands nearest */
    B_MEET, /* 1: the drone lands where the car will be. The crew drives while it is in the air */
    B_ORACLE, /* 1: the drones know the flood before they look. For comparing: no plan can be better */
    B_OLD, /* 1: the crew picks its next spot as Lupad does. For comparing */
    B_PX, /* where */
    B_PY,
    B_LAST
};
static double BR[B_LAST];

/* ---------- looks ---------- */
/* one list of looks per drone, and one per crew for what a person made of a picture. 0 no water, 1 water, 2 a person
 * says no, 3 a person says water */
#define MAXL 9000
#define SRC (2 * MAXD)
#define NODES (2 * MAXD + 1)
static u16 lq[SRC][MAXL];
static u8 ly[SRC][MAXL];
static float lt[SRC][MAXL];
static int ln_[SRC];
/* how many looks of each list a node knows. Nodes: the drones, their crews, the command post */
static int vc[NODES][SRC];
/* what each node knows of the flight of each drone: squares still to come, when it ends, how fresh that is */
static u16 plq[NODES][MAXD][MAXR];
static int pln[NODES][MAXD];
static float plend[NODES][MAXD], plat[NODES][MAXD];
static int plspot[NODES][MAXD]; /* and where its crew stands, or will stand when it lands */
/* the maps: one per drone, the last one for the command post. Looks with and without water, a person's word, the chance
 * from the looks alone, and what the squares around say */
#define MAPS (MAXD + 1)
static u8 ny[MAPS][MAXQ], nn[MAPS][MAXQ], sure[MAPS][MAXQ];
static float mo[MAPS][MAXQ], mA[MAPS][MAXQ], mB[MAPS][MAXQ];
static double mw[MAPS][4], me[MAPS][4];
/* the squares around a square, and how much water or dryness there says about it */
#define KR 5
#define KN ((2 * KR + 1) * (2 * KR + 1))
static int nbq[MAXQ][KN];
static float kw[MAXQ][KN], kd[MAXQ][KN];
/* the command post: when it had a square down as flooded although it is dry, and how its map stands at the end */
static float called[MAXQ];
/* sums over the runs: pieces wrongly called at dusk and at the end, flooded ones looked at and missed, second looks,
 * routes changed in the air, messages */
enum {
    S_WRONG1,
    S_WRONG2,
    S_MISSED1,
    S_MISSED2,
    S_CALLED1,
    S_CALLED2,
    S_LOOPS,
    S_TURNS,
    S_LOOKS,
    S_KM,
    S_LEFT,
    S_LANDED,
    S_ELSE,
    S_ALONE,
    S_NEAR,
    S_FLAT,
    S_LOST,
    S_FLEW,
    S_LAST
};
static double SUM[S_LAST];

/* chance of y looks with water and n without at a place where one look says water with chance h. With chance same a
 * look only repeats what this place gives every time: brown roads and shade fool a camera twice */
static double chance(int y, int n, double h, double same) {
    double a1 = same + (1 - same) * h, a0 = (1 - same) * h, p1 = h, p0 = 1 - h;
    for (int i = 0; i < y; i++) {
        p1 *= a1;
        p0 *= a0;
    }
    for (int i = 0; i < n; i++) {
        p1 *= 1 - a1;
        p0 *= 1 - a0;
    }
    return p1 + p0;
}
#define LOOKS 6
static double cw[LOOKS + 2][LOOKS + 2], cd_[LOOKS + 2][LOOKS + 2];
static void chances(void) {
    for (int y = 0; y < LOOKS + 2; y++)
        for (int n = 0; n < LOOKS + 2; n++) {
            cw[y][n] = chance(y, n, BR[B_HIT2], BR[B_SAME2]);
            cd_[y][n] = chance(y, n, BR[B_FALSE2], BR[B_SAME2]);
        }
}
static void kernel(void) {
    double s = G[G_SIZE], l2 = sq(LK[0]);
    static float z[MAXQ];
    for (int q = 0; q < nq; q++) z[q] = (float)ground(QX[q], QY[q]);
    for (int q = 0; q < nq; q++) {
        int ci = (int)(QX[q] / s), cj = (int)(QY[q] / s), c = 0;
        for (int j = cj - KR; j <= cj + KR; j++)
            for (int i = ci - KR; i <= ci + KR; i++, c++) {
                int o = i < 0 || j < 0 || i >= tw || j >= tw ? -1 : qg[j * tw + i];
                nbq[q][c] = o == q ? -1 : o;
                if (o < 0) continue;
                double d2 = sq(QX[o] - QX[q]) + sq(QY[o] - QY[q]), dz = (z[o] - z[q]) / LK[1], f = 1 / sq(1 + d2 / l2);
                kw[q][c] = (float)(f / (1 + sq(maxd(0, dz))));
                kd[q][c] = (float)(f / (1 + sq(maxd(0, -dz))));
            }
    }
}
static double before(int b, int q) { /* the chance of water in a square from everything but its own looks */
    int l = QL[q];
    double p = mind(LK[4], P0[q] * (mw[b][l] + LK[3]) / (me[b][l] + LK[3]));
    return (LK[2] * p + mB[b][q]) / (LK[2] + mA[b][q]);
}
static double after(int b, int q) { /* and with them */
    if (sure[b][q]) return sure[b][q] == 3;
    double p = before(b, q);
    int y = ny[b][q], n = nn[b][q];
    return y + n ? p * cw[y][n] / (p * cw[y][n] + (1 - p) * cd_[y][n]) : p;
}
static double heard_at;
static void judge_(int q) { /* the command post looks at its map: flooded or not? */
    const int b = nd;
    if (!sure[b][q] && !ny[b][q] && !nn[b][q]) return;
    int says = (ny[b][q] || sure[b][q] == 3) && after(b, q) >= BR[B_SURE];
    if (WET[q]) {
        if (says && HEARD[q] >= BIG) HEARD[q] = (float)heard_at;
    } else {
        if (says && called[q] >= BIG) called[q] = (float)heard_at;
        if (!says) called[q] = (float)BIG;
        if (!says && HEARD[q] >= BIG) HEARD[q] = (float)heard_at;
    }
}
static void absorb(int b, int j, int i) {
    int q = lq[j][i], y = ly[j][i], known = ny[b][q] || nn[b][q] || sure[b][q];
    double was = known ? mo[b][q] : 0, p = P0[q], m;
    if (y >= 2)
        sure[b][q] = (u8)y;
    else if (y && ny[b][q] < LOOKS)
        ny[b][q]++;
    else if (!y && nn[b][q] < LOOKS)
        nn[b][q]++;
    int a = ny[b][q], n = nn[b][q];
    m = sure[b][q] ? sure[b][q] == 3 : p * cw[a][n] / (p * cw[a][n] + (1 - p) * cd_[a][n]);
    if (!known) me[b][QL[q]] += P0[q];
    mw[b][QL[q]] += m - was;
    for (int c = 0; c < KN; c++) {
        int o = nbq[q][c];
        if (o < 0) continue;
        if (known)
            mA[b][o] += (float)((m - was) * (kw[q][c] - kd[q][c]));
        else
            mA[b][o] += (float)(m * kw[q][c] + (1 - m) * kd[q][c]);
        mB[b][o] += (float)((m - was) * kw[q][c]);
    }
    mo[b][q] = (float)m;
    if (b == nd) {
        judge_(q);
        for (int c = 0; c < KN; c++)
            if (nbq[q][c] >= 0) judge_(nbq[q][c]);
    }
}
/* what changed for a drone since it last thought about its route: water found, looks at squares it was going to */
static int fresh_[MAXD], hot_[MAXD];
static u8 mine_[MAXD][MAXQ]; /* 1: on the route of this drone */
static void take(int n, int j, int upto, double t) {
    int b = n < nd ? n : n == 2 * nd ? nd : -1;
    for (int i = vc[n][j]; i < upto && b >= 0; i++) {
        if (b == nd) heard_at = maxd(t, lt[j][i]) + M[M_CALL];
        absorb(b, j, i);
        if (b < nd) {
            fresh_[b]++;
            hot_[b] += (ly[j][i] & 1) + mine_[b][lq[j][i]];
        }
    }
    vc[n][j] = upto;
}
static int same_news(int a, int b) {
    for (int j = 0; j < 2 * nd; j++)
        if (vc[a][j] != vc[b][j]) return 0;
    for (int j = 0; j < nd; j++)
        if (plat[a][j] != plat[b][j]) return 0;
    return 1;
}
static void talk(int a, int b, double t) {
    for (int j = 0; j < 2 * nd; j++) {
        if (vc[a][j] < vc[b][j]) take(a, j, vc[b][j], t);
        if (vc[b][j] < vc[a][j]) take(b, j, vc[a][j], t);
    }
    for (int j = 0; j < nd; j++) {
        int from = plat[a][j] > plat[b][j] ? a : b, to = a + b - from;
        if (plat[a][j] == plat[b][j]) continue;
        memcpy(plq[to][j], plq[from][j], sizeof(u16) * (u32)pln[from][j]);
        pln[to][j] = pln[from][j];
        plend[to][j] = plend[from][j];
        plat[to][j] = plat[from][j];
        plspot[to][j] = plspot[from][j];
        if (to < nd && j != to)
            for (int i = 0; i < pln[to][j]; i++) hot_[to] += mine_[to][plq[to][j][i]];
    }
}
static void note(int src, int q, int y, double t) {
    if (ln_[src] >= MAXL) return;
    int i = ln_[src]++;
    lq[src][i] = (u16)q;
    ly[src][i] = (u8)y;
    lt[src][i] = (float)t;
}

/* ---------- radio ---------- */
/* chance that a message gets through. In the open the power falls with the square of the distance and flickers
 * (Rayleigh), half gets through at B_RADIO. A hill in the way costs what an edge costs (ITU-R P.526) */
static double through(double ax, double ay, double az, double bx_, double by_, double bz) {
    double dx = bx_ - ax, dy = by_ - ay, l = hyp(dx, dy), v = -9, r = BR[B_RADIO];
    if (r <= 0 || l > 2.3 * r) return 0;
    if (RAWS) {
        int n = (int)(l / 60);
        for (int k = 1; k <= n; k++) {
            double d = l * k / (n + 1), e = l - d;
            if (d < 60) continue;
            if (e < 60) break;
            v = maxd(v, (raw_at(ax + dx * d / l, ay + dy * d / l) - az - (bz - az) * d / l) *
                            root(2 / BR[B_WAVE] * l / (d * e)));
        }
    }
    double loss = v > -.78 ? maxd(1, 2.213 * (root(sq(v - .1) + 1) + v - .1)) : 1, x = .6931 * sq(l * loss / r), e = 1;
    /* e to the -x, without a library */
    if (x > 12) return 0;
    for (int i = 0; i < 10; i++) e *= 1;
    x /= 1024;
    e = 1 - x + x * x / 2;
    for (int i = 0; i < 10; i++) e *= e;
    return e;
}

/* ---------- a route from a place in the air ---------- */
static double a_x, a_y, a_z, a_ux, a_uy, a_t; /* place, heading, seconds since take-off */
static double a_w, a_a; /* metres to the nearest wire that nothing may cross, and to the airport circle */
static double fudge =
    1.04; /* the exact path takes so much longer than the quick estimate: hills, short legs. Learned on the way */
static double tour_air(const double *d, int s) {
    double x = a_x, y = a_y, z0 = above(d, s), z = a_z, t = a_t, ux = a_ux, uy = a_uy;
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
    return t + drop(d, s, z0);
}
/* -1: where the drone is. -2: home */
static double ax_(int q, int s) { return q == -1 ? a_x : q == -2 ? SP[s][0] : QX[q]; }
static double ay_(int q, int s) { return q == -1 ? a_y : q == -2 ? SP[s][1] : QY[q]; }
static double qd_air(int a, int b, int s) {
    double x = ax_(a, s), y = ay_(a, s), X = ax_(b, s), Y = ay_(b, s), l0 = hyp(X - x, Y - y), l = far(X - x, Y - y);
    if (!G[G_AIRPORT] &&
        (a == -1   ? a_a
         : a == -2 ? sa[s]
                   : qa[a]) +
                (b == -1   ? a_a
                 : b == -2 ? sa[s]
                           : qa[b]) <
            l0 &&
        cuts(x, y, X, Y))
        l += 1e5;
    if ((a == -1   ? a_w
         : a == -2 ? sw_[s]
                   : qw_[a]) +
                (b == -1   ? a_w
                 : b == -2 ? sw_[s]
                           : qw_[b]) <
            l0 &&
        walled(x, y, X, Y))
        l += 1e5;
    return l;
}
/* the same as tidy(), for a round that starts in the air */
static void tidy_air(const double *d, int s) {
    int n = nR, T[MAXR + 4];
    if (n < 3) return;
    TX[0] = a_x;
    TY[0] = a_y;
    TZ[0] = a_z;
    TX[n + 1] = SP[s][0];
    TY[n + 1] = SP[s][1];
    TZ[n + 1] = above(d, s);
    TA[0] = (float)a_a;
    TW[0] = (float)a_w;
    TA[n + 1] = sa[s];
    TW[n + 1] = sw_[s];
    for (int i = 1; i <= n; i++) {
        int q = R[i - 1];
        TX[i] = QX[q];
        TY[i] = QY[q];
        TZ[i] = QZ[q];
        TA[i] = qa[q];
        TW[i] = qw_[q];
    }
    for (int i = 0; i <= n + 1; i++) T[i] = i;
    for (int pass = 0, moved = 1; moved && pass < 5; pass++) {
        moved = 0;
        for (int i = 1; i < n; i++)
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
        for (int i = 1; i <= n; i++) { /* one square to another place */
            int a = T[i - 1], b = T[i], f = T[i + 1], bj = -1;
            double out = tleg(a, b) + tleg(b, f) - tleg(a, f), bg = 4;
            if (out < 5 || (i < n && tdark(s, a, f))) continue;
            for (int j = 0; j <= n; j++) {
                if (j == i - 1 || j == i) continue;
                int x = T[j], y = T[j + 1];
                double in = tleg(x, b) + tleg(b, y) - tleg(x, y);
                if (out - in > bg && !tdark(s, x, b) && (j == n || !tdark(s, b, y))) {
                    bg = out - in;
                    bj = j;
                }
            }
            if (bj < 0) continue;
            if (bj > i) {
                for (int z = i; z < bj; z++) T[z] = T[z + 1];
                T[bj] = b;
            } else {
                for (int z = i; z > bj + 1; z--) T[z] = T[z - 1];
                T[bj + 1] = b;
            }
            moved = 1;
        }
    }
    static int old[MAXR];
    memcpy(old, R, sizeof(int) * (u32)n);
    for (int i = 1; i <= n; i++) R[i - 1] = old[T[i] - 1];
}
/* fill what is left of the battery. keep: start from the route in R */
static double choose_air(int dr, int s, double away, int keep) {
    const double *d = D[dr];
    double use = a_t + (d[D_USE] - a_t) / fudge, range = d[D_RANGE], v = d[D_SPEED], size = G[G_SIZE], sx = SP[s][0],
           sy = SP[s][1];
    double x = a_x, y = a_y, z0 = above(d, s), z = a_z, t = a_t, end = drop(d, s, z0), ux = a_ux, uy = a_uy;
    int b = -1, np_ = 0;
    static int pick[MAXQ];
    if (!keep) nR = 0;
    tick++;
    a_w = to_shut(a_x, a_y);
    a_a = hyp(a_x - G[G_AX], a_y - G[G_AY]) - G[G_AR];
    wind_table(d);
    horizon(s, range);
    double reach_ = (use - a_t) * v;
    for (int q = 0; q < nq; q++)
        if (!SKIP[q] && !WHY[q] && !low(q, s) && sq(QX[q] - sx) + sq(QY[q] - sy) <= range * range &&
            (away > 0 || SLICE[q] == dr) && absd(QX[q] - x) < reach_ && absd(QY[q] - y) < reach_ && !hidden(q, s))
            can[q] = tick;
    for (int i = 0; i < nnot; i++)
        if (NOTS[i] == s) can[NOTQ[i]] = 0;
    for (int i = 0; i < nR; i++) tag[R[i]] = tick;
    if (!keep) {
        memset(bw, 0, sizeof bw);
        memset(bn, 0, sizeof bn);
        memset(bx, 0, sizeof bx);
        memset(by, 0, sizeof by);
        for (int q = 0; q < nq; q++)
            if (can[q] == tick) pick[np_++] = q;
        for (int i = 0; i < np_; i++) {
            int q = pick[i], k = qb[q];
            double w = QW[q] * (SLICE[q] == dr || away >= 1 ? 1 : away);
            if (w <= 0) continue;
            bw[k] += (float)w;
            bn[k]++;
            bx[k] += QX[q];
            by[k] += QY[q];
        }
        for (;;) {
            if (b >= 0) {
                int c = -1;
                double best = BIG, tc = 0;
                for (int i = bstart[b]; i < bstart[b + 1]; i++) {
                    int q = blist[i];
                    if (!usable(q)) continue;
                    double tl = leg(d, x, y, z, QX[q], QY[q], QZ[q]), tt = turn(d, ux, uy, QX[q] - x, QY[q] - y),
                           l = maxd(far(QX[q] - x, QY[q] - y) / v, absd(QZ[q] - z) / d[D_UP]) + tt;
                    if (l < best && !cuts(x, y, QX[q], QY[q]) && !cuts(QX[q], QY[q], sx, sy) &&
                        (qw_[q] >= hyp(QX[q] - x, QY[q] - y) || !walled(x, y, QX[q], QY[q])) &&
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
                    double cx_ = bx[k] / bn[k], cy_ = by[k] / bn[k], go = hyp(cx_ - x, cy_ - y),
                           back = hyp(cx_ - sx, cy_ - sy), work = bn[k] * (size / v + d[D_STOP] + .8),
                           f = (left - (go + back) / v) / work;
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
    }
    if (nR < 1) return tour_air(d, s);
    t = tour_air(d, s);
    for (int round = 0; round < 3; round++) {
        static int was[MAXR];
        int n0 = nR, added = 0;
        double t0 = t, part = 1;
        if (round || !keep) { /* a route in use is tidy already */
            memcpy(was, R, sizeof(int) * (u32)nR);
            tidy_air(d, s);
            t = tour_air(d, s);
            if (t > t0 + .5) {
                memcpy(R, was, sizeof(int) * (u32)n0);
                t = t0;
            }
            if (round == 2) break;
        }
        for (int pass = 0; pass < 6 && !full(d) && use - t > 12; pass++) {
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
                        int q = qg[j * tw + k], e = -1;
                        if (q < 0 || seen[q] == look || !usable(q)) continue;
                        seen[q] = look;
                        double m = BIG;
                        for (int jj = j - 1; jj <= j + 1; jj++)
                            for (int kk = k - 1; kk <= k + 1; kk++) {
                                if (jj < 0 || kk < 0 || jj >= tw || kk >= tw) continue;
                                int o = qg[jj * tw + kk];
                                if (o < 0 || tag[o] != tick) continue;
                                int p = pos_of[o], u = p ? R[p - 1] : -1, w = p + 1 < nR ? R[p + 1] : -2;
                                double c1 = qd_air(u, q, s) + qd_air(q, o, s) - qd_air(u, o, s),
                                       c2 = qd_air(o, q, s) + qd_air(q, w, s) - qd_air(o, w, s);
                                if (c1 < m) {
                                    m = c1;
                                    e = p;
                                }
                                if (c2 < m) {
                                    m = c2;
                                    e = p + 1;
                                }
                            }
                        if (e < 0) continue;
                        double more = maxd(0, m) / v + d[D_STOP] + 1.2;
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
            for (;;) {
                int b2 = -1;
                for (int i = 0; i < nc; i++)
                    if (cr[i] > 0 && (b2 < 0 || cr[i] > cr[b2])) b2 = i;
                if (b2 < 0) break;
                cr[b2] = 0;
                if (ins[ce[b2]] >= 0 || t1 + cm[b2] > lim) continue;
                ins[ce[b2]] = cq[b2];
                t1 += cm[b2];
                if (nR + ++put_in >= MAXR) break;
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
            t1 = tour_air(d, s);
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
/* the route in R from the air, as points in W3 */
static double path_air(int dr, int s) {
    const double *d = D[dr];
    double x = a_x, y = a_y, z = a_z, z0 = above(d, s), t = a_t;
    nW = 0;
    put(x, y, z, 0);
    for (int i = 0; i < nR; i++) {
        int q = R[i];
        round_towers(x, y, z, QX[q], QY[q], QZ[q], 0);
        x = QX[q];
        y = QY[q];
        z = QZ[q];
        put(x, y, z, 1);
    }
    round_towers(x, y, z, SP[s][0], SP[s][1], z0, 0);
    put(SP[s][0], SP[s][1], z0, 3);
    extras(d);
    for (int i = 1; i < nW; i++)
        t += leg(d, W3[i - 1][0], W3[i - 1][1], W3[i - 1][2], W3[i][0], W3[i][1], W3[i][2]) + EXTRA[i] +
             (W3[i][3] == 1 ? d[D_STOP] : 0);
    return t + drop(d, s, z0);
}
/* the exact path, less the squares that break a rule or do not fit the battery */
static double trim_air(int dr, int s) {
    double e = nR ? tour_air(D[dr], s) - a_t : 0;
    for (int first = 1;; first = 0) {
        double t = path_air(dr, s);
        if (first && e > 300) {
            double r = (t - a_t) / e;
            fudge += .1 * ((r < 1 ? 1 : r > 1.15 ? 1.15 : r) - fudge);
        }
        int c = nR ? clips(s) : -1;
        if (c >= 0) {
            if (c >= nR) c = nR - 1;
            for (int k = c; k < nR - 1; k++) R[k] = R[k + 1];
            nR--;
            continue;
        }
        if (!nR || t <= D[dr][D_USE]) return t;
        nR -= 1 + (t > D[dr][D_USE] * 1.05 ? nR / 30 : 0);
        if (nR < 0) nR = 0;
    }
}
static double sum_R(int dr, double away) {
    double w = 0;
    for (int i = 0; i < nR; i++) w += SKIP[R[i]] ? 0 : worth(R[i], dr, away);
    return w;
}
/* rough value of one flight from a spot: the best blocks within reach, as many as one battery covers */
static float pw_[MAXB], pc_[MAXB], px_[MAXB], py_[MAXB];
static void promises(int dr, double away) { /* once before promise_far() is asked about many spots */
    memset(pw_, 0, sizeof(float) * (u32)nb);
    memset(pc_, 0, sizeof(float) * (u32)nb);
    memset(px_, 0, sizeof(float) * (u32)nb);
    memset(py_, 0, sizeof(float) * (u32)nb);
    for (int q = 0; q < nq; q++) {
        int b = qb[q];
        px_[b] += QX[q];
        py_[b] += QY[q];
        if (SKIP[q] || WHY[q]) continue;
        pw_[b] += (float)worth(q, dr, away);
        pc_[b]++;
    }
    for (int b = 0; b < nb; b++) {
        int n = bstart[b + 1] - bstart[b];
        px_[b] /= (float)n;
        py_[b] /= (float)n;
    }
}
static double promise_far(int dr, int s, double away, double cap) {
    static float w[MAXB], c[MAXB], f[MAXB];
    double range = D[dr][D_RANGE], sx = SP[s][0], sy = SP[s][1], got_ = 0, n = 0;
    if (!LINK) { /* fill the battery with the best blocks, sorted into 64 heaps by value a square */
        double hw[64] = {0}, hc[64] = {0}, top = 1e-9;
        for (int pass = 0; pass < 2; pass++)
            for (int b = 0; b < nb; b++) {
                double l = pc_[b] > 0 ? sq(px_[b] - sx) + sq(py_[b] - sy) : BIG * BIG;
                if (l > range * range) continue;
                double v = pw_[b] / pc_[b] * 1500 / (1500 + root(l));
                if (!pass)
                    top = maxd(top, v);
                else {
                    int h = 63 - (int)(63 * v / top);
                    hw[h] += v * pc_[b];
                    hc[h] += pc_[b];
                }
            }
        for (int h = 0; h < 64 && n < cap; h++) {
            if (hc[h] <= 0) continue;
            got_ += hw[h] * mind(1, (cap - n) / hc[h]);
            n += hc[h];
        }
        return got_;
    }
    horizon(s, range);
    memset(w, 0, sizeof(float) * (u32)nb);
    memset(c, 0, sizeof(float) * (u32)nb);
    for (int q = 0; q < nq; q++) {
        double l = sq(QX[q] - sx) + sq(QY[q] - sy);
        if (SKIP[q] || l > range * range || WHY[q] || low(q, s) || hidden(q, s)) continue;
        w[qb[q]] += (float)(worth(q, dr, away) * 1500 / (1500 + root(l)));
        c[qb[q]]++;
    }
    for (int i = 0; i < nb; i++) f[i] = c[i] > 0 ? w[i] / c[i] : -1;
    while (n < cap) {
        int b = -1;
        for (int i = 0; i < nb; i++)
            if (f[i] > 0 && (b < 0 || f[i] > f[b])) b = i;
        if (b < 0) break;
        double part_ = mind(1, (cap - n) / c[b]);
        got_ += w[b] * part_;
        n += c[b];
        f[b] = -1;
    }
    return got_;
}
/* plan_next() with that promise */
static double next_flight(int dr, int from, double away) {
    static int bestR[MAXR];
    int bestn = 0, cand[MAXS], nc = 0;
    double score = 0, cap = D[dr][D_USE] / (G[G_SIZE] / D[dr][D_SPEED] + D[dr][D_STOP] + .8),
           rest = D[dr][D_USE] + D[dr][D_SWAP];
    plan_rate = 0;
    plan_spot = -1;
    if (from >= 0) cand[nc++] = from;
    if (from < 0 || G[G_MOVES]) {
        static float pot[MAXS];
        if (nr > 0 && car_at >= 0) by_road(car_at, BIG);
        promises(dr, away);
        for (int s = 0; s < ns; s++) {
            double go = drive(from, s);
            pot[s] = !spot_ok[s] || !STOP[s] || NOGO[s] || alone[s] || s == from || (G[G_LATEST] > 0 && go > G[G_LATEST])
                         ? 0
                         : (float)(promise_far(dr, s, away, cap) / (rest + go));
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
        a_x = SP[s][0];
        a_y = SP[s][1];
        a_z = above(D[dr], s);
        a_ux = a_uy = 0;
        a_t = lift(D[dr], s, a_z);
        choose_air(dr, s, away, 0);
        double t = trim_air(dr, s), w = sum_R(dr, away), took = t + rest_and_drive(dr, from, s);
        if (nR < 1 || took >= BIG) continue;
        if (w / took > score) {
            score = w / took;
            bestn = nR;
            memcpy(bestR, R, sizeof(int) * (u32)nR);
            plan_spot = s;
        }
    }
    plan_rate = score;
    nR = bestn;
    memcpy(R, bestR, sizeof(int) * (u32)bestn);
    if (!nR) {
        nW = 0;
        return plan_time = 0;
    }
    a_x = SP[plan_spot][0];
    a_y = SP[plan_spot][1];
    a_z = above(D[dr], plan_spot);
    a_ux = a_uy = 0;
    a_t = lift(D[dr], plan_spot, a_z);
    plan_time = path_air(dr, plan_spot);
    return plan_time;
}

/* The next flight from the spot in hand, looked at together with the one after it. The drone comes back, or it lands at
 * another spot, where the car drives while it is in the air. Compares with what next_flight() found: took_, w_: its
 * seconds and its value. Returns the spot of the landing, or -1 when the plan of next_flight() is better. */
static int elsewhere(int k, int a, double away, double t_, double w_, int s_) {
    static int R1[MAXR], best[MAXR];
    static float p2[MAXS], car[MAXS];
    static u8 skip_[MAXQ];
    const double *d = D[k];
    double cap = d[D_USE] / (G[G_SIZE] / d[D_SPEED] + d[D_STOP] + .8), t2 = d[D_USE] + d[D_SWAP], top = 0, cal,
           z = above(d, a);
    int n1 = nR, bn_ = 0, end = -1;
    if (s_ != a || !nR) return -1;
    memcpy(R1, R, sizeof(int) * (u32)nR);
    promises(k, away);
    cal = w_ / maxd(1e-6, promise_far(k, a, away, cap));
    cal = cal < .3 ? .3 : cal > 1 ? 1 : cal;
    memcpy(skip_, SKIP, (u32)nq);
    for (int i = 0; i < n1; i++) SKIP[R1[i]] = 1;
    promises(k, away);
    by_road(car_at, BIG);
    for (int s = 0; s < ns; s++) {
        p2[s] = car[s] = 0;
        if (!spot_ok[s] || !STOP[s] || NOGO[s] || alone[s]) continue;
        car[s] = s == a ? 0 : (float)(G[G_PACK] + by_car(SR[s]));
        if (car[s] >= BIG) continue;
        p2[s] = (float)(cal * promise_far(k, s, away, cap));
        /* home first, then the drive */
        double r = (w_ + p2[s]) / (t_ + maxd(d[D_SWAP], car[s]) + t2);
        if (r > top) top = r;
    }
    for (int tries = 0; tries < 6; tries++) {
        int b = -1;
        double br = 0;
        for (int s = 0; s < ns; s++) {
            if (s == a || p2[s] <= 0) continue;
            double r = (w_ + p2[s]) / (maxd(d[D_USE] + d[D_SWAP], car[s] + 120) + t2);
            if (r > br && hyp(SP[s][0] - SP[a][0], SP[s][1] - SP[a][1]) < .5 * d[D_USE] * d[D_SPEED]) {
                br = r;
                b = s;
            }
        }
        if (b < 0) break;
        double p_ = p2[b];
        p2[b] = 0;
        memcpy(SKIP, skip_, (u32)nq);
        a_x = SP[a][0];
        a_y = SP[a][1];
        a_z = z;
        a_ux = a_uy = 0;
        a_t = lift(d, a, z);
        choose_air(k, b, away, 0);
        double t = trim_air(k, b), w = sum_R(k, away),
               r = nR && clips(b) < 0 ? (w + p_) / (maxd(t + d[D_SWAP], car[b] + 120) + t2) : 0;
        if (r > top * 1.02) {
            top = r;
            end = b;
            bn_ = nR;
            memcpy(best, R, sizeof(int) * (u32)nR);
        }
    }
    memcpy(SKIP, skip_, (u32)nq);
    a_x = SP[a][0];
    a_y = SP[a][1];
    a_z = z;
    a_ux = a_uy = 0;
    a_t = lift(d, a, z);
    nR = end >= 0 ? bn_ : n1;
    memcpy(R, end >= 0 ? best : R1, sizeof(int) * (u32)nR);
    path_air(k, end >= 0 ? end : a);
    return end;
}

/* ---------- what a drone wants to see ---------- */
/* Writes QW and SKIP from its own map. A square nobody has looked at is worth the street under water that it likely
 * holds. One in doubt is worth what another look would settle. */
static void want(int k, double now) {
    double up[4], h = BR[B_HIT2], least = BR[B_LEAST];
    for (int l = 0; l < 4; l++) up[l] = (mw[k][l] + LK[3]) / (me[k][l] + LK[3]);
    for (int q = 0; q < nq; q++) {
        int y = ny[k][q], n = nn[k][q];
        double g = 0;
        if (!sure[k][q]) {
            double p = mind(LK[4], P0[q] * up[QL[q]]);
            p = (LK[2] * p + mB[k][q]) / (LK[2] + mA[k][q]);
            if (!y && !n)
                g = p;
            else if (y + n < LOOKS && BR[B_PERSON] < 2) {
                double m = p * cw[y][n] / (p * cw[y][n] + (1 - p) * cd_[y][n]);
                g = (y && m >= BR[B_SURE]) || cw[y][n] <= 0 ? 0 : m * cw[y + 1][n] / cw[y][n] / h;
                if (g < least) g = 0;
            }
        }
        if (BR[B_ORACLE] > 0 && g > 0) g = WET[q] ? WV[q] / QN[q] : 1e-4;
        QW[q] = (float)(QB[q] * g / P0[q]);
        SKIP[q] = g <= 0;
    }
    for (int j = 0; j < nd; j++)
        if (j != k && plend[k][j] + 1200 > now)
            for (int i = 0; i < pln[k][j]; i++) SKIP[plq[k][j][i]] = 2;
}

/* a square belongs to the crew that stands nearest, as far as drone k knows where the others stand */
static void parts(int k, bits gone) {
    for (int q = 0; q < nq; q++) {
        double best = BIG;
        int b = -1;
        for (int j = 0; j < nd; j++) {
            int s = plspot[k][j];
            if (s < 0 || (gone >> j & 1)) continue;
            double l = sq(QX[q] - SP[s][0]) + sq(QY[q] - SP[s][1]);
            if (l < best) {
                best = l;
                b = j;
            }
        }
        if (b >= 0) SLICE[q] = (u8)b;
    }
}

/* ---------- the flights ---------- */
/* state: 0 on the ground, 1 at the spot and ready, 2 in the air, 3 lost, 4 on the way home */
static int st[MAXD], fs_[MAXD], fn[MAXD], fi[MAXD], fr[MAXD], fcut[MAXD], floops[MAXD], fb[MAXD], fbn[MAXD];
static double ft[MAXD], fstart[MAXD], fcell[MAXD], fslow[MAXD], fwx[MAXD], fwy[MAXD], flost[MAXD], fgone[MAXD],
    fnext[MAXD], faway[MAXD], fearly[MAXD];
static float FW3[MAXD][MAXW][4], FEX[MAXD][MAXW], flown[MAXD][MAXW][4],
    fpos[MAXD][2][4]; /* last and next place, time */
static int fRn[MAXD];
static u16 FR[MAXD][MAXR];
static bits gone_[MAXD];
/* landing where the car will be: the spot of the take-off, the time when the car is ready at the end, where the car
 * really got to, and when the crew knew */
static int fa_[MAXD], fcarspot[MAXD];
static double fcar[MAXD], fcartold[MAXD];
static float word_t[MAXD]; /* when the crew is done with the pictures it has */
static double changed_[MAXD];

static void adopt(int k, double t) { /* the route in R and W3 is the route of drone k from now on */
    memset(mine_[k], 0, (u32)nq);
    fRn[k] = nR;
    fr[k] = fi[k] = 0;
    fn[k] = nW;
    memcpy(FW3[k], W3, sizeof(float) * 4 * (u32)nW);
    memcpy(FEX[k], EXTRA, sizeof(float) * (u32)nW);
    for (int i = 0; i < nR; i++) {
        FR[k][i] = plq[k][k][i] = (u16)R[i];
        mine_[k][R[i]] = 1;
    }
    TELL("R %d %.0f %d", k, t, nR);
    for (int i = 0; i < nR; i++) TELL(" %d", R[i]);
    TELL("\n");
    pln[k][k] = nR;
    plspot[k][k] = fs_[k];
    plend[k][k] = (float)(t + D[k][D_USE] - a_t);
    plat[k][k] = (float)t;
}
static void here(int k, double t, double *x, double *y, double *z) { /* where a drone is, between two events */
    if (st[k] == 2 || st[k] == 4) {
        double f = fpos[k][1][3] > fpos[k][0][3] ? (t - fpos[k][0][3]) / (fpos[k][1][3] - fpos[k][0][3]) : 1;
        f = f < 0 ? 0 : f > 1 ? 1 : f;
        *x = fpos[k][0][0] + (fpos[k][1][0] - fpos[k][0][0]) * f;
        *y = fpos[k][0][1] + (fpos[k][1][1] - fpos[k][0][1]) * f;
        *z = fpos[k][0][2] + (fpos[k][1][2] - fpos[k][0][2]) * f;
    } else {
        *x = SP[fs_[k]][0];
        *y = SP[fs_[k]][1];
        *z = SG[fs_[k]] + 2.5;
    }
}
static int remote(int k, double x, double y, double z) { /* has the crew the picture on its screen? */
    int s = fs_[k];
    return !RAWS || !silent(SP[s][0], SP[s][1], raw_at(SP[s][0], SP[s][1]) + 1.8, x, y, z);
}
static int meets(double p) { /* three calls within ten seconds */
    return p > 0 && rnd() < 1 - (1 - p) * (1 - p) * (1 - p);
}
static void around(int k, const int *spot, double t) { /* drone k talks to everybody in reach */
    double x, y, z;
    here(k, t, &x, &y, &z);
    int at = fa_[k] != fs_[k] && t < fcar[k] ? fa_[k] : fs_[k];
    if ((fa_[k] == fs_[k] && remote(k, x, y, z)) ||
        meets(through(x, y, z, SP[at][0], SP[at][1], raw_at(SP[at][0], SP[at][1]) + 2.5))) {
        talk(k, nd + k, t);
        if (fcarspot[k] != fs_[k] && t >= fcartold[k]) { /* the car did not get through: land where it stands */
            fs_[k] = fcarspot[k];
            hot_[k] += 100;
        }
    }
    if (BR[B_RADIO] <= 0) return;
    for (int j = 0; j < nd; j++) {
        if (j == k) continue;
        if (st[j] == 2 || st[j] == 4) {
            double X, Y, Z;
            here(j, t, &X, &Y, &Z);
            if (meets(through(x, y, z, X, Y, Z))) {
                TELL("T %d %d %.0f\n", k, j, t);
                talk(k, j, t);
            }
        }
        if (spot[j] >= 0 &&
            meets(through(x, y, z, SP[spot[j]][0], SP[spot[j]][1], raw_at(SP[spot[j]][0], SP[spot[j]][1]) + 2.5)))
            talk(k, nd + j, t);
    }
    if (BR[B_POST] > 0 && meets(through(x, y, z, BR[B_PX], BR[B_PY], raw_at(BR[B_PX], BR[B_PY]) + 12))) {
        double c = M[M_CALL];
        M[M_CALL] = 5; /* from machine to machine */
        talk(k, 2 * nd, t);
        M[M_CALL] = c;
    }
}
/* what the camera makes of a square */
static u8 fool[MAXQ]; /* what this place gives every time: 1 seen when wet, 2 water where there is none */
static int spots_water(int q) {
    if (rnd() < BR[B_SAME]) return WET[q] ? fool[q] & 1 : fool[q] >> 1;
    return rnd() < (WET[q] ? BR[B_HIT] : BR[B_FALSE]);
}
static void look_at(int k, int q, double t) {
    int y = spots_water(q), all = 0;
    note(k, q, y, t);
    SUM[S_LOOKS]++;
    take(k, k, ln_[k], t);
    for (int j = 0; j < nd; j++) all += vc[k][j];
    TELL("L %d %.0f %d %d %d\n", k, t, q, y, all);
    (void)all;
    if (t < PASSED[q]) PASSED[q] = (float)t;
    if (WET[q] && SEENAT[q] >= BIG && ny[k][q] && after(k, q) >= BR[B_SURE]) SEENAT[q] = (float)t;
}
/* a person at the screen looks at the pictures of water that came in */
static void word(int k, double t) {
    const int c = nd + k;
    static int done[MAXD];
    if (t < 0) {
        done[k] = 0;
        return;
    }
    for (; done[k] < vc[c][k]; done[k]++)
        if (ly[k][done[k]] == 1) {
            int q = lq[k][done[k]];
            word_t[k] = (float)(maxd(word_t[k], t) + 15);
            note(c, q, WET[q] ? 3 : 2, word_t[k]);
            vc[c][c] = ln_[c];
        }
}
/* the film after the landing, at four times the speed. A list per crew: square, and when the person gets to it */
static u16 rvq[MAXD][MAXL];
static float rvt[MAXD][MAXL];
static int rvn[MAXD], rvi[MAXD], seen0[MAXD];
static void film(int k, double land) {
    for (int i = seen0[k]; i < ln_[k] && rvn[k] < MAXL; i++) {
        rvq[k][rvn[k]] = lq[k][i];
        rvt[k][rvn[k]++] = (float)(land + 60 + (lt[k][i] - fstart[k]) / 4);
    }
}
static double next_film(int k) { return rvi[k] < rvn[k] ? rvt[k][rvi[k]] + 20 : BIG; }
static void watch(int k, double t) {
    for (; rvi[k] < rvn[k] && rvt[k][rvi[k]] <= t; rvi[k]++)
        note(nd + k, rvq[k][rvi[k]], WET[rvq[k][rvi[k]]] ? 3 : 2, rvt[k][rvi[k]]);
    vc[nd + k][nd + k] = ln_[nd + k];
}
/* from the point in hand to the next square, or home. Sets when the next thing happens */
static void fly_on(int k) {
    int s = fs_[k];
    const double *d = D[k];
    double ox = G[G_WX], oy = G[G_WY], t = ft[k], sx = SP[s][0], sy = SP[s][1], eye = RAWS ? raw_at(sx, sy) + 1.8 : 0;
    int i = fi[k], home = 0;
    G[G_WX] = fwx[k];
    G[G_WY] = fwy[k];
    memcpy(fpos[k][0], FW3[k][i], sizeof(float) * 3);
    fpos[k][0][3] = (float)(fstart[k] + t);
    for (;;) {
        if (i >= fn[k] - 1) {
            home = 1;
            break;
        }
        const float *a = FW3[k][i], *b = FW3[k][i + 1];
        double step = leg(d, a[0], a[1], a[2], b[0], b[1], b[2]) * fslow[k] + FEX[k][i + 1] * fslow[k],
               hl = leg(d, b[0], b[1], b[2], sx, sy, b[2]) * fslow[k] + drop(d, s, b[2]);
        if (i + 1 < fn[k] - 1 && t + step + hl > fcell[k] * .82) {
            fcut[k] = 1;
            home = 2;
            break;
        }
        if ((BR[B_FREE] <= 0 && RAWS && fr[k] < fRn[k]) || (fearly[k] < BIG && fr[k] < fRn[k])) {
            int m = RAWS && BR[B_FREE] <= 0 ? (int)(hyp(b[0] - a[0], b[1] - a[1]) / 24) + 1 : 0;
            for (int j = 1; j <= m && fgone[k] <= 3; j++) {
                double f = (double)j / m;
                fgone[k] =
                    silent(sx, sy, eye, a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)
                        ? fgone[k] + step / m
                        : 0;
            }
            if (fgone[k] > 3 || (BR[B_FREE] <= 0 && t > fearly[k])) {
                fcut[k] = 2;
                home = 2;
                for (int j = fr[k]; j < fRn[k]; j++) {
                    int q = FR[k][j], q0 = FR[k][fr[k]];
                    if (deaf_n[k] < DEAF && sq(QX[q] - QX[q0]) + sq(QY[q] - QY[q0]) < 250 * 250) {
                        int n = deaf_n[k]++;
                        deaf_s[k][n] = s;
                        deaf_q[k][n] = q;
                        deaf_t[k][n] = (float)(fstart[k] + t);
                    }
                }
                break;
            }
        }
        t += step;
        OUT[O_KM] += hyp(b[0] - a[0], b[1] - a[1]) / 1000;
        i++;
        if (fbn[k] < MAXW) memcpy(flown[k][fbn[k]++], b, sizeof(float) * 4);
        log_point(k, fstart[k] + t, b[0], b[1], b[2]);
        TELL("P %d %.0f %.0f %.0f %.0f\n", k, fstart[k] + t, b[0], b[1], b[2]);
        if (b[3] == 1) {
            t += d[D_STOP];
            break;
        }
    }
    const float *p = FW3[k][i];
    if (home) {
        double l = home > 1 ? leg(d, p[0], p[1], p[2], sx, sy, p[2]) * fslow[k] : 0;
        t += l;
        log_point(k, fstart[k] + t, sx, sy, p[2]);
        t += drop(d, s, p[2]);
        TELL("P %d %.0f %.0f %.0f %.0f\n", k, fstart[k] + t, sx, sy, SG[s]);
        log_point(k, fstart[k] + t, sx, sy, SG[s]);
        st[k] = 4;
        fpos[k][1][0] = (float)sx;
        fpos[k][1][1] = (float)sy;
        fpos[k][1][2] = p[2];
    } else
        memcpy(fpos[k][1], p, sizeof(float) * 3);
    fpos[k][1][3] = (float)(fstart[k] + t);
    fi[k] = i;
    ft[k] = t;
    fnext[k] = fstart[k] + t;
    if (flost[k] < t) { /* gone on the way */
        st[k] = 3;
        fnext[k] = fstart[k] + flost[k];
    }
    G[G_WX] = ox;
    G[G_WY] = oy;
}
/* Is there a better route from here? */

static int sound(int k, int s) { return clips(s) < 0 && plan_time <= D[k][D_USE] + 1; }
static void rethink(int k, double t) {
    int s = fs_[k];
    double ox = G[G_WX], oy = G[G_WY], use = D[k][D_USE], away = faway[k];
    const float *p = FW3[k][fi[k]], *b4 = FW3[k][fi[k] ? fi[k] - 1 : 0];
    static int best[MAXR], keep[MAXR];
    int bn_ = 0, kn = 0, ok = 0;
    double wait = BR[B_PAUSE], w0 = 0;
    if (wait > 0 && t - changed_[k] < BR[B_EVERY]) return;
    fresh_[k] = hot_[k] = 0;
    layer(D[k][D_AGL]);
    if (BR[B_NEAR] > 0) parts(k, gone_[k]);
    want(k, t);
    for (int i = fr[k]; i < fRn[k]; i++) w0 += SKIP[FR[k][i]] ? 0 : worth(FR[k][i], k, away);
    G[G_WX] = fwx[k];
    G[G_WY] = fwy[k];
    /* the drone knows its battery */
    D[k][D_USE] = fcell[k] * (1 - BR[B_SPARE]) / fslow[k];
    a_x = p[0];
    a_y = p[1];
    a_z = p[2];
    a_ux = p[0] - b4[0];
    a_uy = p[1] - b4[1];
    a_t = (ft[k] + wait) / fslow[k];
    for (int i = fr[k]; i < fRn[k]; i++)
        if (!SKIP[FR[k][i]]) keep[kn++] = FR[k][i];
    nR = kn;
    memcpy(R, keep, sizeof(int) * (u32)kn);
    choose_air(k, s, away, 1);
    double w1 = sum_R(k, away), w2;
    bn_ = nR;
    memcpy(best, R, sizeof(int) * (u32)nR);
    choose_air(k, s, away, 0);
    w2 = sum_R(k, away);
    if (w2 > w1 * 1.03) { /* the whole route anew. Then it has to hold as an exact path */
        plan_time = trim_air(k, s);
        ok = sound(k, s) && sum_R(k, away) > w1;
        SUM[S_TURNS] += ok;
    }
    if (!ok) { /* the old one, with what fits in */
        nR = bn_;
        memcpy(R, best, sizeof(int) * (u32)bn_);
        plan_time = trim_air(k, s);
        ok = sound(k, s);
    }
    /* no sound route from here: the old one stands, its way home was looked at. A new route from the ground has to be
     * worth the wait */
    if (ok && (wait <= 0 || sum_R(k, away) > 1.05 * w0)) {
        adopt(k, t);
        ft[k] += wait;
        changed_[k] = t;
    }
    D[k][D_USE] = use;
    G[G_WX] = ox;
    G[G_WY] = oy;
}
static double rate_of(int k) { /* value a second of the rest of the route, from the last time it was thought over */
    double w = 0, t = 0;
    for (int i = fr[k]; i < fRn[k]; i++) w += QB[FR[k][i]] * before(k, FR[k][i]) / P0[FR[k][i]];
    t = fcell[k] * (1 - BR[B_SPARE]) - ft[k];
    return w / maxd(60, t);
}
static void tally(int late) { /* the map of the command post against the truth */
    for (int q = 0; q < nq; q++) {
        if (WHY[q]) continue;
        int looked = ny[nd][q] || nn[nd][q] || sure[nd][q],
            says = looked && (ny[nd][q] || sure[nd][q] == 3) && after(nd, q) >= BR[B_SURE];
        if (says) SUM[S_CALLED1 + late] += WET[q] ? WV[q] : QN[q];
        if (says && !WET[q]) SUM[S_WRONG1 + late] += QN[q];
        if (looked && !says && WET[q]) SUM[S_MISSED1 + late] += WV[q];
    }
}

/* nobody knows anything yet */
static void blank(void) {
    chances();
    {
        static int nq_;
        static float x0;
        if (nq_ != nq || x0 != QX[0]) kernel();
        nq_ = nq;
        x0 = QX[0];
    }
    memset(vc, 0, sizeof vc);
    memset(ln_, 0, sizeof ln_);
    memset(pln, 0, sizeof pln);
    memset(plend, 0, sizeof plend);
    memset(plat, 0, sizeof plat);
    memset(plspot, -1, sizeof plspot);
    fudge = 1.04;
    for (int b = 0; b <= nd; b++) {
        memset(ny[b], 0, (u32)nq);
        memset(nn[b], 0, (u32)nq);
        memset(sure[b], 0, (u32)nq);
        memset(mA[b], 0, sizeof(float) * (u32)nq);
        memset(mB[b], 0, sizeof(float) * (u32)nq);
        for (int l = 0; l < 4; l++) mw[b][l] = me[b][l] = 0;
    }
}
static double think(void) {
    double end = M[M_HOURS] * 3600, wx = G[G_WX], wy = G[G_WY], freeAt[MAXD], pack[MAXD][8], gone_t[MAXD],
           hub[MAXD][4] = {{0}}, used[MAXD], last_talk[MAXD], clock_ = 0, dusk = 0;
    int spot[MAXD], alive[MAXD], nbatt[MAXD], link_ = LINK, tallied = 0;
    if (BR[B_FREE] > 0) LINK = 0;
    rs = (u64)M[M_SEED] * 0x2545F4914F6CDD1Dull + 77;
    for (int i = 0; i < O_LAST; i++) OUT[i] = 0;
    OUT[O_MINLEFT] = 1;
    memcpy(QB, QW, sizeof(float) * (u32)nq);
    nz = 0;
    layer(D[0][D_AGL]);
    blank();
    for (int q = 0; q < nq; q++) SEENAT[q] = HEARD[q] = PASSED[q] = called[q] = (float)BIG;
    for (int k = 0; k < nd; k++) {
        spot[k] = (int)D[k][D_SPOT];
        alive[k] = 1;
        gone_t[k] = BIG;
        used[k] = last_talk[k] = -1;
        freeAt[k] = D[k][D_START] + (M[M_LATE] > 0 ? M[M_LATE] * rnd() : 0);
        links(k);
        nbatt[k] = clampi((int)D[k][D_BATT], 1, 8);
        for (int b = 0; b < 8; b++) pack[k][b] = 0;
        st[k] = fresh_[k] = hot_[k] = tn_[k] = deaf_n[k] = 0;
        fs_[k] = 0;
        word_t[k] = 0;
        rvn[k] = rvi[k] = 0;
        changed_[k] = -BIG;
        word(k, -1);
        memset(mine_[k], 0, (u32)nq);
        calm_use[k] = D[k][D_USE];
        pos_[k] = nr > 0 && M[M_FROM] > 0 ? (int)M[M_FROM] - 1 : -1;
    }
    for (int q = 0; q < nq; q++) fool[q] = (u8)((rnd() < BR[B_HIT]) | (rnd() < BR[B_FALSE]) << 1);
    for (int i = 0; i < 3; i++) IDLE[i] = 0;
    memset(closed, 0, sizeof closed);
    memset(nogo, 0, sizeof nogo);
    for (int p = 0; p < nr; p++) closed_at[p] = TOLD && WP[p] ? 0 : (float)BIG;
    while (M[M_SKY] > 0 && dusk < M[M_SKY] && SKY[(int)dusk][2] > 0) dusk++;
    sky(0, 0);
    slices();
    for (int k = 0; k < nd && nbase > 0; k++) {
        double best = BIG;
        for (int b = 0; b < nbase; b++) {
            double l =
                hyp((RC[BASE[b]][0] + RC[BASE[b]][2]) / 2 - cx[k], (RC[BASE[b]][1] + RC[BASE[b]][3]) / 2 - cy[k]);
            if (l < best) {
                best = l;
                pos_[k] = BASE[b];
            }
        }
    }
    for (long guard = 0; guard < 4000000; guard++) {
        /* what happens next, and to whom */
        int k = -1, what = 0;
        double t = BIG;
        for (int i = 0; i < nd; i++) {
            if (!alive[i]) continue;
            double e = st[i] ? fnext[i] : freeAt[i] < end ? freeAt[i] : BIG;
            if (e < t) {
                t = e;
                k = i;
                what = st[i];
            }
        }
        for (int c = 0; c < nd; c++)
            if (next_film(c) < t) {
                t = next_film(c);
                k = c;
                what = 5;
            }
        for (int c = 0; c < nd; c++) { /* a crew and the command post have news for each other */
            if (same_news(nd + c, 2 * nd)) continue;
            double e = next_on(c, last_talk[c] >= 0 ? maxd(clock_, last_talk[c] + 15) : clock_);
            if (e < t) {
                t = e;
                k = c;
                what = 9;
            }
        }
        if (k < 0) break;
        clock_ = maxd(clock_, t);
        if (!tallied && dusk > 0 && clock_ >= dusk * 3600) {
            tally(0);
            tallied = 1;
        }
        if (what == 5) {
            watch(k, t);
            if (!st[k]) talk(k, nd + k, t);
            continue;
        }
        if (what == 9) {
            talk(nd + k, 2 * nd, t);
            last_talk[k] = t;
            continue;
        }
        if (what == 3) { /* the drone is gone, with everything it had not passed on */
            TELL("X %d %.0f\n", k, t);
            OUT[O_LOST]++;
            alive[k] = 0;
            st[k] = 0;
            gone_t[k] = next_on(k, t + 300);
            continue;
        }
        if (what == 1) { /* at the spot, ready to go */
            double wind;
            talk(k, nd + k, t);
            sky(k, t);
            wind = hyp(G[G_WX], G[G_WY]);
            fstart[k] = t;
            OUT[O_BADSKY] += !may_fly(k, t);
            double w2 = maxd(0, wind + M[M_WINDERR] * bell()), slow = 1 + absd(M[M_SLOW] * bell()),
                   cell = D[k][D_FULL] * BR[B_WEIGHT] * (1 - absd(M[M_TIRED] * bell())) * (1 - M[M_DRAIN] * w2),
                   tn = bell() * .25;
            fwx[k] = wind > .1 ? (G[G_WX] - G[G_WY] * tn) / wind * w2 : w2 * .7;
            fwy[k] = wind > .1 ? (G[G_WY] + G[G_WX] * tn) / wind * w2 : w2 * .7;
            fslow[k] = slow;
            fcell[k] = cell;
            fcut[k] = floops[k] = 0;
            fgone[k] = 0;
            flost[k] = rnd() < M[M_LOSE] ? rnd() * calm_use[k] : BIG;
            fearly[k] = M[M_EARLY] > 0 && rnd() < M[M_EARLY] ? rnd() * calm_use[k] : BIG;
            int s = fa_[k];
            t_up[k] = t;
            tn_[k] = 0;
            log_point(k, t, SP[s][0], SP[s][1], SG[s]);
            TELL("U %d %.0f %.0f %.0f %.0f\n", k, t, SP[s][0], SP[s][1], SG[s]);
            ft[k] = lift(D[k], s, FW3[k][0][2]);
            log_point(k, t + ft[k], SP[s][0], SP[s][1], FW3[k][0][2]);
            st[k] = 2;
            fbn[k] = 0;
            memcpy(flown[k][fbn[k]++], FW3[k][0], sizeof(float) * 4);
            OUT[O_FLIGHTS]++;
            seen0[k] = ln_[k];
            if (BR[B_AIR] > 0 && BR[B_PAUSE] <= 0) rethink(k, t);
            fly_on(k);
            continue;
        }
        if (what == 2) { /* over a square */
            int q = FR[k][fr[k]];
            look_at(k, q, t);
            around(k, spot, t);
            if (BR[B_PERSON] > 0) {
                word(k, t);
                around(k, spot, t);
            }
            /* a second look from the other side, when that settles more than the next squares would */
            if (BR[B_LOOP] > 0 && BR[B_PERSON] < 2 && floops[k] < 2 && !sure[k][q] && ny[k][q] + nn[k][q] < LOOKS) {
                int y = ny[k][q], n = nn[k][q];
                double m = after(k, q),
                       g = (y && m >= BR[B_SURE]) || cw[y][n] <= 0 ? 0 : m * cw[y + 1][n] / cw[y][n] / BR[B_HIT2];
                if (QB[q] * g / P0[q] / BR[B_LOOP] > rate_of(k) && ft[k] + BR[B_LOOP] < fcell[k] * .7) {
                    floops[k]++;
                    SUM[S_LOOPS]++;
                    ft[k] += BR[B_LOOP];
                    fnext[k] = fstart[k] + ft[k];
                    continue;
                }
            }
            floops[k] = 0;
            mine_[k][q] = 0;
            fr[k]++;
            if (BR[B_AIR] > 0 && ((hot_[k] && fr[k] > 1) || hot_[k] > 9 || fresh_[k] > 8)) rethink(k, t);
            fly_on(k);
            continue;
        }
        if (what == 4) { /* landed */
            int s = fs_[k];
            double left = 1 - ft[k] / fcell[k], land = t;
            st[k] = 0;
            talk(k, nd + k, t);
            if (BR[B_PERSON] > 0) {
                word(k, t);
                talk(k, nd + k, t);
            }
            if (BR[B_PERSON] > 1) film(k, t);
            memset(mine_[k], 0, (u32)nq);
            pln[k][k] = 0;
            plat[k][k] = (float)t;
            nW = fbn[k];
            memcpy(W3, flown[k], sizeof(float) * 4 * (u32)nW);
            layer(D[k][D_AGL]);
            plan_home = home_height(s);
            check(s);
            near_misses(k);
            OUT[O_AIR] += ft[k];
            OUT[O_CUT] += fcut[k] == 1;
            OUT[O_NOLINK] += fcut[k] == 2;
            OUT[O_MINLEFT] = mind(OUT[O_MINLEFT], left);
            OUT[O_LOW] += left < .15;
            OUT[O_FLAT] += left <= 0;
            SUM[S_LEFT] += left;
            SUM[S_LANDED]++;
            if (D[k][D_HUBS] > 0) {
                int h = 0;
                for (int i = 1; i < clampi((int)D[k][D_HUBS], 1, 4); i++)
                    if (hub[k][i] < hub[k][h]) h = i;
                hub[k][h] = pack[k][fb[k]] = maxd(land, hub[k][h]) + D[k][D_CHARGE];
            } else
                pack[k][fb[k]] = land + D[k][D_CHARGE];
            freeAt[k] = maxd(land, fcar[k]) + D[k][D_SWAP];
            if (fcarspot[k] != s) { /* nobody there: the crew has to find another way */
                freeAt[k] = maxd(land, fcar[k]) + 1800;
                SUM[S_ALONE]++;
            }
            spot[k] = fcarspot[k];
            /* no contact for too long, and water to report: drive to where the phone last had it, ten minutes */
            if (M[M_FIND] > 0 && next_on(k, land) > land && land - last_on(k, land) > M[M_FIND] * 60) {
                double there = land + 600;
                int say = 0;
                for (int j = 0; j < 2 * nd; j++)
                    for (int i = vc[2 * nd][j]; i < vc[nd + k][j]; i++) say |= ly[j][i] & 1;
                if (say && next_on(k, land) > there) {
                    went[k] = there;
                    freeAt[k] = maxd(freeAt[k], there);
                    talk(nd + k, 2 * nd, there);
                }
            }
            continue;
        }
        /* on the ground: the same as in simulate() */
        int b = 0;
        for (int i = 1; i < nbatt[k]; i++)
            if (pack[k][i] < pack[k][b]) b = i;
        double full_ = maxd(pack[k][b], when_fly(k, freeAt[k])), now = maxd(freeAt[k], full_), until_ = 0;
        if (now >= end) {
            freeAt[k] = end;
            continue;
        }
        if (now > freeAt[k] + 1) {
            if (nr > 0 && !STAY && spot[k] >= 0 && used[k] != now && now > freeAt[k] + 60) {
                used[k] = until_ = now;
                now = freeAt[k];
            } else {
                IDLE[1] += now - freeAt[k];
                freeAt[k] = now;
                continue;
            }
        }
        double when = until_ > 0 ? until_ : now, news = last_on(k, now), quiet = BIG;
        if (news >= now) talk(nd + k, 2 * nd, now);
        talk(k, nd + k, now);
        bits gone = 0;
        for (int j = 0; j < nd; j++) {
            if (j != k && (gone_t[j] <= news || !may_fly(j, when))) gone |= (bits)1 << j;
            if (j != k && !(gone >> j & 1)) quiet = mind(quiet, now - plat[k][j]);
        }
        sky(k, when);
        int dark_ = M[M_SKY] > 0 && SKY[sky_(when)][2] <= 0;
        take_over(gone);
        gone_[k] = gone;
        if (BR[B_NEAR] > 0) {
            plspot[k][k] = spot[k];
            parts(k, gone);
        }
        D[k][D_USE] = D[k][D_FULL] * BR[B_WEIGHT] * (1 - BR[B_SPARE] - .03) * (1 - .015 * hyp(G[G_WX], G[G_WY]));
        layer(D[k][D_AGL]);
        want(k, now);
        for (int p = 0; p < nr; p++) {
            int q = RQ[p];
            SHUT[p] = closed[k][p] || closed_at[p] <= news                                           ? 1
                      : q >= 0 && (sure[k][q] == 3 || (ny[k][q] && !sure[k][q] && after(k, q) > .5)) ? 2
                                                                                                     : 0;
        }
        car_at = pos_[k];
        memcpy(NOGO, nogo[k], (u32)ns);
        {
            double lim = 0;
            if (M[M_SKY] > 0) {
                int h = sky_(when);
                while (h < (int)M[M_SKY] && may_fly(k, h * 3600. + 1)) h++;
                lim = maxd(1, h * 3600. - now);
            }
            G[G_LATEST] = lim;
        }
        double away = away_for(mind(quiet, now - news) / 60, nd - __builtin_popcountll(gone));
        nnot = 0;
        for (int j = 0; j < nd; j++)
            for (int i = 0; i < deaf_n[j] && nnot < MAXNOT; i++)
                if (j == k || deaf_t[j][i] <= news) {
                    NOTS[nnot] = deaf_s[j][i];
                    NOTQ[nnot++] = deaf_q[j][i];
                }
        double change = D[k][D_SWAP];
        if (until_ > 0) D[k][D_SWAP] += until_ - now;
        double tf = BR[B_OLD] > 0 ? plan_next(k, spot[k], away, 0) : next_flight(k, spot[k], away);
        D[k][D_SWAP] = change;
        int over = -1;
        if (BR[B_MEET] > 0 && until_ <= 0 && !dark_ && spot[k] >= 0 && plan_spot == spot[k] && nR && tf > 0)
            over = elsewhere(k, spot[k], away, tf, sum_R(k, away), plan_spot);
        if (until_ > 0 && (tf <= 0 || !nR || plan_spot == spot[k])) {
            IDLE[1] += until_ - now;
            freeAt[k] = until_;
            continue;
        }
        if (dark_) {
            double h = now;
            while (h < end && SKY[sky_(h)][2] <= 0 && (int)(h / 3600) < (int)M[M_SKY] - 1)
                h = ((int)(h / 3600) + 1) * 3600. + 1;
            if (SKY[sky_(h)][2] <= 0) h = end;
            for (int i = 0; i < nbatt[k]; i++) pack[k][i] = mind(pack[k][i], h);
            for (int i = 0; i < 4; i++) hub[k][i] = mind(hub[k][i], h);
            freeAt[k] = h;
            continue;
        }
        if (tf <= 0 || !nR) {
            freeAt[k] = now + 600;
            int any = 0;
            for (int i = 0; i < nd; i++)
                any |= i != k && alive[i] && (st[i] || (freeAt[i] < end && freeAt[i] < now + 599));
            for (int c = 0; c < nd; c++) any |= !same_news(nd + c, 2 * nd);
            if (!any) freeAt[k] = end;
            continue;
        }
        double go = drive(spot[k], plan_spot), at = now;
        if (nr > 0 && spot[k] != plan_spot) {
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
            at = first_ ? now : maxd(now, t1 + G[G_PACK] * .57);
            go = 0;
        }
        double start = at + maxd(0, go - D[k][D_SWAP]);
        if (start > now + 1 && when_fly(k, start) > start + 1) {
            spot[k] = plan_spot;
            freeAt[k] = start;
            continue;
        }
        if (spot[k] >= 0 && plan_spot != spot[k]) OUT[O_MOVED]++;
        fs_[k] = fa_[k] = fcarspot[k] = spot[k] = plan_spot;
        fcar[k] = 0;
        if (over >= 0) { /* the car leaves as soon as the drone is up */
            int ok, s = over;
            double t1 = ride(k, start + G[G_PACK] * .43, SR[s], &ok);
            if (ok && BADSPOT[s]) {
                ok = 0;
                t1 += 180;
            }
            fcartold[k] = t1;
            for (int tries = 0; !ok && tries < 6; tries++) { /* the nearest other spot, from where it stands */
                nogo[k][s] = 1;
                IDLE[2]++;
                by_road(pos_[k], BIG);
                car_at = pos_[k];
                double best = BIG;
                for (int i = 0; i < ns; i++)
                    if (spot_ok[i] && STOP[i] && !nogo[k][i] && !alone[i] && by_car(SR[i]) < best) {
                        best = by_car(SR[i]);
                        s = i;
                    }
                if (best >= BIG) break;
                t1 = ride(k, t1, SR[s], &ok);
                if (ok && BADSPOT[s]) {
                    ok = 0;
                    t1 += 180;
                }
            }
            IDLE[0] += t1 - start - G[G_PACK] * .43;
            fs_[k] = over;
            fcarspot[k] = s;
            fcar[k] = t1 + 120;
            SUM[S_ELSE]++;
        }
        faway[k] = away;
        fb[k] = b;
        a_t = 0;
        adopt(k, now);
        plend[k][k] = (float)(start + D[k][D_USE]);
        plat[k][k] = (float)(now + .01 * (k + 1)); /* so that the first plans of all count as news */
        talk(k, nd + k, now);
        if (next_on(k, now) <= now) talk(nd + k, 2 * nd, now);
        st[k] = 1;
        fnext[k] = start;
    }
    if (!tallied) tally(0);
    tally(1);
    for (int k = 0; k < nd; k++) D[k][D_USE] = calm_use[k];
    G[G_WX] = wx;
    G[G_WY] = wy;
    G[G_LATEST] = 0;
    memcpy(QW, QB, sizeof(float) * (u32)nq);
    car_at = -1;
    nnot = 0;
    LINK = link_;
    memset(SHUT, 0, (u32)nr);
    memset(NOGO, 0, (u32)ns);
    for (int q = 0; q < nq; q++) SKIP[q] = SEEN[q] = 0;
    take_over(0);
    SUM[S_KM] += OUT[O_KM];
    SUM[S_NEAR] += OUT[O_NEAR];
    SUM[S_FLAT] += OUT[O_FLATNEAR];
    SUM[S_LOST] += OUT[O_LOST];
    SUM[S_FLEW] += OUT[O_FLIGHTS];
    return 0;
}

/* ---------- one brain, alone in its own drone: sim/webots/brain.py ---------- */
/* There every drone is a program of its own with a memory of its own. It learns about the others from what comes in by
 * radio and from nothing else. Compile with -DALONE -shared. The truth about the water is only for its camera. */
#ifdef ALONE
#include <stdio.h>
#include <stdlib.h>
static int me_;
static int has_[MAXD][MAXD]; /* what drone j said it has of each list */
static int rd1(void *p, size_t s, size_t n, FILE *f) { return fread(p, s, n, f) == n; }
/* the files of sim/century: the town, and a storm with its flood */
API int my_town(const char *raw, const char *flood, double airport) {
    int h[6], n2[3], id;
    float w[3];
    static u8 few[MAXS];
    static float sky_[72][4];
    FILE *f = fopen(raw, "rb");
    if (!f || !rd1(h, 4, 6, f)) return -1;
    np = h[0];
    no = h[1];
    ns = h[2];
    int ok = rd1(PC, 16, np, f) && rd1(PL, 1, np, f) && rd1(PK, 1, np, f) && rd1(MID, 2, GW * GH, f) &&
             rd1(HI, 2, GW * GH, f) && rd1(LO, 2, GW * GH, f) && rd1(OB, 16, no, f) && rd1(SP, 8, ns, f) &&
             rd1(SG, 4, ns, f) && rd1(few, 1, ns, f) && rd1(&nr, 4, 1, f) && rd1(RC, 16, nr, f) && rd1(RK, 1, nr, f) &&
             rd1(RO, 4, nr, f) && rd1(&nw, 4, 1, f) && rd1(WR, 24, nw, f) && rd1(FINE, 2, FW * FH, f) &&
             rd1(RAW, 2, RW * RH, f);
    fclose(f);
    if (!ok) return -2;
    LINK = 0; /* a drone with a brain flies on where its remote has no signal */
    RAWS = 1;
    for (int j = 0; j < 5; j++)
        for (int i = 0; i < 4; i++) WT[i][j] = (float)((i > 1 ? 1 : i ? .7 : .3) * (j < 4 ? 1 : .15));
    double s0[] = {120, 35, 120, 0, 0, airport, h[3], h[4], h[5] + 400, 3, 250, 5, 420, 4, 1, 15, .6, .01, 0};
    for (int i = 0; i < G_LAST; i++) G[i] = s0[i];
    for (int i = 0; i < ns; i++) STOP[i] = 1;
    if (squares() < 0) return -3;
    ready(105);
    if (roads() < 0) return -4;
    f = fopen(flood, "rb");
    if (!f || !rd1(n2, 4, 3, f) || n2[1] != -nr || n2[2] > 72 || !rd1(&id, 4, 1, f) || !rd1(w, 4, 3, f) ||
        !rd1(sky_, 16, n2[2], f) || !rd1(WP, 1, nr, f))
        return -5;
    fclose(f);
    for (int q = 0; q < nq; q++) WET[q] = 0;
    for (int p = 0; p < nr; p++)
        if (RO[p] >= 0 && WP[p] && RK[p] < 4 && RQ[p] >= 0) WET[RQ[p]] = 1;
    return nq;
}
API void my_start(int me, int drones, int seed, int spot, double wx, double wy, double range, double radio, double hit,
                  double fals) {
    static const double kit[14] = {12, 5, 4, 1380, 3, 240, 2520, 0, 2098, 16, 5.8, 1, 11.3, 2.6};
    double set[B_LAST] = {0};
    set[B_ON] = set[B_AIR] = set[B_FREE] = 1;
    set[B_HIT] = set[B_HIT2] = hit;
    set[B_FALSE] = set[B_FALSE2] = fals;
    set[B_SAME] = set[B_SAME2] = .5;
    set[B_SURE] = .8;
    set[B_RADIO] = radio;
    set[B_WAVE] = .125;
    set[B_PERSON] = 2;
    set[B_EVERY] = 45;
    set[B_WEIGHT] = .85;
    set[B_SPARE] = .25;
    set[B_LEAST] = .04;
    memcpy(BR, set, sizeof set);
    me_ = me;
    nd = drones;
    rs = (u64)(seed * 100 + me) * 0x2545F4914F6CDD1Dull + 77;
    G[G_WX] = wx;
    G[G_WY] = wy;
    for (int k = 0; k < nd; k++) {
        double row[D_LAST] = {kit[0], kit[1], kit[2], kit[3], range, 95 + 10 * (k % 3), 0, 3, 240, 2520, -1, 0, 0, 2098,
                              16,     1,      1,      11.3,   2.6};
        for (int i = 0; i < D_LAST; i++) D[k][i] = row[i];
        calm_use[k] = D[k][D_USE];
        st[k] = 0;
        rvn[k] = rvi[k] = 0;
        fs_[k] = 0;
        faway[k] = away_for(0, nd);
    }
    memcpy(QB, QW, sizeof(float) * (u32)nq);
    memset(has_, 0, sizeof has_);
    nz = 0;
    layer(D[me][D_AGL]);
    blank();
    for (int q = 0; q < nq; q++) SEENAT[q] = HEARD[q] = PASSED[q] = called[q] = (float)BIG;
    memset(mine_, 0, sizeof mine_);
    slices();
    for (int q = 0; q < nq; q++) fool[q] = (u8)((rnd() < hit) | (rnd() < fals) << 1);
    fs_[me] = fa_[me] = fcarspot[me] = spot;
    fwx[me] = wx;
    fwy[me] = wy;
    fslow[me] = 1;
    fcell[me] = 2098 * .85 * (1 - .012 * hyp(wx, wy));
    changed_[me] = -BIG;
}
/* the best place to take off, given where the others said they go */
API int my_pick(void) {
    int k = me_;
    want(k, 0);
    D[k][D_USE] = fcell[k] * (1 - BR[B_SPARE]);
    car_at = -1;
    next_flight(k, -1, faway[k]);
    if (plan_spot >= 0) fs_[k] = fa_[k] = fcarspot[k] = plan_spot;
    return plan_spot;
}
/* the first plan, from the ground, with the plans of the others that came in so far */
API double my_plan(double now) {
    int k = me_, s = fs_[k];
    want(k, now);
    D[k][D_USE] = fcell[k] * (1 - BR[B_SPARE]);
    a_x = SP[s][0];
    a_y = SP[s][1];
    a_z = above(D[k], s);
    a_ux = a_uy = 0;
    a_t = lift(D[k], s, a_z);
    choose_air(k, s, faway[k], 0);
    double t = trim_air(k, s);
    ft[k] = a_t;
    st[k] = 2;
    adopt(k, now);
    plat[k][k] = (float)(now + .01 * (k + 1));
    return t;
}
/* over square number i of the path in hand, so many seconds after take-off. cell: seconds that the battery lasts in
 * all, as measured. Returns 1 for water, plus 2 for a new route */
API int my_over(int i, double since, double now, double cell) {
    int k = me_, q = FR[k][fr[k]], n = ln_[k], old = (int)SUM[S_TURNS];
    fi[k] = i;
    ft[k] = since;
    fcell[k] = cell;
    look_at(k, q, now);
    mine_[k][q] = 0;
    fr[k]++;
    int wet = ly[k][n], changed = 0;
    if ((hot_[k] && fr[k] > 1) || hot_[k] > 9 || fresh_[k] > 8) {
        float was = plat[k][k];
        rethink(k, now);
        changed = plat[k][k] != was;
    }
    return wet + 2 * changed + 4 * ((int)SUM[S_TURNS] != old);
}
API int my_route(float *out) {
    memcpy(out, FW3[me_], sizeof(float) * 4 * (u32)fn[me_]);
    return fn[me_];
}
API double my_home(void) { /* safe height for the straight way home */
    int n = nW;
    nW = fn[me_];
    memcpy(W3, FW3[me_], sizeof(float) * 4 * (u32)nW);
    double h = home_height(fs_[me_]);
    nW = n;
    return h - SG[fs_[me_]];
}
/* Two kinds of message, each fits in one packet of 222 bytes. 1: where drone j is going. 2: what drone j has seen, and
 * how much of every list I have. Returns the bytes written */
#define PACKET 222
API int my_say(u8 *out, int kind, int j) {
    int k = me_, n = 0;
    out[n++] = (u8)k;
    out[n++] = (u8)kind;
    out[n++] = (u8)j;
    if (kind == 1) {
        int m = clampi(pln[k][j], 0, (PACKET - 14) / 2);
        if (plat[k][j] <= 0) return 0;
        out[n++] = (u8)m;
        memcpy(out + n, &plat[k][j], 4);
        memcpy(out + n + 4, &plend[k][j], 4);
        u16 s = (u16)plspot[k][j];
        memcpy(out + n + 8, &s, 2);
        memcpy(out + n + 10, plq[k][j], 2 * (u32)m);
        return n + 10 + 2 * m;
    }
    int from = vc[k][j]; /* start where the one who has least of it ends */
    for (int i = 0; i < nd; i++)
        if (i != k && i != j && has_[i][j] < from) from = has_[i][j];
    int m = clampi(vc[k][j] - from, 0, (PACKET - 6 - 2 * nd) / 2);
    out[n++] = (u8)m;
    for (int i = 0; i < nd; i++, n += 2) {
        u16 v = (u16)vc[k][i];
        memcpy(out + n, &v, 2);
    }
    u16 f = (u16)from;
    memcpy(out + n, &f, 2);
    n += 2;
    for (int i = 0; i < m; i++, n += 2) {
        u16 v = (u16)(lq[j][from + i] << 1 | (ly[j][from + i] & 1));
        memcpy(out + n, &v, 2);
    }
    return n;
}
API void my_hear(const u8 *in, double now) {
    int k = me_, from = in[0], j = in[2], m = in[3], n = 4;
    if (from == k || from >= nd || j >= nd) return;
    if (in[1] == 1) {
        float at, end;
        u16 s;
        memcpy(&at, in + n, 4);
        memcpy(&end, in + n + 4, 4);
        memcpy(&s, in + n + 8, 2);
        if (j == k || at <= plat[k][j]) return;
        plat[k][j] = at;
        plend[k][j] = end;
        plspot[k][j] = s;
        pln[k][j] = m;
        memcpy(plq[k][j], in + n + 10, 2 * (u32)m);
        for (int i = 0; i < m; i++) hot_[k] += mine_[k][plq[k][j][i]];
        return;
    }
    for (int i = 0; i < nd; i++, n += 2) {
        u16 v;
        memcpy(&v, in + n, 2);
        has_[from][i] = v;
    }
    u16 first;
    memcpy(&first, in + n, 2);
    n += 2;
    if (j == k || first > vc[k][j]) return;
    for (int i = 0; i < m; i++, n += 2) {
        u16 v;
        if (first + i < ln_[j]) continue;
        memcpy(&v, in + n, 2);
        note(j, v >> 1, v & 1, now);
    }
    take(k, j, ln_[j], now);
}
API double my_reach(double ax, double ay, double az, double bx_, double by_, double bz) {
    return through(ax, ay, az, bx_, by_, bz);
}
API int my_wet(int q) { return WET[q]; }
API void my_place(int s, double *out) {
    out[0] = SP[s][0];
    out[1] = SP[s][1];
    out[2] = SG[s];
}
API int my_count(int j) { return vc[me_][j]; }
API int my_look(int j, int i) { return lq[j][i] << 1 | (ly[j][i] & 1); }
API int my_left(void) { return fRn[me_] - fr[me_]; }
#endif

/* for century.c */
static double think_or_not(void) { return BR[B_ON] > 0 ? think() : simulate(); }
#define simulate think_or_not
#define BRAIN_OPTIONS                                                                                                  \
    BR[B_ON] = opt("brain", 0);                                                                                        \
    BR[B_AIR] = opt("air", 1);                                                                                         \
    BR[B_FREE] = opt("free", 0);                                                                                       \
    BR[B_HIT] = opt("hit", .94);                                                                                       \
    BR[B_FALSE] = opt("false", .02);                                                                                   \
    BR[B_SAME] = opt("same", .5);                                                                                      \
    BR[B_HIT2] = opt("hit2", BR[B_HIT]);                                                                               \
    BR[B_FALSE2] = opt("false2", BR[B_FALSE]);                                                                         \
    BR[B_SAME2] = opt("same2", BR[B_SAME]);                                                                            \
    BR[B_SURE] = opt("sure", .8);                                                                                      \
    BR[B_RADIO] = opt("radio", 5000);                                                                                  \
    BR[B_WAVE] = opt("wave", .125);                                                                                    \
    BR[B_PERSON] = opt("person", 0);                                                                                   \
    BR[B_PAUSE] = opt("pause", 0);                                                                                     \
    BR[B_EVERY] = opt("every", 45);                                                                                    \
    BR[B_WEIGHT] = opt("weight", .85);                                                                                 \
    BR[B_SPARE] = opt("spare", .25);                                                                                   \
    BR[B_LOOP] = opt("loop", 20);                                                                                      \
    BR[B_LEAST] = opt("least", .04);                                                                                   \
    BR[B_NEAR] = opt("nearest", 0);                                                                                    \
    BR[B_MEET] = opt("meet", 0);                                                                                       \
    BR[B_ORACLE] = opt("oracle", 0);                                                                                   \
    BR[B_OLD] = opt("old", 0);                                                                                         \
    BR[B_PX] = opt("postx", 0);                                                                                        \
    BR[B_PY] = opt("posty", 0);                                                                                        \
    BR[B_POST] = BR[B_PX] > 0;
#define BEFORE_ALL BRAIN_OPTIONS
#define AFTER_RUN                                                                                                      \
    if (r == runs - 1 && BR[B_ON] > 0) {                                                                               \
        fprintf(stderr, "B %d", id);                                                                                   \
        for (int i = 0; i < S_LAST; i++) fprintf(stderr, " %.4f", SUM[i] / (double)runs);                              \
        fprintf(stderr, " %d\n", all);                                                                                 \
        memset(SUM, 0, sizeof SUM);                                                                                    \
    }
