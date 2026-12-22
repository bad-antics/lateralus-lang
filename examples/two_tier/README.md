# Can everyone get enough partners?

For a workshop of n people, size people request high distinct partners and
the rest request low. Each pairing is mutual, with no self-pairing or
repeat. Either group can pair with either group. Count feasible request
profiles, not schedules. For four people, (3,1,1,1) works as a star,
but (3,3,0,0) fails even though the sum is even.

Both programs use the Erdős–Gallai test on the same sorted sequence:
check even parity, then every prefix of length k. The first k entries
contain min(k, size) high requests. Their sum cannot exceed k(k−1)
internal endpoints plus min(k, degree) per outsider. Checking every
prefix is sufficient. Grouping equal degrees avoids allocating a list.

From this directory with Python 3.12, lateralus and a C99 compiler on PATH:

    python check.py

The check enumerates every simple graph for n = 2 through 6, then compares
both implementations with the resulting set of degree sequences (140
two-tier profiles). The benchmark uses n = 6, 16, 32 and 64 and expects
30, 964, 8912 and 76464. It times fresh processes including startup and
output, excluding compilation. One warm-up pair precedes seven alternating
pairs. No generated C is edited. Wall times vary by machine.
