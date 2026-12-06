/* SPDX-License-Identifier: GPL-3.0-only */
/* FMtron boot splash: the wordmark as text in the four track colours (no image asset: the logo is
 * 6 letters), drawn into the canvas at up to 2x. `FELUCCA_LOGO_TEXT=1` keeps the original SLOOP logo
 * path for the reference build. */
#ifndef UI_SMALL                 /* (2.7) compiled for size: not the audio path (gfx.c UI_SMALL); the host tests: nothing */
#define UI_SMALL
#endif
#ifndef FELUCCA_LOGO_TEXT       /* (2.7) 1: the boot logo as text (4.6 KB of flash less) */
#define FELUCCA_LOGO_TEXT 0
#endif

#ifdef FMTRON
UI_SMALL static void fmtron_logo_draw(uint32_t y0)
{
    static const char L[6] = {'F', 'M', 'T', 'R', 'O', 'N'};
    uint32_t i, w = (uint32_t)text_w(&FONT_L, "FMTRON"), k = w && w * 2u <= 232u ? 2u : 1u, h = 32u, off, y, x;
    int32_t px = 0;
    char c[2] = {0, 0};
    cv_begin(240, h * k, C_BLACK);
    for (i = 0; i < 6u; i++) {                          /* the four track colours, then white */
        c[0] = L[i];
        px = cv_text(px, 0, &FONT_L, c, i < 4u ? TE_COL_DEF[i] : C_WHITE);
    }
    off = (240u - w * k) / 2u;
    for (y = h * k; y-- > 0;)                           /* then k times as big, in place (from the end: nothing read is
                                                         * overwritten before) */
        for (x = w * k; x-- > 0;)
            cv_px[y * 240u + off + x] = cv_px[(y / k) * 240u + x / k];
    for (y = 0; y < h * k; y++)                         /* (the small one's left-over columns) */
        for (x = 0; x < off; x++)
            cv_px[y * 240u + x] = swap16(C_BLACK);
    cv_blit(0, y0 + 56u);
}
#else
#if FELUCCA_LOGO_TEXT
UI_SMALL static void fmtron_logo_draw(uint32_t y0)
{
    static const char L[5] = {'S', 'L', 'O', 'O', 'P'};
    uint32_t i, w = text_w(&FONT_L, "SLOOP"), k = w * 3u <= 232u ? 3u : 2u, h = 32u, off, y, x;
    int32_t px = 0;
    char c[2] = {0, 0};
    cv_begin(240, h * k, C_BLACK);
    for (i = 0; i < 5u; i++) {                          /* small, at the top left: S white, L O O P the tracks' colours */
        c[0] = L[i];
        px = cv_text(px, 0, &FONT_L, c, i ? TE_COL_DEF[i - 1u] : C_WHITE);
    }
    off = (240u - w * k) / 2u;
    for (y = h * k; y-- > 0;)                           /* then k times as big, in place (from the end: nothing read is
                                                         * overwritten before) */
        for (x = w * k; x-- > 0;)
            cv_px[y * 240u + off + x] = cv_px[(y / k) * 240u + x / k];
    for (y = 0; y < h * k; y++)                         /* (the small one's left-over columns) */
        for (x = 0; x < off; x++)
            cv_px[y * 240u + x] = swap16(C_BLACK);
    cv_blit(0, y0 + 60u);
}
#else
#include "sloop_logo.h"
UI_SMALL static void fmtron_logo_draw(uint32_t y0)
{
    uint32_t r0;
    for (r0 = 0; r0 < SLOOP_SPLASH_H; r0 += 120u) {
        uint32_t rows = SLOOP_SPLASH_H - r0 > 120u ? 120u : SLOOP_SPLASH_H - r0;
        uint32_t lo = r0 * SLOOP_SPLASH_W, hi = (r0 + rows) * SLOOP_SPLASH_W, pos = 0, i;
        cv_begin(SLOOP_SPLASH_W, rows, C_BLACK);
        for (i = 0; i < sizeof SLOOP_SPLASH_RLE && pos < hi; i++) {
            uint32_t run = (SLOOP_SPLASH_RLE[i] >> 4) + 1u, c = SLOOP_SPLASH_RLE[i] & 15u, p;
            if (c && pos + run > lo)
                for (p = pos < lo ? lo : pos; p < pos + run && p < hi; p++)
                    cv_px[p - lo] = swap16(SLOOP_SPLASH_PAL[c]);
            pos += run;
        }
        cv_blit((240u - SLOOP_SPLASH_W) / 2u, y0 + r0);
    }
}
#endif
#endif

/* the boot screen: the logo, the version, where it comes from */
UI_SMALL static void fmtron_splash(void)
{
    lcd_fill(0, 0, 240, 240, C_BLACK);
    fmtron_logo_draw(10);
    const char *v = FELUCCA_VERSION;
#ifdef FMTRON
    if (v[0] == 'F' && v[1] == 'M' && v[6] == ' ')
        v += 7;                                         /* "FMTRON 1.0" -> "1.0" under the wordmark */
#else
    if (v[0] == 'S' && v[1] == 'L' && v[5] == ' ')
        v += 6;                                         /* "SLOOP 1.0" -> "1.0" under the wordmark */
#endif
    cv_begin(240, 36, C_BLACK);
#ifdef FMTRON
    cv_text(120 - text_w(&FONT_S, v) / 2, 0, &FONT_S, v, RGB(198, 176, 240));
    cv_text(120 - text_w(&FONT_S, "based on sloop-fm1") / 2, 18, &FONT_S, "based on sloop-fm1", RGB(110, 96, 150));
#else
    cv_text(120 - text_w(&FONT_S, v) / 2, 0, &FONT_S, v, RGB(196, 196, 204));
    cv_text(120 - text_w(&FONT_S, "based on felucca") / 2, 18, &FONT_S, "based on felucca", RGB(96, 96, 104));
#endif
    cv_blit(0, 202);
}
