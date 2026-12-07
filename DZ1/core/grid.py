from core.state import State

DIRECTIONS = ('UP', 'DOWN', 'LEFT', 'RIGHT')


class Grid:
    def __init__(self, rows: int, cols: int, walls: int, goals: int):
        if rows <= 0 or cols <= 0:
            raise ValueError('Invalid grid dimensions.')
        self.rows, self.cols = rows, cols
        self.board_mask = (1 << (rows * cols)) - 1
        if (walls | goals) & ~self.board_mask or walls & goals:
            raise ValueError('Invalid walls or goals.')
        self.walls, self.goals = walls, goals
        self.left_edge = sum(1 << (r * cols) for r in range(rows))
        self.right_edge = self.left_edge << (cols - 1)

    def in_bounds(self, r, c):
        return 0 <= r < self.rows and 0 <= c < self.cols

    def mask(self, r, c):
        if not self.in_bounds(r, c):
            raise ValueError('Position outside board.')
        return 1 << (r * self.cols + c)

    def get_positions(self, mask):
        """Yield (row, col) for each set bit, in row-major order."""
        if mask & ~self.board_mask:
            raise ValueError('Mask outside board.')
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
        raise ValueError(f'Unknown direction: {direction}')

    def validate_state(self, state):
        p, b = state.player, state.boxes
        if p <= 0 or p.bit_count() != 1 or b < 0:
            raise ValueError('Invalid player or box mask.')
        if (p | b) & ~self.board_mask or (p | b) & self.walls or p & b:
            raise ValueError('Invalid object placement.')
        if b.bit_count() != self.goals.bit_count():
            raise ValueError('Number of boxes must equal number of goals.')

    def move(self, state: State, direction: str) -> State | None:
        p = self.shift(state.player, direction)
        if not p or p & self.walls:
            return None
        if not p & state.boxes:
            return State(p, state.boxes)
        q = self.shift(p, direction)
        if not q or q & (self.walls | state.boxes):
            return None
        return State(p, state.boxes ^ p ^ q)

    def get_successors(self, state: State) -> list[State]:
        result = []
        for direction in DIRECTIONS:
            successor = self.move(state, direction)
            if successor is not None:
                result.append(successor)
        return result

    def is_goal(self, state: State) -> bool:
        return state.boxes == self.goals

    @staticmethod
    def manhattan(a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])
