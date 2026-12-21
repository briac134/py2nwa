import kandinsky
import ion
import time

kandinsky.fill_rect(0, 0, 320, 240, kandinsky.color(248, 248, 240))
kandinsky.draw_string("Hello from py2nwa!", 20, 40, kandinsky.color(24, 76, 130))
kandinsky.draw_string("Press OK, EXE or BACK", 20, 70, kandinsky.color(64, 64, 64))
kandinsky.fill_rect(20, 92, 150, 8, kandinsky.color(36, 183, 164))

while not (ion.keydown(ion.KEY_OK) or ion.keydown(ion.KEY_EXE) or ion.keydown(ion.KEY_BACK)):
    time.sleep(0.05)
