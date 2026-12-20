from lateralus_lang.math_engine import LTLNumber as N

n = 10**16
x = N(n + 1)
assert int(float(n)) == n == N(float(n)).value
for y in (float(n), N(float(n)), n):
    print((x - y).value)
