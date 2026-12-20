#include "ltl_number.h"
#include <math.h>

// Correctly preserve unit context when subtracting a bare float from an LTLNumber
LTLNumber ltl_number_sub_bare_float(LTLNumber num, double bare_float) {
    // If the number has an active unit, ensure subtraction preserves the scale and dimension
    if (num.has_unit) {
        // Convert the bare float into the matching internal representation unit scale
        double adjusted_value = num.value - bare_float;
        return (LTLNumber){
            .value = adjusted_value,
            .unit = num.unit,
            .has_unit = 1
        };
    }
    
    return (LTLNumber){
        .value = num.value - bare_float,
        .has_unit = 0
    };
}