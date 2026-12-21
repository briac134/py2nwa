from PIL import Image, ImageDraw
W,H=320,240; image=Image.new('RGB',(W,H),'white'); draw=ImageDraw.Draw(image)
def color(r,g,b): return (int(r),int(g),int(b))
def fill_rect(x,y,w,h,c): draw.rectangle((int(x),int(y),int(x+w-1),int(y+h-1)),fill=c)
def set_pixel(x,y,c): image.putpixel((int(x),int(y)),c)
def get_pixel(x,y): return image.getpixel((int(x),int(y)))
def draw_string(s,x,y,c,*args): draw.text((int(x),int(y)),str(s),fill=c)
def save(path): image.save(path)
