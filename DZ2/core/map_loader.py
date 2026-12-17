from pathlib import Path
from core.grid import Grid
from core.state import State
from config import PRESENT_VALUES


def load_map(filename, rounds=0):
    if rounds < 0:
        raise ValueError('Rounds must be nonnegative')
    lines = Path(filename).read_text(encoding='utf-8').splitlines()
    if not lines or not lines[0] or any(len(s) != len(lines[0]) for s in lines):
        raise ValueError('Map must be a nonempty rectangle')
    rows, cols = len(lines), len(lines[0])
    obstacles = presents = 0
    players = {}
    values = [0] * (rows * cols)
    for r, line in enumerate(lines):
        for c, ch in enumerate(line):
            i = r * cols + c
            bit = 1 << i
            if ch == '#':
                obstacles |= bit
            elif ch in tuple(map(str, PRESENT_VALUES)):
                presents |= bit
                values[i] = int(ch)
            elif ch in 'ABCD':
                if ch in players:
                    raise ValueError('Duplicate player: ' + ch)
                players[ch] = bit
            elif ch != '-':
                raise ValueError(f'Invalid map symbol {ch!r}')
    n = len(players)
    if not 2 <= n <= 4 or set(players) != set('ABCD'[:n]):
        raise ValueError('Map must contain A and B, optionally C and then D, exactly once each')
    grid = Grid(rows, cols, obstacles, values)
    return grid, State(tuple(players[ch] for ch in 'ABCD'[:n]), presents,
                       (0,) * n, remaining_turns=n * rounds if rounds else None)
