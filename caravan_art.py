"""Original pixel scenery drawn on a small canvas with a fixed palette."""
import math
import pygame as pg

STOPS = [(45, 120), (150, 95), (254, 116), (355, 91), (475, 117), (591, 91)]
ROAD = [STOPS[0], (82, 130), (111, 124), STOPS[1], (184, 101), (214, 120),
        STOPS[2], (288, 111), (322, 101), STOPS[3], (393, 87), (429, 106),
        STOPS[4], (508, 124), (549, 108), STOPS[5]]
def map_sprites(path):
    """Load six landmarks and two walk poses; mirror the originals for westbound trips."""
    sheet = pg.image.load(path).convert_alpha()
    sprites = []
    for row in range(2):
        for col in range(4):
            w,h = sheet.get_size()
            cell = sheet.subsurface((col*w//4,row*h//2,w//4,h//2))
            sprites.append(cell.subsurface(cell.get_bounding_rect(min_alpha=32)).copy())
    walking = sprites[6:]
    return sprites[:6], [walking, [pg.transform.flip(frame,True,False) for frame in walking]]


def road_position(start, end, fraction):
    """Interpolate along the same bends and road segments the player sees."""
    points = ROAD[min(start,end)*3:max(start,end)*3+1]
    if start > end:
        points = points[::-1]
    lengths = [math.dist(a,b) for a,b in zip(points,points[1:])]
    distance = sum(lengths)*fraction
    for a,b,length in zip(points,points[1:],lengths):
        if distance <= length:
            return pg.Vector2(a).lerp(b, distance/length)
        distance -= length
    return pg.Vector2(points[-1])
