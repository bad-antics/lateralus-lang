# tile_estimator.py

def estimate_tiles(rows, tile_length):
    total_tiles = 0
    offcut = 0
    for row in rows:
        if row > tile_length:
            total_tiles += 1
            offcut = row - tile_length
        else:
            if offcut >= row:
                offcut -= row
            else:
                total_tiles += 1
                offcut = tile_length - (row + offcut)
    return total_tiles

if __name__ == "__main__":
    rows = [600, 900, 900]
    tile_length = 600
    print(f"Total tiles needed: {estimate_tiles(rows, tile_length)}")