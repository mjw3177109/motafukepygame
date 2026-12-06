"""Pure model of the original DefineButton2_856 vertical navigation branches.

Source authority: tests/fixtures/original_button856_up.as and
original_button856_down.as (FFDec exports pinned to the audited game.swf).
This models only shop/jump selector deltas; it is not a complete Flash runtime.
"""


def _direction(value):
    if value not in ("up", "down"):
        raise ValueError("direction must be 'up' or 'down'")
    return value


def step_shop_selection(index, y, direction):
    """Apply the source-observed shop selection branch (indices 1..4)."""
    direction = _direction(direction)
    if type(index) is not int or not 1 <= index <= 4:
        raise ValueError("shop index must be an integer from 1 through 4")
    if type(y) not in (int, float):
        raise ValueError("shop y must be numeric")
    if direction == "up":
        moved = index > 1
        delta = -1 if moved else 0
        y_delta = -30 if moved else 0
    else:
        moved = index < 4
        delta = 1 if moved else 0
        y_delta = 30 if moved else 0
    return {
        "index": index + delta,
        "y": y + y_delta,
        "sound": "music_10" if moved else None,
        "moved": moved,
    }


def step_jump_selection(index, x, y, move_x, direction):
    """Apply one original vertical jump-list keypress.

    The source has explicit wrap branches at 0/21 and row transitions at
    7/8 and 14/15. Coordinates are deltas from the existing MovieClip state.
    """
    direction = _direction(direction)
    if type(index) is not int or not 1 <= index <= 20:
        raise ValueError("jump index must be an integer from 1 through 20")
    if any(type(v) not in (int, float) for v in (x, y, move_x)):
        raise ValueError("jump coordinates and move_x must be numeric")

    if direction == "up":
        next_index = index - 1
        if next_index == 0:
            next_index, dx, dy = 20, 2 * move_x, 150
        elif next_index in (7, 14):
            dx, dy = -move_x, 180
        else:
            dx, dy = 0, -30
    else:
        next_index = index + 1
        if next_index == 21:
            next_index, dx, dy = 1, -2 * move_x, -150
        elif next_index in (8, 15):
            dx, dy = move_x, -180
        else:
            dx, dy = 0, 30

    return {
        "index": next_index,
        "x": x + dx,
        "y": y + dy,
        "sound": "music_11",
        "moved": True,
    }
