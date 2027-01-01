"""Check a stream of pixel dimensions against a 6 x 4 inch print at 300 PPI.
Input is one width and height per line, separated by whitespace.
The print rotates to match each source. Crop losses are totals per axis.
"""
import re
import sys


def assess(width, height):
    if min(width, height) <= 0:
        raise ValueError("sizes and resolution must be positive")
    dx, dy = (3, 2) if width >= height else (2, 3)
    fits = width >= dx * 600 and height >= dy * 600
    scale = min(width // dx, height // dy)
    if not scale:
        raise ValueError("too small for an exact integer crop")
    return fits, width - dx * scale, height - dy * scale


def report(lines):
    yield "width,height,meets_ppi,crop_x,crop_y"
    for index, line in enumerate(lines, 1):
        if not line.strip(" \t\v\f\r\n"):
            continue
        try:
            if not re.fullmatch(r"\s*[+]?[0-9]{1,10}\s+[+]?[0-9]{1,10}\s*", line, re.ASCII):
                raise ValueError("expected two decimal dimensions")
            width, height = map(int, line.split())
            if max(width, height) > 2147483647:
                raise ValueError("dimension out of range")
            ok, loss_x, loss_y = assess(width, height)
        except ValueError as error:
            raise ValueError(f"line {index}: {error}") from error
        yield f"{width},{height},{int(ok)},{loss_x},{loss_y}"


def main():
    sys.stdin.reconfigure(newline=None)
    sys.stdout.reconfigure(newline="\n")
    try:
        for row in report(sys.stdin):
            print(row)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
