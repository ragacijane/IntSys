import os
import pygame
import config


class BaseSprite(pygame.sprite.Sprite):
    _images = {}

    @classmethod
    def load_image(cls, file_name):
        key = (file_name, config.TILE_SIZE)

        if key not in cls._images:
            path = os.path.join(config.IMG_FOLDER, file_name)

            img = pygame.image.load(path).convert_alpha()

            img = pygame.transform.smoothscale(
                img,
                (config.TILE_SIZE, config.TILE_SIZE)
            )

            cls._images[key] = img

        return cls._images[key]

    def __init__(self, row, col, file_name):
        super().__init__()

        self.image = self.load_image(file_name)
        self.rect = self.image.get_rect()

        self.place_to(row, col)

    def place_to(self, row, col):
        self.row = row
        self.col = col

        self.rect.topleft = (
            col * config.TILE_SIZE,
            row * config.TILE_SIZE
        )

    def interpolate(self, target, progress):
        r, c = target

        self.rect.topleft = (
            round(
                (self.col + (c - self.col) * progress)
                * config.TILE_SIZE
            ),
            round(
                (self.row + (r - self.row) * progress)
                * config.TILE_SIZE
            )
        )


class TileSprite(BaseSprite):
    def __init__(self, row, col, wall):
        file_name = "wall.png" if wall else "floor.png"

        super().__init__(row, col, file_name)


class GoalSprite(BaseSprite):
    def __init__(self, row, col):
        super().__init__(row, col, "goal.png")


class BoxSprite(BaseSprite):
    def __init__(self, row, col, on_goal=False):
        super().__init__(row, col, "box.png")
        self.set_on_goal(on_goal)

    def set_on_goal(self, on_goal):
        file_name = (
            "box_on_goal.png" if on_goal else "box.png"
        )

        self.image = self.load_image(file_name)


class AgentSprite(BaseSprite):
    def __init__(self, row, col, file_name):
        super().__init__(row, col, file_name)