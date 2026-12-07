import time
import pygame
import config
from core.map_loader import load_map
from core.agents import create_agent
from gui.sprites import TileSprite, GoalSprite, AgentSprite, BoxSprite
from gui.renderer import Renderer


class Game:
    def __init__(self, map_path, agent_name):
        loaded = load_map(map_path)
        self.grid, self.start = loaded.grid, loaded.start
        self.agent = create_agent(agent_name)
        config.TILE_SIZE = min(config.MAX_HEIGHT // self.grid.rows, config.MAX_WIDTH // self.grid.cols, 96)
        if config.TILE_SIZE < 8:
            raise ValueError('Map too large for graphical display.')
        config.HEIGHT = config.TILE_SIZE * self.grid.rows
        config.WIDTH = config.TILE_SIZE * self.grid.cols
        config.RIBBON_HEIGHT = 108
        pygame.display.set_caption('Pysh It!')
        self.screen = pygame.display.set_mode((max(config.WIDTH, 580), config.HEIGHT + config.RIBBON_HEIGHT))
        self.clock = pygame.time.Clock()
        self.renderer = Renderer(self.screen)
        for r in range(self.grid.rows):
            for c in range(self.grid.cols):
                bit = self.grid.mask(r, c)
                self.renderer.tiles.add(TileSprite(r, c, bool(bit & self.grid.walls)))
                if bit & self.grid.goals:
                    self.renderer.goals.add(GoalSprite(r, c))
        self.running = True
        self.path = None
        self.elapsed = 0
        self.reset()

    def reset(self):
        self.index = 0
        self.pushes = 0
        self.progress = 0.0
        self.playing = False
        self.current = self.start
        self.sync_sprites()

    @property
    def solved(self):
        return self.grid.is_goal(self.current)

    @property
    def status(self):
        if self.solved: return 'Solved!'
        if self.path is None: return 'No solution found.'
        return 'Playing...' if self.playing else 'Paused / ready'

    def sync_sprites(self):
        self.renderer.agents.empty()
        self.renderer.boxes.empty()
        self.player_sprite = AgentSprite(*next(self.grid.get_positions(self.current.player)), self.agent.name + ".png")
        self.renderer.agents.add(self.player_sprite)
        self.box_sprites = {}
        for r, c in self.grid.get_positions(self.current.boxes):
            bit = self.grid.mask(r, c)
            sprite = BoxSprite(r, c, bool(bit & self.grid.goals))
            self.box_sprites[bit] = sprite
            self.renderer.boxes.add(sprite)

    def compute_path(self):
        start = time.perf_counter()
        path = self.agent.find_path(self.grid, self.start)
        self.elapsed = time.perf_counter() - start
        if path is not None: path.validate(self.grid, self.start)
        return path

    def run(self):
        self.path = self.compute_path()
        print(f'Agent: {self.agent.name}; time: {self.elapsed:.6f}s; {self.agent.stats}')
        print('No solution.' if self.path is None else f'Moves: {self.path.cost}; pushes: {self.path.pushes}')
        while self.running:
            dt = min(self.clock.tick(60) / 1000, 0.1)
            self.events()
            if self.playing: self.tick(dt)
            self.renderer.draw(self)

    def tick(self, dt):
        if self.path is None or self.index >= len(self.path) - 1:
            self.playing = False
            return
        target = self.path.nodes[self.index + 1]
        self.progress = min(1.0, self.progress + dt * 8)
        self.player_sprite.interpolate(next(self.grid.get_positions(target.player)), self.progress)
        removed = self.current.boxes & ~target.boxes
        added = target.boxes & ~self.current.boxes
        if removed:
            self.box_sprites[removed].interpolate(next(self.grid.get_positions(added)), self.progress)
        if self.progress >= 1:
            self.pushes += bool(removed)
            self.index += 1
            self.current = target
            self.progress = 0
            self.sync_sprites()
            if self.index == len(self.path) - 1: self.playing = False

    def finish(self):
        if self.path is None: return
        self.index = self.path.cost
        self.pushes = self.path.pushes
        self.current = self.path.nodes[-1]
        self.progress = 0
        self.playing = False
        self.sync_sprites()

    def events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_r:
                    self.reset()
                elif event.key == pygame.K_SPACE and self.path is not None and self.index < len(self.path) - 1:
                    self.playing = not self.playing
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.finish()
