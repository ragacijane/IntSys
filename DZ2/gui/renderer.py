import pygame
from threading import Thread
from queue import Queue, Empty
from time import perf_counter
from config import TILE_SIZE, FPS, SLIDE_SECONDS_PER_CELL, PLAYER_COLORS
from core.grid import PASS
from gui.sprites import draw_asset


def run(game):
    pygame.init()
    grid = game.grid
    size = min(TILE_SIZE, max(8, 1000 // grid.cols), max(8, 650 // grid.rows))
    n = len(game.state.players)
    w, h = max(640, grid.cols * size), grid.rows * size
    offset_x = (w - grid.cols * size) // 2
    screen = pygame.display.set_mode((w, h + 154))
    pygame.display.set_caption('SlipPy!')
    font = pygame.font.Font(None, 25)
    small = pygame.font.Font(None, 20)
    present_font = pygame.font.Font(None, max(12, int(size * .42)))
    clock = pygame.time.Clock()
    keys = {pygame.K_UP: 'UP', pygame.K_RIGHT: 'RIGHT', pygame.K_DOWN: 'DOWN', pygame.K_LEFT: 'LEFT'}
    animation = None
    paused = False
    error = ''
    printed = False
    ai_thread = None
    ai_results = Queue()
    generation = 0

    def think(agent, state, depth, token):
        start_time = perf_counter()
        try:
            action = agent.choose_action(grid, state, depth)
            ai_results.put((token, action, perf_counter() - start_time, None))
        except Exception as exc:
            ai_results.put((token, None, perf_counter() - start_time, exc))

    def begin(action):
        nonlocal animation
        state = game.state
        target = grid.move(state, action)
        if target is None:
            return
        if action == PASS:
            game.apply(action)
            return
        path = grid.action_path(state, action)
        start = state.players[state.current_player]
        animation = (action, [start] + path, 0.0)

    def text(s, x, y, f=font, color=(232, 235, 246)):
        screen.blit(f.render(s, True, color), (x, y))

    try:
        running = True
        while running:
            dt = min(clock.tick(FPS) / 1000, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused
                    elif event.key == pygame.K_r:
                        generation += 1
                        game.reset()
                        animation = None
                        error = ''
                        printed = False
                    elif (event.key in keys and not paused and not animation and not error
                          and not grid.is_terminal(game.state)
                          and game.agents[game.state.current_player] is None):
                        begin(('STEP_' if event.mod & pygame.KMOD_SHIFT else '') + keys[event.key])
            if not running:
                break
            if not paused and not error:
                if animation:
                    action, path, elapsed = animation
                    elapsed += dt
                    if elapsed >= (len(path) - 1) * SLIDE_SECONDS_PER_CELL:
                        game.apply(action)
                        animation = None
                    else:
                        animation = (action, path, elapsed)
                elif not grid.is_terminal(game.state):
                    try:
                        if grid.legal_actions(game.state) == [PASS]:
                            begin(PASS)
                        elif game.agents[game.state.current_player] is not None:
                            if ai_thread is None:
                                agent = game.agents[game.state.current_player]
                                ai_thread = Thread(
                                    target=think,
                                    args=(agent, game.state, game.depth, generation),
                                    daemon=True,
                                )
                                ai_thread.start()
                            elif not ai_thread.is_alive():
                                ai_thread = None
                                try:
                                    token, action, elapsed, exc = ai_results.get_nowait()
                                except Empty:
                                    raise ValueError('AI thread finished without a result')
                                if token == generation:
                                    if exc is not None:
                                        raise ValueError(f'{type(exc).__name__}: {exc}')
                                    game.last_seconds = elapsed
                                    if action not in grid.legal_actions(game.state):
                                        raise ValueError(f'Illegal action: {action!r}')
                                    begin(action)
                    except (ValueError, NotImplementedError) as exc:
                        error = str(exc)
            state = game.state
            shown_presents = state.presents
            shown_scores = list(state.scores)
            moving = None
            if animation:
                _, path, elapsed = animation
                progress = elapsed / SLIDE_SECONDS_PER_CELL
                index = min(int(progress), len(path) - 2)
                fraction = progress - index
                for bit in path[1:index + 1]:
                    if bit & shown_presents:
                        shown_scores[state.current_player] += grid.values[bit.bit_length() - 1]
                        shown_presents ^= bit
                r1, c1 = next(grid.get_positions(path[index]))
                r2, c2 = next(grid.get_positions(path[index + 1]))
                moving = (r1 + (r2 - r1) * fraction, c1 + (c2 - c1) * fraction)
            screen.fill((24, 27, 41))
            for r in range(grid.rows):
                for c in range(grid.cols):
                    bit = grid.mask(r, c)
                    rect = pygame.Rect(offset_x + c * size, r * size, size, size)
                    obstacle = bool(bit & grid.obstacles)
                    if not draw_asset(screen, 'obstacle' if obstacle else 'floor', rect):
                        pygame.draw.rect(screen, (64, 67, 91) if obstacle else (
                            (211, 205, 232) if (r + c) % 2 else (230, 225, 244)), rect)
                        pygame.draw.rect(screen, (45, 48, 68) if obstacle else (188, 182, 213), rect, 1)
                    if bit & shown_presents:
                        value = grid.values[r * grid.cols + c]

                        if not draw_asset(screen, f'present{value}', rect):
                            colors = {
                                1: (65, 170, 100),
                                3: (65, 135, 220),
                                5: (220, 50, 65)
                            }

                            color = colors[value]
                            x, y = rect.center
                            a = int(size * 0.6)

                            box = pygame.Rect(
                                x - a // 2, y - a // 2, a, a
                            )

                            pygame.draw.rect(screen, color, box, border_radius=4)

                            ribbon = (255, 210, 60)
                            width = max(2, a // 6)

                            pygame.draw.line(
                                screen, ribbon,
                                (x, box.top), (x, box.bottom), width
                            )

                            pygame.draw.line(
                                screen, ribbon,
                                (box.left, y), (box.right, y), width
                            )

                            pygame.draw.rect(
                                screen, (30, 30, 30), box, 2,
                                border_radius=4
                            )
            for i, bit in enumerate(state.players):
                r, c = moving if moving is not None and i == state.current_player else next(grid.get_positions(bit))
                rect = pygame.Rect(offset_x + round(c * size), round(r * size), size, size)
                if not draw_asset(screen, f'player{chr(65 + i)}', rect):
                    pygame.draw.circle(screen, (35, 38, 52), rect.center, max(3, int(size * .36)))
                    pygame.draw.circle(screen, PLAYER_COLORS[i], rect.center, max(2, int(size * .32)))
                    label = present_font.render(chr(65 + i), True, (255, 255, 255))
                    screen.blit(label, label.get_rect(center=rect.center))
            names = [a.name if a else 'Human' for a in game.agents]
            for i, name in enumerate(names):
                x, y = 12 + (i % 2) * (w // 2), h + 10 + (i // 2) * 26
                text(f'{chr(65 + i)} ({name}): {shown_scores[i]}', x, y, color=PLAYER_COLORS[i])
            limit = 'unlimited' if state.remaining_turns is None else str((game.turns + state.remaining_turns) // n)
            round_number = (game.turns + n - 1) // n if grid.is_terminal(state) else game.turns // n + 1
            text(
                f'Round {round_number} / {limit} | Presents: {shown_presents.bit_count()} | AI: {game.last_seconds:.3f}s',
                12, h + 64, small)
            if grid.is_terminal(state):
                msg = game.result()
                if not printed:
                    print(msg)
                    printed = True
            elif error:
                msg = 'Error: ' + error
            else:
                msg = ('Paused | ' if paused else '') + f'Turn: {chr(65 + state.current_player)} ({names[state.current_player]})'
                if ai_thread is not None and ai_thread.is_alive():
                    msg += ' | Thinking...'
            text(msg, 12, h + 89, small)
            text('Arrows: slide | Shift+arrows: step | Space: pause | R: reset | Esc: quit', 12, h + 117, small)
            pygame.display.flip()
    finally:
        pygame.quit()
