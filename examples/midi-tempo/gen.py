"""Deterministic workload generator for the tempo-map benchmark.

Emits: PPQ, then tempo segments, '#', then a sorted note list.  Tempos change
every 480 ticks and drift, so every segment boundary is also a division the
reference has to carry.
"""
import sys

PPQ = 480
SEGMENTS = 500
NOTES = 20000


def main():
    out = [str(PPQ)]
    tempo = 500000
    for k in range(SEGMENTS):
        out.append(f"{k * PPQ} {tempo}")
        tempo = 300000 + (tempo * 37 + 11003) % 900000
    out.append("#")
    for k in range(NOTES):
        out.append(str(k * 12))
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
