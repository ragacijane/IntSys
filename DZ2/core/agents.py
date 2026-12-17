import random
from core.grid import Grid
from core.state import State


class Agent:
    def __init__(self, name):
        self.name = name

    def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
        """Return a legal action, or None if state is terminal.

        Depth is the maximum number of individual turns (plies),
        including the action chosen at the root.
        """
        raise NotImplementedError


class RandomAgent(Agent):
    def __init__(self, seed=None):
        super().__init__('Random')
        self.rng = random.Random(seed)

    def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
        actions = grid.legal_actions(state)
        if not actions:
            return None
        return self.rng.choice(actions)


class MaxNAgent(Agent):
    def __init__(self):
        super().__init__('MaxN')

    def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
        raise NotImplementedError('Implement MaxN')


class MinimaxAgent(Agent):
    def __init__(self):
        super().__init__('Minimax')

    def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
        raise NotImplementedError('Implement Minimax')


class MinimaxAlphaBetaAgent(Agent):
    def __init__(self):
        super().__init__('MinimaxAlphaBeta')

    def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
        raise NotImplementedError('Implement MinimaxAlphaBeta')


class NegascoutAgent(Agent):
    def __init__(self):
        super().__init__('Negascout')

    def choose_action(self, grid: Grid, state: State, depth: int) -> str | None:
        raise NotImplementedError('Implement NegaScout')


AGENTS = {'Random': RandomAgent, 'MaxN': MaxNAgent, 'Minimax': MinimaxAgent,
          'MinimaxAlphaBeta': MinimaxAlphaBetaAgent, 'Negascout': NegascoutAgent}


def create_agent(name, seed=None):
    if name == 'Human':
        return None
    return RandomAgent(seed) if name == 'Random' else AGENTS[name]()
