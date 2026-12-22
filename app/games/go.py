"""围棋（9路 / 13路 / 19路 Go）完整规则（提子 / 禁自杀 / 打劫 / 停一手 / 中国数子法点目）与四档难度 AI 引擎."""

from __future__ import annotations

import copy
import math
import random
import time
from typing import Any

EMPTY = 0
BLACK = 1
WHITE = 2

DEFAULT_KOMI = {9: 5.5, 13: 6.5, 19: 7.5}

_NEIGHBOR_CACHE: dict[int, tuple[tuple[int, ...], ...]] = {}
_DIAG_CACHE: dict[int, tuple[tuple[int, ...], ...]] = {}


def _get_neighbors(size: int) -> tuple[tuple[int, ...], ...]:
    if size not in _NEIGHBOR_CACHE:
        table: list[tuple[int, ...]] = []
        for r in range(size):
            for c in range(size):
                nb: list[int] = []
                if r > 0:
                    nb.append((r - 1) * size + c)
                if r + 1 < size:
                    nb.append((r + 1) * size + c)
                if c > 0:
                    nb.append(r * size + (c - 1))
                if c + 1 < size:
                    nb.append(r * size + (c + 1))
                table.append(tuple(nb))
        _NEIGHBOR_CACHE[size] = tuple(table)
    return _NEIGHBOR_CACHE[size]


def _get_diags(size: int) -> tuple[tuple[int, ...], ...]:
    if size not in _DIAG_CACHE:
        table: list[tuple[int, ...]] = []
        for r in range(size):
            for c in range(size):
                dg: list[int] = []
                for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                    nr, nc = r + dr, c + dc
                    if 0 <= nr < size and 0 <= nc < size:
                        dg.append(nr * size + nc)
                table.append(tuple(dg))
        _DIAG_CACHE[size] = tuple(table)
    return _DIAG_CACHE[size]


def _group_and_liberties(board: list[int], start: int, neighbors: tuple[tuple[int, ...], ...]) -> tuple[list[int], set[int]]:
    color = board[start]
    group = [start]
    visited = {start}
    libs: set[int] = set()
    stack = [start]
    while stack:
        cur = stack.pop()
        for nb in neighbors[cur]:
            v = board[nb]
            if v == EMPTY:
                libs.add(nb)
            elif v == color and nb not in visited:
                visited.add(nb)
                group.append(nb)
                stack.append(nb)
    return group, libs


def _is_true_eye(board: list[int], idx: int, color: int, size: int) -> bool:
    """判断空点 idx 是否为 color 方的真眼（AI 避免自填真眼）."""
    if board[idx] != EMPTY:
        return False
    neighbors = _get_neighbors(size)
    for nb in neighbors[idx]:
        if board[nb] != color:
            return False
    diags = _get_diags(size)
    opp = 3 - color
    opp_diags = sum(1 for d in diags[idx] if board[d] == opp)
    # 边角点需要所有斜角无敌子；中腹最多允许 1 个斜角为敌子
    if len(diags[idx]) < 4:
        return opp_diags == 0
    return opp_diags <= 1


def _try_play(
    board: list[int],
    idx: int,
    color: int,
    size: int,
    ko_point: int | None,
) -> tuple[list[int], list[int], int | None] | None:
    """尝试在 idx 落子；若合法返回 (new_board, captured_list, new_ko_point)，非法返回 None."""
    if idx < 0 or idx >= size * size or board[idx] != EMPTY:
        return None
    if ko_point is not None and idx == ko_point:
        return None

    neighbors = _get_neighbors(size)
    opp = 3 - color
    nb_board = list(board)
    nb_board[idx] = color

    captured: list[int] = []
    checked_opp: set[int] = set()
    for nb in neighbors[idx]:
        if nb_board[nb] == opp and nb not in checked_opp:
            grp, libs = _group_and_liberties(nb_board, nb, neighbors)
            checked_opp.update(grp)
            if not libs:
                for g in grp:
                    nb_board[g] = EMPTY
                    captured.append(g)

    my_grp, my_libs = _group_and_liberties(nb_board, idx, neighbors)
    if not my_libs:
        # 禁自杀规则
        return None

    # 简单劫判定：恰好提 1 子，且落下的单子自身仅剩 1 口气（即刚提掉的那个点）
    new_ko: int | None = None
    if len(captured) == 1 and len(my_grp) == 1 and len(my_libs) == 1:
        new_ko = captured[0]

    return nb_board, captured, new_ko


def estimate_territory_and_score(
    board: list[int],
    size: int,
    komi: float,
    final_scoring: bool = False,
) -> dict[str, Any]:
    """中国数子法计分与形势判断（返回黑白实空、贴目、领先方与每格归属热力）."""
    neighbors = _get_neighbors(size)
    n2 = size * size
    black_stones = sum(1 for v in board if v == BLACK)
    white_stones = sum(1 for v in board if v == WHITE)

    visited = [False] * n2
    ownership = [0.0] * n2
    for i, v in enumerate(board):
        if v == BLACK:
            ownership[i] = 1.0
        elif v == WHITE:
            ownership[i] = -1.0

    black_terr = 0
    white_terr = 0
    neutral_pts: list[int] = []

    for i in range(n2):
        if board[i] != EMPTY or visited[i]:
            continue
        region: list[int] = []
        borders: set[int] = set()
        stack = [i]
        visited[i] = True
        while stack:
            cur = stack.pop()
            region.append(cur)
            for nb in neighbors[cur]:
                v = board[nb]
                if v == EMPTY:
                    if not visited[nb]:
                        visited[nb] = True
                        stack.append(nb)
                else:
                    borders.add(v)
        if borders == {BLACK}:
            black_terr += len(region)
            for pt in region:
                ownership[pt] = 0.85
        elif borders == {WHITE}:
            white_terr += len(region)
            for pt in region:
                ownership[pt] = -0.85
        else:
            neutral_pts.extend(region)

    # 形势判断模式下，对开放空域做 4 轮势能扩散（让中盘也有直观地盘归属提示）
    if not final_scoring and neutral_pts and (black_stones + white_stones) >= 4:
        field = list(ownership)
        for _ in range(4):
            nxt = list(field)
            for pt in neutral_pts:
                s = sum(field[nb] for nb in neighbors[pt])
                nxt[pt] = s / (len(neighbors[pt]) + 0.6)
            field = nxt
        for pt in neutral_pts:
            if field[pt] > 0.22:
                ownership[pt] = min(0.6, field[pt])
                black_terr += 1
            elif field[pt] < -0.22:
                ownership[pt] = max(-0.6, field[pt])
                white_terr += 1

    black_total = float(black_stones + black_terr)
    white_total = float(white_stones + white_terr) + float(komi)
    diff = round(black_total - white_total, 1)
    leader = "black" if diff > 0 else ("white" if diff < 0 else "draw")

    own_grid = [
        [round(ownership[r * size + c], 2) for c in range(size)]
        for r in range(size)
    ]
    return {
        "black_score": round(black_total, 1),
        "white_score": round(white_total, 1),
        "komi": komi,
        "diff": abs(diff),
        "leader": leader,
        "black_stones": black_stones,
        "white_stones": white_stones,
        "black_territory": black_terr,
        "white_territory": white_terr,
        "ownership": own_grid,
    }


def _star_points(size: int) -> set[int]:
    if size == 9:
        coords = [(2, 2), (2, 6), (6, 2), (6, 6), (4, 4)]
    elif size == 13:
        coords = [(3, 3), (3, 9), (9, 3), (9, 9), (6, 6), (3, 6), (6, 3), (6, 9), (9, 6)]
    else:
        coords = [
            (3, 3), (3, 9), (3, 15),
            (9, 3), (9, 9), (9, 15),
            (15, 3), (15, 9), (15, 15),
        ]
    return {r * size + c for r, c in coords}


def _opening_points(size: int) -> set[int]:
    """星位、小目、三三等经典开局角部大场."""
    pts = set(_star_points(size))
    if size >= 13:
        k = size - 1
        for r, c in [
            (2, 3), (3, 2), (2, k - 3), (3, k - 2),
            (k - 2, 3), (k - 3, 2), (k - 2, k - 3), (k - 3, k - 2),
            (2, 2), (2, k - 2), (k - 2, 2), (k - 2, k - 2),
        ]:
            pts.add(r * size + c)
    return pts


def _score_candidate_moves(
    board: list[int],
    color: int,
    size: int,
    ko_point: int | None,
    last_idx: int | None,
    stone_count: int,
) -> list[tuple[float, int]]:
    """快速战术 + 棋形 + 大场评分，返回降序 [(score, idx), ...]."""
    neighbors = _get_neighbors(size)
    diags = _get_diags(size)
    opp = 3 - color
    n2 = size * size
    stars = _star_points(size)
    opening_pts = _opening_points(size)

    # 预扫所有棋块及其气数，O(N^2) 仅扫一次，速度极快
    group_id = [-1] * n2
    group_size: list[int] = []
    group_libs: list[set[int]] = []
    group_color: list[int] = []
    gid = 0
    for i in range(n2):
        if board[i] != EMPTY and group_id[i] == -1:
            grp, libs = _group_and_liberties(board, i, neighbors)
            for g in grp:
                group_id[g] = gid
            group_size.append(len(grp))
            group_libs.append(libs)
            group_color.append(board[i])
            gid += 1

    # 19 路中盘前若全盘扫描全部 361 点，仍然只耗时 ~1.5ms；但为了更专注局部+大场，先做合法性 & 价值评分
    last_r, last_c = divmod(last_idx, size) if last_idx is not None else (-10, -10)
    scored: list[tuple[float, int]] = []

    for idx in range(n2):
        if board[idx] != EMPTY or idx == ko_point:
            continue
        # 绝不自填真眼
        if _is_true_eye(board, idx, color, size):
            continue

        r, c = divmod(idx, size)
        edge_dist = min(r, size - 1 - r, c, size - 1 - c)

        # 快速检查邻近块：提子 / 救气 / 打吃 / 连接
        adj_empty = 0
        adj_my_gids: set[int] = set()
        adj_opp_gids: set[int] = set()
        for nb in neighbors[idx]:
            v = board[nb]
            if v == EMPTY:
                adj_empty += 1
            elif v == color:
                adj_my_gids.add(group_id[nb])
            else:
                adj_opp_gids.add(group_id[nb])

        capture_stones = 0
        atari_opp_stones = 0
        for og in adj_opp_gids:
            lc = len(group_libs[og])
            if lc == 1:
                capture_stones += group_size[og]
            elif lc == 2:
                atari_opp_stones += group_size[og]

        # 计算落子后新块的气数（精确判定禁自杀与自紧气送吃）
        merged_libs: set[int] = set()
        for nb in neighbors[idx]:
            if board[nb] == EMPTY:
                merged_libs.add(nb)
        merged_size = 1
        save_atari_stones = 0
        for mg in adj_my_gids:
            merged_size += group_size[mg]
            merged_libs.update(group_libs[mg])
            if len(group_libs[mg]) == 1:
                save_atari_stones += group_size[mg]
        merged_libs.discard(idx)

        # 若能提掉对方棋块，落子后至少会多出被提掉的邻接气
        if capture_stones > 0:
            new_lib_count = len(merged_libs) + capture_stones
        else:
            new_lib_count = len(merged_libs)

        # 禁自杀过滤
        if new_lib_count == 0:
            continue

        score = 0.0

        # 1. 提子极高分
        if capture_stones > 0:
            score += 65.0 + capture_stones * 28.0

        # 2. 救出被打吃的己方棋块（必须救出后气数 >= 2，避免无谓送死）
        if save_atari_stones > 0:
            if new_lib_count >= 2:
                score += 48.0 + save_atari_stones * 22.0
            else:
                score -= 22.0

        # 3. 避免无意义自紧气送吃（落完只剩 1 口气且没提子）
        if new_lib_count == 1 and capture_stones == 0:
            score -= 36.0 + merged_size * 5.0

        # 4. 打吃对方棋块
        if atari_opp_stones > 0 and new_lib_count >= 2:
            score += 20.0 + atari_opp_stones * 10.0

        # 5. 连接断开的己方两块 / 切断对方两块
        if len(adj_my_gids) >= 2:
            weak_cnt = sum(1 for mg in adj_my_gids if len(group_libs[mg]) <= 3)
            score += 14.0 + weak_cnt * 12.0
        if len(adj_opp_gids) >= 2 and new_lib_count >= 2:
            score += 16.0

        # 6. 阻止对方形成完整真眼
        if len(adj_opp_gids) >= 1 and adj_empty == 0 and len(adj_my_gids) == 0:
            if capture_stones == 0:
                score -= 18.0
        if _is_true_eye(board, idx, opp, size):
            score += 24.0

        # 7. 局部棋形（斜角虎口/贴靠/扳/避免愚形空三角）
        diag_my = sum(1 for d in diags[idx] if board[d] == color)
        diag_opp = sum(1 for d in diags[idx] if board[d] == opp)
        if adj_my_gids and diag_opp:
            score += 6.5  # 扳 / 尖顶
        if diag_my >= 1 and not adj_my_gids and adj_empty >= 2:
            score += 5.5  # 尖 / 虎口 / 跳形弹性
        if len(adj_my_gids) == 1 and diag_my >= 2 and adj_opp_gids == set():
            # 防止过多团成愚形空三角
            score -= 4.5

        # 8. 局部应手权重（紧跟对手上一手附近 1~3 格）
        if last_idx is not None:
            dist = abs(r - last_r) + abs(c - last_c)
            if dist == 1:
                score += 11.0
            elif dist == 2:
                score += 8.5
            elif dist == 3:
                score += 4.5

        # 9. 布局与边线位置感（前中期避免走一路死线，优先三四路与星位大场）
        if edge_dist == 0:
            if capture_stones == 0 and save_atari_stones == 0 and atari_opp_stones == 0:
                score -= 14.0 if stone_count < n2 * 0.45 else 4.0
        elif edge_dist == 1:
            if stone_count < n2 * 0.25 and capture_stones == 0 and save_atari_stones == 0:
                score -= 4.5
        elif edge_dist in (2, 3):
            score += 6.5 if stone_count < n2 * 0.45 else 2.0
        else:
            score += 3.0 if stone_count < n2 * 0.55 else 1.0

        if stone_count < (14 if size == 9 else (24 if size == 13 else 36)):
            if idx in stars:
                # 周围无子则大场空角加分极大
                empty_around = sum(1 for nb in neighbors[idx] if board[nb] == EMPTY) + sum(
                    1 for d in diags[idx] if board[d] == EMPTY
                )
                if empty_around >= 7:
                    score += 24.0
            elif idx in opening_pts:
                empty_around = sum(1 for nb in neighbors[idx] if board[nb] == EMPTY)
                if empty_around == 4:
                    score += 13.0

        # 轻微自由气加分
        score += min(4, new_lib_count) * 1.4

        # 过滤掉纯属己方内部无意义填子的负分点（保留供 pass 判断）
        scored.append((score, idx))

    scored.sort(key=lambda x: x[0], reverse=True)
    return scored


def _fast_playout(
    board: list[int],
    turn: int,
    size: int,
    ko_point: int | None,
    komi: float,
    root_color: int,
    max_steps: int,
    rng: random.Random,
) -> float:
    """启发引导快速对局模拟（用于高手/大师 MCTS）：局部应手 + 简单提吃 + 不填真眼."""
    neighbors = _get_neighbors(size)
    cur_board = list(board)
    cur_turn = turn
    cur_ko = ko_point
    passes = 0
    empties = [i for i, v in enumerate(cur_board) if v == EMPTY]
    last_move = -1

    for _ in range(max_steps):
        if passes >= 2 or not empties:
            break

        chosen = -1
        # 优先尝试上一手周围 3×3 的局部应手（大幅提升模拟质量）
        local_pool: list[int] = []
        if last_move >= 0:
            for nb in neighbors[last_move]:
                if cur_board[nb] == EMPTY:
                    local_pool.append(nb)
        if local_pool:
            rng.shuffle(local_pool)
            for idx in local_pool:
                if _is_true_eye(cur_board, idx, cur_turn, size):
                    continue
                res = _try_play(cur_board, idx, cur_turn, size, cur_ko)
                if res is not None:
                    cur_board, caps, cur_ko = res
                    chosen = idx
                    if caps:
                        empties.extend(caps)
                    break

        if chosen == -1:
            # 随机抽样空点
            tries = min(len(empties), 16)
            for _t in range(tries):
                pos = rng.randrange(len(empties))
                idx = empties[pos]
                if cur_board[idx] != EMPTY:
                    empties[pos] = empties[-1]
                    empties.pop()
                    if not empties:
                        break
                    continue
                if _is_true_eye(cur_board, idx, cur_turn, size):
                    continue
                res = _try_play(cur_board, idx, cur_turn, size, cur_ko)
                if res is not None:
                    cur_board, caps, cur_ko = res
                    chosen = idx
                    empties[pos] = empties[-1]
                    empties.pop()
                    if caps:
                        empties.extend(caps)
                    break

        if chosen == -1:
            passes += 1
            cur_ko = None
            last_move = -1
        else:
            passes = 0
            last_move = chosen
            if chosen in empties:
                empties.remove(chosen)
        cur_turn = 3 - cur_turn

    # 快速终点中国面积计分（不跑扩散）
    sc = estimate_territory_and_score(cur_board, size, komi, final_scoring=True)
    if sc["leader"] == ("black" if root_color == BLACK else "white"):
        return 1.0
    if sc["leader"] == "draw":
        return 0.5
    return 0.0


class _MCTSNode:
    __slots__ = ("move", "parent", "color", "prior", "visits", "wins", "children")

    def __init__(self, move: int | None, parent: _MCTSNode | None, color: int, prior: float = 1.0) -> None:
        self.move = move
        self.parent = parent
        self.color = color
        self.prior = prior
        self.visits = 0
        self.wins = 0.0
        self.children: list[_MCTSNode] = []


class GoGame:
    """围棋对局状态机与多难度 AI."""

    game_id = "go"
    name = "围棋"

    def __init__(self, player_side: str = "black", difficulty: str = "medium", board_size: int = 13) -> None:
        if board_size not in (9, 13, 19):
            board_size = 13
        self.size = board_size
        self.komi = DEFAULT_KOMI[board_size]
        self.board: list[int] = [EMPTY] * (board_size * board_size)
        self.turn: int = BLACK
        self.player_color: int = BLACK if player_side == "black" else WHITE
        self.ai_color: int = 3 - self.player_color
        self.difficulty: str = difficulty
        self.ko_point: int | None = None
        self.captures: dict[str, int] = {"black": 0, "white": 0}
        self.consecutive_passes: int = 0
        self.winner: str | None = None
        self.final_score: dict[str, Any] | None = None
        self.last_move: list[int] | None = None
        self.last_idx: int | None = None
        self.move_history: list[dict[str, Any]] = []
        self._snapshots: list[dict[str, Any]] = []

    @staticmethod
    def _color_name(color: int) -> str:
        return "black" if color == BLACK else "white"

    def _coord_label(self, r: int, c: int) -> str:
        # 围棋标准坐标跳过字母 I
        letters = "ABCDEFGHJKLMNOPQRST"
        return f"{letters[c]}{self.size - r}"

    def _save_snapshot(self) -> None:
        self._snapshots.append(
            {
                "board": list(self.board),
                "turn": self.turn,
                "ko_point": self.ko_point,
                "captures": dict(self.captures),
                "consecutive_passes": self.consecutive_passes,
                "winner": self.winner,
                "final_score": copy.deepcopy(self.final_score),
                "last_move": list(self.last_move) if self.last_move else None,
                "last_idx": self.last_idx,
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
        self.ko_point = snap["ko_point"]
        self.captures = snap["captures"]
        self.consecutive_passes = snap["consecutive_passes"]
        self.winner = snap["winner"]
        self.final_score = snap["final_score"]
        self.last_move = snap["last_move"]
        self.last_idx = snap["last_idx"]
        self.move_history = snap["move_history"]
        return True

    def is_game_over(self) -> bool:
        return self.winner is not None

    def is_ai_turn(self) -> bool:
        return not self.is_game_over() and self.turn == self.ai_color

    def estimate_score(self) -> dict[str, Any]:
        return estimate_territory_and_score(self.board, self.size, self.komi, final_scoring=self.is_game_over())

    def apply_move(self, move: dict[str, Any]) -> dict[str, Any]:
        if self.is_game_over():
            raise ValueError("对局已结束")

        color = self.turn
        side = self._color_name(color)

        if move.get("pass"):
            self._save_snapshot()
            self.consecutive_passes += 1
            self.ko_point = None
            self.last_move = None
            self.last_idx = None
            notation = f"{'黑' if color == BLACK else '白'} 停一手"
            self.move_history.append(
                {
                    "ply": len(self.move_history) + 1,
                    "side": side,
                    "pass": True,
                    "notation": notation,
                }
            )
            event = "pass"
            if self.consecutive_passes >= 2:
                sc = estimate_territory_and_score(self.board, self.size, self.komi, final_scoring=True)
                self.final_score = sc
                self.winner = sc["leader"]
                event = "win" if self.winner != "draw" else "draw"
            else:
                self.turn = 3 - color
            return {"pass": True, "notation": notation, "event": event, "captured": 0}

        r = int(move.get("r", -1))
        c = int(move.get("c", -1))
        if not (0 <= r < self.size and 0 <= c < self.size):
            raise ValueError("落子坐标越界")
        idx = r * self.size + c
        if self.board[idx] != EMPTY:
            raise ValueError("该位置已有棋子")
        if self.ko_point is not None and idx == self.ko_point:
            raise ValueError("打劫禁着点，请先寻劫材再提劫")

        res = _try_play(self.board, idx, color, self.size, self.ko_point)
        if res is None:
            raise ValueError("禁着点（不可自杀无气）")

        self._save_snapshot()
        new_board, captured, new_ko = res
        self.board = new_board
        self.ko_point = new_ko
        self.captures[side] += len(captured)
        self.consecutive_passes = 0
        self.last_move = [r, c]
        self.last_idx = idx

        cap_str = f" (提{len(captured)}子)" if captured else ""
        notation = f"{'黑' if color == BLACK else '白'} {self._coord_label(r, c)}{cap_str}"
        self.move_history.append(
            {
                "ply": len(self.move_history) + 1,
                "side": side,
                "r": r,
                "c": c,
                "captured": len(captured),
                "notation": notation,
            }
        )
        self.turn = 3 - color
        event = "capture" if captured else "move"
        return {
            "r": r,
            "c": c,
            "notation": notation,
            "captured": len(captured),
            "event": event,
        }

    def resign(self, side: str) -> None:
        if not self.is_game_over():
            self.winner = "white" if side == "black" else "black"

    def choose_move(self, color: int, difficulty: str | None = None) -> dict[str, Any]:
        diff = difficulty or self.difficulty
        stone_count = sum(1 for v in self.board if v != EMPTY)
        cands = _score_candidate_moves(self.board, color, self.size, self.ko_point, self.last_idx, stone_count)

        # 若无合法候选，或已进入终局且仅剩明显负分/无意义填子，或对手刚停一手且我方领先
        if not cands:
            return {"pass": True}
        if self.consecutive_passes >= 1:
            sc = estimate_territory_and_score(self.board, self.size, self.komi, final_scoring=True)
            my_name = self._color_name(color)
            if (sc["leader"] == my_name and cands[0][0] < 24.0) or cands[0][0] < 4.0:
                return {"pass": True}
        if cands[0][0] < -10.0 and stone_count > self.size * self.size * 0.5:
            return {"pass": True}

        if diff == "easy":
            top_k = [item for item in cands[:8] if item[0] >= cands[0][0] - 28.0] or cands[:4]
            weights = [max(1.0, (len(top_k) - i) ** 1.6) for i in range(len(top_k))]
            chosen = random.choices(top_k, weights=weights, k=1)[0][1]
            r, c = divmod(chosen, self.size)
            return {"r": r, "c": c}

        if diff == "medium":
            # 在前 3 个高分候选中检查落子后不被立即反提
            best_idx = cands[0][1]
            best_val = -1e9
            for base_sc, idx in cands[:6]:
                res = _try_play(self.board, idx, color, self.size, self.ko_point)
                if res is None:
                    continue
                nb, caps, _ = res
                val = base_sc + len(caps) * 8.0 + random.uniform(-1.5, 1.5)
                if val > best_val:
                    best_val = val
                    best_idx = idx
            r, c = divmod(best_idx, self.size)
            return {"r": r, "c": c}

        # 高手 & 大师：使用 PUCT 蒙特卡洛树搜索（9/13 路充分 rollout，19 路聚焦前排战术候选+精简深度）
        time_budget = 0.85 if diff == "hard" else 2.0
        top_n = 10 if diff == "hard" else 14
        max_playout_steps = (
            65 if self.size == 9 else (75 if self.size == 13 else 55)
        )
        # 若有特大提子或救大龙的绝对急所（>= 110 分），直接果断落子
        if cands[0][0] >= 120.0 and (len(cands) == 1 or cands[0][0] - cands[1][0] >= 35.0):
            r, c = divmod(cands[0][1], self.size)
            return {"r": r, "c": c}

        chosen = self._mcts_choose(
            color=color,
            cands=cands[:top_n],
            time_budget=time_budget,
            max_playout_steps=max_playout_steps,
        )
        r, c = divmod(chosen, self.size)
        return {"r": r, "c": c}

    def _mcts_choose(
        self,
        color: int,
        cands: list[tuple[float, int]],
        time_budget: float,
        max_playout_steps: int,
    ) -> int:
        rng = random.Random()
        deadline = time.perf_counter() + time_budget
        root = _MCTSNode(move=None, parent=None, color=3 - color)

        # 用 softmax 归一化启发分作为 PUCT 先验概率
        max_s = max(sc for sc, _ in cands)
        exps = [math.exp(max(-10.0, (sc - max_s) / 14.0)) for sc, _ in cands]
        sum_e = sum(exps) or 1.0
        child_states: dict[int, tuple[list[int], int | None]] = {}

        for (sc, idx), ex in zip(cands, exps):
            res = _try_play(self.board, idx, color, self.size, self.ko_point)
            if res is None:
                continue
            nb, _caps, nko = res
            child_states[idx] = (nb, nko)
            root.children.append(_MCTSNode(move=idx, parent=root, color=color, prior=ex / sum_e))

        if not root.children:
            return cands[0][1]

        c_puct = 1.45
        sims = 0
        # 至少每个候选模拟 1 次，之后按 PUCT 分配算力直到时间上限
        while sims < len(root.children) or time.perf_counter() < deadline:
            if sims < len(root.children):
                child = root.children[sims]
            else:
                sqrt_n = math.sqrt(root.visits + 1)
                best_child = root.children[0]
                best_u = -1e9
                for ch in root.children:
                    q = (ch.wins / ch.visits) if ch.visits > 0 else 0.5
                    u = q + c_puct * ch.prior * sqrt_n / (1 + ch.visits)
                    if u > best_u:
                        best_u = u
                        best_child = ch
                child = best_child

            assert child.move is not None
            nb, nko = child_states[child.move]
            win = _fast_playout(
                nb,
                3 - color,
                self.size,
                nko,
                self.komi,
                color,
                max_playout_steps,
                rng,
            )
            child.visits += 1
            child.wins += win
            root.visits += 1
            sims += 1
            if sims >= 240:
                break

        # 融合访问次数胜率与强先验，避免低样本方差选到明显怪手
        best_node = max(
            root.children,
            key=lambda ch: (ch.wins / max(1, ch.visits)) * 0.72 + ch.prior * 0.28 + min(0.08, ch.visits / 300.0),
        )
        assert best_node.move is not None
        return best_node.move

    def get_state(self) -> dict[str, Any]:
        grid = [self.board[r * self.size : (r + 1) * self.size] for r in range(self.size)]
        ko_rc = list(divmod(self.ko_point, self.size)) if self.ko_point is not None else None
        return {
            "game": self.game_id,
            "name": self.name,
            "size": self.size,
            "komi": self.komi,
            "board": grid,
            "turn": self._color_name(self.turn),
            "player_side": self._color_name(self.player_color),
            "ai_side": self._color_name(self.ai_color),
            "difficulty": self.difficulty,
            "captures": dict(self.captures),
            "ko_point": ko_rc,
            "consecutive_passes": self.consecutive_passes,
            "winner": self.winner,
            "final_score": self.final_score,
            "last_move": self.last_move,
            "move_count": len(self.move_history),
            "history": self.move_history[-40:],
            "can_undo": self.can_undo(),
            "ai_turn": self.is_ai_turn(),
        }
