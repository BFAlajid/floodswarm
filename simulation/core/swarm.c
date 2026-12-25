/* swarm.c - the whole flood-mapping swarm in one file.
 *
 * One source, two builds:
 *   native  : included by batch.c and test.c, runs thousands of missions with no graphics
 *   browser : clang --target=wasm32, drives the phone page
 * No libc and no fast-math, so the same seed gives the same mission in both builds.
 *
 * What a drone knows is only what it has seen or been told. The code below never lets a
 * drone read the water, another drone's map, or a "has anyone been here" flag. Those
 * exist for scoring only and are marked SCORE.
 */

typedef unsigned char u8;
typedef unsigned short u16;
typedef short i16;
typedef unsigned int u32;
typedef unsigned long long u64;

#ifndef MAXD
#define MAXD 48 /* drones; the page is built with fewer to save memory */
#endif
#define MAXG 12 /* launch points, each with a ground radio */
#define MAXN (MAXD + MAXG)
#define MAXC 9000 /* 100 m squares that contain streets */
#define MAXGRID (128 * 160)
#define MAXS 4096 /* sightings one drone can log */
#define MAXL 8 /* longest bidding plan */
#define MAXMIN 361
#define NSIM 4 /* missions that can run side by side in the page */

/* 3: careful bidding: takes the crew's map on landing, and favours its own slice when few messages arrive */
enum { ZONES = 0, NEAREST = 1, BIDDING = 2, HOMEBID = 3 };
enum { WAITING = 0, WORKING = 1, RETURNING = 2, SWAPPING = 3, IDLE = 4, DEAD = 5 };

/* mission settings, all doubles so the page and the batch driver can fill them the same way */
enum {
    P_STRAT,
    P_SEED,
    P_ND,
    P_LOSS,
    P_RANGE,
    P_INTERVAL,
    P_NDEAD,
    P_DIE0,
    P_DIE1,
    P_SPEED,
    P_ENDUR,
    P_SWAP,
    P_RESERVE,
    P_BLOCK,
    P_LEASE,
    P_BUNDLE,
    P_DISC,
    P_TEND,
    P_MAILBOX,
    P_NSITE,
    P_VALUE,
    P_SPREAD,
    P_HEAR,
    P_RELAY,
    P_BYTES,
    P_REPLAN,
    P_TURN,
    P_PULL,
    P_HOME,
    P_TRUST0,
    P_TRUST1,
    P_PRIOR,
    P_DEADAT,
    P_RIVER,
    P_NEAR,
    P_CLIP,
    P_PACE,
    P_LAST,
    P_SITE0 = 40,
    P_N = 64 /* launch points sit at 40 and up: x, y, x, y ... */
};
_Static_assert(P_LAST <= P_SITE0 && P_SITE0 + 2 * MAXG <= P_N, "settings overlap");

/* one sighting: which square, when */
typedef struct {
    u16 cell, t;
} Rec;
/* one drone's current bids */
typedef struct {
    int n, stamp;
    u16 blk[MAXL];
    float bid[MAXL];
} Bids;
typedef struct {
    int blk, since, heard;
} Claim; /* "I am working on this block" */

/* ---------- the map, shared by every mission ---------- */
static int NX, NY, CELL, NC, NP;
/* river: distance to mapped water, tens of metres, public knowledge */
static u8 cx[MAXC], cy[MAXC], nAll[MAXC], nWet[MAXC], nHard[MAXC], river[MAXC];
static int gridOf[MAXGRID];
static double px[MAXC], py[MAXC]; /* centre of each square, metres */
static int totAll, totWet, totHard;
static u64 mapBuf[(512 * 1024) / 8];

typedef struct {
    double p[P_N];
    int strat, nd, ng, S, L, t, tend, interval, lease, hear, relay, bytes, replanEvery;
    double loss, R2, endur, swap, reserve, turn, pull, riv;
    int nearR;
    u64 rng;
    double gx[MAXG], gy[MAXG];
    /* how much this drone values squares outside its slice, and its own count of missed messages */
    int leans;
    double away[MAXD], due[MAXD], got[MAXD];
    double x[MAXD], y[MAXD], v[MAXD], batt[MAXD], hx[MAXD], hy[MAXD], slow[MAXD];
    int state[MAXD], timer[MAXD], home[MAXD], cell[MAXD], blk[MAXD], since[MAXD], dieAt[MAXD], phase[MAXD];
    int sorties[MAXD], rot[MAXD], replanAt[MAXD], dirty[MAXD], upAt[MAXD], fellAt[MAXD];
    u8 given[MAXD][MAXD];
    double homeD[MAXC];
    int homeS[MAXC];
    /* blocks: small groups of squares that are claimed or bid on as one job */
    int nb;
    int blkOf[MAXC];
    int bStart[MAXC + 1];
    u16 bCells[MAXC];
    double bx[MAXC], by[MAXC];
    int zone[MAXC];
    /* sightings and who holds them */
    int nown[MAXD];
    Rec log[MAXD][MAXS];
    u64 have[MAXN][MAXD][MAXS / 64];
    int wm[MAXN][MAXD], hi[MAXN][MAXD];
    u16 seen[MAXN][MAXC]; /* 0 = unknown, else second it was seen + 1 */
    /* unmapped squares per block, by this node's own map */
    i16 left[MAXN][MAXC], zleft[MAXN][MAXC];
    i16 rleft[MAXN][MAXC], rzleft[MAXN][MAXC];
    int known[MAXN], heldW[MAXN];
    /* what each drone has heard from the others */
    int lastHeard[MAXD][MAXD];
    u16 peerW[MAXD][MAXD][MAXD];
    int cur[MAXD][MAXD];
    Claim claim[MAXD][MAXD];
    Bids bids[MAXD][MAXD];
    int path[MAXD][MAXL]; /* order the drone will fly its bidding plan */
    double disc[1301];
    /* seconds between messages that counts as a healthy radio */
    double pace;
    /* SCORE: used for results only, never by a drone */
    u16 nLive[MAXC];
    u16 nGnd[MAXC];
    u8 ever[MAXC];
    int liveU, foundA, foundW, foundH, handsA, handsW, handsH, everW, everA;
    int visits, wasted, lastDiff, alive, sent, heardPk, flips;
    int curve[8][MAXMIN];
} Sim;

static Sim sims[NSIM];

/* ---------- small helpers ---------- */
#ifdef __wasm__
void *memset(void *d, int c, unsigned long n) {
    u8 *p = (u8 *)d;
    while (n--) *p++ = (u8)c;
    return d;
}
void *memcpy(void *d, const void *s, unsigned long n) {
    u8 *p = (u8 *)d;
    const u8 *q = (const u8 *)s;
    while (n--) *p++ = *q++;
    return d;
}
#else
#include <string.h>
#endif
static double root(double v) { return __builtin_sqrt(v); }
static double dist(double ax, double ay, double bx, double by) {
    double dx = ax - bx, dy = ay - by;
    return root(dx * dx + dy * dy);
}
static u64 mix(u64 z) {
    z += 0x9E3779B97F4A7C15ull;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
    return z ^ (z >> 31);
}
static u64 next(u64 *s) {
    u64 x = *s;
    x ^= x >> 12;
    x ^= x << 25;
    x ^= x >> 27;
    *s = x;
    return x * 0x2545F4914F6CDD1Dull;
}
static double uni(u64 *s) { return (double)(next(s) >> 11) * (1.0 / 9007199254740992.0); }
static int has(const Sim *S, int r, int a, int n) { return (int)((S->have[r][a][n >> 6] >> (n & 63)) & 1); }

/* ---------- map file ---------- */
static u32 rd16(const u8 *b) { return b[0] | b[1] << 8; }
static u32 rd32(const u8 *b) { return rd16(b) | rd16(b + 2) << 16; }

int map_load(void) {
    const u8 *b = (const u8 *)mapBuf;
    if (b[0] != 'C' || b[1] != 'E' || b[2] != 'B' || b[3] != 'U') return 0;
    NX = rd16(b + 6);
    NY = rd16(b + 8);
    CELL = rd16(b + 10);
    NC = rd32(b + 12);
    NP = rd32(b + 16);
    if (NC > MAXC || NX * NY > MAXGRID) return 0;
    b += 20;
    for (int i = 0; i < NX * NY; i++) gridOf[i] = -1;
    totAll = totWet = totHard = 0;
    for (int c = 0; c < NC; c++) {
        cx[c] = b[c];
        cy[c] = b[NC + c];
        nAll[c] = b[2 * NC + c];
        nWet[c] = b[3 * NC + c];
        nHard[c] = b[4 * NC + c];
        gridOf[cy[c] * NX + cx[c]] = c;
        px[c] = (cx[c] + 0.5) * CELL;
        py[c] = (cy[c] + 0.5) * CELL;
        river[c] = b[5 * NC + (4 - (5 * NC) % 4) % 4 + 9 * NP + c];
        totAll += nAll[c];
        totWet += nWet[c];
        totHard += nHard[c];
    }
    return NC;
}

/* ---------- fixed zones: equal slices of the city, one per drone, drawn before launch ---------- */
static int zc_valid, zc_nd, zc_ng, zc_zone[MAXC];
static double zc_site[2 * MAXG];

static void make_zones(Sim *S) {
    int K = S->nd, same = zc_valid && zc_nd == K && zc_ng == S->ng;
    for (int g = 0; same && g < S->ng; g++) same = zc_site[2 * g] == S->gx[g] && zc_site[2 * g + 1] == S->gy[g];
    if (same) {
        for (int c = 0; c < NC; c++) S->zone[c] = zc_zone[c];
        return;
    }

    static double qx[MAXD], qy[MAXD], w[MAXD], sx[MAXD], sy[MAXD], near2[MAXC];
    static int size[MAXD], own[MAXC], give[MAXD];
    /* spread the starting centres out: each new one is the square farthest from the rest */
    double mx = 0, my = 0;
    for (int c = 0; c < NC; c++) {
        mx += px[c];
        my += py[c];
        near2[c] = 1e18;
    }
    mx /= NC;
    my /= NC;
    int pick = 0;
    double far = -1;
    for (int c = 0; c < NC; c++) {
        double d = (px[c] - mx) * (px[c] - mx) + (py[c] - my) * (py[c] - my);
        if (d > far) {
            far = d;
            pick = c;
        }
    }
    for (int k = 0; k < K; k++) {
        qx[k] = px[pick];
        qy[k] = py[pick];
        w[k] = 0;
        far = -1;
        for (int c = 0; c < NC; c++) {
            double d = (px[c] - qx[k]) * (px[c] - qx[k]) + (py[c] - qy[k]) * (py[c] - qy[k]);
            if (d < near2[c]) near2[c] = d;
            if (near2[c] > far) {
                far = near2[c];
                pick = c;
            }
        }
    }
    double cap = (double)NC / K;
    for (int it = 0; it < 500; it++) {
        for (int k = 0; k < K; k++) {
            size[k] = 0;
            sx[k] = sy[k] = 0;
        }
        for (int c = 0; c < NC; c++) {
            int b = 0;
            double best = 1e30;
            for (int k = 0; k < K; k++) {
                double d = (px[c] - qx[k]) * (px[c] - qx[k]) + (py[c] - qy[k]) * (py[c] - qy[k]) - w[k];
                if (d < best) {
                    best = d;
                    b = k;
                }
            }
            own[c] = b;
            size[b]++;
            sx[b] += px[c];
            sy[b] += py[c];
        }
        double step = it < 300 ? 6000.0 : 6000.0 * (500 - it) / 200.0;
        for (int k = 0; k < K; k++) {
            w[k] += step * (cap - size[k]);
            if (it < 250 && size[k]) {
                qx[k] += 0.3 * (sx[k] / size[k] - qx[k]);
                qy[k] += 0.3 * (sy[k] / size[k] - qy[k]);
            }
        }
    }
    /* hand zones to drones so the total flight from launch point to zone is short */
    for (int k = 0; k < K; k++) give[k] = k; /* give[drone] = zone */
    for (int again = 1; again;) {
        again = 0;
        for (int i = 0; i < K; i++)
            for (int j = i + 1; j < K; j++) {
                int a = i % S->ng, b = j % S->ng;
                double now = dist(S->gx[a], S->gy[a], qx[give[i]], qy[give[i]]) +
                             dist(S->gx[b], S->gy[b], qx[give[j]], qy[give[j]]);
                double alt = dist(S->gx[a], S->gy[a], qx[give[j]], qy[give[j]]) +
                             dist(S->gx[b], S->gy[b], qx[give[i]], qy[give[i]]);
                if (alt < now - 1e-6) {
                    int q = give[i];
                    give[i] = give[j];
                    give[j] = q;
                    again = 1;
                }
            }
    }
    static int droneOf[MAXD];
    for (int k = 0; k < K; k++) droneOf[give[k]] = k;
    for (int c = 0; c < NC; c++) zc_zone[c] = S->zone[c] = droneOf[own[c]];
    zc_valid = 1;
    zc_nd = K;
    zc_ng = S->ng;
    for (int g = 0; g < S->ng; g++) {
        zc_site[2 * g] = S->gx[g];
        zc_site[2 * g + 1] = S->gy[g];
    }
}

static void make_blocks(Sim *S) {
    static int id[MAXGRID];
    int s = S->S, bw = (NX + s - 1) / s, bh = (NY + s - 1) / s;
    for (int i = 0; i < bw * bh; i++) id[i] = -1;
    S->nb = 0;
    static int cnt[MAXC];
    for (int c = 0; c < NC; c++) {
        int k = (cy[c] / s) * bw + cx[c] / s;
        if (id[k] < 0) {
            id[k] = S->nb;
            cnt[S->nb] = 0;
            S->bx[S->nb] = S->by[S->nb] = 0;
            S->nb++;
        }
        S->blkOf[c] = id[k];
        cnt[id[k]]++;
        S->bx[id[k]] += px[c];
        S->by[id[k]] += py[c];
    }
    int o = 0;
    for (int b = 0; b < S->nb; b++) {
        S->bStart[b] = o;
        o += cnt[b];
        S->bx[b] /= cnt[b];
        S->by[b] /= cnt[b];
        cnt[b] = 0;
    }
    S->bStart[S->nb] = o;
    for (int c = 0; c < NC; c++) {
        int b = S->blkOf[c];
        S->bCells[S->bStart[b] + cnt[b]++] = (u16)c;
    }
}

/* ---------- maps: learning one sighting ---------- */
static void learn(Sim *S, int r, int a, int n) {
    u64 *w = &S->have[r][a][n >> 6], bit = 1ull << (n & 63);
    if (*w & bit) return; /* a repeat does no harm */
    *w |= bit;
    if (n >= S->hi[r][a]) S->hi[r][a] = n + 1;
    while (S->wm[r][a] < S->hi[r][a] && has(S, r, a, S->wm[r][a])) S->wm[r][a]++;
    int c = S->log[a][n].cell;
    u16 when = (u16)(S->log[a][n].t + 1);
    /* the newer sighting wins */
    if (S->seen[r][c]) {
        if (when > S->seen[r][c]) S->seen[r][c] = when;
        return;
    }
    S->seen[r][c] = when;
    S->known[r]++;
    S->heldW[r] += nWet[c];
    if (r < S->nd) {
        int b = S->blkOf[c], own = S->zone[c] == r;
        S->left[r][b]--;
        S->zleft[r][b] -= own;
        if (river[c] <= S->nearR) {
            S->rleft[r][b]--;
            S->rzleft[r][b] -= own;
        }
        /* someone else already did my next square */
        if (S->cell[r] == c) S->cell[r] = -1;
        if (S->nLive[c]++ == 0) {
            S->liveU++;
            if (!S->nGnd[c]) {
                S->foundA += nAll[c];
                S->foundW += nWet[c];
                S->foundH += nHard[c];
            }
        }
    } else if (S->nGnd[c]++ == 0) {
        S->handsA += nAll[c];
        S->handsW += nWet[c];
        S->handsH += nHard[c];
        if (!S->nLive[c]) {
            S->foundA += nAll[c];
            S->foundW += nWet[c];
            S->foundH += nHard[c];
        }
    }
}

/* a drone photographs a square it has no record of */
static void sight(Sim *S, int i, int c) {
    if (S->seen[i][c] || S->nown[i] >= MAXS) return;
    int n = S->nown[i]++;
    S->log[i][n].cell = (u16)c;
    S->log[i][n].t = (u16)S->t;
    /* SCORE: was the trip needed? */
    if (c == S->cell[i]) {
        S->visits++;
        if (S->nLive[c] || S->nGnd[c]) S->wasted++;
    }
    if (!S->ever[c]) {
        S->ever[c] = 1;
        S->everW += nWet[c];
        S->everA += nAll[c];
    }
    learn(S, i, i, n);
}

/* everything node a holds is copied to node b over a cable: no loss */
static void hand_over(Sim *S, int from, int to) {
    for (int a = 0; a < S->nd; a++)
        for (int w = 0; w <= (S->hi[from][a] - 1) >> 6 && S->hi[from][a]; w++) {
            u64 d = S->have[from][a][w] & ~S->have[to][a][w];
            while (d) {
                int b = __builtin_ctzll(d);
                d &= d - 1;
                learn(S, to, a, (w << 6) + b);
            }
        }
}

/* ---------- choosing where to go ---------- */
static int reachable(const Sim *S, int i, int c) {
    double d = S->p[P_CLIP] != 0 ? dist(px[c], py[c], S->gx[i % S->ng], S->gy[i % S->ng]) : S->homeD[c];
    return 2 * d / S->v[i] + S->reserve + 10 <= S->endur;
}

/* Nearest square in block b that this drone's own map says is unmapped.
 * "Nearest" counts the time lost in turning, so drones fly straight lines when they can.
 * zoneOnly: never leave my slice. pull: metres charged for a square outside my slice (normally 0). */
static int nearest_in(const Sim *S, int i, int b, int zoneOnly, double *cost) {
    int best = -1;
    double bd = 1e30, bend = S->v[i] * S->turn;
    if (S->hx[i] == 0 && S->hy[i] == 0) bend = 0;
    for (int k = S->bStart[b]; k < S->bStart[b + 1]; k++) {
        int c = S->bCells[k], mine = S->zone[c] == i;
        if (S->seen[i][c] || (zoneOnly && !mine) || !reachable(S, i, c)) continue;
        double dx = px[c] - S->x[i], dy = py[c] - S->y[i], d = root(dx * dx + dy * dy);
        if (bend > 0 && d > 1e-9) d += bend * (1 - (dx * S->hx[i] + dy * S->hy[i]) / d);
        if (!mine) d += S->pull;
        /* option: squares near rivers first */
        if (river[c] > S->nearR && S->strat != BIDDING) d += S->riv;
        if (d < bd) {
            bd = d;
            best = c;
        }
    }
    if (cost) *cost = bd;
    return best;
}

static u32 markTok;
static u32 mark[MAXC];
static float other[MAXC];

static int pick_nearest(Sim *S, int i, int zoneOnly, int useClaims) {
    markTok++;
    if (useClaims)
        for (int k = 0; k < S->nd; k++) {
            const Claim *q = &S->claim[i][k];
            if (k != i && q->blk >= 0 && S->t - q->heard <= S->lease) mark[q->blk] = markTok;
        }
    double half = S->S * CELL * 0.70710678118654752, best = 1e30;
    int bb = -1;
    for (int b = 0; b < S->nb; b++) {
        if ((zoneOnly ? S->zleft[i][b] : S->left[i][b]) <= 0 || mark[b] == markTok) continue;
        double lim = best + half, dx = S->bx[b] - S->x[i], dy = S->by[b] - S->y[i];
        if (best < 1e29 && dx * dx + dy * dy > lim * lim) continue;
        double d;
        int c = nearest_in(S, i, b, zoneOnly, &d);
        if (c >= 0 && d < best) {
            best = d;
            bb = b;
        }
    }
    return bb;
}

/* bidding: worth of a block falls the later it is reached */
static double later(const Sim *S, double sec) {
    int k = (int)(sec / 10.0);
    return S->disc[k < 0 ? 0 : k > 1300 ? 1300 : k];
}
static double worth(const Sim *S, int i, int b) {
    /* squares outside my slice count for less, squares near rivers for more */
    if (S->away[i] < 1 || S->riv > 0) {
        double mine = S->zleft[i][b] + S->riv * S->rzleft[i][b], all = S->left[i][b] + S->riv * S->rleft[i][b];
        return mine + S->away[i] * (all - mine);
    }
    if (S->p[P_VALUE] == 0) return S->left[i][b];
    /* option: count street pieces instead of squares */
    double s = 0;
    for (int k = S->bStart[b]; k < S->bStart[b + 1]; k++) {
        int c = S->bCells[k];
        if (!S->seen[i][c]) s += nAll[c];
    }
    return s / 4.5;
}
static double path_score(const Sim *S, int i, const int *pth, int n, double *part) {
    double x = S->x[i], y = S->y[i], tt = 0, sum = 0;
    for (int k = 0; k < n; k++) {
        int b = pth[k];
        tt += dist(x, y, S->bx[b], S->by[b]) / S->v[i];
        double work = S->left[i][b] * (double)CELL / S->v[i], g = worth(S, i, b) * later(S, tt + work / 2);
        if (part) part[k] = g;
        sum += g;
        tt += work;
        x = S->bx[b];
        y = S->by[b];
    }
    return sum;
}

/* highest valid bid another drone holds on each block, as far as drone i has heard */
static void gather_bids(Sim *S, int i) {
    markTok++;
    for (int k = 0; k < S->nd; k++) {
        const Bids *q = &S->bids[i][k];
        if (k == i || S->t - q->stamp > S->lease) continue;
        for (int m = 0; m < q->n; m++) {
            /* ties go to the lower number */
            int b = q->blk[m];
            float v = q->bid[m] + (k < i ? 1e-4f : -1e-4f);
            if (mark[b] != markTok || v > other[b]) {
                mark[b] = markTok;
                other[b] = v;
            }
        }
    }
}
static float other_bid(int b) { return mark[b] == markTok ? other[b] : -1.0f; }

static void replan(Sim *S, int i) {
    Bids *me = &S->bids[i][i];
    int *pth = S->path[i], n = me->n;
    double part[MAXL];
    /* how many messages arrive per minute sets how far I stray */
    if (S->leans) {
        double heard = S->got[i] / S->due[i], lo = S->p[P_TRUST0], hi = S->p[P_TRUST1], home = S->p[P_HOME],
               dead = S->p[P_DEADAT];
        S->away[i] = heard >= hi     ? 1
                     : heard >= lo   ? home + (1 - home) * (heard - lo) / (hi - lo)
                     : heard >= dead ? home
                                     : home * heard / dead;
    }
    gather_bids(S, i);
    /* drop finished blocks, then drop any block lost to a higher bid and everything added after it */
    int keep = 0, lost = 0;
    u16 kb[MAXL];
    float kv[MAXL];
    for (int m = 0; m < n && !lost; m++) {
        int b = me->blk[m];
        if (S->left[i][b] <= 0) continue;
        if (other_bid(b) > me->bid[m]) {
            lost = 1;
            S->flips++;
            break;
        }
        kb[keep] = (u16)b;
        kv[keep++] = me->bid[m];
    }
    int pn = 0;
    for (int k = 0; k < n; k++)
        for (int m = 0; m < keep; m++)
            if (pth[k] == kb[m]) {
                pth[pn++] = pth[k];
                break;
            }
    /* add blocks one at a time, each where it helps the plan most */
    double base = path_score(S, i, pth, pn, 0);
    while (pn < S->L) {
        int top[12], tn = 0;
        double ts[12];
        for (int b = 0; b < S->nb; b++) {
            if (S->left[i][b] <= 0) continue;
            int in = 0;
            for (int k = 0; k < pn; k++) in |= pth[k] == b;
            if (in) continue;
            double d = dist(S->x[i], S->y[i], S->bx[b], S->by[b]);
            for (int k = 0; k < pn; k++) {
                double e = dist(S->bx[pth[k]], S->by[pth[k]], S->bx[b], S->by[b]);
                if (e < d) d = e;
            }
            double q = worth(S, i, b) * later(S, d / S->v[i]);
            if (q <= other_bid(b) || (tn == 12 && q <= ts[11])) continue;
            int j = tn < 12 ? tn++ : 11;
            while (j > 0 && ts[j - 1] < q) {
                ts[j] = ts[j - 1];
                top[j] = top[j - 1];
                j--;
            }
            ts[j] = q;
            top[j] = b;
        }
        int bb = -1, bp = 0;
        double bg = 0;
        for (int k = 0; k < tn; k++) {
            if (nearest_in(S, i, top[k], 0, 0) < 0) continue;
            /* the block in hand stays first */
            for (int at = (pn && S->blk[i] == pth[0]) ? 1 : 0; at <= pn; at++) {
                int tr[MAXL + 1];
                for (int m = 0, o = 0; m <= pn; m++) tr[m] = m == at ? top[k] : pth[o++];
                double g = path_score(S, i, tr, pn + 1, 0) - base;
                if (g > bg && g > other_bid(top[k])) {
                    bg = g;
                    bb = top[k];
                    bp = at;
                }
            }
        }
        if (bb < 0) break;
        for (int m = pn; m > bp; m--) pth[m] = pth[m - 1];
        pth[bp] = bb;
        pn++;
        kb[keep] = (u16)bb;
        kv[keep++] = 0;
        base = path_score(S, i, pth, pn, 0);
    }
    path_score(S, i, pth, pn, part);
    for (int m = 0; m < keep; m++)
        for (int k = 0; k < pn; k++)
            if (pth[k] == kb[m]) kv[m] = (float)part[k];
    /* the block being flown right now is locked; if two drones lock the same one, the earlier keeps it */
    for (int m = 0; m < keep; m++)
        if (kb[m] == S->blk[i]) kv[m] = 1000.0f + (float)(20000 - S->since[i]) * 0.01f;
    me->n = keep;
    me->stamp = S->t;
    for (int m = 0; m < keep; m++) {
        me->blk[m] = kb[m];
        me->bid[m] = kv[m];
    }
    if (S->blk[i] >= 0) {
        int in = 0;
        for (int m = 0; m < keep; m++) in |= kb[m] == S->blk[i];
        if (!in) S->blk[i] = S->cell[i] = -1;
    }
    S->replanAt[i] = S->t + S->replanEvery;
    S->dirty[i] = 0;
}

static void drop_job(Sim *S, int i) {
    S->blk[i] = -1;
    S->cell[i] = -1;
    S->bids[i][i].n = 0;
    S->bids[i][i].stamp = S->t;
}

/* next square for drone i, or -1 when its own map shows nothing left that it may take */
static int next_square(Sim *S, int i) {
    int zoneOnly = S->strat == ZONES;
    if (S->blk[i] >= 0) {
        int c = nearest_in(S, i, S->blk[i], zoneOnly, 0);
        if (c >= 0) return c;
        S->blk[i] = -1;
    }
    int b;
    if (S->strat == BIDDING) {
        replan(S, i);
        b = S->bids[i][i].n ? S->path[i][0] : -1;
    } else
        b = pick_nearest(S, i, zoneOnly, S->strat != ZONES);
    if (b < 0) return -1;
    S->blk[i] = b;
    S->since[i] = S->t;
    if (S->strat == BIDDING) {
        Bids *me = &S->bids[i][i];
        for (int m = 0; m < me->n; m++)
            if (me->blk[m] == b) me->bid[m] = 1000.0f + (float)(20000 - S->t) * 0.01f;
    }
    return nearest_in(S, i, b, zoneOnly, 0);
}

static int nearest_site(const Sim *S, double x, double y, double *d) {
    int g = 0;
    double b = 1e30;
    for (int k = 0; k < S->ng; k++) {
        double e = dist(x, y, S->gx[k], S->gy[k]);
        if (e < b) {
            b = e;
            g = k;
        }
    }
    if (d) *d = b;
    return g;
}

/* ---------- flying ---------- */
/* a square is caught when its centre is within 20 m */
static void look_down(Sim *S, int i) {
    int ix = (int)(S->x[i] / CELL), iy = (int)(S->y[i] / CELL);
    if (ix < 0 || iy < 0 || ix >= NX || iy >= NY) return;
    int c = gridOf[iy * NX + ix];
    if (c < 0) return;
    double dx = S->x[i] - px[c], dy = S->y[i] - py[c];
    if (dx <= 20 && dx >= -20 && dy <= 20 && dy >= -20) sight(S, i, c);
}

static void go_home(Sim *S, int i) {
    drop_job(S, i);
    S->home[i] = S->p[P_CLIP] != 0 ? i % S->ng : nearest_site(S, S->x[i], S->y[i], 0);
    S->state[i] = RETURNING;
}

/* Option for fixed zones: the crew at each launch point keeps a list of its own drones. One that is overdue is written
 * off, and its unmapped squares go to the crew's other drones, a share to each as it lands. This needs no radio. */
static void clipboard(Sim *S, int j, int g) {
    static int sq[MAXC];
    static double key[MAXC];
    double mx = 0, my = 0;
    int m = 0;
    for (int c = 0; c < NC; c++)
        if (S->zone[c] == j) {
            mx += px[c];
            my += py[c];
            m++;
        }
    if (m) {
        mx /= m;
        my /= m;
    }
    for (int k = g; k < S->nd; k += S->ng) {
        if (k == j || S->given[k][j] || S->state[k] != DEAD) continue;
        /* still could be in the air, as far as the crew knows */
        if (S->t < S->upAt[k] + S->endur && S->fellAt[k] > S->upAt[k]) continue;
        int n = 0, share = 0;
        for (int q = g; q < S->nd; q += S->ng)
            if (!S->given[k][q] && (S->state[q] != DEAD || S->t < S->upAt[q] + S->endur)) share++;
        for (int c = 0; c < NC; c++)
            if (S->zone[c] == k && !S->seen[S->nd + g][c]) {
                double d = dist(px[c], py[c], mx, my);
                int e = n++;
                while (e > 0 && key[e - 1] > d) {
                    key[e] = key[e - 1];
                    sq[e] = sq[e - 1];
                    e--;
                }
                key[e] = d;
                sq[e] = c;
            }
        n = share > 1 ? (n + share - 1) / share : n;
        for (int e = 0; e < n; e++) {
            S->zone[sq[e]] = j;
            if (!S->seen[j][sq[e]]) S->zleft[j][S->blkOf[sq[e]]]++;
        }
        S->given[k][j] = 1;
    }
}

static void fly(Sim *S, int i) {
    /* metres this second */
    double pause = S->slow[i] > 1 ? 1 : S->slow[i], budget = S->v[i] * (1 - pause);
    S->batt[i] -= 1;
    S->slow[i] -= pause;
    while (budget > 1e-9) {
        double tx, ty;
        if (S->state[i] == WORKING) {
            double dh;
            nearest_site(S, S->x[i], S->y[i], &dh);
            if (S->p[P_CLIP] != 0) dh = dist(S->x[i], S->y[i], S->gx[i % S->ng], S->gy[i % S->ng]);
            if (dh / S->v[i] + S->reserve >= S->batt[i]) go_home(S, i);
        }
        if (S->state[i] == WORKING) {
            if (S->cell[i] < 0) {
                int c = next_square(S, i);
                if (c < 0) {
                    go_home(S, i);
                    continue;
                }
                double back = S->p[P_CLIP] != 0 ? dist(px[c], py[c], S->gx[i % S->ng], S->gy[i % S->ng]) : S->homeD[c];
                double need = dist(S->x[i], S->y[i], px[c], py[c]) / S->v[i] + back / S->v[i] + S->reserve + 2;
                if (need > S->batt[i]) {
                    go_home(S, i);
                    continue;
                }
                S->cell[i] = c;
            }
            tx = px[S->cell[i]];
            ty = py[S->cell[i]];
        } else {
            tx = S->gx[S->home[i]];
            ty = S->gy[S->home[i]];
        }
        double d = dist(S->x[i], S->y[i], tx, ty);
        /* a right-angle turn costs `turn` seconds, a U-turn twice that */
        if (d > 1e-9 && S->turn > 0) {
            double hx = (tx - S->x[i]) / d, hy = (ty - S->y[i]) / d,
                   lost = S->turn * (1 - hx * S->hx[i] - hy * S->hy[i]);
            if (S->hx[i] == 0 && S->hy[i] == 0) lost = 0;
            S->hx[i] = hx;
            S->hy[i] = hy;
            if (lost > 0.01) {
                S->slow[i] += lost;
                return;
            }
        }
        if (d > budget) {
            S->x[i] += (tx - S->x[i]) * budget / d;
            S->y[i] += (ty - S->y[i]) * budget / d;
            look_down(S, i);
            return;
        }
        S->x[i] = tx;
        S->y[i] = ty;
        budget -= d;
        if (S->state[i] == WORKING) {
            sight(S, i, S->cell[i]);
            S->cell[i] = -1;
        } else {
            int g = S->nd + S->home[i];
            /* landed: the ground crew copies the whole map */
            hand_over(S, i, g);
            /* careful bidding: and the drone takes theirs */
            if (S->p[P_MAILBOX] != 0) hand_over(S, g, i);
            if (S->p[P_CLIP] != 0 && S->home[i] == i % S->ng) clipboard(S, i, S->home[i]);
            S->state[i] = SWAPPING;
            S->timer[i] = (int)S->swap;
            return;
        }
    }
}

static void die(Sim *S, int i) {
    /* -1: it broke on the ground, so the crew knows at once */
    S->fellAt[i] = S->state[i] == WORKING || S->state[i] == RETURNING ? 1 << 30 : -1;
    S->state[i] = DEAD;
    S->alive--;
    S->cell[i] = S->blk[i] = -1;
    for (int c = 0; c < NC; c++)
        if (S->seen[i][c] && --S->nLive[c] == 0) {
            S->liveU--;
            if (!S->nGnd[c]) {
                S->foundA -= nAll[c];
                S->foundW -= nWet[c];
                S->foundH -= nHard[c];
            }
        }
}

static void act(Sim *S, int i) {
    if (S->state[i] == DEAD) return;
    if (S->t >= S->dieAt[i]) {
        die(S, i);
        return;
    }
    switch (S->state[i]) {
    case WAITING:
    case SWAPPING:
    case IDLE:
        if (S->timer[i] > 0) {
            S->timer[i]--;
            return;
        }
        {
            int c = next_square(S, i);
            if (c < 0) {
                drop_job(S, i);
                S->state[i] = IDLE;
                S->timer[i] = 10;
                return;
            }
            S->batt[i] = S->endur;
            S->state[i] = WORKING;
            S->cell[i] = c;
            S->sorties[i]++;
            S->upAt[i] = S->t;
            S->hx[i] = S->hy[i] = S->slow[i] = 0;
        }
        return;
    default:
        fly(S, i);
    }
}

/* ---------- radio ---------- */
static void send_packet(Sim *S, int d) {
    static int ra[256], rn[256], relays[MAXD];
    int nr = 0, nrel = 0;
    /* one packet: who and where I am, what I already hold, my job, then as many sightings as fit */
    int used = 12 + (S->nd * 3 + 1) / 2;
    if (S->strat == NEAREST) used += 3;
    if (S->strat == BIDDING) {
        used += 3 + 4 * S->L;
        /* pass on bids heard from others, freshest first */
        for (int k = 0; k < S->relay; k++) {
            int b = -1;
            for (int m = 0; m < S->nd; m++) {
                if (m == d || S->t - S->bids[d][m].stamp > S->lease) continue;
                int dup = 0;
                for (int q = 0; q < nrel; q++) dup |= relays[q] == m;
                if (!dup && (b < 0 || S->bids[d][m].stamp > S->bids[d][b].stamp)) b = m;
            }
            if (b < 0) break;
            relays[nrel++] = b;
            used += 3 + 4 * S->L;
        }
    }
    int room = (S->bytes - used) / 4;
    if (room < 0) room = 0;
    if (room > 256) room = 256;
    /* start from the oldest sighting that someone I can hear is still missing */
    int need[MAXD], any = 0;
    for (int a = 0; a < S->nd; a++) need[a] = 1 << 30;
    for (int k = 0; k < S->nd; k++)
        if (k != d && S->t - S->lastHeard[d][k] <= S->hear) {
            any = 1;
            for (int a = 0; a < S->nd; a++)
                if (S->peerW[d][k][a] < need[a]) need[a] = S->peerW[d][k][a];
        }
    /* nobody around: repeat my newest, in case */
    if (!any) {
        for (int n = S->nown[d] - 1; n >= 0 && nr < room; n--) {
            ra[nr] = d;
            rn[nr++] = n;
        }
    } else {
        int r0 = S->rot[d]++;
        for (int q = 0; q < S->nd && nr < room; q++) {
            int a = (r0 + q) % S->nd, h = S->hi[d][a];
            if (need[a] >= h) continue;
            int n = S->cur[d][a];
            if (n < need[a] || n >= h) n = need[a];
            int span = h - need[a];
            for (int s = 0; s < span && nr < room; s++) {
                if (has(S, d, a, n)) {
                    ra[nr] = a;
                    rn[nr++] = n;
                }
                if (++n >= h) n = need[a];
            }
            S->cur[d][a] = n;
        }
    }
    S->sent++;
    if (S->strat == BIDDING) S->bids[d][d].stamp = S->t; /* still mine */
    for (int r = 0; r < S->nd + S->ng; r++) {
        if (r == d || (r < S->nd && S->state[r] == DEAD)) continue;
        double qx = r < S->nd ? S->x[r] : S->gx[r - S->nd], qy = r < S->nd ? S->y[r] : S->gy[r - S->nd];
        double dx = qx - S->x[d], dy = qy - S->y[d];
        if (dx * dx + dy * dy > S->R2 || uni(&S->rng) < S->loss) continue;
        for (int k = 0; k < nr; k++) learn(S, r, ra[k], rn[k]);
        if (r >= S->nd) continue; /* ground radios only listen */
        S->heardPk++;
        /* everyone sends on a fixed beat, so a long gap means missed messages */
        int gap = S->t - S->lastHeard[r][d];
        if (gap <= 120) {
            S->due[r] += gap / S->pace;
            S->got[r] += 1;
            if (S->due[r] > 200) {
                S->due[r] /= 2;
                S->got[r] /= 2;
            }
        }
        S->lastHeard[r][d] = S->t;
        for (int a = 0; a < S->nd; a++) S->peerW[r][d][a] = (u16)S->wm[d][a];
        if (S->strat == NEAREST) {
            Claim *q = &S->claim[r][d];
            q->blk = S->blk[d];
            q->since = S->since[d];
            q->heard = S->t;
            if (q->blk >= 0 && q->blk == S->blk[r] && S->state[r] == WORKING &&
                (q->since < S->since[r] || (q->since == S->since[r] && d < r))) {
                S->blk[r] = S->cell[r] = -1;
                S->flips++;
            }
        } else if (S->strat == BIDDING) {
            for (int k = -1; k < nrel; k++) {
                int m = k < 0 ? d : relays[k];
                if (m != r && S->bids[d][m].stamp > S->bids[r][m].stamp) S->bids[r][m] = S->bids[d][m];
            }
            S->dirty[r] = 1;
        }
    }
}

/* ---------- running a mission ---------- */
/* The standard mission. Every number here is an assumption that the backtests vary. */
void defaults(int s, int strat) {
    double *p = sims[s].p;
    for (int i = 0; i < P_N; i++) p[i] = 0;
    p[P_STRAT] = strat;
    p[P_SEED] = 1;
    p[P_ND] = 12;
    /* Zurich street test: about 1.2 km, 92% delivered */
    p[P_LOSS] = 0.08;
    p[P_RANGE] = 1200;
    p[P_INTERVAL] = 5;
    p[P_BYTES] = 200; /* one 200-byte message every 5 seconds */
    p[P_NDEAD] = 0;
    p[P_DIE0] = 300;
    p[P_DIE1] = 3600;
    p[P_SPEED] = 12;
    p[P_SPREAD] = 0.1;
    p[P_ENDUR] = 1500;
    p[P_SWAP] = 300;
    p[P_RESERVE] = 120;
    /* these six were tuned on practice seeds: see scripts/tune.py */
    p[P_BLOCK] = strat == ZONES ? 1 : 8;
    p[P_LEASE] = 7200;
    p[P_BUNDLE] = 2;
    p[P_DISC] = 0.99;
    p[P_REPLAN] = 30;
    p[P_RELAY] = 2;
    p[P_HEAR] = 120;
    p[P_TEND] = 10800;
    p[P_MAILBOX] = 0;
    p[P_TURN] = 2;
    p[P_PULL] = 0;
    p[P_HOME] = 0.6;
    p[P_TRUST0] = 0.15;
    p[P_TRUST1] = 0.3;
    p[P_PRIOR] = 3;
    p[P_DEADAT] = 0.04;
    p[P_RIVER] = 0;
    p[P_NEAR] = 150;
    p[P_PACE] = 0;
    /* see scripts/tune_careful.py */
    if (strat == HOMEBID) {
        p[P_MAILBOX] = 1;
        p[P_PACE] = 5;
        p[P_HOME] = 0.8;
        p[P_TRUST0] = 0.03;
        p[P_DEADAT] = 0.03;
    }
    /* Basak, Sambag, Talamban, Mandaue Centro */
    static const double site[8] = {1750, 1550, 4950, 2850, 6950, 8450, 10350, 5650};
    p[P_NSITE] = 4;
    for (int i = 0; i < 8; i++) p[P_SITE0 + i] = site[i];
}

static void snapshot(Sim *S) {
    int m = S->t / 60;
    if (m >= MAXMIN) return;
    double held = 0;
    int n = 0;
    for (int i = 0; i < S->nd; i++)
        if (S->state[i] != DEAD) {
            held += S->heldW[i];
            n++;
        }
    S->curve[0][m] = S->foundW;
    S->curve[1][m] = S->handsW;
    S->curve[2][m] = S->foundH;
    S->curve[3][m] = S->handsH;
    S->curve[4][m] = n ? (int)(held / n) : 0;
    S->curve[5][m] = S->everW;
    S->curve[6][m] = S->foundA;
    S->curve[7][m] = S->handsA;
}

int sim_init(int s) {
    Sim *S = &sims[s];
    double p[P_N];
    for (int i = 0; i < P_N; i++) p[i] = S->p[i];
    memset(S, 0, sizeof *S);
    for (int i = 0; i < P_N; i++) S->p[i] = p[i];
    S->strat = (int)p[P_STRAT];
    S->nd = (int)p[P_ND];
    S->ng = (int)p[P_NSITE];
    S->S = (int)p[P_BLOCK];
    S->L = (int)p[P_BUNDLE];
    if (S->nd < 1 || S->nd > MAXD || S->ng < 1 || S->ng > MAXG || S->S < 1 || S->L > MAXL || !NC) return 0;
    S->tend = (int)p[P_TEND];
    S->interval = (int)p[P_INTERVAL];
    S->lease = (int)p[P_LEASE];
    S->hear = (int)p[P_HEAR];
    S->relay = (int)p[P_RELAY];
    S->bytes = (int)p[P_BYTES];
    S->replanEvery = (int)p[P_REPLAN];
    S->loss = p[P_LOSS];
    S->R2 = p[P_RANGE] * p[P_RANGE];
    S->endur = p[P_ENDUR];
    S->swap = p[P_SWAP];
    S->reserve = p[P_RESERVE];
    S->turn = p[P_TURN];
    S->pull = S->strat == NEAREST ? p[P_PULL] : 0;
    S->riv = p[P_RIVER];
    S->nearR = (int)(p[P_NEAR] / 10);
    S->pace = p[P_PACE] > 0 ? p[P_PACE] : S->interval;
    if (S->strat == HOMEBID) {
        S->leans = 1;
        S->strat = BIDDING;
    }
    for (int g = 0; g < S->ng; g++) {
        S->gx[g] = p[P_SITE0 + 2 * g];
        S->gy[g] = p[P_SITE0 + 2 * g + 1];
    }
    S->disc[0] = 1;
    for (int k = 1; k <= 1300; k++) S->disc[k] = S->disc[k - 1] * p[P_DISC];
    for (int c = 0; c < NC; c++) S->homeS[c] = nearest_site(S, px[c], py[c], &S->homeD[c]);
    make_blocks(S);
    make_zones(S);

    /* luck that does not depend on the strategy: who dies and when, speed, launch delay */
    u64 q = mix(((u64)p[P_SEED] << 8) ^ 1);
    S->rng = mix(((u64)p[P_SEED] << 8) ^ 2);
    int order[MAXD];
    for (int i = 0; i < S->nd; i++) order[i] = i;
    for (int i = S->nd - 1; i > 0; i--) {
        int j = (int)(uni(&q) * (i + 1));
        int o = order[i];
        order[i] = order[j];
        order[j] = o;
    }
    int nDead = (int)p[P_NDEAD];
    for (int i = 0; i < S->nd; i++) {
        double when = p[P_DIE0] + uni(&q) * (p[P_DIE1] - p[P_DIE0]);
        S->dieAt[order[i]] = i < nDead ? (int)when : 1 << 30;
    }
    for (int i = 0; i < S->nd; i++) {
        S->v[i] = p[P_SPEED] * (1 + p[P_SPREAD] * (2 * uni(&q) - 1));
        S->timer[i] = (int)(uni(&q) * 120);
        S->phase[i] = (int)(uni(&q) * S->interval);
        S->home[i] = i % S->ng;
        S->x[i] = S->gx[S->home[i]];
        S->y[i] = S->gy[S->home[i]];
        /* the radio is presumed dead until messages arrive */
        S->cell[i] = S->blk[i] = -1;
        S->batt[i] = S->endur;
        S->away[i] = 1;
        S->due[i] = p[P_PRIOR];
        for (int k = 0; k < S->nd; k++) {
            S->lastHeard[i][k] = -100000;
            S->claim[i][k].blk = -1;
            S->bids[i][k].stamp = -100000;
        }
    }
    for (int i = 0; i < S->nd; i++)
        for (int c = 0; c < NC; c++) {
            int b = S->blkOf[c], own = S->zone[c] == i, wetland = river[c] <= S->nearR;
            S->left[i][b]++;
            S->zleft[i][b] += own;
            S->rleft[i][b] += wetland;
            S->rzleft[i][b] += own && wetland;
        }
    S->alive = S->nd;
    snapshot(S);
    return 1;
}

int sim_step(int s, int seconds) {
    Sim *S = &sims[s];
    while (seconds-- > 0 && S->t < S->tend) {
        S->t++;
        for (int i = 0; i < S->nd; i++) act(S, i);
        for (int i = 0; i < S->nd; i++)
            if (S->state[i] != DEAD && (S->t + S->phase[i]) % S->interval == 0) send_packet(S, i);
        if (S->strat == BIDDING)
            for (int i = 0; i < S->nd; i++)
                if (S->state[i] == WORKING && (S->t >= S->replanAt[i] || S->dirty[i])) {
                    /* heard new bids: replan only if one of mine was beaten */
                    if (S->t < S->replanAt[i]) {
                        Bids *me = &S->bids[i][i];
                        int hit = 0;
                        gather_bids(S, i);
                        for (int m = 0; m < me->n; m++) hit |= other_bid(me->blk[m]) > me->bid[m];
                        S->dirty[i] = 0;
                        if (!hit) continue;
                    }
                    replan(S, i);
                }
        /* SCORE: do all living drones hold one map? */
        int same = 1;
        for (int i = 0; i < S->nd && same; i++)
            if (S->state[i] != DEAD && S->known[i] != S->liveU) same = 0;
        if (!same) S->lastDiff = S->t;
        if (S->t % 60 == 0) snapshot(S);
    }
    return S->t;
}

/* ---------- live controls and read-outs for the page ---------- */
void *map_ptr(void) { return mapBuf; }
double *par(int s) { return sims[s].p; }
void set_loss(int s, double v) { sims[s].loss = v; }
void set_range(int s, double v) { sims[s].R2 = v * v; }
void kill_drone(int s, int i) {
    if (i >= 0 && i < sims[s].nd && sims[s].state[i] != DEAD) {
        sims[s].dieAt[i] = sims[s].t;
        die(&sims[s], i);
    }
}
int total(int k) { return k == 0 ? totAll : k == 1 ? totWet : k == 2 ? totHard : k == 3 ? NC : NP; }

void *view(int s, int what, int i) {
    Sim *S = &sims[s];
    switch (what) {
    case 0:
        return S->x;
    case 1:
        return S->y;
    case 2:
        return S->state;
    case 3:
        return S->batt;
    case 4:
        return S->seen[i];
    case 5:
        return S->nLive;
    case 6:
        return S->nGnd;
    case 7:
        return S->cell;
    case 8:
        return S->known;
    case 9:
        return S->heldW;
    case 10:
        return S->curve[i];
    case 11:
        return S->zone;
    case 12:
        return S->lastHeard[i];
    case 13:
        return S->ever;
    case 14:
        return S->sorties;
    case 15:
        return S->blk;
    default:
        return 0;
    }
}
int score(int s, int k) {
    Sim *S = &sims[s];
    int v[] = {S->t,      S->foundA, S->foundW,   S->foundH, S->handsA, S->handsW,  S->handsH, S->everW, S->visits,
               S->wasted, S->alive,  S->lastDiff, S->liveU,  S->sent,   S->heardPk, S->flips,  S->nb,    S->everA};
    return k >= 0 && k < (int)(sizeof v / sizeof *v) ? v[k] : 0;
}
