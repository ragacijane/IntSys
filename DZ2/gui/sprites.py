from functools import lru_cache
import pygame
from config import IMG_FOLDER


@lru_cache(maxsize=None)
def image(name, size):
    path = IMG_FOLDER / (name + '.png')
    if not path.exists():
        return None
    return pygame.transform.smoothscale(pygame.image.load(str(path)).convert_alpha(), (size, size))


def draw_asset(screen, name, rect):
    asset = image(name, rect.width)
    if asset is None:
        return False
    screen.blit(asset, rect)
    return True
