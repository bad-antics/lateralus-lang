"""Tempo-map note timer: print elapsed microseconds for sorted note ticks.

Input (stdin): a PPQ line, then "tick tempo_us" lines until '#', then note ticks.
Time is accumulated as an exact fraction of a tick so no segment is ever
rounded on its own: ticks * tempo_us / ppq, carried as numerator over ppq.
"""
import sys


def read_input(text):
    lines = text.splitlines()
    ppq = int(lines[0])
    i = 1
    tempos = []
    while i < len(lines) and lines[i].strip() not in ("", "#"):
        tick, tempo = lines[i].split()
        tempos.append((int(tick), int(tempo)))
        i += 1
    notes = sorted(int(x) for x in lines[i + 1:] if x.strip())
    return ppq, tempos, notes


def elapsed(ppq, tempos, notes):
    num, den = 0, ppq
    cur, idx, tempo = 0, 0, tempos[0][1]
    out = []
    for note in notes:
        while cur < note:
            boundary = tempos[idx + 1][0] if idx + 1 < len(tempos) else note
            step = min(note, boundary) - cur
            num += step * tempo
            cur += step
            if cur == boundary and idx + 1 < len(tempos):
                idx += 1
                tempo = tempos[idx][1]
        out.append(num // den)
    return out


def main():
    for value in elapsed(*read_input(sys.stdin.read())):
        print(value)


if __name__ == "__main__":
    main()
