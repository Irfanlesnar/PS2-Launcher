#include "arabic_shaper.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int expect(const char *name, const char *input, const char *expected)
{
    char *actual = arabicShapeUtf8(input);
    int ok = actual && strcmp(actual, expected) == 0;
    if (!ok)
        fprintf(stderr, "%s: expected %s; got %s\n", name, expected, actual ? actual : "<NULL>");
    free(actual);
    return ok;
}

int main(void)
{
    int ok = 1;
    char *mixed;

    ok &= expect("salaam", "سلام", "\xEF\xBA\xB3\xEF\xBB\xBC\xEF\xBB\xA1");
    ok &= expect("taareeb", "تعريب", "\xEF\xBA\x97\xEF\xBB\x8C\xEF\xBA\xAE\xEF\xBB\xB3\xEF\xBA\x90");
    ok &= expect("alef-baa", "اب", "\xEF\xBA\x8D\xEF\xBA\x8F");
    ok &= expect("lam-alef", "لا", "\xEF\xBB\xBB");
    ok &= expect("baa-lam-alef", "بلا", "\xEF\xBA\x91\xEF\xBB\xBC");
    ok &= expect("diacritic", "بَ", "\xEF\xBA\x8F\xD9\x8E");
    ok &= expect("joining-with-mark", "بَت", "\xEF\xBA\x91\xD9\x8E\xEF\xBA\x96");
    ok &= expect("zwnj", "ب\xE2\x80\x8Cب", "\xEF\xBA\x8F\xE2\x80\x8C\xEF\xBA\x8F");
    ok &= expect("zwj", "ب\xE2\x80\x8Dب", "\xEF\xBA\x91\xE2\x80\x8D\xEF\xBA\x90");

    mixed = arabicShapeUtf8("تعريب TEa.G3");
    if (!mixed || !strstr(mixed, "TEa.G3")) {
        fprintf(stderr, "Latin identifier was changed or lost in mixed text\n");
        ok = 0;
    }
    free(mixed);

    if (arabicShapeUtf8("TEa.G3") != NULL) {
        fprintf(stderr, "Latin-only text should not be reshaped\n");
        ok = 0;
    }

    return ok ? 0 : 1;
}
