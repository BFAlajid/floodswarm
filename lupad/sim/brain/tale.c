/* One replay, told event by event, for the page. Built like core/century.c; TALE names the file for the story.
 *
 * With a brain: U drone seconds x y z (take-off) | P drone seconds x y z | L drone seconds square 0 or 1 (a look) |
 * R drone seconds squares ... (a new route) | T drone drone seconds (they talk) | X drone seconds (lost)
 * Lupad: F crew start seconds lost cut points then x y z kind for each. Both: K squares then x y passed, marked, heard,
 * wet, pieces, blocked | C squares, then when the command post had a dry one down as flooded */
#include <stdio.h>
static FILE *tale;
#define TELL(...) (tale ? (void)fprintf(tale, __VA_ARGS__) : (void)0)
#define ON_DRIVE(crew, time, piece) TELL("D %d %.0f %d\n", crew, time, piece)
#define ON_WATER(crew, time, piece) TELL("W %d %.0f %d\n", crew, time, piece)
#define ON_SPOT(crew, time, spot, ok) TELL("S %d %.0f %d %d\n", crew, time, spot, ok)
#define ON_FLIGHT(crew, start, seconds, lost, cut, last)                                                               \
    do {                                                                                                               \
        TELL("F %d %.0f %.0f %d %d %d", crew, start, seconds, lost, cut, (last) + 1);                                  \
        for (int i_ = 0; i_ <= (last); i_++) TELL(" %.0f %.0f %.0f %.0f", W3[i_][0], W3[i_][1], W3[i_][2], W3[i_][3]); \
        TELL("\n");                                                                                                    \
    } while (0)
#include "../../core/brain.c"
#undef BEFORE_ALL
#undef AFTER_RUN
#define BEFORE_ALL BRAIN_OPTIONS tale = getenv("TALE") ? fopen(getenv("TALE"), "w") : 0;
#define AFTER_RUN                                                                                                      \
    if (tale) {                                                                                                        \
        TELL("K %d", nq);                                                                                              \
        for (int q = 0; q < nq; q++)                                                                                   \
            TELL(" %.0f %.0f %.0f %.0f %.0f %d %.0f %d", QX[q], QY[q], PASSED[q], SEENAT[q], HEARD[q], WET[q], WV[q],  \
                 WHY[q]);                                                                                              \
        TELL("\nC %d", nq);                                                                                            \
        for (int q = 0; q < nq; q++) TELL(" %.0f", BR[B_ON] > 0 && !WET[q] ? called[q] : BIG);                         \
        TELL("\n");                                                                                                    \
        fclose(tale);                                                                                                  \
        tale = 0; /* only the first run is told */                                                                     \
    }
