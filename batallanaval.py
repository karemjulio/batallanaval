# -*- coding: utf-8 -*-
import pygame
import random
import sys
from typing import List, Tuple, Set

# ---------------- Configuración general ----------------
WIDTH, HEIGHT = 900, 720
GRID_SIZE = 10
CELL = 48
GRID_ORIGIN = (60, 100)     # esquina sup-izq del tablero principal
PANEL_X = 620               # panel lateral
MARGIN = 2

FLEET = [("Portaaviones", 5), ("Acorazado", 4), ("Submarino", 3), ("Crucero", 3), ("Destructor", 2)]

# Estados de celda
EMPTY = 0
SHIP = 1
MISS = 2
HIT = 3

# Colores
BG = (18, 18, 22)
GRID_BG = (28, 28, 34)
LINE = (80, 80, 95)
TXT = (235, 235, 245)
ACCENT = (120, 160, 255)
OK = (80, 200, 120)
BAD = (228, 85, 85)
WATER = (120, 140, 170)
SHIP_COLOR = (90, 140, 200)
HIT_COLOR = (230, 80, 80)
MISS_COLOR = (110, 120, 140)
GHOST_OK = (100, 200, 140, 120)
GHOST_BAD = (230, 90, 90, 120)
BUTTON = (50, 50, 65)
BUTTON_H = (65, 65, 85)

pygame.init()
pygame.display.set_caption("Batalla Naval - 2 Jugadores (Pygame)")
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 22)
font_big = pygame.font.SysFont("arial", 34, bold=True)
font_small = pygame.font.SysFont("arial", 18)

# ---------------- Utilidades ----------------
def coord_to_rc(mx, my) -> Tuple[int, int]:
    gx, gy = GRID_ORIGIN
    if gx <= mx < gx + GRID_SIZE * CELL and gy <= my < gy + GRID_SIZE * CELL:
        c = (mx - gx) // CELL
        r = (my - gy) // CELL
        return int(r), int(c)
    return -1, -1

def rc_to_rect(r, c):
    gx, gy = GRID_ORIGIN
    return pygame.Rect(gx + c * CELL + MARGIN, gy + r * CELL + MARGIN, CELL - 2*MARGIN, CELL - 2*MARGIN)

def draw_button(rect, label):
    mx, my = pygame.mouse.get_pos()
    hover = rect.collidepoint(mx, my)
    pygame.draw.rect(screen, BUTTON_H if hover else BUTTON, rect, border_radius=10)
    txt = font.render(label, True, TXT)
    screen.blit(txt, txt.get_rect(center=rect.center))
    return hover

def draw_grid_base():
    gx, gy = GRID_ORIGIN
    pygame.draw.rect(screen, GRID_BG, (gx, gy, GRID_SIZE * CELL, GRID_SIZE * CELL), border_radius=8)
    for i in range(GRID_SIZE + 1):
        # líneas
        pygame.draw.line(screen, LINE, (gx, gy + i * CELL), (gx + GRID_SIZE * CELL, gy + i * CELL), 1)
        pygame.draw.line(screen, LINE, (gx + i * CELL, gy), (gx + i * CELL, gy + GRID_SIZE * CELL), 1)
    # etiquetas
    for r in range(GRID_SIZE):
        ch = chr(ord('A') + r)
        screen.blit(font_small.render(ch, True, TXT), (gx - 25, gy + r*CELL + CELL//2 - 10))
    for c in range(GRID_SIZE):
        screen.blit(font_small.render(str(c+1), True, TXT), (gx + c*CELL + CELL//2 - 8, gy - 26))

def can_place(board, r, c, length, horizontal) -> bool:
    if r < 0 or c < 0:
        return False
    if horizontal:
        if c + length > GRID_SIZE: return False
        for k in range(length):
            if board[r][c+k] == SHIP:
                return False
    else:
        if r + length > GRID_SIZE: return False
        for k in range(length):
            if board[r+k][c] == SHIP:
                return False
    return True

def place_ship(board, ships, r, c, length, horizontal) -> Set[Tuple[int,int]]:
    coords = set()
    if horizontal:
        for k in range(length):
            board[r][c+k] = SHIP
            coords.add((r, c+k))
    else:
        for k in range(length):
            board[r+k][c] = SHIP
            coords.add((r+k, c))
    ships.append(coords)
    return coords

def auto_place(board, ships):
    for _, length in FLEET:
        placed = False
        for _ in range(1000):
            horizontal = random.choice([True, False])
            r = random.randrange(GRID_SIZE)
            c = random.randrange(GRID_SIZE)
            if can_place(board, r, c, length, horizontal):
                place_ship(board, ships, r, c, length, horizontal)
                placed = True
                break
        if not placed:
            raise RuntimeError("No se pudo auto-colocar.")

def draw_board(board, reveal_ships=False):
    # pinta celdas según estado
    for r in range(GRID_SIZE):
        for c in range(GRID_SIZE):
            rect = rc_to_rect(r, c)
            val = board[r][c]
            if val == SHIP and reveal_ships:
                pygame.draw.rect(screen, SHIP_COLOR, rect, border_radius=6)
            elif val == HIT:
                pygame.draw.rect(screen, HIT_COLOR, rect, border_radius=6)
            elif val == MISS:
                pygame.draw.rect(screen, MISS_COLOR, rect, border_radius=6)

def draw_ghost(length, horizontal, good, r, c):
    if r < 0 or c < 0: return
    surf = pygame.Surface((GRID_SIZE*CELL, GRID_SIZE*CELL), pygame.SRCALPHA)
    col = GHOST_OK if good else GHOST_BAD
    if horizontal:
        for k in range(length):
            rr = r
            cc = c + k
            if 0 <= rr < GRID_SIZE and 0 <= cc < GRID_SIZE:
                pygame.draw.rect(surf, col, rc_to_rect(rr, cc).move(-GRID_ORIGIN[0], -GRID_ORIGIN[1]), border_radius=6)
    else:
        for k in range(length):
            rr = r + k
            cc = c
            if 0 <= rr < GRID_SIZE and 0 <= cc < GRID_SIZE:
                pygame.draw.rect(surf, col, rc_to_rect(rr, cc).move(-GRID_ORIGIN[0], -GRID_ORIGIN[1]), border_radius=6)
    screen.blit(surf, GRID_ORIGIN)

def fire(board, ships, r, c) -> Tuple[bool, bool]:
    """Devuelve (valido, fin_de_jugada) donde fin_de_jugada True si fue un disparo realizado (hit o miss)."""
    if r < 0 or c < 0 or r >= GRID_SIZE or c >= GRID_SIZE:
        return False, False
    if board[r][c] in (HIT, MISS):
        return False, False
    if board[r][c] == SHIP:
        board[r][c] = HIT
        # actualizar barco hundido
        for s in ships:
            if (r, c) in s:
                s.remove((r, c))
                break
        return True, True
    else:
        board[r][c] = MISS
        return True, True

def all_sunk(ships) -> bool:
    return all(len(s) == 0 for s in ships)

# ---------------- Estructuras de juego ----------------
def new_board():
    return [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

class Player:
    def __init__(self, name):
        self.name = name
        self.board = new_board()     # tablero propio
        self.ships: List[Set[Tuple[int,int]]] = []
        self.placed_index = 0        # índice de barco a colocar
        self.horizontal = True

# ---------------- Pantallas ----------------
def draw_header(title):
    screen.fill(BG)
    screen.blit(font_big.render(title, True, TXT), (60, 30))

def draw_side_panel(lines: List[str]):
    pygame.draw.rect(screen, (24, 24, 30), (PANEL_X-20, 80, WIDTH-(PANEL_X-20)-40, HEIGHT-160), border_radius=12)
    y = 100
    for ln in lines:
        screen.blit(font.render(ln, True, TXT), (PANEL_X, y))
        y += 28

def handoff_screen(next_player_name):
    # Pantalla de entrega entre turnos
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                return
        screen.fill(BG)
        text1 = font_big.render("Entrega al siguiente jugador", True, TXT)
        text2 = font.render(f"Turno de: {next_player_name}", True, ACCENT)
        text3 = font.render("Presiona ESPACIO para continuar", True, TXT)
        screen.blit(text1, text1.get_rect(center=(WIDTH//2, HEIGHT//2 - 20)))
        screen.blit(text2, text2.get_rect(center=(WIDTH//2, HEIGHT//2 + 20)))
        screen.blit(text3, text3.get_rect(center=(WIDTH//2, HEIGHT//2 + 60)))
        pygame.display.flip()
        clock.tick(60)

def main():
    p1 = Player("Jugador 1")
    p2 = Player("Jugador 2")

    # Entrada nombres (rápida)
    # Puedes cambiar los nombres aquí si quieres que sean fijos:
    # p1.name, p2.name = "Alice", "Bob"

    # Estados del flujo
    state = "place_p1"  # place_p1 -> place_p2 -> handoff -> play -> game_over
    current = p1
    opponent = p2
    message = ""
    winner = None

    # Botones
    btn_auto = pygame.Rect(PANEL_X, 400, 200, 44)
    btn_rotate = pygame.Rect(PANEL_X, 460, 200, 44)
    btn_done = pygame.Rect(PANEL_X, 520, 200, 44)

    while True:
        clock.tick(60)
        mx, my = pygame.mouse.get_pos()
        clicked = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                clicked = True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    current.horizontal = not current.horizontal
                if event.key == pygame.K_a and state.startswith("place"):
                    try:
                        # limpiar tablero previo si estaba a medias
                        current.board = new_board()
                        current.ships.clear()
                        current.placed_index = 0
                        auto_place(current.board, current.ships)
                        current.placed_index = len(FLEET)
                    except Exception:
                        message = "Auto-colocación falló. Intenta de nuevo."
                if event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()

        # ---- Render según estado ----
        if state == "place_p1" or state == "place_p2":
            draw_header(f"Coloca tu flota - {current.name}")
            draw_grid_base()
            draw_board(current.board, reveal_ships=True)

            # Panel
            left = len(FLEET) - current.placed_index
            lines = [
                "Colocación:",
                f"- Barcos restantes: {left}",
                "- Clic en el tablero para colocar",
                "- R: Rotar horizontal/vertical",
                "- A: Auto-colocar",
                "",
            ]
            if current.placed_index < len(FLEET):
                ship_name, length = FLEET[current.placed_index]
                lines.append(f"Colocando: {ship_name} (tamaño {length})")
            else:
                lines.append("Flota completa ✅")
            if message:
                lines.append("")
                lines.append(message)

            draw_side_panel(lines)

            # Botones
            hover_auto = draw_button(btn_auto, "Auto-colocar (A)")
            hover_rot = draw_button(btn_rotate, "Rotar (R)")
            hover_done = draw_button(btn_done, "Listo")

            # Fantasma de colocación
            if current.placed_index < len(FLEET):
                _, length = FLEET[current.placed_index]
                r, c = coord_to_rc(mx, my)
                good = can_place(current.board, r, c, length, current.horizontal)
                draw_ghost(length, current.horizontal, good, r, c)

            # Lógica de clics
            if clicked:
                if hover_auto:
                    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
                elif hover_rot:
                    pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
                elif hover_done:
                    if current.placed_index == len(FLEET):
                        # avanzar al siguiente estado
                        if state == "place_p1":
                            state = "place_p2"
                            current = p2
                            opponent = p1
                            message = ""
                        else:
                            state = "handoff"
                            current = p1
                            opponent = p2
                            message = ""
                    else:
                        message = "Debes colocar todos los barcos antes de continuar."
                else:
                    # click en tablero para colocar barco actual
                    if current.placed_index < len(FLEET):
                        _, length = FLEET[current.placed_index]
                        r, c = coord_to_rc(mx, my)
                        if can_place(current.board, r, c, length, current.horizontal):
                            place_ship(current.board, current.ships, r, c, length, current.horizontal)
                            current.placed_index += 1
                            message = ""
                        else:
                            message = "No cabe o se solapa. Elige otra posición."

        elif state == "handoff":
            handoff_screen(current.name)  # quien jugará ahora
            state = "play"

        elif state == "play":
            draw_header(f"Turno de {current.name} - Dispara al tablero enemigo")
            draw_grid_base()

            # Mostrar solo impactos/fallos en el tablero del oponente (radar)
            # (los barcos ocultos)
            for r in range(GRID_SIZE):
                for c in range(GRID_SIZE):
                    val = opponent.board[r][c]
                    rect = rc_to_rect(r, c)
                    if val == HIT:
                        pygame.draw.rect(screen, HIT_COLOR, rect, border_radius=6)
                    elif val == MISS:
                        pygame.draw.rect(screen, MISS_COLOR, rect, border_radius=6)

            # Panel
            lines = [
                f"Atacando a: {opponent.name}",
                "- Clic en una celda para disparar.",
                "- No puedes repetir un disparo.",
                "",
                "Leyenda:",
                "Rojo = Impacto, Gris = Agua",
            ]
            if message:
                lines.append("")
                lines.append(message)
            draw_side_panel(lines)

            # Disparo
            if clicked:
                r, c = coord_to_rc(mx, my)
                valid, done = fire(opponent.board, opponent.ships, r, c)
                if valid and done:
                    # ¿Ganó?
                    if all_sunk(opponent.ships):
                        winner = current
                        state = "game_over"
                    else:
                        # Cambiar turno
                        current, opponent = opponent, current
                        state = "handoff"
                        message = ""
                elif not valid:
                    message = "Disparo inválido (fuera o repetido)."

        elif state == "game_over":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        # reiniciar partida
                        p1.__init__(p1.name)
                        p2.__init__(p2.name)
                        current = p1
                        opponent = p2
                        state = "place_p1"
                        message = ""
                        winner = None
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()

            screen.fill(BG)
            t1 = font_big.render(f"¡{winner.name} ha ganado! 🎉", True, TXT)
            t2 = font.render("ENTER: Nueva partida    ESC: Salir", True, TXT)
            screen.blit(t1, t1.get_rect(center=(WIDTH//2, HEIGHT//2 - 10)))
            screen.blit(t2, t2.get_rect(center=(WIDTH//2, HEIGHT//2 + 36)))
            pygame.display.flip()
            continue

        # Dibujar encabezados fijos
        # marco de tablero y textos se pintan en cada estado
        # Render final de frame
        pygame.display.flip()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        pygame.quit()
        raise
