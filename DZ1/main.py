import argparse
import os
import time
import config
from core.agents import AGENTS, create_agent
from core.map_loader import load_map


def main():
    parser = argparse.ArgumentParser(description='Pysh It!')
    parser.add_argument('map_file', nargs='?', default=os.path.join(config.MAP_FOLDER, 'map0.txt'))
    parser.add_argument('agent', nargs='?', choices=AGENTS, default='Example')
    parser.add_argument('--headless', action='store_true', help='Run search without Pygame')
    args = parser.parse_args()
    if args.headless:
        loaded = load_map(args.map_file);
        agent = create_agent(args.agent)
        start = time.perf_counter();
        path = agent.find_path(loaded.grid, loaded.start);
        elapsed = time.perf_counter() - start
        if path is None:
            print('No solution.')
        else:
            path.validate(loaded.grid, loaded.start)
            print(f'Moves: {path.cost}; pushes: {path.pushes}')
        print(f'{agent.stats}; time: {elapsed:.6f}s')
        return
    import pygame
    from game import Game
    pygame.init()
    try:
        Game(args.map_file, args.agent).run()
    finally:
        pygame.quit()


if __name__ == '__main__': main()
