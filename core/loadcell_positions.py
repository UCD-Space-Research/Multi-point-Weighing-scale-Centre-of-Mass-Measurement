# loadcell_positions.py

positions = {
    'A': {
        'A_x': 312.5e-3, 'A_y': 162.5e-3,
        'B_x': 174.187e-3, 'B_y': 82.645e-3,
        'C_x': 174.187e-3, 'C_y': 242.355e-3,
        'length': 138.313e-3, 'width': 159.71e-3
    },
    'B': {
        'A_x': 312.5e-3, 'A_y': 162.5e-3, #297.5
        'B_x': 93.085e-3, 'B_y': 93.085e-3,
        'C_x': 93.085e-3, 'C_y': 231.915e-3,
        'length': 204.415e-3, 'width': 138.83e-3
    },
    'C': {
        'A_x': 407.5e-3, 'A_y': 162.5e-3,
        'B_x': 15.303e-3, 'B_y': 15.303e-3,
        'C_x': 15.303e-3, 'C_y': 309.697e-3,
        'length': 392.197e-3, 'width': 294.393e-3
    }
}


def get_loadcell_positions(position_key):
    """
    Retrieve load cell positions for a given position key ('A', 'B', 'C')
    """
    key = position_key.upper()
    if key not in positions:
        raise ValueError(f"Invalid load cell position '{position_key}'. Choose 'A', 'B' or 'C'.")

    pos = positions[key]

    coords = [
        (pos['A_x'], pos['A_y']),
        (pos['B_x'], pos['B_y']),
        (pos['C_x'], pos['C_y'])
    ]

    dims = (pos['length'], pos['width'])

    return coords, dims


# Example usage
if __name__ == "__main__":
    lc_pos = 'B'
    coords, dims = get_loadcell_positions(lc_pos)

    print(f"Load cell positions for Position {lc_pos}: {coords}")
    print(f"Load cell platform dimensions (length, width): {dims}")