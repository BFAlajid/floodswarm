/* One replay of the whole metro, told event by event: every drive, every street that water closes, every flight.
 * Built like core/century.c with -DMETRO; the first argument after the usual ones names the file for the story.
 *
 * Lines: D crew seconds piece | W crew seconds piece (water, the car turns round) | S crew seconds spot 0 or 1 (arrived, or of no use)
 *        F crew start seconds lost cut spot points then x y height kind for each | K squares then x y seconds passed, marked, heard, wet
 *        Q pieces then the square that each street piece of the job belongs to */
#include <stdio.h>
static FILE *tale;
#define ON_DRIVE(crew, time, piece) (tale ? (void)fprintf(tale, "D %d %.0f %d\n", crew, time, piece) : (void)0)
#define ON_WATER(crew, time, piece) (tale ? (void)fprintf(tale, "W %d %.0f %d\n", crew, time, piece) : (void)0)
#define ON_SPOT(crew, time, spot, ok) (tale ? (void)fprintf(tale, "S %d %.0f %d %d\n", crew, time, spot, ok) : (void)0)
#define ON_FLIGHT(crew, start, seconds, lost, cut, last)                                                               \
    do {                                                                                                               \
        if (!tale) break;                                                                                              \
        fprintf(tale, "F %d %.0f %.0f %d %d %d %d", crew, start, seconds, lost, cut, plan_spot, (last) + 1);           \
        for (int i_ = 0; i_ <= (last); i_++)                                                                           \
            fprintf(tale, " %.0f %.0f %.0f %.0f", W3[i_][0], W3[i_][1], W3[i_][2], W3[i_][3]);                         \
        fprintf(tale, "\n");                                                                                           \
    } while (0)
#define AFTER_RUN                                                                                                      \
    if (tale) {                                                                                                        \
        fprintf(tale, "K %d", nq);                                                                                     \
        for (int q = 0; q < nq; q++)                                                                                   \
            fprintf(tale, " %.0f %.0f %.0f %.0f %.0f %d %.0f %d", QX[q], QY[q], PASSED[q], SEENAT[q], HEARD[q],         \
                    WET[q], WV[q], WHY[q]);                                                                             \
        fprintf(tale, "\nQ %d", np);                                                                                   \
        for (int p = 0; p < np; p++) fprintf(tale, " %d", PQ[p]);                                                      \
        fprintf(tale, "\n");                                                                                           \
        fclose(tale);                                                                                                  \
        tale = 0; /* only the first run is told */                                                                     \
    }
#define BEFORE_ALL tale = getenv("TALE") ? fopen(getenv("TALE"), "w") : 0;
#include "../../core/century.c"
