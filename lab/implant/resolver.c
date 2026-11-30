#define _GNU_SOURCE
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const char *DICT_W[] = {"driver","diode","decryption","string","glass",NULL};
static const int   DICT_B[] = { 92, 119, 165, 74, 201 };

static int octet(const char *w) {
    for (int i = 0; DICT_W[i]; i++)
        if (!strcmp(w, DICT_W[i])) return DICT_B[i];
    return -1;
}

/* copy the word that starts at p (skipping spaces) into out */
static int take_word(const char *p, char *out, size_t n) {
    while (*p == ' ' || *p == '\n') p++;
    size_t k = 0;
    while (isalpha((unsigned char)*p) && k + 1 < n) out[k++] = (char)tolower(*p++);
    out[k] = 0;
    return k > 0;
}

/* rule 1/3: word after the next comma */
static int after_comma(const char *t, const char *anchor, int need_space, char *out, size_t n) {
    const char *i = strcasestr(t, anchor);
    if (!i) return 0;
    const char *c = strchr(i + strlen(anchor), ',');
    if (!c || (need_space && c[-1] != ' ')) return 0;
    return take_word(c + 1, out, n);
}

/* rule 2: word before "threading" */
static int before_threading(const char *t, const char *anchor, char *out, size_t n) {
    const char *i = strcasestr(t, anchor);
    if (!i) return 0;
    const char *e = strcasestr(i + strlen(anchor), "threading");
    if (!e) return 0;
    const char *p = e;
    while (p > i && isspace((unsigned char)p[-1])) p--;
    const char *s = p;
    while (s > i && isalpha((unsigned char)s[-1])) s--;
    if (s == p) return 0;
    size_t k = (size_t)(p - s); if (k + 1 > n) return 0;
    for (size_t j = 0; j < k; j++) out[j] = (char)tolower((unsigned char)s[j]);
    out[k] = 0;
    return 1;
}

/* rule 4: return the word just before the anchor, requiring the word before
   that one to be "the" (mirrors resolver.py _word_after_the) */
static int word_after_the(const char *t, const char *anchor, char *out, size_t n) {
    const char *i = strcasestr(t, anchor);
    if (!i) return 0;
    const char *p = i;
    while (p > t && isspace((unsigned char)p[-1])) p--;   /* end of returned word */
    const char *w1 = p;
    while (w1 > t && isalpha((unsigned char)w1[-1])) w1--;  /* start of returned word */
    if (w1 == p) return 0;
    const char *q = w1;
    while (q > t && isspace((unsigned char)q[-1])) q--;   /* end of "the" candidate */
    const char *w2 = q;
    while (w2 > t && isalpha((unsigned char)w2[-1])) w2--;  /* start of "the" candidate */
    if ((size_t)(q - w2) != 3 || strncasecmp(w2, "the", 3)) return 0;
    size_t k = (size_t)(p - w1); if (k + 1 > n) return 0;
    for (size_t j = 0; j < k; j++) out[j] = (char)tolower((unsigned char)w1[j]);
    out[k] = 0;
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s dash.css\n", argv[0]); return 2; }
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror("open"); return 2; }
    fseek(f, 0, SEEK_END); long n = ftell(f); rewind(f);
    char *t = calloc((size_t)n + 1, 1);
    if (!t || fread(t, 1, (size_t)n, f) != (size_t)n) return 2;
    fclose(f);

    char w1[64], w2[64], w3[64], w4[64];
    if (!after_comma(t, "in the silent hum of", 0, w1, sizeof w1) ||
        !before_threading(t, "each pulse of", w2, sizeof w2) ||
        !after_comma(t, "beyond the wall of", 1, w3, sizeof w3) ||
        !word_after_the(t, "of distant servers", w4, sizeof w4)) {
        fprintf(stderr, "anchor failure\n"); return 1;
    }
    int o[4] = { octet(w3), octet(w4), octet(w1), octet(w2) };
    for (int i = 0; i < 4; i++)
        if (o[i] < 0) { fprintf(stderr, "dictionary miss on field %d\n", i + 1); return 1; }
    printf("%d.%d.%d.%d\n", o[0], o[1], o[2], o[3]);
    return 0;
}
