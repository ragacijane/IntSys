from core.state import State
from config import PRESENT_VALUES

DIRECTIONS = ('UP', 'RIGHT', 'DOWN', 'LEFT')
STEP_ACTIONS = tuple('STEP_' + d for d in DIRECTIONS)
PASS = 'PASS'


class Grid:
    def __init__(self, rows, cols, obstacles, values):
        self.rows, self.cols = rows, cols
        self.obstacles = obstacles
        self.values = tuple(values)  # value per cell, zero for no original present
        self.board_mask = (1 << (rows * cols)) - 1
        self.left_edge = sum(1 << (r * cols) for r in range(rows))
        self.right_edge = self.left_edge << (cols - 1)
        self.value_masks = {
            k: sum(1 << i for i, v in enumerate(values) if v == k)
            for k in PRESENT_VALUES
        }
        if any(v != 0 and v not in PRESENT_VALUES for v in values):
            raise ValueError('Invalid present value')

    def mask(self, r, c):
        if not (0 <= r < self.rows and 0 <= c < self.cols):
            raise ValueError('Position outside board')
        return 1 << (r * self.cols + c)

    def get_positions(self, mask):
        while mask:
            bit = mask & -mask
            yield divmod(bit.bit_length() - 1, self.cols)
            mask ^= bit

    def shift(self, mask, direction):
        if direction == 'UP':
            return mask >> self.cols
        if direction == 'DOWN':
            return (mask << self.cols) & self.board_mask
        if direction == 'LEFT':
            return (mask & ~self.left_edge) >> 1
        if direction == 'RIGHT':
            return (mask & ~self.right_edge) << 1
        raise ValueError('Unknown direction')

    def is_terminal(self, state):
        return (state.presents == 0 or state.remaining_turns == 0
                or state.consecutive_passes >= len(state.players))

    def slide(self, state, direction):
        p = state.players[state.current_player]
        blocked = self.obstacles
        for i, other in enumerate(state.players):
            if i != state.current_player:
                blocked |= other
        path = []
        while True:
            p = self.shift(p, direction)
            if not p or p & blocked:
                return path
            path.append(p)

    def action_path(self, state, action):
        if action in DIRECTIONS:
            return self.slide(state, action)
        if action in STEP_ACTIONS:
            p = self.shift(state.players[state.current_player], action[5:])
            blocked = self.obstacles
            for player in state.players:
                blocked |= player
            return [p] if p and not p & blocked else []
        return []

    def legal_actions(self, state):
        if self.is_terminal(state):
            return []
        actions = []
        occupied = self.obstacles
        for p in state.players:
            occupied |= p
        p = state.players[state.current_player]
        for direction in DIRECTIONS:
            q = self.shift(p, direction)
            if q and not q & occupied:
                actions.append(direction)
                actions.append('STEP_' + direction)
        return actions or [PASS]

    def move(self, state, action):
        if self.is_terminal(state):
            return None
        players = list(state.players)
        scores = list(state.scores)
        presents = state.presents
        i = state.current_player
        if action == PASS:
            if self.legal_actions(state) != [PASS]:
                return None
            passes = state.consecutive_passes + 1
        elif action in DIRECTIONS or action in STEP_ACTIONS:
            path = self.action_path(state, action)
            if not path:
                return None
            for p in path:
                if p & presents:
                    scores[i] += self.values[p.bit_length() - 1]
                    presents ^= p
            players[i] = path[-1]
            passes = 0
        else:
            return None
        turns = state.remaining_turns
        return State(tuple(players), presents, tuple(scores),
                     (i + 1) % len(players), None if turns is None else turns - 1, passes)

    def get_successors(self, state):
        return [(a, self.move(state, a)) for a in self.legal_actions(state)]

    def winners(self, state):
        if not self.is_terminal(state):
            raise ValueError('Game has not ended')
        best = max(state.scores)
        return tuple(i for i, score in enumerate(state.scores) if score == best)
