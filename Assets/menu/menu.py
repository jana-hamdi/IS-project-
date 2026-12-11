"""
menu.py - Main menu for "Mister Bomber-B" (Pygame).

Usage from main.py:

    import pygame
    from menu import show_menu, set_window_icon

    pygame.init()
    screen = pygame.display.set_mode((600, 640))
    pygame.display.set_caption("Mister Bomber-B")
    set_window_icon()
    clock = pygame.time.Clock()

    result = show_menu(screen, clock)
    if result == "quit":
        pygame.quit()
        raise SystemExit
    action, mode = result          # action == "start", mode == "escape" or "fight"

Flow: Main menu -> (Start Game) -> Mode select -> returns ("start", mode)

Modes (edit the MODES list below to rename or change them):
    "escape" : win by reaching the exit door first
    "fight"  : win by knocking out all of the opponent's hearts

Controls: Up/Down (or Left/Right on the mode screen) + Enter, or the mouse.
ESC goes back one screen. Expects logo.png and icon.png in assets/images/.
Optional: pass a SoundManager as `sounds=` to play the "click" sound.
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
RED = (225, 70, 70)

# ---------- game modes ----------
MODES = [
    {
        "id": "escape",
        "title": "ESCAPE",
        "desc": ["Race the AI", "to the exit door.", "First one out wins!"],
    },
    {
        "id": "fight",
        "title": "FIGHT",
        "desc": ["Bomb the AI", "until its hearts", "run out. Last one wins!"],
    },
]


# ---------- helpers ----------
def _find_image(name):
    """Look for assets/images/<name> relative to this file or its parent."""
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.path.dirname(here)):
        path = os.path.join(base, "assets", "images", name)
        if os.path.exists(path):
            return path
    return None


def set_window_icon():
    """Set the window icon from assets/images/icon.png (call after set_mode)."""
    path = _find_image("D:\\Mister Bomber-B\\Assets\\icon\\icon.png")
    if path:
        pygame.display.set_icon(pygame.image.load(path))


def _load_logo(max_width, max_height=None):
    path = _find_image("D:\\Mister Bomber-B\\Assets\\logo\\logo.png")
    if path is None:
        return None
    logo = pygame.image.load(path).convert_alpha()
    ratio = min(1.0, max_width / logo.get_width())
    if max_height:
        ratio = min(ratio, max_height / logo.get_height())
    if ratio < 1.0:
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


def _click(sounds):
    if sounds is not None:
        sounds.play("click")


def _draw_button(screen, rect, label, font, selected):
    color = BTN_HOVER if selected else BTN
    pygame.draw.rect(screen, BTN_BORDER, rect.inflate(6, 6), border_radius=14)
    pygame.draw.rect(screen, color, rect, border_radius=12)
    text = font.render(label, True, BTN_TEXT_HOVER if selected else TEXT)
    screen.blit(text, text.get_rect(center=rect.center))


def _draw_heart(screen, cx, cy, size, color):
    r = size // 4
    pygame.draw.circle(screen, color, (cx - r, cy - r // 2), r)
    pygame.draw.circle(screen, color, (cx + r, cy - r // 2), r)
    pygame.draw.polygon(screen, color, [
        (cx - 2 * r, cy - r // 4), (cx + 2 * r, cy - r // 4), (cx, cy + int(1.6 * r))])


def _draw_door(screen, cx, cy, size, color):
    w, h = int(size * 0.7), size
    frame = pygame.Rect(0, 0, w, h)
    frame.center = (cx, cy)
    pygame.draw.rect(screen, color, frame, width=4, border_radius=8)
    pygame.draw.circle(screen, color, (frame.right - 10, frame.centery), 4)


# ---------- screens ----------
def _how_to_play(screen, clock, bg, sounds=None):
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
        "Escape mode: reach the exit door first",
        "Fight mode: knock out all the AI's hearts",
    ]
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                raise SystemExit
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                _click(sounds)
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


def _mode_select(screen, clock, bg, sounds=None):
    """Pick a game mode. Returns the mode id, "back", or "quit"."""
    w, h = screen.get_size()
    logo = _load_logo(int(w * 0.6), 110)
    title_font = pygame.font.SysFont("arial", 30, bold=True)
    head_font = pygame.font.SysFont("arial", 34, bold=True)
    desc_font = pygame.font.SysFont("arial", 19)
    btn_font = pygame.font.SysFont("arial", 26, bold=True)
    small = pygame.font.SysFont("arial", 18)

    card_w, card_h, gap = min(250, (w - 60) // 2), 270, 20
    total = len(MODES) * card_w + (len(MODES) - 1) * gap
    x0 = (w - total) // 2
    top = 30 + (logo.get_height() if logo else 60) + 70
    cards = [pygame.Rect(x0 + i * (card_w + gap), top, card_w, card_h)
             for i in range(len(MODES))]
    back_rect = pygame.Rect(0, 0, min(200, w - 80), 50)
    back_rect.midtop = (w // 2, top + card_h + 25)

    selected = 0          # index into MODES; len(MODES) means the Back button
    t = 0.0
    while True:
        t += clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_LEFT, pygame.K_UP):
                    selected = (selected - 1) % (len(MODES) + 1)
                elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                    selected = (selected + 1) % (len(MODES) + 1)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    _click(sounds)
                    return "back" if selected == len(MODES) else MODES[selected]["id"]
                elif event.key == pygame.K_ESCAPE:
                    _click(sounds)
                    return "back"
            if event.type == pygame.MOUSEMOTION:
                for i, rect in enumerate(cards):
                    if rect.collidepoint(event.pos):
                        selected = i
                if back_rect.collidepoint(event.pos):
                    selected = len(MODES)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(cards):
                    if rect.collidepoint(event.pos):
                        _click(sounds)
                        return MODES[i]["id"]
                if back_rect.collidepoint(event.pos):
                    _click(sounds)
                    return "back"

        screen.blit(bg, (0, 0))
        if logo:
            screen.blit(logo, logo.get_rect(midtop=(w // 2, 25)))
        head = head_font.render("Choose Your Mode", True, TEXT)
        screen.blit(head, head.get_rect(center=(w // 2, top - 32)))

        for i, (mode, rect) in enumerate(zip(MODES, cards)):
            sel = i == selected
            r = rect.move(0, -int(abs(math.sin(t * 4)) * 4) if sel else 0)
            pygame.draw.rect(screen, BTN_BORDER, r.inflate(8, 8), border_radius=18)
            pygame.draw.rect(screen, BTN_HOVER if sel else BTN, r, border_radius=14)
            fg = BTN_TEXT_HOVER if sel else TEXT
            icon_col = BTN_TEXT_HOVER if sel else (BTN_HOVER if mode["id"] == "escape" else RED)
            cx, cy = r.centerx, r.y + 62
            if mode["id"] == "escape":
                _draw_door(screen, cx, cy, 64, icon_col)
            else:
                _draw_heart(screen, cx, cy, 72, icon_col)
            title = title_font.render(mode["title"], True, fg)
            screen.blit(title, title.get_rect(center=(r.centerx, r.y + 125)))
            for j, line in enumerate(mode["desc"]):
                s = desc_font.render(line, True, fg)
                screen.blit(s, s.get_rect(center=(r.centerx, r.y + 170 + j * 26)))

        _draw_button(screen, back_rect, "Back", btn_font, selected == len(MODES))
        hint = small.render("Arrows + Enter, or use the mouse  |  ESC = back", True, MUTED)
        screen.blit(hint, hint.get_rect(center=(w // 2, h - 22)))
        pygame.display.flip()


def show_menu(screen, clock=None, sounds=None):
    """Show the menu flow. Returns ("start", mode_id) or "quit"."""
    if clock is None:
        clock = pygame.time.Clock()
    set_window_icon()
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

    def activate(action):
        """Run an action. Returns a value to leave the menu with, or None to stay."""
        _click(sounds)
        if action == "help":
            _how_to_play(screen, clock, bg, sounds)
            return None
        if action == "start":
            choice = _mode_select(screen, clock, bg, sounds)
            if choice == "quit":
                return "quit"
            if choice == "back":
                return None
            return ("start", choice)
        return "quit"

    selected = 0
    t = 0.0
    while True:
        t += clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            result = None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(items)
                elif event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(items)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    result = activate(items[selected][1])
                elif event.key == pygame.K_ESCAPE:
                    return "quit"
            if event.type == pygame.MOUSEMOTION:
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        selected = i
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for i, rect in enumerate(rects):
                    if rect.collidepoint(event.pos):
                        selected = i
                        result = activate(items[i][1])
            if result is not None:
                return result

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
    set_window_icon()
    print("Menu returned:", show_menu(screen))
    pygame.quit()
