from dataclasses import dataclass, field
from core.grid import Grid
from core.state import State
from core.path import Path
import random
import heapq
from collections import deque
from itertools import count


@dataclass(slots=True)
class SearchStats:
    generated: int = 0  # initial state + all returned successors, including duplicates
    expanded: int = 0   # states whose successors were requested
    max_frontier: int = 0


@dataclass(slots=True)
class Agent:
    name: str
    stats: SearchStats = field(default_factory=SearchStats, init=False)

    def find_path(self, grid: Grid, start: State) -> Path | None:
        raise NotImplementedError


def build_path(parent, goal_state):
    """Follow the parent links from the goal back to the start and return the Path."""
    nodes = []
    current = goal_state
    while current is not None:
        nodes.append(current)
        current = parent[current]
    nodes.reverse()
    return Path(nodes)


class ExampleAgent(Agent):
    def __init__(self):
        super().__init__('Example')

    def find_path(self, grid: Grid, start: State) -> Path | None:
        self.stats = SearchStats(generated=1, max_frontier=1)

        current = start
        nodes = [start]

        for _ in range(1000):
            if grid.is_goal(current):
                return Path(nodes)

            successors = grid.get_successors(current)

            self.stats.expanded += 1
            self.stats.generated += len(successors)

            if not successors:
                return None

            current = random.choice(successors)
            nodes.append(current)

        if grid.is_goal(current):
            return Path(nodes)

        return None


class DFSAgent(Agent):
    def __init__(self):
        super().__init__('DFS')

    def find_path(self, grid: Grid, start: State) -> Path | None:
        self.stats = SearchStats(generated=1, expanded=0, max_frontier=1)

        # Each stack entry is (state, the state it was reached from).
        # LIFO: the last entry added is the first one taken.
        stack = [(start, None)]
        visited = set()            # states already processed (marked when taken, like recursive DFS)
        parent = {}

        while stack:
            current, came_from = stack.pop()

            # The same state can be on the stack more than once; only the first
            # time it is taken counts. This also prevents infinite loops on cycles.
            if current in visited:
                continue
            visited.add(current)
            parent[current] = came_from

            if grid.is_goal(current):
                return build_path(parent, current)

            successors = grid.get_successors(current)
            self.stats.expanded += 1
            self.stats.generated += len(successors)

            # Push in reverse order so that UP ends on top of the stack
            # and is therefore visited first (UP, DOWN, LEFT, RIGHT).
            for successor in reversed(successors):
                if successor not in visited:
                    stack.append((successor, current))

            self.stats.max_frontier = max(self.stats.max_frontier, len(stack))

        return None


class BFSAgent(Agent):
    def __init__(self):
        super().__init__('BFS')

    def find_path(self, grid: Grid, start: State) -> Path | None:
        self.stats = SearchStats(generated=1, expanded=0, max_frontier=1)

        queue = deque([start])     # FIFO: the oldest state is taken first
        discovered = {start}       # states already put in the queue
        parent = {start: None}

        while queue:
            current = queue.popleft()

            if grid.is_goal(current):
                return build_path(parent, current)

            successors = grid.get_successors(current)
            self.stats.expanded += 1
            self.stats.generated += len(successors)

            for successor in successors:
                if successor not in discovered:
                    discovered.add(successor)
                    parent[successor] = current
                    queue.append(successor)

            self.stats.max_frontier = max(self.stats.max_frontier, len(queue))

        return None


class AStar(Agent):
    def __init__(self):
        super().__init__('AStar')

    def heuristic(self, grid: Grid, state: State, goals) -> int:
        """Sum over all boxes of the Manhattan distance to the nearest goal."""
        total = 0
        for box in grid.get_positions(state.boxes):
            total += min(grid.manhattan(box, goal) for goal in goals)
        return total

    def find_path(self, grid: Grid, start: State) -> Path | None:
        self.stats = SearchStats(generated=1, expanded=0, max_frontier=1)

        goals = list(grid.get_positions(grid.goals))  # a generator can be read only once
        counter = count()          # insertion numbers: earlier insertion wins when f is equal

        g_score = {start: 0}       # best known number of moves to reach each state
        parent = {start: None}

        sequence = next(counter)
        # heap entries: (f, insertion number, g, state)
        heap = [(self.heuristic(grid, start, goals), sequence, 0, start)]
        # states that are really waiting in OPEN -> insertion number of their valid heap entry
        open_entries = {start: sequence}

        while heap:
            f, sequence, g, current = heapq.heappop(heap)

            # Old heap entry of a state that was improved or already processed: ignore it.
            if open_entries.get(current) != sequence:
                continue
            del open_entries[current]

            if grid.is_goal(current):
                return build_path(parent, current)

            successors = grid.get_successors(current)
            self.stats.expanded += 1
            self.stats.generated += len(successors)

            for successor in successors:
                new_g = g + 1
                # Only accept the successor if it is new or reached with fewer moves.
                if successor in g_score and new_g >= g_score[successor]:
                    continue
                g_score[successor] = new_g
                parent[successor] = current
                sequence = next(counter)
                new_f = new_g + self.heuristic(grid, successor, goals)
                heapq.heappush(heap, (new_f, sequence, new_g, successor))
                open_entries[successor] = sequence

            self.stats.max_frontier = max(self.stats.max_frontier, len(open_entries))

        return None


AGENTS = {'Example': ExampleAgent, 'DFS': DFSAgent, 'BFS': BFSAgent, 'AStar': AStar}


def create_agent(name: str) -> Agent:
    if name not in AGENTS:
        raise ValueError(f'Unknown agent {name!r}. Available: {", ".join(AGENTS)}')
    return AGENTS[name]()
