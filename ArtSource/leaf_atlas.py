"""Leaf atlas: 4 quadrants (bottom-left origin): (0,0) leaf cluster, (1,0) fern frond, (0,1) broad leaf, (1,1) solid."""
import sys, math, random
from PIL import Image, ImageDraw, ImageFilter
S = 512; K = 3; out = sys.argv[1]; random.seed(5)
def leaf(im, x, y, ang, L, Wd, g):
    d = ImageDraw.Draw(im); pts, ribs = [], []
    ca, sa = math.cos(ang), math.sin(ang)
    prof = lambda t: math.sin(math.pi * t ** .75) * Wd * (1 - .25 * t)
    for sg in (1, -1):
        r = [(t / 16, sg * prof(t / 16)) for t in range(17)]; pts += r if sg > 0 else r[::-1]
    T = lambda t, w: (x + ca * t * L - sa * w, y + sa * t * L + ca * w)
    d.polygon([T(*p) for p in pts], fill=(g, g, g, 255)); half = [T(t / 16, prof(t / 16)) for t in range(17)] + [T(1, 0), T(0, 0)]
    d.polygon(half, fill=(int(g * .86),) * 3 + (255,)); d.line([T(0, 0), T(.94, 0)], fill=(min(255, int(g * 1.14)),) * 3 + (255,), width=max(2, int(Wd * .10)))
def quad(fn):
    im = Image.new('RGBA', (S * K, S * K), (0, 0, 0, 0)); fn(im, S * K); return im.resize((S, S), Image.LANCZOS)
def cluster(im, n):
    c = n / 2
    for ring, (cnt, rad, L, g) in enumerate(((11, .20, .27, 175), (9, .11, .27, 208), (6, .02, .25, 240))):
        for i in range(cnt):
            a = 2 * math.pi * (i + random.random() * .5) / cnt + ring * .3; r = rad * n; leaf(im, c + math.cos(a) * r, c + math.sin(a) * r, a + random.uniform(-.35, .35), L * n * random.uniform(.85, 1.05), n * .052, int(g * random.uniform(.92, 1.05)))
def fern(im, n):
    d = ImageDraw.Draw(im)
    for i in range(24):
        t = i / 24; y = n * (.985 - .95 * t); L = n * .47 * math.sin(math.pi * min(1, (t * .9 + .12))) ** .8 * (1 - t * .55)
        for sg in (1, -1): leaf(im, n / 2, y, -math.pi / 2 + sg * (1.18 - .35 * t), L, n * .024, int(190 + 50 * t))
    d.line([(n / 2, n), (n / 2, n * .04)], fill=(225, 225, 225, 255), width=int(n * .012))
def broad(im, n):
    leaf(im, n / 2, n * .995, -math.pi / 2, n * .98, n * .40, 215); shape = im.getchannel('A'); d = ImageDraw.Draw(im)
    for i in range(9):
        t = .12 + i * .088; y = n * (1 - t)
        for sg in (1, -1): d.line([(n / 2, y), (n / 2 + sg * n * .36 * math.sin(math.pi * t ** .75), y - n * .11)], fill=(236, 236, 236, 255), width=int(n * .006))
    im.putalpha(shape)                                            # veins stay inside the leaf
    mask = Image.new('L', im.size, 255); md = ImageDraw.Draw(mask)
    for i in range(6):                                            # split edges
        t = .22 + i * .11; y = n * (1 - t)
        for sg in (1, -1): x = n / 2 + sg * n * .42; md.polygon([(x, y - n * .10), (x, y - n * .065), (n / 2 + sg * n * .15, y)], fill=0)
    a = im.getchannel('A'); im.putalpha(Image.composite(a, Image.new('L', im.size, 0), mask))
A = Image.new('RGBA', (S * 2, S * 2), (200, 200, 200, 0)); A.paste(quad(cluster), (0, S)); A.paste(quad(fern), (S, S)); A.paste(quad(broad), (0, 0)); A.paste(Image.new('RGBA', (S, S), (255, 255, 255, 255)), (S, 0))
bg = A.convert('RGB'); al = A.getchannel('A')                    # bleed colour under the transparent area to avoid dark edges
f = Image.new('RGB', A.size, (205, 205, 205)); f.paste(bg, mask=al.point(lambda v: 255 if v > 200 else 0)); f = f.filter(ImageFilter.GaussianBlur(6)); f.paste(bg, mask=al.point(lambda v: 255 if v > 200 else 0)); f.putalpha(al); f.save(out)
