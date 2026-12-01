#include "arabic_shaper.h"

#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

typedef struct arabic_form {
    uint32_t base;
    uint32_t isolated;
    uint32_t finalForm;
    uint32_t initial;
    uint32_t medial;
} arabic_form_t;

/* Unicode Arabic Presentation Forms-B plus the common Persian forms. */
static const arabic_form_t gArabicForms[] = {
    {0x0621, 0xFE80, 0,      0,      0},
    {0x0622, 0xFE81, 0xFE82, 0,      0},
    {0x0623, 0xFE83, 0xFE84, 0,      0},
    {0x0624, 0xFE85, 0xFE86, 0,      0},
    {0x0625, 0xFE87, 0xFE88, 0,      0},
    {0x0626, 0xFE89, 0xFE8A, 0xFE8B, 0xFE8C},
    {0x0627, 0xFE8D, 0xFE8E, 0,      0},
    {0x0628, 0xFE8F, 0xFE90, 0xFE91, 0xFE92},
    {0x0629, 0xFE93, 0xFE94, 0,      0},
    {0x062A, 0xFE95, 0xFE96, 0xFE97, 0xFE98},
    {0x062B, 0xFE99, 0xFE9A, 0xFE9B, 0xFE9C},
    {0x062C, 0xFE9D, 0xFE9E, 0xFE9F, 0xFEA0},
    {0x062D, 0xFEA1, 0xFEA2, 0xFEA3, 0xFEA4},
    {0x062E, 0xFEA5, 0xFEA6, 0xFEA7, 0xFEA8},
    {0x062F, 0xFEA9, 0xFEAA, 0,      0},
    {0x0630, 0xFEAB, 0xFEAC, 0,      0},
    {0x0631, 0xFEAD, 0xFEAE, 0,      0},
    {0x0632, 0xFEAF, 0xFEB0, 0,      0},
    {0x0633, 0xFEB1, 0xFEB2, 0xFEB3, 0xFEB4},
    {0x0634, 0xFEB5, 0xFEB6, 0xFEB7, 0xFEB8},
    {0x0635, 0xFEB9, 0xFEBA, 0xFEBB, 0xFEBC},
    {0x0636, 0xFEBD, 0xFEBE, 0xFEBF, 0xFEC0},
    {0x0637, 0xFEC1, 0xFEC2, 0xFEC3, 0xFEC4},
    {0x0638, 0xFEC5, 0xFEC6, 0xFEC7, 0xFEC8},
    {0x0639, 0xFEC9, 0xFECA, 0xFECB, 0xFECC},
    {0x063A, 0xFECD, 0xFECE, 0xFECF, 0xFED0},
    {0x0641, 0xFED1, 0xFED2, 0xFED3, 0xFED4},
    {0x0642, 0xFED5, 0xFED6, 0xFED7, 0xFED8},
    {0x0643, 0xFED9, 0xFEDA, 0xFEDB, 0xFEDC},
    {0x0644, 0xFEDD, 0xFEDE, 0xFEDF, 0xFEE0},
    {0x0645, 0xFEE1, 0xFEE2, 0xFEE3, 0xFEE4},
    {0x0646, 0xFEE5, 0xFEE6, 0xFEE7, 0xFEE8},
    {0x0647, 0xFEE9, 0xFEEA, 0xFEEB, 0xFEEC},
    {0x0648, 0xFEED, 0xFEEE, 0,      0},
    {0x0649, 0xFEEF, 0xFEF0, 0,      0},
    {0x064A, 0xFEF1, 0xFEF2, 0xFEF3, 0xFEF4},
    {0x067E, 0xFB56, 0xFB57, 0xFB58, 0xFB59},
    {0x0686, 0xFB7A, 0xFB7B, 0xFB7C, 0xFB7D},
    {0x0698, 0xFB8A, 0xFB8B, 0,      0},
    {0x06A9, 0xFB8E, 0xFB8F, 0xFB90, 0xFB91},
    {0x06AF, 0xFB92, 0xFB93, 0xFB94, 0xFB95},
    {0x06CC, 0xFBFC, 0xFBFD, 0xFBFE, 0xFBFF}
};

typedef struct lam_alef_form {
    uint32_t alef;
    uint32_t isolated;
    uint32_t finalForm;
} lam_alef_form_t;

static const lam_alef_form_t gLamAlefForms[] = {
    {0x0622, 0xFEF5, 0xFEF6},
    {0x0623, 0xFEF7, 0xFEF8},
    {0x0625, 0xFEF9, 0xFEFA},
    {0x0627, 0xFEFB, 0xFEFC}
};

static const arabic_form_t *findForm(uint32_t codepoint)
{
    size_t i;
    for (i = 0; i < sizeof(gArabicForms) / sizeof(gArabicForms[0]); ++i) {
        if (gArabicForms[i].base == codepoint)
            return &gArabicForms[i];
    }
    return NULL;
}

static int isTransparent(uint32_t cp)
{
    return (cp >= 0x064B && cp <= 0x065F) || cp == 0x0670 ||
           (cp >= 0x06D6 && cp <= 0x06ED) || cp == 0x200D;
}

static int canJoinPrevious(uint32_t cp)
{
    const arabic_form_t *form;
    if (cp == 0x0640) /* Tatweel */
        return 1;
    form = findForm(cp);
    return form && (form->finalForm || form->medial);
}

static int canJoinNext(uint32_t cp)
{
    const arabic_form_t *form;
    if (cp == 0x0640) /* Tatweel */
        return 1;
    form = findForm(cp);
    return form && (form->initial || form->medial);
}

/* ZWNJ blocks joining; diacritics and ZWJ do not split a joining sequence. */
static int findPreviousBase(const uint32_t *cp, size_t index, uint32_t *value)
{
    while (index > 0) {
        uint32_t current = cp[--index];
        if (current == 0x200C)
            return 0;
        if (isTransparent(current))
            continue;
        *value = current;
        return 1;
    }
    return 0;
}

static int findNextBase(const uint32_t *cp, size_t count, size_t index, uint32_t *value)
{
    while (index < count) {
        uint32_t current = cp[index++];
        if (current == 0x200C)
            return 0;
        if (isTransparent(current))
            continue;
        *value = current;
        return 1;
    }
    return 0;
}

static int decodeUtf8(const unsigned char *input, size_t length, size_t *offset, uint32_t *out)
{
    unsigned char a, b, c, d;
    size_t i = *offset;

    if (i >= length)
        return 0;

    a = input[i++];
    if (a < 0x80) {
        *out = a;
    } else if (a >= 0xC2 && a <= 0xDF && i < length) {
        b = input[i++];
        if ((b & 0xC0) != 0x80) { *out = 0xFFFD; i = *offset + 1; }
        else *out = ((uint32_t)(a & 0x1F) << 6) | (b & 0x3F);
    } else if (a >= 0xE0 && a <= 0xEF && i + 1 < length) {
        b = input[i++]; c = input[i++];
        if ((b & 0xC0) != 0x80 || (c & 0xC0) != 0x80 ||
            (a == 0xE0 && b < 0xA0) || (a == 0xED && b >= 0xA0)) {
            *out = 0xFFFD; i = *offset + 1;
        } else {
            *out = ((uint32_t)(a & 0x0F) << 12) | ((uint32_t)(b & 0x3F) << 6) | (c & 0x3F);
        }
    } else if (a >= 0xF0 && a <= 0xF4 && i + 2 < length) {
        b = input[i++]; c = input[i++]; d = input[i++];
        if ((b & 0xC0) != 0x80 || (c & 0xC0) != 0x80 || (d & 0xC0) != 0x80 ||
            (a == 0xF0 && b < 0x90) || (a == 0xF4 && b >= 0x90)) {
            *out = 0xFFFD; i = *offset + 1;
        } else {
            *out = ((uint32_t)(a & 0x07) << 18) | ((uint32_t)(b & 0x3F) << 12) |
                   ((uint32_t)(c & 0x3F) << 6) | (d & 0x3F);
        }
    } else {
        *out = 0xFFFD;
        i = *offset + 1;
    }

    *offset = i;
    return 1;
}

static size_t encodeUtf8(uint32_t cp, char *out)
{
    if (cp < 0x80) {
        out[0] = (char)cp;
        return 1;
    }
    if (cp < 0x800) {
        out[0] = (char)(0xC0 | (cp >> 6));
        out[1] = (char)(0x80 | (cp & 0x3F));
        return 2;
    }
    if (cp < 0x10000) {
        out[0] = (char)(0xE0 | (cp >> 12));
        out[1] = (char)(0x80 | ((cp >> 6) & 0x3F));
        out[2] = (char)(0x80 | (cp & 0x3F));
        return 3;
    }
    out[0] = (char)(0xF0 | (cp >> 18));
    out[1] = (char)(0x80 | ((cp >> 12) & 0x3F));
    out[2] = (char)(0x80 | ((cp >> 6) & 0x3F));
    out[3] = (char)(0x80 | (cp & 0x3F));
    return 4;
}

static uint32_t shapeLamAlef(uint32_t alef, int joinedPrevious)
{
    size_t i;
    for (i = 0; i < sizeof(gLamAlefForms) / sizeof(gLamAlefForms[0]); ++i) {
        if (gLamAlefForms[i].alef == alef)
            return joinedPrevious ? gLamAlefForms[i].finalForm : gLamAlefForms[i].isolated;
    }
    return 0;
}

char *arabicShapeUtf8(const char *input)
{
    size_t inputLength, offset, count = 0, i, outputLength = 0;
    uint32_t *codepoints;
    char *output;
    int hasArabic = 0;

    if (!input)
        return NULL;

    inputLength = strlen(input);
    if (inputLength == 0)
        return NULL;

    codepoints = (uint32_t *)malloc((inputLength + 1) * sizeof(uint32_t));
    if (!codepoints)
        return NULL;

    offset = 0;
    while (offset < inputLength &&
           decodeUtf8((const unsigned char *)input, inputLength, &offset, &codepoints[count])) {
        if (findForm(codepoints[count]) != NULL)
            hasArabic = 1;
        count++;
    }

    if (!hasArabic) {
        free(codepoints);
        return NULL;
    }

    /* Presentation forms may use three UTF-8 bytes where base Arabic used two. */
    output = (char *)malloc((count * 4) + 1);
    if (!output) {
        free(codepoints);
        return NULL;
    }

    for (i = 0; i < count; ++i) {
        uint32_t cp = codepoints[i];
        const arabic_form_t *form = findForm(cp);
        uint32_t previous = 0, next = 0;
        int hasPrevious = 0, hasNext = 0;
        int joinPrevious, joinNext;

        if (cp == 0x0644 && i + 1 < count) {
            uint32_t ligature = shapeLamAlef(codepoints[i + 1], 0);
            if (ligature) {
                hasPrevious = findPreviousBase(codepoints, i, &previous);
                joinPrevious = hasPrevious && canJoinNext(previous) && canJoinPrevious(cp);
                ligature = shapeLamAlef(codepoints[i + 1], joinPrevious);
                outputLength += encodeUtf8(ligature, output + outputLength);
                i++;
                continue;
            }
        }

        if (form) {
            hasPrevious = findPreviousBase(codepoints, i, &previous);
            hasNext = findNextBase(codepoints, count, i + 1, &next);
            joinPrevious = hasPrevious && canJoinNext(previous) && canJoinPrevious(cp);
            joinNext = hasNext && canJoinNext(cp) && canJoinPrevious(next);

            if (joinPrevious && joinNext && form->medial)
                cp = form->medial;
            else if (joinPrevious && form->finalForm)
                cp = form->finalForm;
            else if (joinNext && form->initial)
                cp = form->initial;
            else if (form->isolated)
                cp = form->isolated;
        }

        outputLength += encodeUtf8(cp, output + outputLength);
    }

    output[outputLength] = '\0';
    free(codepoints);
    return output;
}
