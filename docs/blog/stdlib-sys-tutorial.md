# x86 System Instructions in Lateralus

`stdlib/sys.ltl` wraps raw x86 instructions: port I/O (`outb` / `inb` /
`outw` / `inw` / `outl` / `inl`), model-specific registers (`rdmsr` /
`wrmsr`), control registers (`read_cr0` …), CPU identification (`cpuid`),
the timestamp counter (`rdtsc`), serialisation fences (`mfence` / `lfence` /
`sfence`), and the big red buttons (`halt`, `cli`, `sti`, `hang`).

**The single most important thing this module teaches is which of its
functions you must never call from userland.**

## The privilege line

Privileged instructions (#GP fault outside ring 0):

```lateralus
assert privilege_of("halt") == "ring0"
assert privilege_of("outb") == "ring0"
assert privilege_of("rdmsr") == "ring0"
assert privilege_of("hang") == "ring0"   // never returns, ever
```

Safe from anywhere (no privilege required):

```lateralus
assert privilege_of("nop") == "userland"
assert privilege_of("mfence") == "userland"
assert privilege_of("rdtsc") == "userland"   // read-only counter
assert privilege_of("cpuid") == "userland"   // leaf query, no side effects
```

Anything unrecognised is flagged rather than assumed safe:

```lateralus
assert privilege_of("bogus") == "unknown"
```

## Pinned vectors

`tests/stdlib_sys_tutorial.ltl` pins the three classes — ring-0,
userland, unknown — so the catalogue in the tutorial cannot drift from the
one in the example.

## A note on running the example

The runner does not yet resolve `import sys` (issue #260), so — following
`examples/spiral_ranking.ltl` — `examples/sys_tutorial.ltl` inlines the
privilege catalogue with an attribution header. The example deliberately
prints the classification instead of executing any instruction: calling
`halt` or `outb` from a test suite would take the machine down.

```text
python -m lateralus_lang check tests/stdlib_sys_tutorial.ltl
python -m lateralus_lang run examples/sys_tutorial.ltl
```
