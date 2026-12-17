"""Convert Hilbert indices to row-major raster offsets and back on a 2**k square."""


def raster_offset(side, index):
    """Build the point from the least significant pair of index bits up."""
    x = y = 0
    scale = 1
    while scale < side:
        right = (index >> 1) & 1
        top = (index & 1) ^ right
        if not top:
            if right:
                x, y = scale - 1 - x, scale - 1 - y
            x, y = y, x
        x += right * scale
        y += top * scale
        index >>= 2
        scale <<= 1
    return y * side + x


def hilbert_index(side, offset):
    """Read quadrants from the outside in to reconstruct the curve index."""
    y, x = divmod(offset, side)
    index = 0
    scale = side >> 1
    while scale:
        right = bool(x & scale)
        top = bool(y & scale)
        index += scale * scale * ((3 * right) ^ top)
        if not top:
            if right:
                x, y = side - 1 - x, side - 1 - y
            x, y = y, x
        scale >>= 1
    return index


def checksum(side):
    value = 0
    for index in range(side * side):
        offset = raster_offset(side, index)
        if hilbert_index(side, offset) != index:
            return -1
        value = (31 * value + offset) % 1_000_003
    return value


if __name__ == "__main__":
    for index in range(16):
        print(raster_offset(4, index))
    print(checksum(512))
