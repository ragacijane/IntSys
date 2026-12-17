import argparse
from config import GAME_FOLDER
from core.agents import AGENTS, create_agent
from core.map_loader import load_map
from game import Game


def main():
    p = argparse.ArgumentParser(description='SlipPy')
    choices = ['Human', *AGENTS]
    p.add_argument('map', nargs='?', default=str(GAME_FOLDER / 'maps/map0.txt'))
    p.add_argument('players', nargs='*', metavar='AGENT', help='One agent per map player: ' + ', '.join(choices))
    p.add_argument('--rounds', type=int, default=0, help='Maximum complete rounds; 0 = unlimited')
    p.add_argument('--depth', type=int, default=6, help='Search depth in individual turns')
    p.add_argument('--seed', type=int, default=None)
    p.add_argument('--headless', action='store_true')
    args = p.parse_args()
    if args.rounds < 0 or args.depth < 1:
        p.error('rounds must be >= 0 and depth >= 1')
    try:
        grid, state = load_map(args.map, args.rounds)
        n = len(state.players)
        names = args.players or ['Human'] + ['Random'] * (n - 1)
        if len(names) != n:
            p.error(f'Map requires {n} agents; received {len(names)}')
        if any(name not in choices for name in names):
            p.error('Unknown agent; choose from ' + ', '.join(choices))
        if n > 2 and any(name in ('Minimax', 'MinimaxAlphaBeta', 'Negascout') for name in names):
            p.error('For 3–4 players use Human, Random or MaxN; other algorithms are two-player only')
        if args.headless and ('Human' in names or not args.rounds):
            p.error('headless requires only AI agents and a positive --rounds safety limit')
        agents = [create_agent(name, None if args.seed is None else args.seed + i)
                  for i, name in enumerate(names)]
        game = Game(grid, state, agents, args.depth)
        if args.headless:
            while not grid.is_terminal(game.state):
                game.apply(game.select())
            print(game.result())
        else:
            from gui.renderer import run
            run(game)
    except (ValueError, OSError, NotImplementedError, ImportError) as e:
        p.exit(1, f'Error: {e}\n')


if __name__ == '__main__':
    main()
