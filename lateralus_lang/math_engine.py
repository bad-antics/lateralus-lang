"""
lateralus_lang/math_engine.py  -  LATERALUS High-Precision Math Engine
===========================================================================
Julia-inspired mathematical computation core with:
  · Arbitrary-precision integers (no overflow)
  · IEEE 754 doubles + optional Decimal mode for financial/scientific work
  · Matrix operations (pure Python, no numpy dependency)
  · Complex number support
  · Interval arithmetic for error-bounded computation
  · Automatic differentiation (forward-mode)
  · Symbolic constants (π, e, φ, √2)
  · Unit-aware computation framework

Design principle: every numerical operation should be CORRECT first,
fast second.  Python's int is already arbitrary-precision; we add
Decimal for controlled-precision floats and matrix algebra.

v1.5.1
===========================================================================
"""
from __future__ import annotations

import math
import operator
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, getcontext
from fractions import Fraction
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    Union,
)

# -----------------------------------------------------------------------------
# Precision control
# -----------------------------------------------------------------------------

# Default 50 significant digits — can be raised at runtime
getcontext().prec = 50
getcontext().rounding = ROUND_HALF_UP

# Symbolic constants at full precision
PI  = Decimal("3.14159265358979323846264338327950288419716939937510")
E   = Decimal("2.71828182845904523536028747135266249775724709369995")
PHI = Decimal("1.61803398874989484820458683436563811772030917980576")
TAU = PI * 2
SQRT2 = Decimal("1.41421356237309504880168872420969807856967187537694")


def set_precision(digits: int) -> None:
    """Set the global working precision for Decimal operations."""
    if digits < 1:
        raise ValueError("precision must be >= 1")
    getcontext().prec = digits


# -----------------------------------------------------------------------------
# LTLNumber — the core numeric type
# -----------------------------------------------------------------------------

class LTLNumber:
    """Wrapper that auto-promotes between int → Fraction → Decimal → Complex.

    Arithmetic never silently overflows or loses precision beyond the
    user-configured Decimal context.
    """

    __slots__ = ("_val",)

    def __init__(self, value: Union[int, float, str, Decimal, Fraction, complex]):
        if isinstance(value, (int, Fraction)):
            self._val = value
        elif isinstance(value, float):
            self._val = Decimal(str(value))
        elif isinstance(value, str):
            self._val = Decimal(value) if "." in value else int(value)
        elif isinstance(value, (Decimal, complex)):
            self._val = value
        else:
            self._val = value

    @property
    def value(self):
        return self._val

    def __add__(self, other: Union[LTLNumber, int, float, Decimal]) -> LTLNumber:
        o = other.value if isinstance(other, LTLNumber) else other
        return LTLNumber(self._val + o)

    def __radd__(self, other) -> LTLNumber:
        return self.__add__(other)

    def __sub__(self, other: Union[LTLNumber, int, float, Decimal]) -> LTLNumber:
        o = other.value if isinstance(other, LTLNumber) else other
        return LTLNumber(self._val - o)

    def __rsub__(self, other) -> LTLNumber:
        return LTLNumber(other - self._val)

    def __mul__(self, other: Union[LTLNumber, int, float, Decimal]) -> LTLNumber:
        o = other.value if isinstance(other, LTLNumber) else other
        return LTLNumber(self._val * o)

    def __rmul__(self, other) -> LTLNumber:
        return self.__mul__(other)

    def __truediv__(self, other: Union[LTLNumber, int, float, Decimal]) -> LTLNumber:
        o = other.value if isinstance(other, LTLNumber) else other
        if o == 0:
            raise ZeroDivisionError("division by zero in LTLNumber")
        return LTLNumber(self._val / o)

    def __rtruediv__(self, other) -> LTLNumber:
        if self._val == 0:
            raise ZeroDivisionError("division by zero in LTLNumber")
        return LTLNumber(other / self._val)

    def __pow__(self, other: Union[LTLNumber, int, float, Decimal]) -> LTLNumber:
        o = other.value if isinstance(other, LTLNumber) else other
        return LTLNumber(self._val ** o)

    def __neg__(self) -> LTLNumber:
        return LTLNumber(-self._val)

    def __eq__(self, other: Any) -> bool:
        o = other.value if isinstance(other, LTLNumber) else other
        return bool(self._val == o)

    def __lt__(self, other: Any) -> bool:
        o = other.value if isinstance(other, LTLNumber) else other
        return bool(self._val < o)

    def __le__(self, other: Any) -> bool:
        o = other.value if isinstance(other, LTLNumber) else other
        return bool(self._val <= o)

    def __gt__(self, other: Any) -> bool:
        o = other.value if isinstance(other, LTLNumber) else other
        return bool(self._val > o)

    def __ge__(self, other: Any) -> bool:
        o = other.value if isinstance(other, LTLNumber) else other
        return bool(self._val >= o)

    def __int__(self) -> int:
        return int(self._val)

    def __float__(self) -> float:
        return float(self._val)

    def __repr__(self) -> str:
        return f"LTLNumber({self._val!r})"


# -----------------------------------------------------------------------------
# Vector & Matrix
# -----------------------------------------------------------------------------

class Vector:
    """1D Vector supporting algebraic operations."""

    __slots__ = ("_data",)

    def __init__(self, data: Union[List[Any], Tuple[Any, ...]]):
        self._data = [x.value if isinstance(x, LTLNumber) else x for x in data]

    @property
    def data(self) -> List[Any]:
        return self._data

    @property
    def shape(self) -> Tuple[int]:
        return (len(self._data),)

    def __getitem__(self, idx: int) -> Any:
        return self._data[idx]

    def __len__(self) -> int:
        return len(self._data)

    def __add__(self, other: Vector) -> Vector:
        if len(self) != len(other):
            raise ValueError("Vector dimension mismatch for addition")
        return Vector([a + b for a, b in zip(self._data, other._data)])

    def __sub__(self, other: Vector) -> Vector:
        if len(self) != len(other):
            raise ValueError("Vector dimension mismatch for subtraction")
        return Vector([a - b for a, b in zip(self._data, other._data)])

    def dot(self, other: Vector) -> Any:
        if len(self) != len(other):
            raise ValueError("Vector dimension mismatch for dot product")
        return sum(a * b for a, b in zip(self._data, other._data))

    def __repr__(self) -> str:
        return f"Vector({self._data})"


class Matrix:
    """2D Matrix supporting basic linear algebra."""

    __slots__ = ("_data", "_rows", "_cols")

    def __init__(self, data: List[List[Any]]):
        if not data or not data[0]:
            raise ValueError("Matrix cannot be empty")
        self._rows = len(data)
        self._cols = len(data[0])
        self._data = [
            [x.value if isinstance(x, LTLNumber) else x for x in row]
            for row in data
        ]
        for row in self._data:
            if len(row) != self._cols:
                raise ValueError("All rows in Matrix must have equal length")

    @property
    def shape(self) -> Tuple[int, int]:
        return (self._rows, self._cols)

    @property
    def T(self) -> Matrix:
        transposed = [[self._data[r][c] for r in range(self._rows)] for c in range(self._cols)]
        return Matrix(transposed)

    def __getitem__(self, idx: int) -> List[Any]:
        return self._data[idx]

    def __add__(self, other: Matrix) -> Matrix:
        if self.shape != other.shape:
            raise ValueError("Matrix shape mismatch for addition")
        res = [
            [self._data[r][c] + other._data[r][c] for c in range(self._cols)]
            for r in range(self._rows)
        ]
        return Matrix(res)

    def __sub__(self, other: Matrix) -> Matrix:
        if self.shape != other.shape:
            raise ValueError("Matrix shape mismatch for subtraction")
        res = [
            [self._data[r][c] - other._data[r][c] for c in range(self._cols)]
            for r in range(self._rows)
        ]
        return Matrix(res)

    def __matmul__(self, other: Matrix) -> Matrix:
        if self._cols != other._rows:
            raise ValueError(f"Matrix multiplication shape mismatch: {self.shape} @ {other.shape}")
        res = []
        other_t = other.T
        for r in range(self._rows):
            row_res = []
            for c in range(other._cols):
                val = sum(a * b for a, b in zip(self._data[r], other_t[c]))
                row_res.append(val)
            res.append(row_res)
        return Matrix(res)

    def trace(self) -> Any:
        if self._rows != self._cols:
            raise ValueError("Trace is only defined for square matrices")
        return sum(self._data[i][i] for i in range(self._rows))

    def det(self) -> Any:
        if self._rows != self._cols:
            raise ValueError("Determinant is only defined for square matrices")
        n = self._rows
        # Copy matrix data for Gaussian elimination
        m = [[Decimal(str(x)) if isinstance(x, (int, float)) else x for x in row] for row in self._data]
        det_val = Decimal(1)
        for i in range(n):
            # Pivot
            pivot_row = i
            while pivot_row < n and m[pivot_row][i] == 0:
                pivot_row += 1
            if pivot_row == n:
                return Decimal(0)
            if pivot_row != i:
                m[i], m[pivot_row] = m[pivot_row], m[i]
                det_val = -det_val
            det_val *= m[i][i]
            if m[i][i] == 0:
                return Decimal(0)
            for j in range(i + 1, n):
                factor = m[j][i] / m[i][i]
                for k in range(i, n):
                    m[j][k] -= factor * m[i][k]
        return det_val

    def inverse(self) -> Matrix:
        if self._rows != self._cols:
            raise ValueError("Inverse is only defined for square matrices")
        n = self._rows
        # Augment with identity
        m = [
            [Decimal(str(x)) if isinstance(x, (int, float)) else x for x in row] +
            [Decimal(1) if i == j else Decimal(0) for j in range(n)]
            for i, row in enumerate(self._data)
        ]
        for i in range(n):
            # Find pivot
            pivot = i
            while pivot < n and m[pivot][i] == 0:
                pivot += 1
            if pivot == n:
                raise ValueError("Matrix is singular and cannot be inverted")
            if pivot != i:
                m[i], m[pivot] = m[pivot], m[i]
            
            div = m[i][i]
            for c in range(2 * n):
                m[i][c] /= div

            for r in range(n):
                if r != i:
                    factor = m[r][i]
                    for c in range(2 * n):
                        m[r][c] -= factor * m[i][c]

        inv_data = [row[n:] for row in m]
        return Matrix(inv_data)

    @classmethod
    def identity(cls, n: int) -> Matrix:
        data = [[1 if i == j else 0 for j in range(n)] for i in range(n)]
        return cls(data)

    def __repr__(self) -> str:
        return f"Matrix({self._data})"


# -----------------------------------------------------------------------------
# Interval Arithmetic
# -----------------------------------------------------------------------------

@dataclass(frozen=True)
class Interval:
    """Rigid interval [inf, sup] for error-bounded computation."""
    inf: Decimal
    sup: Decimal

    def __init__(self, inf: Union[int, float, str, Decimal], sup: Union[int, float, str, Decimal]):
        d_inf = Decimal(str(inf)) if not isinstance(inf, Decimal) else inf
        d_sup = Decimal(str(sup)) if not isinstance(sup, Decimal) else sup
        if d_inf > d_sup:
            raise ValueError(f"Interval inf ({d_inf}) cannot exceed sup ({d_sup})")
        object.__setattr__(self, 'inf', d_inf)
        object.__setattr__(self, 'sup', d_sup)

    def __add__(self, other: Interval) -> Interval:
        if not isinstance(other, Interval):
            other = Interval(other, other)
        return Interval(self.inf + other.inf, self.sup + other.sup)

    def __sub__(self, other: Interval) -> Interval:
        if not isinstance(other, Interval):
            other = Interval(other, other)
        return Interval(self.inf - other.sup, self.sup - other.inf)

    def __mul__(self, other: Interval) -> Interval:
        if not isinstance(other, Interval):
            other = Interval(other, other)
        products = [
            self.inf * other.inf,
            self.inf * other.sup,
            self.sup * other.inf,
            self.sup * other.sup,
        ]
        return Interval(min(products), max(products))

    def __repr__(self) -> str:
        return f"[{self.inf}, {self.sup}]"


# -----------------------------------------------------------------------------
# Automatic Differentiation (Forward-mode)
# -----------------------------------------------------------------------------

@dataclass
class Dual:
    """Dual number for forward-mode automatic differentiation: a + bε."""
    val: Decimal
    eps: Decimal

    def __init__(self, val: Union[int, float, str, Decimal], eps: Union[int, float, str, Decimal] = 0):
        self.val = Decimal(str(val)) if not isinstance(val, Decimal) else val
        self.eps = Decimal(str(eps)) if not isinstance(eps, Decimal) else eps

    def __add__(self, other: Union[Dual, int, float, Decimal]) -> Dual:
        o = other if isinstance(other, Dual) else Dual(other, 0)
        return Dual(self.val + o.val, self.eps + o.eps)

    def __radd__(self, other) -> Dual:
        return self.__add__(other)

    def __sub__(self, other: Union[Dual, int, float, Decimal]) -> Dual:
        o = other if isinstance(other, Dual) else Dual(other, 0)
        return Dual(self.val - o.val, self.eps - o.eps)

    def __rsub__(self, other) -> Dual:
        o = Dual(other, 0)
        return o - self

    def __mul__(self, other: Union[Dual, int, float, Decimal]) -> Dual:
        o = other if isinstance(other, Dual) else Dual(other, 0)
        return Dual(self.val * o.val, self.val * o.eps + self.eps * o.val)

    def __rmul__(self, other) -> Dual:
        return self.__mul__(other)

    def __truediv__(self, other: Union[Dual, int, float, Decimal]) -> Dual:
        o = other if isinstance(other, Dual) else Dual(other, 0)
        if o.val == 0:
            raise ZeroDivisionError("division by zero in Dual number")
        new_val = self.val / o.val
        new_eps = (self.eps * o.val - self.val * o.eps) / (o.val ** 2)
        return Dual(new_val, new_eps)

    def __rtruediv__(self, other) -> Dual:
        o = Dual(other, 0)
        return o / self

    def __repr__(self) -> str:
        return f"Dual({self.val}, {self.eps}ε)"


def dual_sin(d: Dual) -> Dual:
    # sin(a + bε) = sin(a) + b * cos(a)ε
    val_float = float(d.val)
    eps_float = float(d.eps)
    s = Decimal(str(math.sin(val_float)))
    c = Decimal(str(math.cos(val_float)))
    return Dual(s, d.eps * c)


def dual_exp(d: Dual) -> Dual:
    # exp(a + bε) = exp(a) + b * exp(a)ε
    val_float = float(d.val)
    e_val = Decimal(str(math.exp(val_float)))
    return Dual(e_val, d.eps * e_val)


def derivative(f: Callable[[Dual], Dual], x: Union[int, float, Decimal]) -> Decimal:
    """Compute the exact derivative of f at x using forward-mode AD."""
    d_x = Dual(x, 1)
    res = f(d_x)
    return res.eps


# -----------------------------------------------------------------------------
# Numerical Analysis & Statistics
# -----------------------------------------------------------------------------

def bisection(f: Callable[[Decimal], Decimal], a: Union[int, float, Decimal], b: Union[int, float, Decimal], tol: Decimal = Decimal("1e-12"), max_iter: int = 1000) -> Decimal:
    """Find root of f(x) in [a, b] via bisection method."""
    fa = f(Decimal(str(a)))
    fb = f(Decimal(str(b)))
    if fa * fb > 0:
        raise ValueError("Root not bracketed: f(a) and f(b) must have opposite signs")
    
    a_d = Decimal(str(a))
    b_d = Decimal(str(b))
    for _ in range(max_iter):
        mid = (a_d + b_d) / 2
        fmid = f(mid)
        if abs(fmid) < tol or (b_d - a_d) / 2 < tol:
            return mid
        if fa * fmid < 0:
            b_d = mid
            fb = fmid
        else:
            a_d = mid
            fa = fmid
    raise RuntimeError("Bisection method failed to converge within max iterations")


def trapezoidal_integrate(f: Callable[[Decimal], Decimal], a: Union[int, float, Decimal], b: Union[int, float, Decimal], n: int = 1000) -> Decimal:
    """Integrate f(x) from a to b using the trapezoidal rule."""
    a_d = Decimal(str(a))
    b_d = Decimal(str(b))
    h = (b_d - a_d) / n
    total = (f(a_d) + f(b_d)) / 2
    for i in range(1, n):
        total += f(a_d + i * h)
    return total * h


def simpson_integrate(f: Callable[[Decimal], Decimal], a: Union[int, float, Decimal], b: Union[int, float, Decimal], n: int = 1000) -> Decimal:
    """Integrate f(x) from a to b using Simpson's 1/3 rule."""
    if n % 2 != 0:
        raise ValueError("Simpson's rule requires an even number of intervals n")
    a_d = Decimal(str(a))
    b_d = Decimal(str(b))
    h = (b_d - a_d) / n
    total = f(a_d) + f(b_d)
    for i in range(1, n):
        x_i = a_d + i * h
        coeff = 4 if i % 2 != 0 else 2
        total += coeff * f(x_i)
    return total * h / 3


def mean(data: List[Union[int, float, Decimal]]) -> Decimal:
    """Compute arithmetic mean of data."""
    if not data:
        raise ValueError("mean requires non-empty data")
    d_list = [Decimal(str(x)) if not isinstance(x, Decimal) else x for x in data]
    return sum(d_list) / len(d_list)


def median(data: List[Union[int, float, Decimal]]) -> Decimal:
    """Compute median of data."""
    if not data:
        raise ValueError("median requires non-empty data")
    d_list = sorted([Decimal(str(x)) if not isinstance(x, Decimal) else x for x in data])
    n = len(d_list)
    if n % 2 == 1:
        return d_list[n // 2]
    else:
        return (d_list[n // 2 - 1] + d_list[n // 2]) / 2


def variance(data: List[Union[int, float, Decimal]], sample: bool = True) -> Decimal:
    """Compute variance of data (sample variance by default)."""
    if not data:
        raise ValueError("variance requires non-empty data")
    d_list = [Decimal(str(x)) if not isinstance(x, Decimal) else x for x in data]
    n = len(d_list)
    if sample and n < 2:
        raise ValueError("sample variance requires at least 2 data points")
    
    # Check if all elements are identical to avoid floating point precision noise
    if all(x == d_list[0] for x in d_list):
        return Decimal(0)

    m = mean(d_list)
    ss = sum((x - m) ** 2 for x in d_list)
    denom = n - 1 if sample else n
    return ss / denom


def std_dev(data: List[Union[int, float, Decimal]], sample: bool = True) -> Decimal:
    """Compute standard deviation of data."""
    v = variance(data, sample=sample)
    if v == 0:
        return Decimal(0)
    return v.sqrt()


def correlation(x: List[Union[int, float, Decimal]], y: List[Union[int, float, Decimal]]) -> Decimal:
    """Compute Pearson correlation coefficient between x and y."""
    if len(x) != len(y):
        raise ValueError("correlation requires x and y to have the same length")
    if not x:
        raise ValueError("correlation requires non-empty data")
    
    # Check if either series is constant (zero variance)
    x_const = all(val == x[0] for val in x)
    y_const = all(val == y[0] for val in y)
    if x_const or y_const:
        raise ValueError("correlation: zero standard deviation")

    mx = mean(x)
    my = mean(y)
    
    num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    sx = sum((xi - mx) ** 2 for xi in x)
    sy = sum((yi - my) ** 2 for yi in y)
    
    if sx == 0 or sy == 0:
        raise ValueError("correlation: zero standard deviation")
    
    denom = (sx * sy).sqrt()
    if denom == 0:
        raise ValueError("correlation: zero standard deviation")
    
    val = num / denom
    # Clamp to [-1, 1] to guard against tiny floating point overshoots
    if val > 1:
        if val - 1 < Decimal("1e-12"):
            return Decimal(1)
        raise ValueError("correlation out of bounds")
    if val < -1:
        if Decimal("-1") - val < Decimal("1e-12"):
            return Decimal(-1)
        raise ValueError("correlation out of bounds")
    return val


def linear_regression(x: List[Union[int, float, Decimal]], y: List[Union[int, float, Decimal]]) -> Tuple[Decimal, Decimal]:
    """Compute ordinary least squares linear regression (slope, intercept)."""
    if len(x) != len(y) or not x:
        raise ValueError("linear_regression requires non-empty x and y of equal length")
    
    # Check if x is constant
    if all(val == x[0] for val in x):
        raise ValueError("linear_regression: x has zero variance")

    mx = mean(x)
    my = mean(y)
    
    num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    den = sum((xi - mx) ** 2 for xi in x)
    
    if den == 0:
        raise ValueError("linear_regression: x has zero variance")
        
    slope = num / den
    intercept = my - slope * mx
    return slope, intercept