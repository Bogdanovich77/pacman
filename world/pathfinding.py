"""
pathfinding.py -- Ghost target-tile Euclidean distance calculations.

Provides helper functions for ghost AI: distance computation and
one-tile-lookahead direction selection with correct tie-breaking.
"""

import math

from settings import Direction, DIRECTION_VECTORS, OPPOSITE_DIRECTION, NO_UPWARD_TILES


def euclidean_distance(col1: int, row1: int, col2: int, row2: int) -> float:
    """Calculate Euclidean distance between two tile positions."""
    return math.sqrt((col2 - col1) ** 2 + (row2 - row1) ** 2)


def choose_direction(
    col: int,
    row: int,
    current_dir: Direction,
    target_col: int,
    target_row: int,
    maze,
    can_use_door: bool = False,
) -> Direction:
    """
    Choose the best direction at a tile intersection using one-tile lookahead.

    Evaluates adjacent tiles (excluding reverse of current direction),
    filters out walls, and selects the direction minimizing Euclidean
    distance to target.  Tie-breaking: Up > Left > Down > Right
    (which is the natural enum order in Direction).

    Args:
        col, row: Current tile position.
        current_dir: Current Direction (cannot reverse).
        target_col, target_row: Target tile position.
        maze: Maze instance for wall checks.
        can_use_door: If True, can pass through ghost door (for eaten ghosts).

    Returns:
        Best Direction to move.
    """
    best_dir = None
    best_dist = float("inf")

    # Check directions in tie-breaking priority order: UP, LEFT, DOWN, RIGHT
    for direction in Direction:
        # Cannot reverse
        if direction == OPPOSITE_DIRECTION[current_dir]:
            continue

        # Check no-upward zones
        if direction == Direction.UP and (col, row) in NO_UPWARD_TILES:
            continue

        dx, dy = DIRECTION_VECTORS[direction]
        new_col = col + dx
        new_row = row + dy

        # Check if tile is passable
        if can_use_door:
            passable = maze.can_move_ghost(new_col, new_row)
        else:
            passable = maze.can_move(new_col, new_row)

        if not passable:
            continue

        dist = euclidean_distance(new_col, new_row, target_col, target_row)
        if dist < best_dist:
            best_dist = dist
            best_dir = direction

    return best_dir if best_dir is not None else current_dir
