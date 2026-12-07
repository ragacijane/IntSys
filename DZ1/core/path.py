from dataclasses import dataclass
from core.state import State
from core.grid import Grid


@dataclass(frozen=True, slots=True)
class Path:
    nodes: list[State]

    def __iter__(self):
        return iter(self.nodes)

    def __len__(self):
        return len(self.nodes)

    @property
    def cost(self):
        return max(0, len(self.nodes) - 1)

    @property
    def pushes(self):
        return sum(a.boxes != b.boxes for a, b in zip(self.nodes, self.nodes[1:]))

    def validate(self, grid: Grid, start: State):
        if not self.nodes or self.nodes[0] != start:
            raise ValueError('Path must start at the initial state.')
        for state in self.nodes:
            grid.validate_state(state)
        for a, b in zip(self.nodes, self.nodes[1:]):
            if b not in grid.get_successors(a):
                raise ValueError('Illegal state transition.')
        if not grid.is_goal(self.nodes[-1]):
            raise ValueError('Path does not end at a goal state.')
