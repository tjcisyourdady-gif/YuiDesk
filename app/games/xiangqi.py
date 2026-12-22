"""中国象棋（9×10 Xiangqi）完整规则（飞将 / 蹩马腿 / 塞象眼 / 隔山打炮 / 过河兵 / 困毙判负 / 中文记谱）与四档难度 AI 引擎."""

from __future__ import annotations

import copy
import random
import time
from typing import Any

ROWS = 10
COLS = 9

# 红方大写（下方，行 5..9）：R车 H马 E相 A仕 K帅 C炮 P兵
# 黑方小写（上方，行 0..4）：r车 h马 e象 a士 k将 c炮 p卒
INITIAL_BOARD = [
    "r", "h", "e", "a", "k", "a", "e", "h", "r",
    "",  "",  "",  "",  "",  "",  "",  "",  "",
    "",  "c", "",  "",  "",  "",  "",  "c", "",
    "p", "",  "p", "",  "p", "",  "p", "",  "p",
    "",  "",  "",  "",  "",  "",  "",  "",  "",
    "",  "",  "",  "",  "",  "",  "",  "",  "",
    "P", "",  "P", "",  "P", "",  "P", "",  "P",
    "",  "C", "",  "",  "",  "",  "",  "C", "",
    "",  "",  "",  "",  "",  "",  "",  "",  "",
    "R", "H", "E", "A", "K", "A", "E", "H", "R",
]

PIECE_CN = {
    "K": "帥", "A": "仕", "E": "相", "H": "馬", "R": "車", "C": "炮", "P": "兵",
    "k": "將", "a": "士", "e": "象", "h": "馬", "r": "車", "c": "砲", "p": "卒",
}

PIECE_VALUES = {
    "K": 20000, "R": 1000, "C": 490, "H": 450, "A": 200, "E": 200, "P": 100,
    "k": 20000, "r": 1000, "c": 490, "h": 450, "a": 200, "e": 200, "p": 100,
}

# 红方视角 10×9 位置分表（黑方通过 (9-r)*9 + c 垂直镜像）
PST_R = (
    14, 14, 12, 18, 16, 18, 12, 14, 14,
    16, 20, 18, 24, 26, 24, 18, 20, 16,
    12, 12, 12, 18, 18, 18, 12, 12, 12,
    12, 18, 16, 22, 22, 22, 16, 18, 12,
    12, 14, 12, 18, 18, 18, 12, 14, 12,
    12, 16, 14, 20, 20, 20, 14, 16, 12,
     6, 10,  8, 14, 14, 14,  8, 10,  6,
     4,  8,  6, 14, 12, 14,  6,  8,  4,
     8,  4,  8, 16,  8, 16,  8,  4,  8,
    -2, 10,  6, 14, 12, 14,  6, 10, -2,
)
PST_H = (
     4,  8, 16, 12,  4, 12, 16,  8,  4,
     4, 10, 28, 16,  8, 16, 28, 10,  4,
    12, 14, 16, 20, 18, 20, 16, 14, 12,
     8, 24, 18, 24, 20, 24, 18, 24,  8,
     6, 16, 14, 18, 16, 18, 14, 16,  6,
     4, 12, 16, 14, 12, 14, 16, 12,  4,
     2,  6,  8,  6, 10,  6,  8,  6,  2,
     4,  2,  8,  8,  4,  8,  8,  2,  4,
     0,  2,  4,  4, -2,  4,  4,  2,  0,
     0, -4,  0,  0,  0,  0,  0, -4,  0,
)
PST_C = (
     6,  4,  0,-10,-12,-10,  0,  4,  6,
     2,  2,  0, -4,-14, -4,  0,  2,  2,
     2,  2,  0,-10, -8,-10,  0,  2,  2,
     0,  0, -2,  4, 10,  4, -2,  0,  0,
     0,  0,  0,  2,  8,  2,  0,  0,  0,
    -2,  0,  4,  2,  6,  2,  4,  0, -2,
     0,  0,  0,  2,  4,  2,  0,  0,  0,
     4,  0,  8,  6, 22,  6,  8,  0,  4,
     0,  2,  4,  6,  6,  6,  4,  2,  0,
     0,  0,  2,  6,  6,  6,  2,  0,  0,
)
PST_P = (
     0,  3,  6,  9, 12,  9,  6,  3,  0,
    18, 36, 56, 80,105, 80, 56, 36, 18,
    14, 26, 42, 60, 80, 60, 42, 26, 14,
    10, 20, 30, 38, 44, 38, 30, 20, 10,
     6, 14, 20, 22, 26, 22, 20, 14,  6,
     2,  0,  8,  0,  8,  0,  8,  0,  2,
     0,  0, -2,  0,  4,  0, -2,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
)
PST_A = (
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0, 18,  0, 18,  0,  0,  0,
     0,  0,  0,  0, 24,  0,  0,  0,  0,
     0,  0,  0, 20,  0, 20,  0,  0,  0,
)
PST_E = (
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0, 18,  0,  0,  0, 18,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
    18,  0,  0,  0, 24,  0,  0,  0, 18,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0, 20,  0,  0,  0, 20,  0,  0,
)
PST_K = (
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  0,  0,  0,  0,  0,  0,
     0,  0,  0,  2,  4,  2,  0,  0,  0,
     0,  0,  0,  8, 12,  8,  0,  0,  0,
     0,  0,  0, 14, 22, 14,  0,  0,  0,
)

PST_MAP = {
    "R": PST_R, "H": PST_H, "C": PST_C, "P": PST_P, "A": PST_A, "E": PST_E, "K": PST_K,
}

# 经典中国象棋开局库（编码 "fr,fc-tr,tc"）
OPENING_BOOK: dict[tuple[str, ...], list[str]] = {
    # 红方首步：中炮 / 飞相 / 仙人指路 / 起马
    (): ["7,1-7,4", "7,7-7,4", "9,2-7,4", "6,2-5,2", "6,6-5,6", "9,1-7,2", "9,7-7,6"],
    # 应中炮（炮二平五）：屏风马 / 顺炮 / 反宫马
    ("7,7-7,4",): ["0,7-2,6", "0,1-2,2", "2,7-2,4", "2,1-2,4"],
    ("7,1-7,4",): ["0,1-2,2", "0,7-2,6", "2,1-2,4", "2,7-2,4"],
    # 中炮对屏风马续招
    ("7,7-7,4", "0,7-2,6"): ["9,7-7,6", "9,1-7,2"],
    ("7,7-7,4", "0,7-2,6", "9,7-7,6"): ["0,1-2,2", "3,6-4,6", "0,8-0,7"],
    ("7,1-7,4", "0,1-2,2"): ["9,1-7,2", "9,7-7,6"],
    ("7,1-7,4", "0,1-2,2", "9,1-7,2"): ["0,7-2,6", "3,2-4,2", "0,0-0,1"],
    # 应飞相局
    ("9,2-7,4",): ["2,1-2,4", "2,7-2,4", "0,7-2,6", "3,6-4,6"],
    # 应仙人指路
    ("6,2-5,2",): ["2,7-2,6", "3,2-4,2", "0,7-2,6"],
    ("6,6-5,6",): ["2,1-2,2", "3,6-4,6", "0,1-2,2"],
}

# 预计算马步（目标位移 + 马腿位移）与象步（目标位移 + 象眼位移）
HORSE_STEPS = (
    (-2, -1, -1, 0), (-2, 1, -1, 0),
    (2, -1, 1, 0),   (2, 1, 1, 0),
    (-1, -2, 0, -1), (1, -2, 0, -1),
    (-1, 2, 0, 1),   (1, 2, 0, 1),
)
ELEPHANT_STEPS = (
    (-2, -2, -1, -1), (-2, 2, -1, 1),
    (2, -2, 1, -1),   (2, 2, 1, 1),
)
ADVISOR_STEPS = ((-1, -1), (-1, 1), (1, -1), (1, 1))
ORTHO_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))

# Zobrist 哈希
_rng = random.Random(7788991)
_ALL_PIECES = ("K", "A", "E", "H", "R", "C", "P", "k", "a", "e", "h", "r", "c", "p")
Z_PIECE: dict[str, tuple[int, ...]] = {
    p: tuple(_rng.getrandbits(64) for _ in range(90)) for p in _ALL_PIECES
}
Z_SIDE = _rng.getrandbits(64)


def _is_red(p: str) -> bool:
    return bool(p) and p.isupper()


def _in_palace(r: int, c: int, red: bool) -> bool:
    if not (3 <= c <= 5):
        return False
    return (7 <= r <= 9) if red else (0 <= r <= 2)


def _find_king(board: list[str], red: bool) -> int:
    target = "K" if red else "k"
    rows = range(7, 10) if red else range(0, 3)
    for r in rows:
        base = r * 9
        for c in (3, 4, 5):
            if board[base + c] == target:
                return base + c
    return -1


def _is_king_attacked(board: list[str], red_king: bool) -> bool:
    """判定 red_king（红帅或黑将）当前是否被将军（含飞将面对面）."""
    ksq = _find_king(board, red_king)
    if ksq < 0:
        return True
    kr, kc = divmod(ksq, 9)

    enemy_k = "k" if red_king else "K"
    enemy_r = "r" if red_king else "R"
    enemy_c = "c" if red_king else "C"
    enemy_h = "h" if red_king else "H"
    enemy_p = "p" if red_king else "P"

    # 1. 四向直线扫描：车、炮、飞将
    for dr, dc in ORTHO_DIRS:
        nr, nc = kr + dr, kc + dc
        jumped = False
        while 0 <= nr < ROWS and 0 <= nc < COLS:
            p = board[nr * 9 + nc]
            if p:
                if not jumped:
                    if p == enemy_r or (dc == 0 and p == enemy_k):
                        return True
                    jumped = True
                else:
                    if p == enemy_c:
                        return True
                    break
            nr += dr
            nc += dc

    # 2. 敌方马攻击（反向检查马腿在敌马身旁）
    for dr, dc, leg_dr, leg_dc in (
        (-2, -1, -1, -1), (-2, 1, -1, 1),
        (2, -1, 1, -1),   (2, 1, 1, 1),
        (-1, -2, -1, -1), (1, -2, 1, -1),
        (-1, 2, -1, 1),   (1, 2, 1, 1),
    ):
        hr, hc = kr + dr, kc + dc
        if 0 <= hr < ROWS and 0 <= hc < COLS and board[hr * 9 + hc] == enemy_h:
            # 敌马跳向将时的马腿是 (kr+leg_dr, kc+leg_dc) 吗？验证一下：
            # 若敌马在 (kr-2, kc-1)，它向 (kr, kc) 跳，第一正步为 (kr-1, kc-1)，即 (kr+leg_dr, kc+leg_dc)! 完全正确!
            lr, lc = kr + leg_dr, kc + leg_dc
            if not board[lr * 9 + lc]:
                return True

    # 3. 敌方兵/卒攻击
    if red_king:
        # 黑卒向下走或横走攻击红帅
        if kr > 0 and board[(kr - 1) * 9 + kc] == enemy_p:
            return True
    else:
        # 红兵向上走或横走攻击黑将
        if kr + 1 < ROWS and board[(kr + 1) * 9 + kc] == enemy_p:
            return True
    if kc > 0 and board[kr * 9 + (kc - 1)] == enemy_p:
        return True
    if kc + 1 < COLS and board[kr * 9 + (kc + 1)] == enemy_p:
        return True

    return False


def _gen_pseudo_moves(board: list[str], red: bool, captures_only: bool = False) -> list[tuple[int, int]]:
    moves: list[tuple[int, int]] = []
    for sq, p in enumerate(board):
        if not p or (_is_red(p) != red):
            continue
        r, c = divmod(sq, 9)
        pt = p.upper()

        if pt == "K":
            for dr, dc in ORTHO_DIRS:
                nr, nc = r + dr, c + dc
                if _in_palace(nr, nc, red):
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_red(tp) != red:
                            moves.append((sq, tsq))
                    elif not captures_only:
                        moves.append((sq, tsq))

        elif pt == "A":
            for dr, dc in ADVISOR_STEPS:
                nr, nc = r + dr, c + dc
                if _in_palace(nr, nc, red):
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_red(tp) != red:
                            moves.append((sq, tsq))
                    elif not captures_only:
                        moves.append((sq, tsq))

        elif pt == "E":
            for dr, dc, er, ec in ELEPHANT_STEPS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < ROWS and 0 <= nc < COLS:
                    # 象不能过河
                    if (red and nr < 5) or ((not red) and nr > 4):
                        continue
                    # 塞象眼检测
                    if board[(r + er) * 9 + (c + ec)]:
                        continue
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_red(tp) != red:
                            moves.append((sq, tsq))
                    elif not captures_only:
                        moves.append((sq, tsq))

        elif pt == "H":
            for dr, dc, lr, lc in HORSE_STEPS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < ROWS and 0 <= nc < COLS:
                    # 蹩马腿检测
                    if board[(r + lr) * 9 + (c + lc)]:
                        continue
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_red(tp) != red:
                            moves.append((sq, tsq))
                    elif not captures_only:
                        moves.append((sq, tsq))

        elif pt == "R":
            for dr, dc in ORTHO_DIRS:
                nr, nc = r + dr, c + dc
                while 0 <= nr < ROWS and 0 <= nc < COLS:
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_red(tp) != red:
                            moves.append((sq, tsq))
                        break
                    if not captures_only:
                        moves.append((sq, tsq))
                    nr += dr
                    nc += dc

        elif pt == "C":
            for dr, dc in ORTHO_DIRS:
                nr, nc = r + dr, c + dc
                jumped = False
                while 0 <= nr < ROWS and 0 <= nc < COLS:
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if not jumped:
                        if tp:
                            jumped = True
                        elif not captures_only:
                            moves.append((sq, tsq))
                    else:
                        if tp:
                            if _is_red(tp) != red:
                                moves.append((sq, tsq))
                            break
                    nr += dr
                    nc += dc

        elif pt == "P":
            # 红兵向上(r-1)，过河(r<=4)可横走；黑卒向下(r+1)，过河(r>=5)可横走
            fr_step = -1 if red else 1
            crossed = (r <= 4) if red else (r >= 5)
            targets = [(r + fr_step, c)]
            if crossed:
                targets.append((r, c - 1))
                targets.append((r, c + 1))
            for nr, nc in targets:
                if 0 <= nr < ROWS and 0 <= nc < COLS:
                    tsq = nr * 9 + nc
                    tp = board[tsq]
                    if tp:
                        if _is_red(tp) != red:
                            moves.append((sq, tsq))
                    elif not captures_only:
                        moves.append((sq, tsq))

    return moves


def _gen_legal_moves(board: list[str], red: bool, captures_only: bool = False) -> list[tuple[int, int]]:
    legal: list[tuple[int, int]] = []
    for f_sq, t_sq in _gen_pseudo_moves(board, red, captures_only=captures_only):
        moved = board[f_sq]
        cap = board[t_sq]
        board[f_sq] = ""
        board[t_sq] = moved
        if not _is_king_attacked(board, red):
            legal.append((f_sq, t_sq))
        board[f_sq] = moved
        board[t_sq] = cap
    return legal


def _evaluate(board: list[str], red_to_move: bool) -> int:
    score = 0
    for sq, p in enumerate(board):
        if not p:
            continue
        if p.isupper():
            score += PIECE_VALUES[p] + PST_MAP[p][sq]
        else:
            up = p.upper()
            r, c = divmod(sq, 9)
            mirror_sq = (9 - r) * 9 + c
            score -= PIECE_VALUES[p] + PST_MAP[up][mirror_sq]
    return score if red_to_move else -score


def _compute_zobrist(board: list[str], red: bool) -> int:
    h = 0 if red else Z_SIDE
    for sq, p in enumerate(board):
        if p:
            h ^= Z_PIECE[p][sq]
    return h


def _format_cn_notation(board_before: list[str], f_sq: int, t_sq: int, red: bool, is_check: bool) -> str:
    """生成地道中国象棋中文记谱（如 炮二平五、马8进7）."""
    fr, fc = divmod(f_sq, 9)
    tr, tc = divmod(t_sq, 9)
    p = board_before[f_sq]
    cn_name = PIECE_CN.get(p, p)

    red_nums = "九八七六五四三二一"
    blk_nums = "１２３４５６７８９"
    col_from = red_nums[fc] if red else blk_nums[fc]
    col_to = red_nums[tc] if red else blk_nums[tc]

    if fr == tr:
        action = f"平{col_to}"
    else:
        moving_forward = (tr < fr) if red else (tr > fr)
        verb = "进" if moving_forward else "退"
        if p.upper() in ("H", "E", "A"):
            action = f"{verb}{col_to}"
        else:
            steps = abs(tr - fr)
            step_str = "一二三四五六七八九"[steps - 1] if red else "１２３４５６７８９"[steps - 1]
            action = f"{verb}{step_str}"

    return f"{cn_name}{col_from}{action}" + (" 将!" if is_check else "")


class XiangqiGame:
    """中国象棋对局状态机与多难度 AI."""

    game_id = "xiangqi"
    name = "中国象棋"

    def __init__(self, player_side: str = "red", difficulty: str = "medium") -> None:
        self.board: list[str] = list(INITIAL_BOARD)
        self.red_turn: bool = True
        self.player_red: bool = player_side == "red"
        self.difficulty: str = difficulty
        self.halfmove: int = 0
        self.winner: str | None = None  # "red" | "black" | "draw" | None
        self.end_reason: str = ""
        self.last_move: dict[str, Any] | None = None
        self.code_history: list[str] = []
        self.move_history: list[dict[str, Any]] = []
        self.captured: dict[str, list[str]] = {"red": [], "black": []}
        self.position_counts: dict[str, int] = {self._pos_key(): 1}
        self._snapshots: list[dict[str, Any]] = []

    def _pos_key(self) -> str:
        return "".join(p or "." for p in self.board) + ("r" if self.red_turn else "b")

    @staticmethod
    def _side_name(red: bool) -> str:
        return "red" if red else "black"

    def _save_snapshot(self) -> None:
        self._snapshots.append(
            {
                "board": list(self.board),
                "red_turn": self.red_turn,
                "halfmove": self.halfmove,
                "winner": self.winner,
                "end_reason": self.end_reason,
                "last_move": copy.deepcopy(self.last_move),
                "code_history": list(self.code_history),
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
        self.red_turn = snap["red_turn"]
        self.halfmove = snap["halfmove"]
        self.winner = snap["winner"]
        self.end_reason = snap["end_reason"]
        self.last_move = snap["last_move"]
        self.code_history = snap["code_history"]
        self.move_history = snap["move_history"]
        self.captured = snap["captured"]
        self.position_counts = snap["position_counts"]
        return True

    def is_game_over(self) -> bool:
        return self.winner is not None

    def is_ai_turn(self) -> bool:
        return not self.is_game_over() and (self.red_turn != self.player_red)

    def apply_move(self, move: dict[str, Any]) -> dict[str, Any]:
        if self.is_game_over():
            raise ValueError("对局已结束")
        fr = int(move.get("fr", -1))
        fc = int(move.get("fc", -1))
        tr = int(move.get("tr", -1))
        tc = int(move.get("tc", -1))
        if not (0 <= fr < ROWS and 0 <= fc < COLS and 0 <= tr < ROWS and 0 <= tc < COLS):
            raise ValueError("走子坐标越界")

        f_sq = fr * 9 + fc
        t_sq = tr * 9 + tc
        legal = _gen_legal_moves(self.board, self.red_turn)
        if (f_sq, t_sq) not in legal:
            raise ValueError("不符合中国象棋行棋规则（注意马腿/象眼/飞将/应将）")

        self._save_snapshot()
        side_red = self.red_turn
        side_name = self._side_name(side_red)
        board_before = list(self.board)

        moved = self.board[f_sq]
        captured = self.board[t_sq]
        self.board[f_sq] = ""
        self.board[t_sq] = moved

        if captured:
            self.halfmove = 0
            self.captured[side_name].append(captured)
        else:
            self.halfmove += 1

        self.red_turn = not side_red
        code = f"{fr},{fc}-{tr},{tc}"
        self.code_history.append(code)
        pkey = self._pos_key()
        self.position_counts[pkey] = self.position_counts.get(pkey, 0) + 1

        opp_in_check = _is_king_attacked(self.board, self.red_turn)
        next_legal = _gen_legal_moves(self.board, self.red_turn)

        event = "capture" if captured else "move"
        if not next_legal:
            # 中国象棋：无子可动（将死或困毙）一律判行棋方负
            self.winner = side_name
            self.end_reason = "绝杀" if opp_in_check else "困毙"
            event = "win"
        elif self.halfmove >= 120:
            self.winner = "draw"
            self.end_reason = "60 回合无吃子和棋"
            event = "draw"
        elif self.position_counts[pkey] >= 3:
            self.winner = "draw"
            self.end_reason = "三次重复局面和棋"
            event = "draw"
        elif opp_in_check:
            event = "check"

        notation = _format_cn_notation(board_before, f_sq, t_sq, side_red, opp_in_check)
        self.last_move = {"fr": fr, "fc": fc, "tr": tr, "tc": tc}
        self.move_history.append(
            {
                "ply": len(self.move_history) + 1,
                "side": side_name,
                "notation": notation,
            }
        )
        return {"notation": notation, "event": event, "captured": bool(captured), "check": opp_in_check}

    def resign(self, side: str) -> None:
        if not self.is_game_over():
            self.winner = "black" if side == "red" else "red"
            self.end_reason = "认输"

    def choose_move(self, red: bool, difficulty: str | None = None) -> dict[str, Any]:
        diff = difficulty or self.difficulty
        legal = _gen_legal_moves(self.board, red)
        if not legal:
            raise ValueError("无合法着法")

        # 进阶以上查精选象棋开局库
        if diff != "easy" and len(self.code_history) <= 4:
            book_codes = OPENING_BOOK.get(tuple(self.code_history))
            if book_codes:
                legal_map = {
                    f"{m[0] // 9},{m[0] % 9}-{m[1] // 9},{m[1] % 9}": m
                    for m in legal
                }
                valid = [legal_map[c] for c in book_codes if c in legal_map]
                if valid:
                    chosen = random.choice(valid)
                    return self._mv_to_dict(chosen)

        if diff == "easy":
            scored: list[tuple[int, tuple[int, int]]] = []
            board = list(self.board)
            for f_sq, t_sq in legal:
                moved, cap = board[f_sq], board[t_sq]
                board[f_sq], board[t_sq] = "", moved
                val = -_evaluate(board, not red) + random.randint(-120, 120)
                board[f_sq], board[t_sq] = moved, cap
                scored.append((val, (f_sq, t_sq)))
            scored.sort(key=lambda x: x[0], reverse=True)
            top = scored[: min(4, len(scored))]
            chosen = random.choices([m for _, m in top], weights=[5, 3, 2, 1][: len(top)], k=1)[0]
            return self._mv_to_dict(chosen)

        if diff == "medium":
            mv = self._search_best(red, max_depth=2, time_limit=0.35, use_quiesce=True)
            return self._mv_to_dict(mv)
        if diff == "hard":
            mv = self._search_best(red, max_depth=3, time_limit=1.05, use_quiesce=True)
            return self._mv_to_dict(mv)
        mv = self._search_best(red, max_depth=5, time_limit=2.2, use_quiesce=True)
        return self._mv_to_dict(mv)

    @staticmethod
    def _mv_to_dict(mv: tuple[int, int]) -> dict[str, Any]:
        fr, fc = divmod(mv[0], 9)
        tr, tc = divmod(mv[1], 9)
        return {"fr": fr, "fc": fc, "tr": tr, "tc": tc}

    def _search_best(
        self,
        root_red: bool,
        max_depth: int,
        time_limit: float,
        use_quiesce: bool,
    ) -> tuple[int, int]:
        board = list(self.board)
        deadline = time.perf_counter() + time_limit
        tt: dict[int, tuple[int, int, int, tuple[int, int] | None]] = {}
        killers: dict[int, list[tuple[int, int]]] = {}
        seen_positions = set(self.position_counts.keys())

        legal_root = _gen_legal_moves(board, root_red)
        best_move = legal_root[0]

        class _Timeout(Exception):
            pass

        nodes = 0

        def order_moves(
            moves: list[tuple[int, int]],
            tt_mv: tuple[int, int] | None,
            ply: int,
        ) -> list[tuple[int, int]]:
            k_list = killers.get(ply, ())

            def score_mv(m: tuple[int, int]) -> int:
                if m == tt_mv:
                    return 1_000_000
                tp = board[m[1]]
                if tp:
                    return 100_000 + PIECE_VALUES[tp] * 10 - PIECE_VALUES[board[m[0]]]
                if m in k_list:
                    return 40_000
                return 0

            moves.sort(key=score_mv, reverse=True)
            return moves

        def quiesce(alpha: int, beta: int, red: bool, qply: int) -> int:
            nonlocal nodes
            nodes += 1
            if (nodes & 127) == 0 and time.perf_counter() >= deadline:
                raise _Timeout()

            stand_pat = _evaluate(board, red)
            if stand_pat >= beta:
                return beta
            if stand_pat > alpha:
                alpha = stand_pat
            if qply >= 4:
                return alpha

            caps = _gen_legal_moves(board, red, captures_only=True)
            order_moves(caps, None, 99)
            for f_sq, t_sq in caps:
                moved, cap = board[f_sq], board[t_sq]
                board[f_sq], board[t_sq] = "", moved
                val = -quiesce(-beta, -alpha, not red, qply + 1)
                board[f_sq], board[t_sq] = moved, cap
                if val >= beta:
                    return beta
                if val > alpha:
                    alpha = val
            return alpha

        def negamax(
            depth: int,
            alpha: int,
            beta: int,
            red: bool,
            ply: int,
        ) -> tuple[int, tuple[int, int] | None]:
            nonlocal nodes
            nodes += 1
            if (nodes & 127) == 0 and time.perf_counter() >= deadline:
                raise _Timeout()

            alpha_orig = alpha
            h = _compute_zobrist(board, red)
            tt_mv: tuple[int, int] | None = None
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

            legal = _gen_legal_moves(board, red)
            if not legal:
                return -50_000 + ply * 100, None

            if depth <= 0:
                if use_quiesce:
                    return quiesce(alpha, beta, red, 0), None
                return _evaluate(board, red), None

            order_moves(legal, tt_mv, ply)
            best_val = -100_000
            local_best = legal[0]

            for mv in legal:
                f_sq, t_sq = mv
                moved, cap = board[f_sq], board[t_sq]
                board[f_sq], board[t_sq] = "", moved

                # 根节点避免无谓重复长将/长捉导致和棋
                rep_pen = 0
                if ply == 0:
                    pk = "".join(p or "." for p in board) + ("r" if (not red) else "b")
                    if pk in seen_positions:
                        rep_pen = -45

                val, _ = negamax(depth - 1, -beta, -alpha, not red, ply + 1)
                val = -val + rep_pen
                board[f_sq], board[t_sq] = moved, cap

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
                val, mv = negamax(d, -100_000, 100_000, root_red, 0)
                if mv is not None:
                    best_move = mv
                if val >= 40_000:
                    break
            except _Timeout:
                break

        return best_move

    def get_legal_moves_map(self) -> dict[str, list[dict[str, Any]]]:
        if self.is_game_over():
            return {}
        res: dict[str, list[dict[str, Any]]] = {}
        for f_sq, t_sq in _gen_legal_moves(self.board, self.red_turn):
            fr, fc = divmod(f_sq, 9)
            tr, tc = divmod(t_sq, 9)
            key = f"{fr},{fc}"
            res.setdefault(key, []).append(
                {
                    "tr": tr,
                    "tc": tc,
                    "capture": bool(self.board[t_sq]),
                }
            )
        return res

    def get_state(self) -> dict[str, Any]:
        grid = [self.board[r * 9 : (r + 1) * 9] for r in range(ROWS)]
        king_in_check = None
        if _is_king_attacked(self.board, self.red_turn):
            ksq = _find_king(self.board, self.red_turn)
            if ksq >= 0:
                king_in_check = list(divmod(ksq, 9))
        return {
            "game": self.game_id,
            "name": self.name,
            "rows": ROWS,
            "cols": COLS,
            "board": grid,
            "turn": self._side_name(self.red_turn),
            "player_side": self._side_name(self.player_red),
            "ai_side": self._side_name(not self.player_red),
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
