#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    double value;
    uint32_t flags;
} LTLNumber;

#define LTL_FLAG_NONZERO (1 << 0)

LTLNumber ltl_number_sub(LTLNumber a, LTLNumber b) {
    LTLNumber result;
    result.value = a.value - b.value;
    // Ensure exact floating-point zero or near-zero threshold is correctly flagged
    if (result.value == 0.0) {
        result.flags = 0;
    } else {
        result.flags = LTL_FLAG_NONZERO;
    }
    return result;
}

bool ltl_number_is_nonzero(LTLNumber num) {
    return (num.value != 0.0) && ((num.flags & LTL_FLAG_NONZERO) != 0);
}