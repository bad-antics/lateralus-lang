import math

class LTLNumber:
    def __init__(self, value):
        if not isinstance(value, (int, float)):
            raise TypeError("LTLNumber requires int or float value")
        self.value = value

    def __floordiv__(self, other):
        other_val = other.value if isinstance(other, LTLNumber) else other
        if isinstance(self.value, int) and isinstance(other_val, int):
            return LTLNumber(self.value // other_val)
        
        # Float or mixed floor division: Python's math.floor(a / b) matches integer // semantics
        result = math.floor(self.value / other_val)
        if isinstance(self.value, int) and isinstance(other_val, int):
            return LTLNumber(int(result))
        return LTLNumber(float(result))

    def __mod__(self, other):
        other_val = other.value if isinstance(other, LTLNumber) else other
        if isinstance(self.value, int) and isinstance(other_val, int):
            return LTLNumber(self.value % other_val)
        
        # Float or mixed modulo: a - b * floor(a / b) ensures correct sign semantics matching int %
        result = self.value - other_val * math.floor(self.value / other_val)
        if isinstance(self.value, int) and isinstance(other_val, int):
            return LTLNumber(int(result))
        return LTLNumber(float(result))

    def __repr__(self):
        return f"LTLNumber({self.value})"