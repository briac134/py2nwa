import kandinsky
import ion
import time

def run():
    x = 50
    y = 50
    while True:
        if ion.keydown(ion.KEY_BACK):
            break
        if ion.keydown(ion.KEY_RIGHT):
            x = x + 1
        if ion.keydown(ion.KEY_LEFT):
            x = x - 1
        kandinsky.fill_rect(0, 0, 320, 240, kandinsky.color(0, 0, 0))
        kandinsky.fill_rect(x, y, 8, 8, kandinsky.color(0, 255, 0))
        time.sleep(0.05)

run()
