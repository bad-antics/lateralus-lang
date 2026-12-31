import math

class Dual:
    def __init__(self, real: float, dual: float = 0.0):
        self.real = float(real)
        self.dual = float(dual)

    def __abs__(self):
        if math.isnan(self.real) or math.isnan(self.dual):
            return Dual(float('nan'), float('nan'))
        if self.real < 0:
            return Dual(-self.real, -self.dual)
        return Dual(self.real, self.dual)

    def __repr__(self):
        return f"Dual({self.real}, {self.dual})"