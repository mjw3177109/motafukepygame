"""Source-pinned normal keyboard gate from original Button 856 handlers."""

NORMAL_MOVE_FLAGS = (
    "Now_key_flag",
    "Display_list",
    "Display_jump",
    "Display_text",
)


def allows_normal_move(flags):
    """Exact four-flag gate; missing, bool, and non-integer values fail closed."""
    if type(flags) is not dict:
        return False
    if any(type(flags.get(name)) is not int for name in NORMAL_MOVE_FLAGS):
        return False
    return (
        flags["Now_key_flag"] == 1
        and flags["Display_list"] == 0
        and flags["Display_jump"] == 0
        and flags["Display_text"] == 0
    )
