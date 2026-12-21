import kandinsky
import ion
import time
import random

def play():
    CELL = 12
    COLS = 26
    ROWS = 16
    BG = kandinsky.color(12, 18, 28)
    BODY = kandinsky.color(36, 190, 135)
    HEAD = kandinsky.color(150, 255, 90)
    FOOD = kandinsky.color(255, 90, 95)
    xs = [0] * 400
    ys = [0] * 400
    x = 10
    y = 8
    length = 3
    direction = 3
    next_direction = 3
    score = 0
    alive = 1
    quit_game = 0
    i = 0
    nx = 0
    ny = 0
    fx = 0
    fy = 0
    ate = 0
    xs[0] = 10
    xs[1] = 9
    xs[2] = 8
    ys[0] = 8
    ys[1] = 8
    ys[2] = 8
    fx = random.randint(1, COLS - 2)
    fy = random.randint(1, ROWS - 2)
    kandinsky.fill_rect(0, 0, 320, 240, BG)
    kandinsky.draw_string("SNAKE  Score: 0", 8, 4, HEAD)
    for i in range(length):
        kandinsky.fill_rect(xs[i] * CELL, 32 + ys[i] * CELL, CELL - 1, CELL - 1, HEAD if i == 0 else BODY)
    kandinsky.fill_rect(fx * CELL, 32 + fy * CELL, CELL - 1, CELL - 1, FOOD)

    while alive and not quit_game:
        if ion.keydown(ion.KEY_BACK):
            quit_game = 1
        if ion.keydown(ion.KEY_LEFT) and direction != 3:
            next_direction = 0
        if ion.keydown(ion.KEY_UP) and direction != 2:
            next_direction = 1
        if ion.keydown(ion.KEY_DOWN) and direction != 1:
            next_direction = 2
        if ion.keydown(ion.KEY_RIGHT) and direction != 0:
            next_direction = 3
        if not quit_game:
            direction = next_direction
            nx = xs[0]
            ny = ys[0]
            if direction == 0:
                nx = nx - 1
            if direction == 1:
                ny = ny - 1
            if direction == 2:
                ny = ny + 1
            if direction == 3:
                nx = nx + 1
            ate = nx == fx and ny == fy
            if nx <= 0 or nx >= COLS - 1 or ny <= 0 or ny >= ROWS - 1:
                alive = 0
            for i in range(length - (0 if ate else 1)):
                if nx == xs[i] and ny == ys[i]:
                    alive = 0
            if alive:
                if not ate:
                    kandinsky.fill_rect(xs[length - 1] * CELL, 32 + ys[length - 1] * CELL, CELL - 1, CELL - 1, BG)
                for i in range(length - 1, 0, -1):
                    xs[i] = xs[i - 1]
                    ys[i] = ys[i - 1]
                xs[0] = nx
                ys[0] = ny
                if ate:
                    length = length + 1
                    score = score + 1
                    kandinsky.draw_string("SNAKE  Score: " + str(score), 8, 4, HEAD)
                    fx = random.randint(1, COLS - 2)
                    fy = random.randint(1, ROWS - 2)
                    kandinsky.fill_rect(fx * CELL, 32 + fy * CELL, CELL - 1, CELL - 1, FOOD)
                kandinsky.fill_rect(xs[1] * CELL, 32 + ys[1] * CELL, CELL - 1, CELL - 1, BODY)
                kandinsky.fill_rect(xs[0] * CELL, 32 + ys[0] * CELL, CELL - 1, CELL - 1, HEAD)
            time.sleep(0.12)
    if quit_game:
        return 0
    kandinsky.draw_string("GAME OVER - OK restart / BACK quit", 28, 112, FOOD)
    while not (ion.keydown(ion.KEY_OK) or ion.keydown(ion.KEY_EXE) or ion.keydown(ion.KEY_BACK)):
        time.sleep(0.05)
    if ion.keydown(ion.KEY_BACK):
        return 0
    return 1


restart = 1
while restart:
    restart = play()
