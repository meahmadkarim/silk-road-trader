"""Scenery and small signs used by the graphical interface."""
from pathlib import Path
import pygame as pg

try:
    from PIL import Image
except ImportError:
    Image = None

ASSETS = Path(__file__).parent / "assets"
INK = "#102B4C"
BLUE = "#164FAA"


TOWN_FILES = ["town-kashgar.png", "town-tash-rabat.png", "naryn-bazaar.png",
              "town-osh.png", "town-samarkand.png", "town-bukhara.png"]


def town_source_info():
    """Return the resolved source file path (and fallback flag) for each town."""
    info = []
    for name in TOWN_FILES:
        path = ASSETS / name
        if path.exists():
            info.append((path, False))
        else:
            info.append((ASSETS / "towns.png", True))
    return info


def town_scenes():
    """Load each town's full-size original; the small atlas tile is only a fallback."""
    atlas = None
    tiles = []
    for i, (path, is_fallback) in enumerate(town_source_info()):
        if not is_fallback:
            tiles.append(pg.image.load(path).convert())
        else:
            if atlas is None:
                atlas = pg.image.load(path).convert()
            w, h = atlas.get_size()
            x, y = (i % 2)*w//2, (i//2)*h//3
            tiles.append(atlas.subsurface((x,y,w//2,h//3)).copy())
    return tiles


def resample(source, size, crisp=False):
    """Scale directly from source using Lanczos for detailed art or nearest-neighbor for small pixel icons."""
    w, h = max(1, size[0]), max(1, size[1])
    if source.get_size() == (w, h):
        return source
    if crisp:
        return pg.transform.scale(source, (w, h))
    has_alpha = bool(source.get_flags() & pg.SRCALPHA or source.get_masks()[3])
    if Image is not None:
        fmt = "RGBA" if has_alpha else "RGB"
        raw = pg.image.tobytes(source, fmt)
        scaled = Image.frombytes(fmt, source.get_size(), raw).resize((w, h), Image.Resampling.LANCZOS)
        surface = pg.image.frombytes(scaled.tobytes(), (w, h), fmt)
        return surface.convert_alpha() if has_alpha else surface.convert()
    return pg.transform.smoothscale(source, (w, h))


def cover(source, size, focus=0.5):
    """Crop to the destination shape without stretching, then scale once from the original.
    focus picks the crop height: 0 keeps the top, 1 keeps the bottom."""
    w, h = max(1, size[0]), max(1, size[1])
    sw, sh = source.get_size()
    cw = min(sw, max(1, round(sh * w / h)))
    ch = min(sh, max(1, round(sw * h / w)))
    crop = pg.Rect(0, 0, cw, ch)
    crop.centerx = sw // 2
    crop.y = round((sh - crop.h) * focus)
    return resample(source.subsurface(crop), (w, h))


def navigation_icons():
    """Extract the eight illustrated signs from the reference, without its labels."""
    source = pg.image.load(ASSETS / "alpine-reference.png").convert()
    signs = {}
    for name,y in [("Market",229),("Travel",307),("Bank",379),("Cart",452),
                   ("Market News",534),("Achievements",612),("End Turn",731),("Finish Journey",818)]:
        icon = pg.Surface((64,53),pg.SRCALPHA)
        for x in range(64):
            for row in range(53):
                r,g,b,_ = source.get_at((21+x,y+row))
                ink = r<85 and g<110 and b<150
                if name == "End Turn":
                    ink = r>180 and g>180 and b>145
                if ink:
                    color = "#f0f7ec" if name in ("Market","Travel") else INK
                    icon.set_at((x,row),color)
        signs[name] = icon
    return signs


def peaks(surface,x,y,scale=1):
    """The mountain emblem above the town name."""
    for dx, height in [(0,14),(16,22),(38,15)]:
        dx, h = dx*scale, height*scale
        pg.draw.polygon(surface,INK,[(x+dx,y),(x+dx+h,y-h),(x+dx+h*2,y)])
        pg.draw.polygon(surface,"#f3f8ed",[(x+dx+h-5*scale,y-h+6*scale),(x+dx+h,y-h+scale),
                                           (x+dx+h+6*scale,y-h+8*scale),(x+dx+h,y-h+5*scale)])


def good_icon(surface,item,x,y):
    """A silk roll, tea leaf, spice heap and folded felt mark manifest rows."""
    if item == "silk":
        pg.draw.polygon(surface,"#9268a0",[(x,y+3),(x+8,y),(x+14,y+5),(x+5,y+9)])
        pg.draw.line(surface,"#e5c8e6",(x+3,y+4),(x+9,y+2),2)
    elif item == "tea":
        pg.draw.ellipse(surface,"#398466",(x,y,14,8))
        pg.draw.line(surface,"#c8dba4",(x+1,y+7),(x+12,y+2))
    elif item == "spices":
        pg.draw.polygon(surface,"#b85e32",[(x,y+8),(x+7,y),(x+14,y+8)])
        pg.draw.line(surface,"#70472c",(x,y+9),(x+14,y+9))
    else:
        for dy,color in [(5,"#a87557"),(2,"#d5ae87"),(0,"#915c49")]:
            pg.draw.rect(surface,color,(x,y+dy,14,4))
