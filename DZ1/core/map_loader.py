from dataclasses import dataclass
from core.grid import Grid
from core.state import State
from core.tiles import SYMBOLS


@dataclass(frozen=True, slots=True)
class LoadedMap:
    grid: Grid
    start: State
    char_map: tuple[str, ...]


def load_map(path: str) -> LoadedMap:
    with open(path, encoding='utf-8-sig') as f:
        return parse_map(f.read())


def parse_map(text: str) -> LoadedMap:
    lines = tuple(text.strip('\r\n').splitlines())
    if not lines or not lines[0] or any(len(s) != len(lines[0]) for s in lines):
        raise ValueError('Map must be a nonempty rectangle.')
    cols = len(lines[0])
    walls = goals = boxes = player = 0
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            if ch not in SYMBOLS:
                raise ValueError(f'Unknown map symbol {ch!r} at {(r, c)}.')
            bit = 1 << (r * cols + c)
            if ch == '#':
                walls |= bit
            if ch in 'G*+':
                goals |= bit
            if ch in 'B*':
                boxes |= bit
            if ch in 'A+':
                player |= bit
    grid = Grid(len(lines), cols, walls, goals)
    state = State(player, boxes)
    grid.validate_state(state)
    if not goals:
        raise ValueError('Map must contain at least one goal.')
    return LoadedMap(grid, state, lines)
