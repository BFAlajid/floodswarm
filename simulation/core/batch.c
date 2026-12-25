/* batch.c - run many missions with no graphics, on every CPU core.
 *
 * usage: batch map.bin jobs.bin out.bin [workers] [curves]
 * jobs.bin : rows of P_N doubles, one mission each
 * out.bin  : rows of NOUT floats, plus 8 x 361 minute curves when "curves" is given
 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include "swarm.c"

enum { NOUT = 64 };

static void run(const double *job, float *o, float *cv) {
    for (int i = 0; i < P_N; i++) sims[0].p[i] = job[i];
    if (!sim_init(0)) {
        for (int i = 0; i < NOUT; i++) o[i] = -1;
        return;
    }
    Sim *S = &sims[0];
    sim_step(0, S->tend);
    int k = 0;
    static const int at[6] = {30, 60, 90, 120, 150, 180};
    for (int c = 0; c < 6; c++)
        for (int j = 0; j < 6; j++) {
            int m = at[j] * 60 <= S->tend ? at[j] : S->tend / 60;
            /* 0..35: foundW handsW foundH handsH held everW */
            o[k++] = (float)S->curve[c][m];
        }
    /* 36..39 */
    o[k++] = (float)S->visits;
    o[k++] = (float)S->wasted;
    o[k++] = (float)S->lastDiff;
    o[k++] = (float)S->alive;
    /* 40..43 */
    o[k++] = (float)S->sent;
    o[k++] = (float)S->heardPk;
    o[k++] = (float)S->flips;
    o[k++] = (float)S->nb;
    int known_all = 1;
    for (int i = 0; i < S->nd; i++)
        if (S->state[i] != DEAD && S->known[i] != S->liveU) known_all = 0;
    /* 44,45 */
    o[k++] = (float)known_all;
    o[k++] = (float)S->liveU;
    /* 46..51: minutes to 50, 80, 90% found / on the ground */
    for (int c = 0; c < 2; c++)
        for (int q = 0; q < 3; q++) {
            static const double lev[3] = {0.5, 0.8, 0.9};
            int m = 0, end = S->tend / 60;
            while (m <= end && S->curve[c][m] < lev[q] * totWet) m++;
            o[k++] = m <= end ? (float)m : 9999.0f;
        }
    int so = 0;
    for (int i = 0; i < S->nd; i++) so += S->sorties[i];
    /* 52 */
    o[k++] = (float)so;
    /* 53,54 all pieces */
    o[k++] = (float)S->curve[6][S->tend / 60];
    o[k++] = (float)S->curve[7][S->tend / 60];
    while (k < NOUT) o[k++] = 0;
    if (cv)
        for (int c = 0; c < 8; c++)
            for (int m = 0; m < MAXMIN; m++) *cv++ = (float)S->curve[c][m];
}

int main(int argc, char **argv) {
    if (argc < 4) {
        fprintf(stderr, "usage: batch map.bin jobs.bin out.bin [workers] [curves]\n");
        return 2;
    }
    int workers = argc > 4 ? atoi(argv[4]) : 2, curves = argc > 5;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 3;
    size_t got = fread(mapBuf, 1, sizeof mapBuf, f);
    fclose(f);
    if (!got || !map_load()) return 4;
    f = fopen(argv[2], "rb");
    if (!f) return 5;
    fseek(f, 0, SEEK_END);
    long n = ftell(f) / (long)(P_N * sizeof(double));
    rewind(f);
    double *jobs = malloc((size_t)n * P_N * sizeof(double));
    if (fread(jobs, sizeof(double) * P_N, (size_t)n, f) != (size_t)n) return 6;
    fclose(f);
    size_t row = NOUT + (curves ? 8 * MAXMIN : 0);
    char *shared = mmap(0, 64 + (size_t)n * row * 4, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    long *nextJob = (long *)shared;
    float *out = (float *)(shared + 64);
    for (int w = 0; w < workers; w++)
        if (fork() == 0) {
            for (;;) {
                long j = __sync_fetch_and_add(nextJob, 1);
                if (j >= n) break;
                float *o = out + (size_t)j * row;
                run(jobs + j * P_N, o, curves ? o + NOUT : 0);
            }
            _exit(0);
        }
    int st, bad = 0;
    while (wait(&st) > 0) bad |= st;
    if (bad) {
        fprintf(stderr, "a worker failed\n");
        return 7;
    }
    f = fopen(argv[3], "wb");
    fwrite(out, 4, (size_t)n * row, f);
    fclose(f);
    fprintf(stderr, "%ld missions\n", n);
    return 0;
}
