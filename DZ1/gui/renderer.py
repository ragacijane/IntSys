import pygame
import config


class Renderer:
    def __init__(self, screen):
        self.screen = screen
        self.tiles = pygame.sprite.Group()
        self.goals = pygame.sprite.Group()
        self.boxes = pygame.sprite.Group()
        self.agents = pygame.sprite.Group()
        self.font = pygame.font.Font(None, 24)
        self.small = pygame.font.Font(None, 20)

    def draw(self, game):
        self.screen.fill((24, 32, 43))
        for group in (self.tiles, self.goals, self.boxes, self.agents):
            group.draw(self.screen)
        state = game.current
        lines = [
            f'{game.agent.name}  |  Moves: {game.index}  |  Pushes: {game.pushes}  |  Goals: {(state.boxes & game.grid.goals).bit_count()}/{game.grid.goals.bit_count()}',
            f'Expanded: {game.agent.stats.expanded}  |  Search: {game.elapsed:.4f}s',
            game.status,
            'Space: play/pause   Enter: finish   R: reset   Esc: quit']
        for i, line in enumerate(lines):
            font = self.font if i == 0 else self.small
            # Fit long text on small boards.
            image = font.render(line, True, (140, 220, 165) if i == 2 and game.solved else (226, 233, 240))
            if image.get_width() > self.screen.get_width() - 20:
                ratio = (self.screen.get_width() - 20) / image.get_width()
                image = pygame.transform.smoothscale(image, (
                self.screen.get_width() - 20, max(1, round(image.get_height() * ratio))))
            self.screen.blit(image, (10, config.HEIGHT + 8 + i * 24))
        pygame.display.flip()
