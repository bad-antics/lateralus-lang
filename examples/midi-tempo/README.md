# MIDI tempo-map note timer (native port)

Prints the elapsed microseconds for each note of a tempo-mapped sequence, so a
player can schedule notes without a MIDI parser or audio device. Input is plain
integer pairs, and time is carried as an exact fraction of a tick — no segment
is rounded on its own.

This is the reference half of the `$25` recurring native-port bounty, plus the
two `lateralus c` codegen fixes it needed (string `==`, `push`, stdin).

## Input (stdin)

```
<ppq>
<tick> <tempo_us>        # tempo segments, ascending tick, ends at '#'
#
<note tick>              # one per line
```

## Runnable check

With 480 ticks per quarter and a change from 500,000 to 400,000 µs/quarter at
tick 480, notes at 0/480/720/960 land at 0/500,000/700,000/900,000:

```sh
printf '480\n0 500000\n480 400000\n#\n0\n480\n720\n960\n' | python3 reference.py
printf '480\n0 500000\n480 400000\n#\n0\n480\n720\n960\n' | \
  lateralus run midi_tempo.ltl
```

The `720` and `960` notes straddle a segment boundary and divide by 480 with a
remainder, so per-segment rounding shows up immediately.

## Benchmark

`bench.py` pipes a deterministic 20,000-note workload to both implementations
from stdin and compares median wall time over 5 runs. Compilation is outside
the timed runs.

```sh
python3 bench.py
```

Expected on the machine this was written on:

```
outputs match: 20000 notes
python median: 0.0537s
native median: 0.0206s
speedup: 2.6x
```
