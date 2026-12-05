/* SPDX-License-Identifier: GPL-3.0-only */
/* FMtron drums: the 16 Cassette lanes play the PERC sample set, one zone per GM note, each
 * sound audible, bounded and finished (one-shot). The drum track's default kit is 0. */
#define main hostsim_main
#include "hostsim.c"
#undef main
#include <assert.h>

int main(void)
{
    int fails = 0;
    uint32_t lane, k, j;
    int32_t l[CTL], r[CTL], rv[CTL];

    host_tracks_init();

    /* the PERC set is in the bank and holds one zone per lane */
    {
        int32_t set = drum_set();
        uint32_t nz = set >= 0 ? SMP_SETS[set].nz : 0;
        int ok = set >= 0 && str_eq(SMP_SETS[set].name, "PERC") && nz == DRUM_LANES;
        printf("drums: PERC set %d, %u zones: %s\n", set, nz, ok ? "ok" : "FAIL");
        fails += !ok;
    }

    for (lane = 0; lane < DRUM_LANES; lane++) {
        int32_t peak = 0;
        uint64_t energy = 0;
        uint32_t blocks = 0, note = LANE_NOTE[lane];
        int ok = 1;

        memset(&drums, 0, sizeof drums);
        drums.set = -2;
        TDRUM->p[P_E0] = (int16_t)DRUM_DEFAULT_KIT;
        song.g[G_DRLVL] = 100;
        drum_on(note, 110);

        /* the voice took the lane's zone (same GM note, one-shot) */
        for (j = 0; j < NDRUM && !drums.v[j].active; j++)
            ;
        if (j == NDRUM) {
            printf("drums: lane %2u note %u: no voice\n", lane, note);
            fails++;
            continue;
        }
        {
            const smp_zone_t *z = drum_zone_of(&drums.v[j]);
            if (z->lo != note || z->hi != note || z->root16 != note * 16 || z->looped) {
                printf("drums: lane %2u note %u: zone lo %u hi %u root %d loop %u\n", lane, note,
                       z->lo, z->hi, z->root16, z->looped);
                ok = 0;
            }
        }

        for (j = 0; j < FS * 6u / CTL; j++) {
            memset(l, 0, sizeof l), memset(r, 0, sizeof r), memset(rv, 0, sizeof rv);
            drums_render(l, r, rv, rv, CTL);
            for (k = 0; k < CTL; k++) {
                int32_t a = l[k] < 0 ? -l[k] : l[k];
                assert(a < 131072);
                if (a > peak) peak = a;
                energy += (uint64_t)a;
            }
            blocks++;
            for (k = 0; k < NDRUM && !drums.v[k].active; k++)
                ;
            if (k == NDRUM)
                break;
        }
        ok &= peak > 300 && energy > 10000 && blocks < FS * 6u / CTL;
        printf("drums: lane %2u %-9s note %2u: peak %5d, %4u ms, %s\n", lane, LANE_SHORT[lane], note,
               peak, blocks * CTL * 1000u / FS, ok ? "ok" : "FAIL");
        fails += !ok;
    }

    printf("drums: %d failed\n", fails);
    return fails;
}
