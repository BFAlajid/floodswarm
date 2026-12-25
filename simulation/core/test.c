/* test.c - checks that the swarm does what it claims, and never cheats.
 * usage: test map.bin
 */
#include <stdio.h>
#include <stdlib.h>
#include "swarm.c"

static int fails;
#define CHECK(ok, ...)                                                                                                 \
    do {                                                                                                               \
        printf(ok ? "  pass  " : "  FAIL  ");                                                                          \
        printf(__VA_ARGS__);                                                                                           \
        printf("\n");                                                                                                  \
        if (!(ok)) fails++;                                                                                            \
    } while (0)
static const char *NAME[] = {"fixed zones", "nearest gap", "bidding", "careful bidding"};

static u64 hash(u64 h, double v) {
    union {
        double d;
        u64 u;
    } q;
    q.d = v;
    return mix(h ^ q.u);
}
/* fingerprint of every position, every second */
static u64 fly_hash(int s, int only) {
    Sim *S = &sims[s];
    u64 h = 7;
    sim_init(s);
    while (S->t < S->tend) {
        sim_step(s, 1);
        for (int i = 0; i < S->nd; i++)
            if (only < 0 || i == only) h = hash(hash(h, S->x[i]), S->y[i]);
    }
    return h;
}

int main(int argc, char **argv) {
    FILE *f = fopen(argc > 1 ? argv[1] : "data/cebu_map.bin", "rb");
    if (!f || !fread(mapBuf, 1, sizeof mapBuf, f) || !map_load()) {
        printf("no map\n");
        return 1;
    }
    fclose(f);
    printf("map: %d squares, %d street pieces, %d flooded\n", NC, NP, totWet);
    CHECK(totAll == NP, "every street piece belongs to one square");

    for (int st = 0; st < 4; st++) {
        printf("%s\n", NAME[st]);
        defaults(0, st);
        double *p = sims[0].p;
        Sim *S = &sims[0];

        /* 1. physics: speed limit, battery, and score-keeping, checked every second */
        p[P_LOSS] = 0.3;
        p[P_NDEAD] = 3;
        p[P_SEED] = 11;
        sim_init(0);
        double ox[MAXD], oy[MAXD], fast = 0, low = 1e9;
        int badCount = 0, deadMoves = 0;
        for (int i = 0; i < S->nd; i++) {
            ox[i] = S->x[i];
            oy[i] = S->y[i];
        }
        while (S->t < S->tend) {
            sim_step(0, 1);
            for (int i = 0; i < S->nd; i++) {
                double m = dist(ox[i], oy[i], S->x[i], S->y[i]) / S->v[i];
                if (m > fast) fast = m;
                if (S->state[i] == DEAD && m > 0 && S->t > S->dieAt[i]) deadMoves++;
                if ((S->state[i] == WORKING || S->state[i] == RETURNING) && S->batt[i] < low) low = S->batt[i];
                ox[i] = S->x[i];
                oy[i] = S->y[i];
            }
            if (S->t % 600 == 0) {
                int fw = 0, hw = 0, lu = 0;
                for (int c = 0; c < NC; c++) {
                    int l = 0, g = 0;
                    for (int i = 0; i < S->nd; i++)
                        if (S->state[i] != DEAD) l += S->seen[i][c] > 0;
                    for (int k = 0; k < S->ng; k++) g += S->seen[S->nd + k][c] > 0;
                    if (l || g) fw += nWet[c];
                    if (g) hw += nWet[c];
                    lu += l > 0;
                    if (l != S->nLive[c] || g != S->nGnd[c]) badCount++;
                }
                if (fw != S->foundW || hw != S->handsW || lu != S->liveU) badCount++;
            }
        }
        CHECK(fast <= 1.0000001, "no drone beats its top speed (%.4f of limit)", fast);
        CHECK(low > 0, "no drone runs flat in the air (lowest %.0f s left)", low);
        CHECK(!badCount && !deadMoves, "running totals match a full recount, dead drones stay put");
        CHECK(S->alive == S->nd - 3, "exactly 3 drones were lost");

        /* 2. same seed, same mission */
        defaults(0, st);
        u64 a = fly_hash(0, -1), b = fly_hash(0, -1);
        p[P_SEED] = 2;
        u64 c = fly_hash(0, -1);
        CHECK(a == b && a != c, "same seed repeats exactly, another seed differs");

        /* 3. the water is hidden: flooding the whole city or none of it must not change one metre of flight */
        static u8 kw[MAXC], kh[MAXC];
        memcpy(kw, nWet, sizeof kw);
        memcpy(kh, nHard, sizeof kh);
        p[P_SEED] = 1;
        memset(nWet, 0, sizeof nWet);
        memset(nHard, 0, sizeof nHard);
        u64 d = fly_hash(0, -1);
        memcpy(nWet, nAll, sizeof nWet);
        u64 e = fly_hash(0, -1);
        memcpy(nWet, kw, sizeof kw);
        memcpy(nHard, kh, sizeof kh);
        CHECK(a == d && a == e, "drones cannot see the flood answer");

        /* 4. no secret link: with the radio off, a drone flies the same whether or not the others exist */
        /* the crew's map is an open link, checked on its own below */
        double mail = p[P_MAILBOX];
        p[P_MAILBOX] = 0;
        p[P_LOSS] = 1;
        u64 with = fly_hash(0, 4);
        sim_init(0);
        {
            Sim *Q = &sims[0];
            u64 h = 7;
            for (int i = 0; i < Q->nd; i++)
                if (i != 4) Q->dieAt[i] = 1;
            while (Q->t < Q->tend) {
                sim_step(0, 1);
                h = hash(hash(h, Q->x[4]), Q->y[4]);
            }
            CHECK(h == with, "radio off: drone 5 flies the same path with the other 11 gone");
        }
        sim_init(0);
        sim_step(0, 10800);
        int own = 1;
        for (int i = 0; i < S->nd; i++) own &= S->known[i] == S->nown[i];
        CHECK(own && S->heardPk == 0, "radio off: each drone knows only what it saw itself");
        /* radio off, crew's map on: a drone may learn from others only in the second it lands, and only what that crew
         * holds */
        if (mail != 0) {
            p[P_MAILBOX] = 1;
            sim_init(0);
            int bad = 0, gains = 0, pk[MAXD], po[MAXD], ps[MAXD];
            for (int i = 0; i < S->nd; i++) {
                pk[i] = S->known[i];
                po[i] = S->nown[i];
                ps[i] = S->state[i];
            }
            while (S->t < S->tend) {
                sim_step(0, 1);
                for (int i = 0; i < S->nd; i++) {
                    int told = (S->known[i] - pk[i]) - (S->nown[i] - po[i]);
                    if (told > 0) {
                        gains++;
                        bad += !(ps[i] == RETURNING && S->state[i] == SWAPPING &&
                                 S->known[i] == S->known[S->nd + S->home[i]]);
                    }
                    bad += told < 0;
                    pk[i] = S->known[i];
                    po[i] = S->nown[i];
                    ps[i] = S->state[i];
                }
            }
            CHECK(!bad && gains > 0 && S->heardPk == 0,
                  "radio off: drones learn from a crew only as they land (%d times)", gains);
        }

        /* 5. perfect radio: everyone ends with the same full map */
        p[P_LOSS] = 0;
        p[P_RANGE] = 1e6;
        p[P_INTERVAL] = 1;
        p[P_BYTES] = 1000;
        sim_init(0);
        sim_step(0, 10800);
        int gap = 0;
        for (int i = 0; i < S->nd; i++)
            if (S->liveU - S->known[i] > gap) gap = S->liveU - S->known[i];
        CHECK(gap <= 6, "perfect radio: every drone holds the shared map (largest gap %d of %d squares)", gap,
              S->liveU);

        /* 6. merging: any order, with repeats, gives the same map */
        defaults(0, st);
        sim_init(0);
        sim_step(0, 3600);
        static u16 one[MAXC], two[MAXC];
        u64 r = 99;
        int R1 = S->nd, R2 = S->nd + 1;
        for (int pass = 0; pass < 2; pass++) {
            int R = pass ? R2 : R1;
            for (int k = 0; k < NC; k++) {
                if (S->seen[R][k]) S->nGnd[k]--;
                S->seen[R][k] = 0;
            }
            memset(S->have[R], 0, sizeof S->have[R]);
            memset(S->wm[R], 0, sizeof S->wm[R]);
            memset(S->hi[R], 0, sizeof S->hi[R]);
            static int la[MAXD * MAXS], ln[MAXD * MAXS];
            int n = 0;
            for (int i = 0; i < S->nd; i++)
                for (int k = 0; k < S->nown[i]; k++) {
                    la[n] = i;
                    ln[n++] = k;
                }
            for (int k = n - 1; k > 0; k--) {
                int j = (int)(uni(&r) * (k + 1)), q = la[k];
                la[k] = la[j];
                la[j] = q;
                q = ln[k];
                ln[k] = ln[j];
                ln[j] = q;
            }
            for (int k = 0; k < n; k++) {
                learn(S, R, la[k], ln[k]);
                if (k % 3 == 0) {
                    int j = (int)(uni(&r) * (k + 1));
                    learn(S, R, la[j], ln[j]);
                }
            }
            memcpy(pass ? two : one, S->seen[R], sizeof one);
        }
        int diff = 0;
        for (int k = 0; k < NC; k++) diff += one[k] != two[k];
        CHECK(diff == 0, "sightings merged in two random orders, with repeats, give one map");
    }

    printf("slices and losses\n");
    defaults(0, ZONES);
    sim_init(0);
    int lo = 1 << 30, hi = 0;
    for (int i = 0; i < 12; i++) {
        int n = 0;
        for (int c = 0; c < NC; c++) n += sims[0].zone[c] == i;
        if (n < lo) lo = n;
        if (n > hi) hi = n;
    }
    CHECK(hi - lo <= NC / 12 / 25, "12 fixed slices are equal (%d to %d squares)", lo, hi);
    int nested = 1, samedead = 1;
    int d3[MAXD], d6[MAXD];
    for (int sd = 1; sd <= 100; sd++) {
        defaults(0, ZONES);
        sims[0].p[P_SEED] = sd;
        sims[0].p[P_NDEAD] = 3;
        sim_init(0);
        memcpy(d3, sims[0].dieAt, sizeof d3);
        sims[0].p[P_NDEAD] = 6;
        sim_init(0);
        memcpy(d6, sims[0].dieAt, sizeof d6);
        for (int i = 0; i < 12; i++)
            if (d3[i] < 1 << 29 && d3[i] != d6[i]) nested = 0;
        defaults(0, BIDDING);
        sims[0].p[P_SEED] = sd;
        sims[0].p[P_NDEAD] = 6;
        sims[0].p[P_LOSS] = .9;
        sim_init(0);
        for (int i = 0; i < 12; i++)
            if (sims[0].dieAt[i] != d6[i]) samedead = 0;
    }
    CHECK(nested && samedead, "same seed loses the same drones at the same second in every strategy");
    printf(fails ? "\n%d FAILED\n" : "\nall checks passed\n", fails);
    return fails != 0;
}
