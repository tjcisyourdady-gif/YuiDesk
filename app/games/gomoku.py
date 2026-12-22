"""五子棋（15×15 Gomoku）完整规则与四档难度 AI 引擎."""

from __future__ import annotations

import copy
import random
import time
from typing import Any

BOARD_SIZE = 15
EMPTY = 0
BLACK = 1
WHITE = 2

DIRS = ((0, 1), (1, 0), (1, 1), (1, -1))

# 预生成 72 条长度 >= 5 的直线坐标序列（15 行 + 15 列 + 21 主对角 + 21 副对角）
def _build_lines() -> tuple[tuple[int, ...], ...]:
    lines: list[tuple[int, ...]] = []
    for r in range(BOARD_SIZE):
        lines.append(tuple(r * BOARD_SIZE + c for c in range(BOARD_SIZE)))
    for c in range(BOARD_SIZE):
        lines.append(tuple(r * BOARD_SIZE + c for r in range(BOARD_SIZE)))
    # 主对角线 (dr=1, dc=1)
    for start_c in range(BOARD_SIZE - 4):
        lines.append(tuple(i * BOARD_SIZE + (start_c + i) for i in range(BOARD_SIZE - start_c)))
    for start_r in range(1, BOARD_SIZE - 4):
        lines.append(tuple((start_r + i) * BOARD_SIZE + i for i in range(BOARD_SIZE - start_r)))
    # 副对角线 (dr=1, dc=-1)
    for start_c in range(4, BOARD_SIZE):
        lines.append(tuple(i * BOARD_SIZE + (start_c - i) for i in range(start_c + 1)))
    for start_r in range(1, BOARD_SIZE - 4):
        lines.append(tuple((start_r + i) * BOARD_SIZE + (BOARD_SIZE - 1 - i) for i in range(BOARD_SIZE - start_r)))
    return tuple(lines)


ALL_LINES = _build_lines()

# 预计算每格的中心权重与邻域（切比雪夫距离 <= 2）
CENTER_WEIGHT = tuple(
    max(0, 7 - max(abs(r - 7), abs(c - 7))) * 4
    for r in range(BOARD_SIZE)
    for c in range(BOARD_SIZE)
)


def _build_near2() -> tuple[tuple[int, ...], ...]:
    res: list[tuple[int, ...]] = []
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            pts: list[int] = []
            for dr in range(-2, 3):
                nr = r + dr
                if not (0 <= nr < BOARD_SIZE):
                    continue
                for dc in range(-2, 3):
                    if dr == 0 and dc == 0:
                        continue
                    nc = c + dc
                    if 0 <= nc < BOARD_SIZE:
                        pts.append(nr * BOARD_SIZE + nc)
            res.append(tuple(pts))
    return tuple(res)


NEAR2 = _build_near2()

# Zobrist 哈希表（固定种子保证可复现）
_rng = random.Random(20261216)
ZOBRIST = tuple((0, _rng.getrandbits(64), _rng.getrandbits(64)) for _ in range(BOARD_SIZE * BOARD_SIZE))

# 棋型分值（字符串视角：'1'=己方, '0'=空, '2'=对方/边界）
_P_FIVE = "11111"
_P_LIVE4 = "011110"
_P_RUSH4 = ("211110", "011112", "10111", "11011", "11101")
_P_LIVE3 = ("001110", "011100", "010110", "011010")
_P_SLEEP3 = ("001112", "211100", "010112", "211010", "011012", "210110", "10011", "11001", "10101")
_P_LIVE2 = ("001100", "001010", "010100", "010010")
_P_SLEEP2 = ("000112", "211000", "001012", "210100")


def _score_line_for_one(s: str) -> int:
    """对单条线字符串（已归一化为 '1'=己方, '2'=对手/边界, '0'=空）打分."""
    if _P_FIVE in s:
        return 10_000_000
    score = 0
    if _P_LIVE4 in s:
        score += 500_000 * s.count(_P_LIVE4)
    for pat in _P_RUSH4:
        if pat in s:
            score += 48_000 * s.count(pat)
    for pat in _P_LIVE3:
        if pat in s:
            score += 13_500 * s.count(pat)
    for pat in _P_SLEEP3:
        if pat in s:
            score += 1_400 * s.count(pat)
    for pat in _P_LIVE2:
        if pat in s:
            score += 420 * s.count(pat)
    for pat in _P_SLEEP2:
        if pat in s:
            score += 75 * s.count(pat)
    return score


def _evaluate_board(board: list[int], side_to_move: int) -> int:
    """站在 side_to_move 视角评估当前棋盘局势分."""
    opp = 3 - side_to_move
    my_total = 0
    opp_total = 0
    my_rush4 = 0
    my_live3 = 0
    opp_rush4 = 0
    opp_live3 = 0

    for line in ALL_LINES:
        has_my = False
        has_opp = False
        for idx in line:
            v = board[idx]
            if v == side_to_move:
                has_my = True
            elif v == opp:
                has_opp = True
        if not has_my and not has_opp:
            continue

        if has_my:
            s_my = "2" + "".join("1" if board[i] == side_to_move else ("0" if board[i] == 0 else "2") for i in line) + "2"
            if _P_FIVE in s_my:
                return 10_000_000
            sc = _score_line_for_one(s_my)
            my_total += sc
            if sc >= 48_000 and sc < 500_000:
                my_rush4 += 1
            elif 13_500 <= sc < 48_000:
                my_live3 += 1

        if has_opp:
            s_op = "2" + "".join("1" if board[i] == opp else ("0" if board[i] == 0 else "2") for i in line) + "2"
            if _P_FIVE in s_op:
                return -10_000_000
            sc = _score_line_for_one(s_op)
            opp_total += sc
            if sc >= 48_000 and sc < 500_000:
                opp_rush4 += 1
            elif 13_500 <= sc < 48_000:
                opp_live3 += 1

    # 组合必杀加分：双冲四、冲四活三、双活三
    if my_rush4 >= 2 or (my_rush4 >= 1 and my_live3 >= 1):
        my_total += 320_000
    elif my_live3 >= 2:
        my_total += 95_000
    if opp_rush4 >= 2 or (opp_rush4 >= 1 and opp_live3 >= 1):
        opp_total += 280_000
    elif opp_live3 >= 2:
        opp_total += 80_000

    # 先手方获得轻微主动权加成（但在对手已成活四/冲四时依然极度警觉）
    return int(my_total * 1.12) - opp_total


def _point_pattern_score(board: list[int], idx: int, color: int) -> tuple[int, int, int]:
    """评估在 idx 落 color 一子后的局部四方向棋型分，返回 (总分, 冲四/活四数, 活三数)."""
    r, c = divmod(idx, BOARD_SIZE)
    total = 0
    fours = 0
    live3s = 0
    for dr, dc in DIRS:
        # 提取半径 4 的 9 格片段
        chars: list[str] = ["2"]
        for k in range(-4, 5):
            if k == 0:
                chars.append("1")
                continue
            nr = r + dr * k
            nc = c + dc * k
            if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                v = board[nr * BOARD_SIZE + nc]
                chars.append("1" if v == color else ("0" if v == 0 else "2"))
            else:
                chars.append("2")
        chars.append("2")
        s = "".join(chars)
        if _P_FIVE in s:
            return 10_000_000, 10, 0
        sc = _score_line_for_one(s)
        total += sc
        if sc >= 48_000:
            fours += 1
        elif sc >= 13_500:
            live3s += 1

    if fours >= 2 or (fours >= 1 and live3s >= 1):
        total += 350_000
    elif live3s >= 2:
        total += 120_000
    return total + CENTER_WEIGHT[idx], fours, live3s


def _check_win_at(board: list[int], idx: int, color: int) -> list[list[int]] | None:
    r, c = divmod(idx, BOARD_SIZE)
    for dr, dc in DIRS:
        line = [[r, c]]
        for step in (1, -1):
            nr, nc = r + dr * step, c + dc * step
            while 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE and board[nr * BOARD_SIZE + nc] == color:
                if step == 1:
                    line.append([nr, nc])
                else:
                    line.insert(0, [nr, nc])
                nr += dr * step
                nc += dc * step
        if len(line) >= 5:
            return line
    return None


def _generate_candidates(board: list[int], side: int, limit: int = 16) -> list[tuple[int, int, int, int]]:
    """生成高价值候选落点，返回 [(综合排序分, idx, 己方局部势, 对手局部势), ...]."""
    opp = 3 - side
    cand_set: set[int] = set()
    has_stone = False
    for idx, v in enumerate(board):
        if v != 0:
            has_stone = True
            for n in NEAR2[idx]:
                if board[n] == 0:
                    cand_set.add(n)

    if not has_stone:
        center = 7 * BOARD_SIZE + 7
        return [(1000, center, 1000, 0)]

    scored: list[tuple[int, int, int, int]] = []
    for idx in cand_set:
        my_sc, my_4, my_3 = _point_pattern_score(board, idx, side)
        op_sc, op_4, op_3 = _point_pattern_score(board, idx, opp)
        # 进攻略优先于防守，但对手立即连五/活四必须极高优先级拦截
        comb = my_sc * 11 // 10 + op_sc
        if my_sc >= 10_000_000:
            comb = 100_000_000
        elif op_sc >= 10_000_000:
            comb = 80_000_000
        elif my_sc >= 500_000:
            comb = 40_000_000 + my_sc
        elif op_sc >= 500_000:
            comb = 30_000_000 + op_sc
        elif my_4 >= 1 and my_3 >= 1:
            comb = 20_000_000 + my_sc
        elif op_4 >= 1 and op_3 >= 1:
            comb = 15_000_000 + op_sc
        scored.append((comb, idx, my_sc, op_sc))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[:limit]


class GomokuGame:
    """五子棋对局状态机与多难度 AI."""

    game_id = "gomoku"
    name = "五子棋"

    def __init__(self, player_side: str = "black", difficulty: str = "medium") -> None:
        self.size = BOARD_SIZE
        self.board: list[int] = [EMPTY] * (BOARD_SIZE * BOARD_SIZE)
        self.turn: int = BLACK
        self.player_color: int = BLACK if player_side == "black" else WHITE
        self.ai_color: int = 3 - self.player_color
        self.difficulty: str = difficulty
        self.winner: str | None = None  # "black" | "white" | "draw" | None
        self.win_line: list[list[int]] = []
        self.last_move: list[int] | None = None
        self.move_history: list[dict[str, Any]] = []
        self._snapshots: list[dict[str, Any]] = []

    @staticmethod
    def _color_name(color: int) -> str:
        return "black" if color == BLACK else "white"

    @staticmethod
    def _coord_label(r: int, c: int) -> str:
        col_ch = chr(ord("A") + c)
        row_num = BOARD_SIZE - r
        return f"{col_ch}{row_num}"

    def _save_snapshot(self) -> None:
        self._snapshots.append(
            {
                "board": list(self.board),
                "turn": self.turn,
                "winner": self.winner,
                "win_line": copy.deepcopy(self.win_line),
                "last_move": list(self.last_move) if self.last_move else None,
                "move_history": copy.deepcopy(self.move_history),
            }
        )

    def can_undo(self) -> bool:
        return len(self._snapshots) > 0

    def undo_one(self) -> bool:
        if not self._snapshots:
            return False
        snap = self._snapshots.pop()
        self.board = snap["board"]
        self.turn = snap["turn"]
        self.winner = snap["winner"]
        self.win_line = snap["win_line"]
        self.last_move = snap["last_move"]
        self.move_history = snap["move_history"]
        return True

    def is_game_over(self) -> bool:
        return self.winner is not None

    def is_ai_turn(self) -> bool:
        return not self.is_game_over() and self.turn == self.ai_color

    def apply_move(self, move: dict[str, Any]) -> dict[str, Any]:
        if self.is_game_over():
            raise ValueError("对局已结束")
        r = int(move.get("r", -1))
        c = int(move.get("c", -1))
        if not (0 <= r < BOARD_SIZE and 0 <= c < BOARD_SIZE):
            raise ValueError("落子坐标越界")
        idx = r * BOARD_SIZE + c
        if self.board[idx] != EMPTY:
            raise ValueError("该位置已有棋子")

        self._save_snapshot()
        color = self.turn
        self.board[idx] = color
        self.last_move = [r, c]
        notation = f"{'黑' if color == BLACK else '白'} {self._coord_label(r, c)}"
        self.move_history.append(
            {
                "ply": len(self.move_history) + 1,
                "side": self._color_name(color),
                "r": r,
                "c": c,
                "notation": notation,
            }
        )

        win_line = _check_win_at(self.board, idx, color)
        event = "move"
        if win_line:
            self.winner = self._color_name(color)
            self.win_line = win_line
            event = "win"
        elif all(v != EMPTY for v in self.board):
            self.winner = "draw"
            event = "draw"
        else:
            # 检测是否形成冲四/活四威胁，用于桌宠实时台词反馈
            sc, fours, live3s = _point_pattern_score(self.board, idx, color)
            if sc >= 500_000 or fours >= 1:
                event = "threat"
            elif live3s >= 2:
                event = "threat"
            self.turn = 3 - color

        return {"r": r, "c": c, "notation": notation, "event": event}

    def resign(self, side: str) -> None:
        if not self.is_game_over():
            self.winner = "white" if side == "black" else "black"

    def choose_move(self, color: int, difficulty: str | None = None) -> dict[str, Any]:
        diff = difficulty or self.difficulty
        cands = _generate_candidates(self.board, color, limit=18)
        if not cands:
            raise ValueError("无合法落点")

        # 1. 首步开局（棋盘空）直接落天元；第二步贴近首子随机选直指/斜指开局
        stone_count = sum(1 for v in self.board if v != EMPTY)
        if stone_count == 0:
            return {"r": 7, "c": 7}
        if stone_count == 1:
            r0, c0 = divmod(next(i for i, v in enumerate(self.board) if v != EMPTY), BOARD_SIZE)
            offsets = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-1, 0), (1, 0), (0, -1), (0, 1)]
            valid = [(r0 + dr, c0 + dc) for dr, dc in offsets if 2 <= r0 + dr <= 12 and 2 <= c0 + dc <= 12]
            if valid:
                rr, cc = random.choice(valid)
                return {"r": rr, "c": cc}

        # 2. 立即连五必杀，立即堵对方连五（所有难度均识五，但入门对活三留空隙）
        for _, idx, my_sc, _ in cands:
            if my_sc >= 10_000_000:
                r, c = divmod(idx, BOARD_SIZE)
                return {"r": r, "c": c}

        opp_win_blocks = [idx for _, idx, _, op_sc in cands if op_sc >= 10_000_000]
        if opp_win_blocks:
            # 入门难度有 82% 概率会堵四，偶尔给新手体验绝杀乐趣
            if diff != "easy" or random.random() < 0.82:
                r, c = divmod(opp_win_blocks[0], BOARD_SIZE)
                return {"r": r, "c": c}

        # 3. 立即成活四（非入门必下）
        if diff != "easy":
            for _, idx, my_sc, _ in cands:
                if my_sc >= 500_000:
                    r, c = divmod(idx, BOARD_SIZE)
                    return {"r": r, "c": c}

        # 4. 分档搜索策略
        if diff == "easy":
            top_k = cands[: min(6, len(cands))]
            weights = [max(1, 7 - i) ** 2 for i in range(len(top_k))]
            chosen = random.choices(top_k, weights=weights, k=1)[0][1]
            r, c = divmod(chosen, BOARD_SIZE)
            return {"r": r, "c": c}

        if diff == "medium":
            idx = self._search_best(color, max_depth=2, branch=10, time_limit=0.28)
            r, c = divmod(idx, BOARD_SIZE)
            return {"r": r, "c": c}

        if diff == "hard":
            idx = self._search_best(color, max_depth=4, branch=12, time_limit=0.95)
            r, c = divmod(idx, BOARD_SIZE)
            return {"r": r, "c": c}

        # master：先试算快速连续冲四必杀（VCF），再执行迭代加深 Alpha-Beta
        vcf_idx = self._find_vcf(color, max_plies=8, deadline=time.perf_counter() + 0.35)
        if vcf_idx is not None:
            r, c = divmod(vcf_idx, BOARD_SIZE)
            return {"r": r, "c": c}

        idx = self._search_best(color, max_depth=6, branch=14, time_limit=2.0)
        r, c = divmod(idx, BOARD_SIZE)
        return {"r": r, "c": c}

    def _find_vcf(self, attacker: int, max_plies: int, deadline: float) -> int | None:
        """快速连续冲四必杀搜索（仅探索进攻方冲四 + 防守方唯一应手）."""
        board = list(self.board)
        defender = 3 - attacker

        def dfs(depth: int) -> int | None:
            if depth <= 0 or time.perf_counter() >= deadline:
                return None
            cands = _generate_candidates(board, attacker, limit=14)
            # 先查是否有立即赢或立即活四
            for _, idx, my_sc, _ in cands:
                if my_sc >= 10_000_000:
                    return idx
            # 对手有立即连五则无法单靠冲四绕过（除非自己直接连五）
            if any(op_sc >= 10_000_000 for _, _, _, op_sc in cands):
                return None
            for _, idx, my_sc, _ in cands:
                if my_sc >= 500_000:
                    return idx
            # 枚举所有冲四点
            four_moves = [idx for _, idx, my_sc, _ in cands if 48_000 <= my_sc < 500_000][:5]
            for idx in four_moves:
                board[idx] = attacker
                # 找防守方必须堵的连五点
                def_cands = _generate_candidates(board, defender, limit=8)
                must_blocks = [d_idx for _, d_idx, _, op_sc in def_cands if op_sc >= 10_000_000]
                if len(must_blocks) >= 2:
                    board[idx] = EMPTY
                    return idx
                if len(must_blocks) == 1:
                    b_idx = must_blocks[0]
                    # 防守方堵完是否反杀连五？
                    d_sc, _, _ = _point_pattern_score(board, b_idx, defender)
                    if d_sc < 10_000_000:
                        board[b_idx] = defender
                        sub = dfs(depth - 2)
                        board[b_idx] = EMPTY
                        if sub is not None:
                            board[idx] = EMPTY
                            return idx
                board[idx] = EMPTY
            return None

        return dfs(max_plies)

    def _search_best(self, side: int, max_depth: int, branch: int, time_limit: float) -> int:
        board = list(self.board)
        deadline = time.perf_counter() + time_limit
        tt: dict[tuple[int, int], tuple[int, int, int, int]] = {}  # (h, side) -> (depth, flag, val, best_idx)
        h0 = 0
        for i, v in enumerate(board):
            if v:
                h0 ^= ZOBRIST[i][v]

        root_cands = _generate_candidates(board, side, limit=branch)
        best_move = root_cands[0][1]

        class _Timeout(Exception):
            pass

        nodes = 0

        def negamax(depth: int, alpha: int, beta: int, cur_side: int, h: int, ply: int) -> tuple[int, int]:
            nonlocal nodes
            nodes += 1
            if (nodes & 63) == 0 and time.perf_counter() >= deadline:
                raise _Timeout()

            alpha_orig = alpha
            tt_key = (h, cur_side)
            tt_entry = tt.get(tt_key)
            tt_move = -1
            if tt_entry is not None:
                t_depth, t_flag, t_val, t_best = tt_entry
                tt_move = t_best
                if t_depth >= depth:
                    if t_flag == 0:
                        return t_val, t_best
                    if t_flag == 1:
                        alpha = max(alpha, t_val)
                    elif t_flag == 2:
                        beta = min(beta, t_val)
                    if alpha >= beta:
                        return t_val, t_best

            if depth == 0:
                return _evaluate_board(board, cur_side), -1

            cands = _generate_candidates(board, cur_side, limit=branch if ply < 2 else max(8, branch - 2))
            if not cands:
                return 0, -1

            # 快速终结检查：己方立即成五
            for _, idx, my_sc, _ in cands:
                if my_sc >= 10_000_000:
                    return 10_000_000 - ply * 100, idx

            # 若对方已有一步连五威胁，缩小分支为仅堵点
            opp_blocks = [item for item in cands if item[3] >= 10_000_000]
            if opp_blocks:
                cands = opp_blocks[:3]

            # 将 TT 最佳着法置顶提升剪枝效率
            if tt_move != -1:
                for pos, item in enumerate(cands):
                    if item[1] == tt_move:
                        if pos > 0:
                            cands.insert(0, cands.pop(pos))
                        break

            best_val = -20_000_000
            best_idx = cands[0][1]
            nxt_side = 3 - cur_side

            for _, idx, _, _ in cands:
                board[idx] = cur_side
                nh = h ^ ZOBRIST[idx][cur_side]
                val, _ = negamax(depth - 1, -beta, -alpha, nxt_side, nh, ply + 1)
                val = -val
                board[idx] = EMPTY

                if val > best_val:
                    best_val = val
                    best_idx = idx
                if best_val > alpha:
                    alpha = best_val
                if alpha >= beta:
                    break

            flag = 0
            if best_val <= alpha_orig:
                flag = 2
            elif best_val >= beta:
                flag = 1
            if len(tt) < 60_000:
                tt[tt_key] = (depth, flag, best_val, best_idx)
            return best_val, best_idx

        # 迭代加深：至少完成深度 2，超时则优雅使用上一完成深度的最佳着法
        for d in range(2, max_depth + 1):
            try:
                val, mv = negamax(d, -20_000_000, 20_000_000, side, h0, 0)
                if mv != -1:
                    best_move = mv
                if val >= 9_000_000:
                    break
            except _Timeout:
                break

        return best_move

    def get_state(self) -> dict[str, Any]:
        grid = [self.board[r * BOARD_SIZE : (r + 1) * BOARD_SIZE] for r in range(BOARD_SIZE)]
        return {
            "game": self.game_id,
            "name": self.name,
            "size": self.size,
            "board": grid,
            "turn": self._color_name(self.turn),
            "player_side": self._color_name(self.player_color),
            "ai_side": self._color_name(self.ai_color),
            "difficulty": self.difficulty,
            "winner": self.winner,
            "win_line": self.win_line,
            "last_move": self.last_move,
            "move_count": len(self.move_history),
            "history": self.move_history[-40:],
            "can_undo": self.can_undo(),
            "ai_turn": self.is_ai_turn(),
        }
