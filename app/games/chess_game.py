"""国际象棋（8×8 International Chess）完整 FIDE 规则（王车易位 / 吃过路兵 / 兵升变 / 将杀逼和 / 50步 / 三次重复）与四档难度 AI 引擎."""

from __future__ import annotations

import copy
import random
import time
from typing import Any

# 棋子表示：白方大写 P N B R Q K，黑方小写 p n b r q k，空为 ""
INITIAL_BOARD = [
    "r", "n", "b", "q", "k", "b", "n", "r",
    "p", "p", "p", "p", "p", "p", "p", "p",
    "",  "",  "",  "",  "",  "",  "",  "",
    "",  "",  "",  "",  "",  "",  "",  "",
    "",  "",  "",  "",  "",  "",  "",  "",
    "",  "",  "",  "",  "",  "",  "",  "",
    "P", "P", "P", "P", "P", "P", "P", "P",
    "R", "N", "B", "Q", "K", "B", "N", "R",
]

PIECE_VALUES = {
    "P": 100, "N": 320, "B": 335, "R": 500, "Q": 900, "K": 20000,
    "p": 100, "n": 320, "b": 335, "r": 500, "q": 900, "k": 20000,
}

# 白方视角位置分表（行 0 = 第 8 横线，行 7 = 第 1 横线；黑方做垂直镜像 sq ^ 56）
PST_P = (
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    12, 12, 22, 32, 32, 22, 12, 12,
     6,  6, 12, 26, 26, 12,  6,  6,
     0,  0,  2, 22, 22,  2,  0,  0,
     5, -4, -8,  0,  0, -8, -4,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
)
PST_N = (
   -50,-40,-30,-30,-30,-30,-40,-50,
   -40,-20,  0,  2,  2,  0,-20,-40,
   -30,  2, 12, 16, 16, 12,  2,-30,
   -30,  6, 16, 22, 22, 16,  6,-30,
   -30,  2, 16, 22, 22, 16,  2,-30,
   -30,  6, 12, 16, 16, 12,  6,-30,
   -40,-20,  0,  6,  6,  0,-20,-40,
   -50,-40,-30,-30,-30,-30,-40,-50,
)
PST_B = (
   -20,-10,-10,-10,-10,-10,-10,-20,
   -10,  2,  0,  0,  0,  0,  2,-10,
   -10,  4,  8, 12, 12,  8,  4,-10,
   -10,  6,  8, 12, 12,  8,  6,-10,
   -10,  2, 12, 12, 12, 12,  2,-10,
   -10, 10, 10, 10, 10, 10, 10,-10,
   -10,  6,  0,  0,  0,  0,  6,-10,
   -20,-10,-10,-10,-10,-10,-10,-20,
)
PST_R = (
     0,  0,  2,  4,  4,  2,  0,  0,
     6, 12, 12, 12, 12, 12, 12,  6,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  2,  8,  8,  2,  0,  0,
)
PST_Q = (
   -20,-10,-10, -5, -5,-10,-10,-20,
   -10,  0,  2,  0,  0,  0,  0,-10,
   -10,  2,  6,  6,  6,  6,  0,-10,
    -5,  0,  6,  6,  6,  6,  0, -5,
     0,  0,  6,  6,  6,  6,  0, -5,
   -10,  5,  6,  6,  6,  6,  0,-10,
   -10,  0,  5,  0,  0,  0,  0,-10,
   -20,-10,-10, -5, -5,-10,-10,-20,
)
PST_K_MG = (
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -30,-40,-40,-50,-50,-40,-40,-30,
   -20,-30,-30,-40,-40,-30,-30,-20,
   -10,-20,-20,-20,-20,-20,-20,-10,
    18, 18,  0,  0,  0,  0, 18, 18,
    20, 32, 12,  0,  0, 12, 32, 20,
)
PST_K_EG = (
   -50,-30,-20,-20,-20,-20,-30,-50,
   -30,-15,  0,  0,  0,  0,-15,-30,
   -20,  0, 15, 22, 22, 15,  0,-20,
   -20,  0, 22, 30, 30, 22,  0,-20,
   -20,  0, 22, 30, 30, 22,  0,-20,
   -20,  0, 15, 22, 22, 15,  0,-20,
   -30,-15,  0,  0,  0,  0,-15,-30,
   -50,-30,-20,-20,-20,-20,-30,-50,
)

PST_MAP = {
    "P": PST_P, "N": PST_N, "B": PST_B, "R": PST_R, "Q": PST_Q,
}

# 精选经典开局库（UCI 序列 -> 推荐应手列表）
OPENING_BOOK: dict[tuple[str, ...], list[str]] = {
    (): ["e2e4", "d2d4", "c2c4", "g1f3"],
    ("e2e4",): ["e7e5", "c7c5", "e7e6", "c7c6"],
    ("d2d4",): ["d7d5", "g8f6", "e7e6"],
    ("c2c4",): ["e7e5", "g8f6", "c7c5"],
    ("g1f3",): ["d7d5", "g8f6", "c7c5"],
    ("e2e4", "e7e5"): ["g1f3", "f1c4", "b1c3"],
    ("e2e4", "e7e5", "g1f3"): ["b8c6", "g8f6"],
    ("e2e4", "e7e5", "g1f3", "b8c6"): ["f1b5", "f1c4", "d2d4"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5"): ["a7a6", "g8f6"],
    ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4"): ["f8c5", "g8f6"],
    ("e2e4", "c7c5"): ["g1f3", "b1c3"],
    ("e2e4", "c7c5", "g1f3"): ["d7d6", "b8c6", "e7e6"],
    ("e2e4", "c7c5", "g1f3", "d7d6"): ["d2d4"],
    ("e2e4", "e7e6"): ["d2d4"],
    ("e2e4", "e7e6", "d2d4"): ["d7d5"],
    ("e2e4", "c7c6"): ["d2d4"],
    ("e2e4", "c7c6", "d2d4"): ["d7d5"],
    ("d2d4", "d7d5"): ["c2c4", "g1f3", "c1f4"],
    ("d2d4", "d7d5", "c2c4"): ["e7e6", "c7c6"],
    ("d2d4", "g8f6"): ["c2c4", "g1f3", "c1f4"],
    ("d2d4", "g8f6", "c2c4"): ["e7e6", "g7g6"],
}

KNIGHT_OFFSETS = ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1))
KING_OFFSETS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
ORTHO_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAG_DIRS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
ALL_DIRS = ORTHO_DIRS + DIAG_DIRS

# 预生成每格马/王跳点表
KNIGHT_MOVES: tuple[tuple[int, ...], ...] = tuple(
    tuple(
        (r + dr) * 8 + (c + dc)
        for dr, dc in KNIGHT_OFFSETS
        if 0 <= r + dr < 8 and 0 <= c + dc < 8
    )
    for r in range(8)
    for c in range(8)
)
KING_MOVES: tuple[tuple[int, ...], ...] = tuple(
    tuple(
        (r + dr) * 8 + (c + dc)
        for dr, dc in KING_OFFSETS
        if 0 <= r + dr < 8 and 0 <= c + dc < 8
    )
    for r in range(8)
    for c in range(8)
)

# Zobrist 哈希
_rng = random.Random(9012345)
_PIECES_ALL = ("P", "N", "B", "R", "Q", "K", "p", "n", "b", "r", "q", "k")
Z_PIECE: dict[str, tuple[int, ...]] = {
    p: tuple(_rng.getrandbits(64) for _ in range(64)) for p in _PIECES_ALL
}
Z_SIDE = _rng.getrandbits(64)
Z_CASTLE = {ch: _rng.getrandbits(64) for ch in ("K", "Q", "k", "q")}
Z_EP = tuple(_rng.getrandbits(64) for _ in range(64))


def _is_white(piece: str) -> bool:
    return bool(piece) and piece.isupper()


def _sq_name(sq: int) -> str:
    r, c = divmod(sq, 8)
    return f"{chr(ord('a') + c)}{8 - r}"


def _name_sq(name: str) -> int:
    c = ord(name[0].lower()) - ord("a")
    r = 8 - int(name[1])
    return r * 8 + c


def _is_square_attacked(board: list[str], sq: int, by_white: bool) -> bool:
    r, c = divmod(sq, 8)
    # 兵攻击
    if by_white:
        pr = r + 1
        if pr < 8:
            if c > 0 and board[pr * 8 + c - 1] == "P":
                return True
            if c < 7 and board[pr * 8 + c + 1] == "P":
                return True
        enemy_n, enemy_k, enemy_r, enemy_b, enemy_q = "N", "K", "R", "B", "Q"
    else:
        pr = r - 1
        if pr >= 0:
            if c > 0 and board[pr * 8 + c - 1] == "p":
                return True
            if c < 7 and board[pr * 8 + c + 1] == "p":
                return True
        enemy_n, enemy_k, enemy_r, enemy_b, enemy_q = "n", "k", "r", "b", "q"

    for nsq in KNIGHT_MOVES[sq]:
        if board[nsq] == enemy_n:
            return True
    for ksq in KING_MOVES[sq]:
        if board[ksq] == enemy_k:
            return True

    for dr, dc in ORTHO_DIRS:
        nr, nc = r + dr, c + dc
        while 0 <= nr < 8 and 0 <= nc < 8:
            p = board[nr * 8 + nc]
            if p:
                if p == enemy_r or p == enemy_q:
                    return True
                break
            nr += dr
            nc += dc

    for dr, dc in DIAG_DIRS:
        nr, nc = r + dr, c + dc
        while 0 <= nr < 8 and 0 <= nc < 8:
            p = board[nr * 8 + nc]
            if p:
                if p == enemy_b or p == enemy_q:
                    return True
                break
            nr += dr
            nc += dc
    return False


def _find_king(board: list[str], white: bool) -> int:
    target = "K" if white else "k"
    for i, p in enumerate(board):
        if p == target:
            return i
    return -1


# 走法编码为元组: (from_sq, to_sq, promo_piece_upper_or_empty, flags)
# flags: "" | "ep" | "castle_k" | "castle_q" | "double"
def _gen_pseudo_moves(
    board: list[str],
    white: bool,
    castling: str,
    ep: int | None,
    captures_only: bool = False,
) -> list[tuple[int, int, str, str]]:
    moves: list[tuple[int, int, str, str]] = []
    for sq, p in enumerate(board):
        if not p or (_is_white(p) != white):
            continue
        r, c = divmod(sq, 8)
        pt = p.upper()

        if pt == "P":
            step = -1 if white else 1
            start_r = 6 if white else 1
            promo_r = 0 if white else 7
            nr = r + step
            if 0 <= nr < 8:
                # 直进（静走）
                if not captures_only:
                    fwd = nr * 8 + c
                    if not board[fwd]:
                        if nr == promo_r:
                            for pr in ("Q", "R", "B", "N"):
                                moves.append((sq, fwd, pr, ""))
                        else:
                            moves.append((sq, fwd, "", ""))
                            if r == start_r:
                                fwd2 = (r + 2 * step) * 8 + c
                                if not board[fwd2]:
                                    moves.append((sq, fwd2, "", "double"))
                # 斜吃与吃过路兵
                for dc in (-1, 1):
                    nc = c + dc
                    if 0 <= nc < 8:
                        tsq = nr * 8 + nc
                        tp = board[tsq]
                        if tp and (_is_white(tp) != white):
                            if nr == promo_r:
                                for pr in ("Q", "R", "B", "N"):
                                    moves.append((sq, tsq, pr, ""))
                            else:
                                moves.append((sq, tsq, "", ""))
                        elif ep is not None and tsq == ep:
                            moves.append((sq, tsq, "", "ep"))

        elif pt == "N":
            for tsq in KNIGHT_MOVES[sq]:
                tp = board[tsq]
                if tp:
                    if _is_white(tp) != white:
                        moves.append((sq, tsq, "", ""))
                elif not captures_only:
                    moves.append((sq, tsq, "", ""))

        elif pt == "K":
            for tsq in KING_MOVES[sq]:
                tp = board[tsq]
                if tp:
                    if _is_white(tp) != white:
                        moves.append((sq, tsq, "", ""))
                elif not captures_only:
                    moves.append((sq, tsq, "", ""))

            # 王车易位
            if not captures_only:
                if white and sq == 60:
                    if (
                        "K" in castling
                        and board[61] == ""
                        and board[62] == ""
                        and board[63] == "R"
                        and not _is_square_attacked(board, 60, False)
                        and not _is_square_attacked(board, 61, False)
                        and not _is_square_attacked(board, 62, False)
                    ):
                        moves.append((60, 62, "", "castle_k"))
                    if (
                        "Q" in castling
                        and board[59] == ""
                        and board[58] == ""
                        and board[57] == ""
                        and board[56] == "R"
                        and not _is_square_attacked(board, 60, False)
                        and not _is_square_attacked(board, 59, False)
                        and not _is_square_attacked(board, 58, False)
                    ):
                        moves.append((60, 58, "", "castle_q"))
                elif (not white) and sq == 4:
                    if (
                        "k" in castling
                        and board[5] == ""
                        and board[6] == ""
                        and board[7] == "r"
                        and not _is_square_attacked(board, 4, True)
                        and not _is_square_attacked(board, 5, True)
                        and not _is_square_attacked(board, 6, True)
                    ):
                        moves.append((4, 6, "", "castle_k"))
                    if (
                        "q" in castling
                        and board[3] == ""
                        and board[2] == ""
                        and board[1] == ""
                        and board[0] == "r"
                        and not _is_square_attacked(board, 4, True)
                        and not _is_square_attacked(board, 3, True)
                        and not _is_square_attacked(board, 2, True)
                    ):
                        moves.append((4, 2, "", "castle_q"))

        else:
            dirs = ORTHO_DIRS if pt == "R" else (DIAG_DIRS if pt == "B" else ALL_DIRS)
            for dr, dc in dirs:
                nr, nc = r + dr, c + dc
                while 0 <= nr < 8 and 0 <= nc < 8:
                    tsq = nr * 8 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_white(tp) != white:
                            moves.append((sq, tsq, "", ""))
                        break
                    if not captures_only:
                        moves.append((sq, tsq, "", ""))
                    nr += dr
                    nc += dc

    return moves


def _make_move(
    board: list[str],
    mv: tuple[int, int, str, str],
    white: bool,
    castling: str,
    ep: int | None,
) -> tuple[str, str, int | None, str, int | None]:
    """原地执行走法，返回 (moved_piece, captured_piece, ep_cap_sq, old_castling, old_ep) 供快速回退."""
    f_sq, t_sq, promo, flag = mv
    moved = board[f_sq]
    captured = board[t_sq]
    ep_cap_sq: int | None = None

    board[f_sq] = ""
    if promo:
        board[t_sq] = promo if white else promo.lower()
    else:
        board[t_sq] = moved

    if flag == "ep":
        ep_cap_sq = t_sq + 8 if white else t_sq - 8
        captured = board[ep_cap_sq]
        board[ep_cap_sq] = ""
    elif flag == "castle_k":
        if white:
            board[63] = ""
            board[61] = "R"
        else:
            board[7] = ""
            board[5] = "r"
    elif flag == "castle_q":
        if white:
            board[56] = ""
            board[59] = "R"
        else:
            board[0] = ""
            board[3] = "r"

    # 更新易位权
    new_castling = castling
    if new_castling:
        if moved == "K":
            new_castling = new_castling.replace("K", "").replace("Q", "")
        elif moved == "k":
            new_castling = new_castling.replace("k", "").replace("q", "")
        if f_sq == 63 or t_sq == 63:
            new_castling = new_castling.replace("K", "")
        if f_sq == 56 or t_sq == 56:
            new_castling = new_castling.replace("Q", "")
        if f_sq == 7 or t_sq == 7:
            new_castling = new_castling.replace("k", "")
        if f_sq == 0 or t_sq == 0:
            new_castling = new_castling.replace("q", "")

    new_ep = (f_sq + t_sq) // 2 if flag == "double" else None
    return moved, captured, ep_cap_sq, new_castling, new_ep


def _unmake_move(
    board: list[str],
    mv: tuple[int, int, str, str],
    white: bool,
    moved: str,
    captured: str,
    ep_cap_sq: int | None,
) -> None:
    f_sq, t_sq, _promo, flag = mv
    board[f_sq] = moved
    if flag == "ep":
        board[t_sq] = ""
        if ep_cap_sq is not None:
            board[ep_cap_sq] = captured
    else:
        board[t_sq] = captured
        if flag == "castle_k":
            if white:
                board[61] = ""
                board[63] = "R"
            else:
                board[5] = ""
                board[7] = "r"
        elif flag == "castle_q":
            if white:
                board[59] = ""
                board[56] = "R"
            else:
                board[3] = ""
                board[0] = "r"


def _gen_legal_moves(
    board: list[str],
    white: bool,
    castling: str,
    ep: int | None,
    captures_only: bool = False,
) -> list[tuple[int, int, str, str]]:
    legal: list[tuple[int, int, str, str]] = []
    for mv in _gen_pseudo_moves(board, white, castling, ep, captures_only=captures_only):
        moved, cap, ep_sq, _nc, _nep = _make_move(board, mv, white, castling, ep)
        ksq = _find_king(board, white)
        ok = ksq >= 0 and not _is_square_attacked(board, ksq, not white)
        _unmake_move(board, mv, white, moved, cap, ep_sq)
        if ok:
            legal.append(mv)
    return legal


def _compute_zobrist(board: list[str], white: bool, castling: str, ep: int | None) -> int:
    h = 0 if white else Z_SIDE
    for sq, p in enumerate(board):
        if p:
            h ^= Z_PIECE[p][sq]
    for ch in castling:
        h ^= Z_CASTLE[ch]
    if ep is not None:
        h ^= Z_EP[ep]
    return h


def _evaluate(board: list[str], white_to_move: bool) -> int:
    """站在当前行棋方视角评估局面（单位：厘兵 centipawn）."""
    score = 0
    w_bishops = 0
    b_bishops = 0
    non_pawn_mat = 0
    wk_sq = -1
    bk_sq = -1

    for sq, p in enumerate(board):
        if not p:
            continue
        if p == "K":
            wk_sq = sq
            score += 20000
        elif p == "k":
            bk_sq = sq
            score -= 20000
        elif p.isupper():
            val = PIECE_VALUES[p]
            score += val + PST_MAP[p][sq]
            if p != "P":
                non_pawn_mat += val
                if p == "B":
                    w_bishops += 1
        else:
            up = p.upper()
            val = PIECE_VALUES[p]
            score -= val + PST_MAP[up][sq ^ 56]
            if up != "P":
                non_pawn_mat += val
                if up == "B":
                    b_bishops += 1

    # 残局王活性切换
    endgame = non_pawn_mat <= 2600
    kpst = PST_K_EG if endgame else PST_K_MG
    if wk_sq >= 0:
        score += kpst[wk_sq]
    if bk_sq >= 0:
        score -= kpst[bk_sq ^ 56]

    if w_bishops >= 2:
        score += 32
    if b_bishops >= 2:
        score -= 32

    return score if white_to_move else -score


def _is_insufficient_material(board: list[str]) -> bool:
    pieces = [(sq, p) for sq, p in enumerate(board) if p and p.upper() != "K"]
    if not pieces:
        return True
    if len(pieces) == 1 and pieces[0][1].upper() in ("N", "B"):
        return True
    if len(pieces) == 2 and all(p.upper() == "B" for _, p in pieces):
        sq0, p0 = pieces[0]
        sq1, p1 = pieces[1]
        if _is_white(p0) != _is_white(p1):
            c0 = ((sq0 // 8) + (sq0 % 8)) % 2
            c1 = ((sq1 // 8) + (sq1 % 8)) % 2
            if c0 == c1:
                return True
    return False


class ChessGame:
    """国际象棋对局状态机与多难度 AI."""

    game_id = "chess"
    name = "国际象棋"

    def __init__(self, player_side: str = "white", difficulty: str = "medium") -> None:
        self.board: list[str] = list(INITIAL_BOARD)
        self.white_turn: bool = True
        self.player_white: bool = player_side == "white"
        self.difficulty: str = difficulty
        self.castling: str = "KQkq"
        self.ep: int | None = None
        self.halfmove: int = 0
        self.winner: str | None = None  # "white" | "black" | "draw" | None
        self.end_reason: str = ""
        self.last_move: dict[str, Any] | None = None
        self.uci_history: list[str] = []
        self.move_history: list[dict[str, Any]] = []
        self.captured: dict[str, list[str]] = {"white": [], "black": []}
        self.position_counts: dict[str, int] = {self._pos_key(): 1}
        self._snapshots: list[dict[str, Any]] = []

    def _pos_key(self) -> str:
        return "".join(p or "." for p in self.board) + ("w" if self.white_turn else "b") + self.castling + str(self.ep)

    def _side_name(self, white: bool) -> str:
        return "white" if white else "black"

    def _save_snapshot(self) -> None:
        self._snapshots.append(
            {
                "board": list(self.board),
                "white_turn": self.white_turn,
                "castling": self.castling,
                "ep": self.ep,
                "halfmove": self.halfmove,
                "winner": self.winner,
                "end_reason": self.end_reason,
                "last_move": copy.deepcopy(self.last_move),
                "uci_history": list(self.uci_history),
                "move_history": copy.deepcopy(self.move_history),
                "captured": copy.deepcopy(self.captured),
                "position_counts": dict(self.position_counts),
            }
        )

    def can_undo(self) -> bool:
        return len(self._snapshots) > 0

    def undo_one(self) -> bool:
        if not self._snapshots:
            return False
        snap = self._snapshots.pop()
        self.board = snap["board"]
        self.white_turn = snap["white_turn"]
        self.castling = snap["castling"]
        self.ep = snap["ep"]
        self.halfmove = snap["halfmove"]
        self.winner = snap["winner"]
        self.end_reason = snap["end_reason"]
        self.last_move = snap["last_move"]
        self.uci_history = snap["uci_history"]
        self.move_history = snap["move_history"]
        self.captured = snap["captured"]
        self.position_counts = snap["position_counts"]
        return True

    def is_game_over(self) -> bool:
        return self.winner is not None

    def is_ai_turn(self) -> bool:
        return not self.is_game_over() and (self.white_turn != self.player_white)

    def in_check(self, white: bool | None = None) -> bool:
        side = self.white_turn if white is None else white
        ksq = _find_king(self.board, side)
        return ksq >= 0 and _is_square_attacked(self.board, ksq, not side)

    def _format_notation(self, mv: tuple[int, int, str, str], moved: str, captured: str, check_suffix: str) -> str:
        f_sq, t_sq, promo, flag = mv
        if flag == "castle_k":
            return "O-O" + check_suffix
        if flag == "castle_q":
            return "O-O-O" + check_suffix
        pt = moved.upper()
        prefix = "" if pt == "P" else pt
        cap_sym = "×" if captured else "→"
        if pt == "P" and captured:
            prefix = _sq_name(f_sq)[0]
        body = f"{prefix}{_sq_name(f_sq)}{cap_sym}{_sq_name(t_sq)}" if not captured or pt != "P" else f"{_sq_name(f_sq)}×{_sq_name(t_sq)}"
        if promo:
            body += f"={promo}"
        return body + check_suffix

    def apply_move(self, move: dict[str, Any]) -> dict[str, Any]:
        if self.is_game_over():
            raise ValueError("对局已结束")

        fr = int(move.get("fr", -1))
        fc = int(move.get("fc", -1))
        tr = int(move.get("tr", -1))
        tc = int(move.get("tc", -1))
        promo_req = str(move.get("promotion") or "").upper()
        if not (0 <= fr < 8 and 0 <= fc < 8 and 0 <= tr < 8 and 0 <= tc < 8):
            raise ValueError("走子坐标越界")
        f_sq = fr * 8 + fc
        t_sq = tr * 8 + tc

        legal = _gen_legal_moves(self.board, self.white_turn, self.castling, self.ep)
        matched = [m for m in legal if m[0] == f_sq and m[1] == t_sq]
        if not matched:
            raise ValueError("不符合国际象棋走法规则")

        if any(m[2] for m in matched):
            want = promo_req if promo_req in ("Q", "R", "B", "N") else "Q"
            chosen = next((m for m in matched if m[2] == want), matched[0])
        else:
            chosen = matched[0]

        self._save_snapshot()
        side_white = self.white_turn
        side_name = self._side_name(side_white)
        moved, captured, _ep_sq, new_castling, new_ep = _make_move(
            self.board, chosen, side_white, self.castling, self.ep
        )
        self.castling = new_castling
        self.ep = new_ep
        if moved.upper() == "P" or captured:
            self.halfmove = 0
        else:
            self.halfmove += 1

        if captured:
            self.captured[side_name].append(captured)

        self.white_turn = not side_white
        uci = _sq_name(chosen[0]) + _sq_name(chosen[1]) + (chosen[2].lower() if chosen[2] else "")
        self.uci_history.append(uci)

        pkey = self._pos_key()
        self.position_counts[pkey] = self.position_counts.get(pkey, 0) + 1

        next_legal = _gen_legal_moves(self.board, self.white_turn, self.castling, self.ep)
        opp_in_check = self.in_check(self.white_turn)

        check_suffix = ""
        event = "capture" if captured else "move"
        if not next_legal:
            if opp_in_check:
                self.winner = side_name
                self.end_reason = "将杀"
                check_suffix = "#"
                event = "win"
            else:
                self.winner = "draw"
                self.end_reason = "逼和（无子可动）"
                event = "draw"
        elif _is_insufficient_material(self.board):
            self.winner = "draw"
            self.end_reason = "子力不足和棋"
            event = "draw"
        elif self.halfmove >= 100:
            self.winner = "draw"
            self.end_reason = "50 回合无吃子/动兵和棋"
            event = "draw"
        elif self.position_counts[pkey] >= 3:
            self.winner = "draw"
            self.end_reason = "三次重复局面和棋"
            event = "draw"
        elif opp_in_check:
            check_suffix = "+"
            event = "check"

        notation = self._format_notation(chosen, moved, captured, check_suffix)
        self.last_move = {
            "fr": fr,
            "fc": fc,
            "tr": tr,
            "tc": tc,
            "promotion": chosen[2],
        }
        self.move_history.append(
            {
                "ply": len(self.move_history) + 1,
                "side": side_name,
                "notation": notation,
                "uci": uci,
            }
        )
        return {"notation": notation, "event": event, "captured": bool(captured), "check": opp_in_check}

    def resign(self, side: str) -> None:
        if not self.is_game_over():
            self.winner = "black" if side == "white" else "white"
            self.end_reason = "认输"

    def choose_move(self, white: bool, difficulty: str | None = None) -> dict[str, Any]:
        diff = difficulty or self.difficulty
        legal = _gen_legal_moves(self.board, white, self.castling, self.ep)
        if not legal:
            raise ValueError("无合法着法")

        # 中级以上使用精选开局库（避免千篇一律）
        if diff != "easy" and len(self.uci_history) <= 6:
            book_moves = OPENING_BOOK.get(tuple(self.uci_history))
            if book_moves:
                legal_by_uci = {
                    (_sq_name(m[0]) + _sq_name(m[1]) + m[2].lower()): m
                    for m in legal
                }
                valid_book = [legal_by_uci[u] for u in book_moves if u in legal_by_uci]
                if valid_book:
                    chosen = random.choice(valid_book)
                    return self._mv_to_dict(chosen)

        if diff == "easy":
            # 入门：1 层估值 + 随机扰动（会吃明显白送的子，但给玩家充足战术机会）
            scored: list[tuple[int, tuple[int, int, str, str]]] = []
            board = list(self.board)
            for mv in legal:
                moved, cap, ep_sq, _nc, _nep = _make_move(board, mv, white, self.castling, self.ep)
                val = -_evaluate(board, not white) + random.randint(-95, 95)
                _unmake_move(board, mv, white, moved, cap, ep_sq)
                scored.append((val, mv))
            scored.sort(key=lambda x: x[0], reverse=True)
            top = scored[: min(4, len(scored))]
            chosen = random.choices([m for _, m in top], weights=[5, 3, 2, 1][: len(top)], k=1)[0]
            return self._mv_to_dict(chosen)

        if diff == "medium":
            mv = self._search_best(white, max_depth=2, time_limit=0.35, use_quiesce=True)
            return self._mv_to_dict(mv)
        if diff == "hard":
            mv = self._search_best(white, max_depth=3, time_limit=1.05, use_quiesce=True)
            return self._mv_to_dict(mv)
        mv = self._search_best(white, max_depth=5, time_limit=2.2, use_quiesce=True)
        return self._mv_to_dict(mv)

    @staticmethod
    def _mv_to_dict(mv: tuple[int, int, str, str]) -> dict[str, Any]:
        fr, fc = divmod(mv[0], 8)
        tr, tc = divmod(mv[1], 8)
        return {"fr": fr, "fc": fc, "tr": tr, "tc": tc, "promotion": mv[2] or "Q"}

    def _search_best(
        self,
        root_white: bool,
        max_depth: int,
        time_limit: float,
        use_quiesce: bool,
    ) -> tuple[int, int, str, str]:
        board = list(self.board)
        deadline = time.perf_counter() + time_limit
        tt: dict[int, tuple[int, int, int, tuple[int, int, str, str] | None]] = {}
        killers: dict[int, list[tuple[int, int, str, str]]] = {}

        legal_root = _gen_legal_moves(board, root_white, self.castling, self.ep)
        best_move = legal_root[0]

        class _Timeout(Exception):
            pass

        nodes = 0

        def order_moves(
            moves: list[tuple[int, int, str, str]],
            tt_mv: tuple[int, int, str, str] | None,
            ply: int,
        ) -> list[tuple[int, int, str, str]]:
            k_list = killers.get(ply, ())

            def score_mv(m: tuple[int, int, str, str]) -> int:
                if m == tt_mv:
                    return 1_000_000
                sc = 0
                tp = board[m[1]]
                if tp:
                    # MVV-LVA：优先用小兵/轻子吃对方大子
                    sc += 100_000 + PIECE_VALUES[tp] * 10 - PIECE_VALUES[board[m[0]]]
                elif m[3] == "ep":
                    sc += 100_500
                if m[2]:
                    sc += 80_000 + PIECE_VALUES[m[2]] * 10
                if m in k_list:
                    sc += 40_000
                if m[3] in ("castle_k", "castle_q"):
                    sc += 10_000
                return sc

            moves.sort(key=score_mv, reverse=True)
            return moves

        def quiesce(alpha: int, beta: int, white: bool, castling: str, ep: int | None, qply: int) -> int:
            nonlocal nodes
            nodes += 1
            if (nodes & 127) == 0 and time.perf_counter() >= deadline:
                raise _Timeout()

            stand_pat = _evaluate(board, white)
            if stand_pat >= beta:
                return beta
            if stand_pat > alpha:
                alpha = stand_pat
            if qply >= 4:
                return alpha

            caps = _gen_legal_moves(board, white, castling, ep, captures_only=True)
            order_moves(caps, None, 99)
            for mv in caps:
                moved, cap, ep_sq, nc, nep = _make_move(board, mv, white, castling, ep)
                val = -quiesce(-beta, -alpha, not white, nc, nep, qply + 1)
                _unmake_move(board, mv, white, moved, cap, ep_sq)
                if val >= beta:
                    return beta
                if val > alpha:
                    alpha = val
            return alpha

        def negamax(
            depth: int,
            alpha: int,
            beta: int,
            white: bool,
            castling: str,
            ep: int | None,
            ply: int,
        ) -> tuple[int, tuple[int, int, str, str] | None]:
            nonlocal nodes
            nodes += 1
            if (nodes & 127) == 0 and time.perf_counter() >= deadline:
                raise _Timeout()

            alpha_orig = alpha
            h = _compute_zobrist(board, white, castling, ep)
            tt_mv: tuple[int, int, str, str] | None = None
            entry = tt.get(h)
            if entry is not None:
                td, tf, tv, tm = entry
                tt_mv = tm
                if td >= depth and ply > 0:
                    if tf == 0:
                        return tv, tm
                    if tf == 1:
                        alpha = max(alpha, tv)
                    elif tf == 2:
                        beta = min(beta, tv)
                    if alpha >= beta:
                        return tv, tm

            legal = _gen_legal_moves(board, white, castling, ep)
            if not legal:
                ksq = _find_king(board, white)
                if ksq >= 0 and _is_square_attacked(board, ksq, not white):
                    return -50_000 + ply * 100, None
                return 0, None

            if depth <= 0:
                if use_quiesce:
                    return quiesce(alpha, beta, white, castling, ep, 0), None
                return _evaluate(board, white), None

            order_moves(legal, tt_mv, ply)
            best_val = -100_000
            local_best = legal[0]

            for mv in legal:
                moved, cap, ep_sq, nc, nep = _make_move(board, mv, white, castling, ep)
                val, _ = negamax(depth - 1, -beta, -alpha, not white, nc, nep, ply + 1)
                val = -val
                _unmake_move(board, mv, white, moved, cap, ep_sq)

                if val > best_val:
                    best_val = val
                    local_best = mv
                if best_val > alpha:
                    alpha = best_val
                if alpha >= beta:
                    if not cap:
                        kl = killers.setdefault(ply, [])
                        if mv not in kl:
                            kl.insert(0, mv)
                            if len(kl) > 2:
                                kl.pop()
                    break

            flag = 0
            if best_val <= alpha_orig:
                flag = 2
            elif best_val >= beta:
                flag = 1
            if len(tt) < 80_000:
                tt[h] = (depth, flag, best_val, local_best)
            return best_val, local_best

        for d in range(1, max_depth + 1):
            try:
                val, mv = negamax(d, -100_000, 100_000, root_white, self.castling, self.ep, 0)
                if mv is not None:
                    best_move = mv
                if val >= 40_000:
                    break
            except _Timeout:
                break

        return best_move

    def get_legal_moves_map(self) -> dict[str, list[dict[str, Any]]]:
        """按起点 'r,c' 汇总当前合法走法（供前端直接高亮可落格与判断升变）."""
        if self.is_game_over():
            return {}
        res: dict[str, list[dict[str, Any]]] = {}
        seen_pair: set[tuple[int, int]] = set()
        for mv in _gen_legal_moves(self.board, self.white_turn, self.castling, self.ep):
            f_sq, t_sq, promo, flag = mv
            if (f_sq, t_sq) in seen_pair:
                continue
            seen_pair.add((f_sq, t_sq))
            fr, fc = divmod(f_sq, 8)
            tr, tc = divmod(t_sq, 8)
            key = f"{fr},{fc}"
            res.setdefault(key, []).append(
                {
                    "tr": tr,
                    "tc": tc,
                    "promo": bool(promo),
                    "capture": bool(self.board[t_sq]) or flag == "ep",
                    "castle": flag in ("castle_k", "castle_q"),
                }
            )
        return res

    def get_state(self) -> dict[str, Any]:
        grid = [self.board[r * 8 : (r + 1) * 8] for r in range(8)]
        king_in_check = None
        if self.in_check(self.white_turn):
            ksq = _find_king(self.board, self.white_turn)
            if ksq >= 0:
                king_in_check = list(divmod(ksq, 8))
        return {
            "game": self.game_id,
            "name": self.name,
            "rows": 8,
            "cols": 8,
            "board": grid,
            "turn": self._side_name(self.white_turn),
            "player_side": self._side_name(self.player_white),
            "ai_side": self._side_name(not self.player_white),
            "difficulty": self.difficulty,
            "in_check": king_in_check is not None,
            "check_square": king_in_check,
            "captured": copy.deepcopy(self.captured),
            "winner": self.winner,
            "end_reason": self.end_reason,
            "last_move": self.last_move,
            "legal_moves": self.get_legal_moves_map(),
            "move_count": len(self.move_history),
            "history": self.move_history[-40:],
            "can_undo": self.can_undo(),
            "ai_turn": self.is_ai_turn(),
        }
