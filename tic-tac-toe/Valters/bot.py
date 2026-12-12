"""Heuristic 15x15 Gomoku bot with Swap2 support."""

BOT_NAME: str = "Valters Gomoku"
BOARD_SIZE = 15
WIN_LENGTH = 5
EMPTY = "_"
CENTER = BOARD_SIZE // 2
DIRECTIONS = ((0, 1), (1, 0), (1, 1), (1, -1))

_PATTERN_SCORES = (0, 1, 6, 60, 2_000, 1_000_000)
_WIN_SCORE = 10_000_000


def _opponent(player: str) -> str:
    if player == "X":
        return "O"
    if player == "O":
        return "X"
    raise ValueError("player must be 'X' or 'O'")


def _in_bounds(row: int, col: int) -> bool:
    return 0 <= row < BOARD_SIZE and 0 <= col < BOARD_SIZE


def _would_win(board: list[list[str]], row: int, col: int, player: str) -> bool:
    for row_step, col_step in DIRECTIONS:
        count = 1
        for direction in (-1, 1):
            next_row = row + direction * row_step
            next_col = col + direction * col_step
            while (
                _in_bounds(next_row, next_col)
                and board[next_row][next_col] == player
            ):
                count += 1
                next_row += direction * row_step
                next_col += direction * col_step
        if count >= WIN_LENGTH:
            return True
    return False


def _winning_moves(board: list[list[str]], player: str) -> list[tuple[int, int]]:
    return [
        (row, col)
        for row in range(BOARD_SIZE)
        for col in range(BOARD_SIZE)
        if board[row][col] == EMPTY and _would_win(board, row, col, player)
    ]


def _candidate_moves(board: list[list[str]]) -> list[tuple[int, int]]:
    candidates = set()
    has_stones = False

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            if board[row][col] == EMPTY:
                continue
            has_stones = True
            for next_row in range(max(0, row - 2), min(BOARD_SIZE, row + 3)):
                for next_col in range(max(0, col - 2), min(BOARD_SIZE, col + 3)):
                    if board[next_row][next_col] == EMPTY:
                        candidates.add((next_row, next_col))

    if not has_stones:
        return [(CENTER, CENTER)] if board[CENTER][CENTER] == EMPTY else []
    if not candidates:
        candidates = {
            (row, col)
            for row in range(BOARD_SIZE)
            for col in range(BOARD_SIZE)
            if board[row][col] == EMPTY
        }

    return sorted(
        candidates,
        key=lambda move: (
            (move[0] - CENTER) ** 2 + (move[1] - CENTER) ** 2,
            move[0],
            move[1],
        ),
    )


def _score_move(
    board: list[list[str]], row: int, col: int, player: str
) -> int:
    """Score five-cell windows that would include a stone at (row, col)."""
    opponent = _opponent(player)
    score = 0

    for row_step, col_step in DIRECTIONS:
        for offset in range(WIN_LENGTH):
            start_row = row - offset * row_step
            start_col = col - offset * col_step
            end_row = start_row + (WIN_LENGTH - 1) * row_step
            end_col = start_col + (WIN_LENGTH - 1) * col_step
            if not (_in_bounds(start_row, start_col) and _in_bounds(end_row, end_col)):
                continue

            stones = 1
            blocked = False
            for index in range(WIN_LENGTH):
                if index == offset:
                    continue
                cell = board[start_row + index * row_step][start_col + index * col_step]
                if cell == opponent:
                    blocked = True
                    break
                if cell == player:
                    stones += 1
            if blocked:
                continue
            if stones == WIN_LENGTH:
                return _WIN_SCORE

            open_ends = 0
            for end_row, end_col in (
                (start_row - row_step, start_col - col_step),
                (end_row + row_step, end_col + col_step),
            ):
                if _in_bounds(end_row, end_col) and board[end_row][end_col] == EMPTY:
                    open_ends += 1
            score += _PATTERN_SCORES[stones] * (1 + open_ends)

    return score


def _position_score(board: list[list[str]], player: str) -> int:
    """Evaluate the board by unblocked five-cell patterns for one symbol."""
    opponent = _opponent(player)
    score = 0

    for row in range(BOARD_SIZE):
        for col in range(BOARD_SIZE):
            for row_step, col_step in DIRECTIONS:
                end_row = row + (WIN_LENGTH - 1) * row_step
                end_col = col + (WIN_LENGTH - 1) * col_step
                if not _in_bounds(end_row, end_col):
                    continue

                stones = 0
                blocked = False
                for index in range(WIN_LENGTH):
                    cell = board[row + index * row_step][col + index * col_step]
                    if cell == opponent:
                        blocked = True
                        break
                    if cell == player:
                        stones += 1
                if blocked or not stones:
                    continue

                open_ends = 0
                for end_row, end_col in (
                    (row - row_step, col - col_step),
                    (row + WIN_LENGTH * row_step, col + WIN_LENGTH * col_step),
                ):
                    if _in_bounds(end_row, end_col) and board[end_row][end_col] == EMPTY:
                        open_ends += 1
                score += _PATTERN_SCORES[stones] * (1 + open_ends)

    return score


def get_move(board: list[list[str]], player: str) -> tuple[int, int]:
    """Return a winning move, block an immediate win, or extend the best pattern."""
    opponent = _opponent(player)

    winning = _winning_moves(board, player)
    if winning:
        return winning[0]

    opponent_wins = _winning_moves(board, opponent)
    if opponent_wins:
        return opponent_wins[0]

    candidates = _candidate_moves(board)
    if not candidates:
        raise ValueError("No legal move remains.")

    best_move = candidates[0]
    best_score = float("-inf")
    for row, col in candidates:
        attack = _score_move(board, row, col, player)
        defense = _score_move(board, row, col, opponent)
        center_distance = (row - CENTER) ** 2 + (col - CENTER) ** 2
        score = attack + 1.1 * defense - center_distance
        if score > best_score:
            best_move = (row, col)
            best_score = score

    return best_move


def swap2_propose(board: list[list[str]]) -> list[tuple[int, int, str]]:
    """Offer a compact, central opening with two X stones and one O stone."""
    if any(cell != EMPTY for row in board for cell in row):
        raise ValueError("Swap2 opening requires an empty board")
    return [(7, 7, "X"), (7, 8, "O"), (8, 7, "X")]


def swap2_respond(board: list[list[str]]) -> dict:
    """Take the colour with the stronger current pattern potential."""
    x_score = _position_score(board, "X")
    o_score = _position_score(board, "O")
    return {"action": "TAKE_X" if x_score >= o_score else "TAKE_O"}


def swap2_final_choice(board: list[list[str]]) -> str:
    """Choose the colour with the stronger position after PLACE_TWO."""
    x_score = _position_score(board, "X")
    o_score = _position_score(board, "O")
    return "X" if x_score >= o_score else "O"