# Packed-Integer Colors in Lateralus: stdlib/color.ltl

## 1. Introduction

`stdlib/color.ltl` represents colors as packed integers —
`0xRRGGBB` for RGB and `0xAARRGGBB` for RGBA — with channel
extractors, hex formatting, and manipulation helpers (lighten,
darken, mix, invert, grayscale). No strings or structs required.

## 2. Value Shapes

| Function | Packing |
|---|---|
| `rgb(r,g,b)` | `r*65536 + g*256 + b` → `0xRRGGBB` |
| `rgba(r,g,b,a)` | `a*16777216 + rgb(r,g,b)` → `0xAARRGGBB` |
| `red`/`green`/`blue` | `(c / 65536) % 256`, `(c / 256) % 256`, `c % 256` |
| `alpha` | `(c / 16777216) % 256` — **top byte** |

Channels are clamped to `0..255` on construction, so
`rgb(300,-5,128)` == `rgb(255,0,128)`.

Named constants (`BLACK`…`SILVER`) are exported for convenience.

## 3. Pinned Edge-Case Vectors

- `rgb(255,0,128)` = `16711808` (`0xFF0080`).
- `rgba(1,2,3,4)` keeps alpha in the **high** byte:
  `alpha()` → `4`, `red()` → `1`.
- `to_hex` emits lowercase `#rrggbb`: `to_hex(rgb(18,52,86))` →
  `"#123456"`.
- **`lighten(c, f)`** moves each channel toward 255:
  `r2 = r + int((255-r)*f)` — `lighten(100-gray, 1.0)` → white,
  `factor 0.0` is identity.
- **`darken(c, f)`** scales toward 0: `int(c*(1-f))` —
  `darken(mid, 1.0)` → black.
- **`mix(a, b, ratio)`** uses `int()` **truncation**: mixing black and
  white at `0.5` yields `int(127.5) = 127` per channel → `0x7F7F7F`,
  not 128.
- **`invert`** is per-channel `255 - c`: `invert(0x123456)` →
  `0xEDCBA9`.
- **`grayscale`** uses Rec.601 luma `0.299R + 0.587G + 0.114B` with
  `int()` truncation: pure red → `int(76.245) = 76` → `0x4C4C4C`.

## 4. Runnable Example

`examples/color_tutorial.ltl` packs/extracts channels, prints hex,
and demos lighten/darken/mix/invert/grayscale — run with
`lateralus run examples/color_tutorial.ltl`.

## 5. Exercises

1. Add `hsl_to_rgb(h, s, l)` and `rgb_to_hsl(c)`.
2. Implement `blend_over(fg, bg)` alpha compositing.
3. Write `contrast_ratio(c1, c2)` per WCAG relative luminance.
4. Add `adjust_hue(c, degrees)` via RGB→HSV→RGB.
