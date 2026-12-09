"""
menu.py - Main menu for "Mister Bomber-B" (Pygame).

Usage from main.py:

    import pygame
    from menu import show_menu

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    choice = show_menu(screen, clock)   # returns "start" or "quit"
    if choice == "quit":
        pygame.quit()
        raise SystemExit
    # ... otherwise start the game loop

Controls: Up/Down arrows + Enter, or the mouse (hover + click).
Expects logo.png (and optionally icon.png) inside assets/images/.
"""
import os
import math
import pygame

# ---------- colors ----------
BG_TOP = (28, 32, 52)
BG_BOTTOM = (12, 14, 26)
TEXT = (245, 240, 225)
MUTED = (160, 165, 185)
BTN = (52, 58, 88)
BTN_HOVER = (255, 170, 40)
BTN_BORDER = (20, 22, 36)
BTN_TEXT_HOVER = (40, 20, 10)


def _find_image(name):
    """Look for assets/images/<name> relative to this file or its parent."""
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.path.dirname(here)):
        path = os.path.join(base, "assets", "images", name)
        if os.path.exists(path):
            return path
    return None


def _load_logo(max_width):
    path = _find_image("logo.png")
    if path is None:
        return None
    logo = pygame.image.load(path).convert_alpha()
    if logo.get_width() > max_width:
        ratio = max_width / logo.get_width()
        size = (int(logo.get_width() * ratio), int(logo.get_height() * ratio))
        logo = pygame.transform.smoothscale(logo, size)
    return logo


def _gradient(size):
    w, h = size
    surf = pygame.Surface(size)
    for y in range(h):
        t = y / max(h - 1, 1)
        color = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        pygame.draw.line(surf, color, (0, y), (w, y))
    return surf


def _draw_button(screen, rect, label, font, selected):
    color = BTN_HOVER if selected else BTN
    pygame.draw.rect(screen, BTN_BORDER, rect.inflate(6, 6), border_radius=14)
    pygame.draw.rect(screen, color, rect, border_radius=12)
    text = font.render(label, True, BTN_TEXT_HOVER if selected else TEXT)
    screen.blit(text, text.get_rect(center=rect.center))


def _how_to_play(screen, clock, bg):
    w, h = screen.get_size()
    title_font = pygame.font.SysFont("arial", 40, bold=True)
    font = pygame.font.SysFont("arial", 24)
    small = pygame.font.SysFont("arial", 20)
    lines = [
        "Arrow keys  -  move",
        "SPACE  -  place a bomb",
        "Bomb explodes after 2.5 seconds in a + shape",
        "Explosions destroy boxes and hurt anyone nearby",
        "Each player has 3 hearts",
        "Win: reach the exit door first, or knock out the AI",
    ]
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                return
        screen.blit(bg, (0, 0))
        title = title_font.render("How to Play", True, BTN_HOVER)
        screen.blit(title, title.get_rect(center=(w // 2, 70)))
        y = 150
        for line in lines:
            surf = font.render(line, True, TEXT)
            screen.blit(surf, surf.get_rect(center=(w // 2, y)))
            y += 46
        hint = small.render("Press any key to go back", True, MUTED)
        screen.blit(hint, hint.get_rect(center=(w // 2, h - 40)))
        pygame.display.flip()
        clock.tick(60)


def show_menu(screen, clock=None):
    """Show the main menu. Returns "start" or "quit"."""
    if clock is None:
        clock = pygame.time.Clock()
    w, h = screen.get_size()
    bg = _gradient((w, h))
    logo = _load_logo(int(w * 0.92))
    btn_font = pygame.font.SysFont("arial", 30, bold=True)
    small = pygame.font.SysFont("arial", 18)

    items = [("Start Game", "start"), ("How to Play", "help"), ("Quit", "quit")]
    btn_w, btn_h, gap = min(300, w - 80), 58, 18
    logo_h = logo.get_height() if logo else 80
    top = 30 + logo_h + 50
    rects = []
    for i in range(len(items)):
        rect = pygame.Rect(0, 0, btn_w, btn_h)
        rect.centerx = w // 2
        rect.y = top + i * (btn_h + gap)
        rects.append(rect)

    selected = 0
    t = 0.0
    while True:
        dt = clock.tick(60) / 1000.0
        t += dt
        mouse = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(items)
                elif event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(items)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    action = items[selected][1]
                    if action == "help":
                        _how_to_play(screen, clock, bg)
                    else:
                        return action
                elif event.key == pygame.K_ESCAPE:
                    return "quit"
            if event.type == pygame.MOUSEMOTION:
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        selected = i
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        action = items[i][1]
                        if action == "help":
                            _how_to_play(screen, clock, bg)
                        else:
                            return action

        screen.blit(bg, (0, 0))

        # logo with a small floating animation
        if logo:
            bob = int(math.sin(t * 2.0) * 5)
            screen.blit(logo, logo.get_rect(midtop=(w // 2, 30 + bob)))
        else:
            fallback = pygame.font.SysFont("arial", 48, bold=True).render(
                "MISTER BOMBER-B", True, BTN_HOVER)
            screen.blit(fallback, fallback.get_rect(center=(w // 2, 90)))

        for i, (label, _) in enumerate(items):
            _draw_button(screen, rects[i], label, btn_font, i == selected)

        hint = small.render("Up/Down + Enter, or use the mouse", True, MUTED)
        screen.blit(hint, hint.get_rect(center=(w // 2, h - 28)))

        pygame.display.flip()


if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((600, 640))
    pygame.display.set_caption("Mister Bomber-B")
    icon_path = _find_image("icon.png")
    if icon_path:
        pygame.display.set_icon(pygame.image.load(icon_path))
    print("Menu returned:", show_menu(screen))
    pygame.quit()
