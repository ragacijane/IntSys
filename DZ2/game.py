from time import perf_counter


class Game:
    def __init__(self, grid, state, agents, depth):
        if len(agents) != len(state.players):
            raise ValueError('One agent per player is required')
        self.grid, self.initial = grid, state
        self.state, self.agents, self.depth = state, agents, depth
        self.turns = 0
        self.last_seconds = 0.0

    def apply(self, action):
        successor = self.grid.move(self.state, action)
        if successor is None:
            raise ValueError(f'Illegal action: {action!r}')
        self.state = successor
        self.turns += 1

    def select(self):
        agent = self.agents[self.state.current_player]
        if agent is None:
            raise ValueError('Human turn')
        t = perf_counter()
        action = agent.choose_action(self.grid, self.state, self.depth)
        self.last_seconds = perf_counter() - t
        if action not in self.grid.legal_actions(self.state):
            raise ValueError(f'{agent.name} returned illegal action: {action!r}')
        return action

    def reset(self):
        self.state, self.turns, self.last_seconds = self.initial, 0, 0.0

    def result(self):
        winners = self.grid.winners(self.state)
        return f'Scores: {self.state.scores}; turns: {self.turns}; ' + (
            ('Draw: ' + ', '.join(chr(65+i) for i in winners)) if len(winners) > 1
            else f'Winner: {chr(65 + winners[0])}')
