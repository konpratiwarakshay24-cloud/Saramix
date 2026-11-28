#!/usr/bin/env python3
"""Generate the Ember & Clay sample-shop illustrations as SVG files.

Usage: python make_images.py <images-dir>
Every object is drawn in an 800 x 800 space with its ground contact at y = G,
centred on x = 400, so place() can drop it into any scene.
"""
import math
import os
import random
import sys

OUT = sys.argv[1]
G = 610


# ---------------------------------------------------------------- colour --
def h2r(h):
    h = h.lstrip('#')
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def r2h(c):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(round(v)))) for v in c)


def mix(a, b, t):
    A, B = h2r(a), h2r(b)
    return r2h([A[i] + (B[i] - A[i]) * t for i in range(3)])


def lt(c, t):
    return mix(c, '#ffffff', t)


def dk(c, t):
    return mix(c, '#1c130d', t)


GLAZES = {
    'terracotta': dict(base='#b45a37', speck='#4e2414', n=80, gloss=1.0),
    'oat':        dict(base='#e2d5bd', speck='#6f5236', n=150, gloss=.8),
    'tide':       dict(base='#3d6d8c', speck='#17303f', n=60, gloss=1.1),
    'sage':       dict(base='#93a28b', speck='#45533f', n=80, gloss=.8),
    'charcoal':   dict(base='#3c3a37', speck='#141312', n=40, gloss=1.2),
    'blush':      dict(base='#d9a596', speck='#7f4c3e', n=80, gloss=.9),
    'moss':       dict(base='#6c7a4c', speck='#2c351e', n=70, gloss=.9),
    'sand':       dict(base='#cdb28a', speck='#634a2c', n=120, gloss=.7),
    'chalk':      dict(base='#eeeae2', speck='#8a8073', n=50, gloss=.7),
    'raw':        dict(base='#c39875', speck='#76513a', n=55, gloss=0),
    'bisque':     dict(base='#e2c9b0', speck='#9a7558', n=35, gloss=0),
}

BACKDROPS = {
    'cream': ('#efe5d8', '#dfd0bc'),
    'rose':  ('#f0e0d9', '#e0c9bf'),
    'mist':  ('#e2e7e1', '#cfd7ce'),
    'sky':   ('#dde5ea', '#c9d4db'),
    'sand':  ('#eee2cd', '#ddcaab'),
    'stone': ('#e7e2db', '#d3cbbf'),
}


# ------------------------------------------------------------- svg defs --
class Ctx:
    def __init__(self):
        self.n = 0
        self.defs = []
        self.cache = {}

    def uid(self, k):
        self.n += 1
        return f'{k}{self.n}'


def _stops(stops):
    out = []
    for st in stops:
        a = f' stop-opacity="{st[2]}"' if len(st) > 2 else ''
        out.append(f'<stop offset="{st[0]}" stop-color="{st[1]}"{a}/>')
    return ''.join(out)


def lin(ctx, stops, x1=0, y1=0, x2=1, y2=0):
    i = ctx.uid('l')
    ctx.defs.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{_stops(stops)}</linearGradient>')
    return f'url(#{i})'


def rad(ctx, stops, cx=.5, cy=.5, r=.5, fx=None, fy=None):
    i = ctx.uid('r')
    f = f' fx="{fx}" fy="{fy}"' if fx is not None else ''
    ctx.defs.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}"{f}>{_stops(stops)}</radialGradient>')
    return f'url(#{i})'


def cyl(ctx, b):
    return lin(ctx, [(0, dk(b, .30)), (.14, dk(b, .10)), (.34, lt(b, .16)), (.52, b), (.80, dk(b, .14)), (1, dk(b, .36))])


def sphere(ctx, b):
    return rad(ctx, [(0, lt(b, .22)), (.5, b), (1, dk(b, .38))], cx=.42, cy=.40, r=.68, fx=.34, fy=.30)


def clip(ctx, d):
    i = ctx.uid('c')
    ctx.defs.append(f'<clipPath id="{i}"><path d="{d}"/></clipPath>')
    return i


def clip_ell(ctx, cx, cy, rx, ry):
    i = ctx.uid('c')
    ctx.defs.append(f'<clipPath id="{i}"><ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}"/></clipPath>')
    return i


def blur(ctx, s):
    k = f'b{s}'
    if k not in ctx.cache:
        i = ctx.uid('f')
        ctx.defs.append(f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{s}"/></filter>')
        ctx.cache[k] = i
    return ctx.cache[k]


# --------------------------------------------------------- surface bits --
def speckle(ctx, cid, box, gk, seed, density=1.0):
    g = GLAZES[gk]
    r = random.Random(seed)
    x0, y0, x1, y1 = box
    n = int(g['n'] * density * (x1 - x0) * (y1 - y0) / (250 * 310))
    dots = []
    for _ in range(n):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        rr = r.choice([.8, 1.1, 1.4, 1.8, 2.4])
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr}" opacity="{r.uniform(.35, .85):.2f}"/>')
    return f'<g clip-path="url(#{cid})" fill="{g["speck"]}">{"".join(dots)}</g>'


def gloss_rect(ctx, cid, x, y0, y1, w, gk):
    a = .26 * GLAZES[gk]['gloss']
    if a <= 0:
        return ''
    return (f'<g clip-path="url(#{cid})">'
            f'<rect x="{x}" y="{y0}" width="{w}" height="{y1 - y0}" rx="{w / 2}" fill="#fff" opacity="{a:.2f}" filter="url(#{blur(ctx, 7)})"/>'
            f'<rect x="{x + w * .3:.1f}" y="{y0 + 10}" width="{w * .25:.1f}" height="{(y1 - y0) * .55:.1f}" rx="{w * .12:.1f}" fill="#fff" opacity="{min(a * 1.4, .6):.2f}" filter="url(#{blur(ctx, 2)})"/></g>')


def gloss_ell(ctx, cid, cx, cy, rx, ry, rot, gk):
    a = .3 * GLAZES[gk]['gloss']
    if a <= 0:
        return ''
    return (f'<g clip-path="url(#{cid})">'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({rot} {cx} {cy})" fill="#fff" opacity="{a:.2f}" filter="url(#{blur(ctx, 9)})"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * .35:.1f}" ry="{ry * .3:.1f}" transform="rotate({rot} {cx} {cy})" fill="#fff" opacity="{min(a * 1.3, .6):.2f}" filter="url(#{blur(ctx, 3)})"/></g>')


def wave(x0, x1, y, r, amp=4.5, drip=.2):
    pts, x = [], x0 - 12
    while x <= x1 + 24:
        dy = r.uniform(-amp, amp)
        if r.random() < drip:
            dy += r.uniform(7, 16)
        pts.append((x, y + dy))
        x += r.uniform(15, 24)
    d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for i in range(1, len(pts) - 1):
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        d += f' Q{pts[i][0]:.1f},{pts[i][1]:.1f} {mx:.1f},{my:.1f}'
    d += f' L{pts[-1][0]:.1f},{pts[-1][1]:.1f}'
    return d, pts[0][0], pts[-1][0]


def foot(ctx, cid, x0, x1, yline, ybot, seed, gk):
    """Unglazed clay band at the base, with a wavy glaze line and drips."""
    if gk in ('raw', 'bisque'):
        return ''
    r = random.Random(seed)
    d, xs, xe = wave(x0, x1, yline, r)
    area = d + f' L{xe:.1f},{ybot + 30} L{xs:.1f},{ybot + 30} Z'
    fid = clip(ctx, area)
    b = GLAZES[gk]['base']
    return (f'<g clip-path="url(#{cid})"><path d="{area}" fill="{cyl(ctx, GLAZES["raw"]["base"])}"/>'
            f'{speckle(ctx, fid, (x0, yline - 20, x1, ybot + 5), "raw", seed + 5, 1.4)}'
            f'<path d="{d}" fill="none" stroke="{dk(b, .3)}" stroke-width="3.5" stroke-opacity=".55"/></g>')


def shadow(ctx, cx, cy, rx, ry, a=.30):
    f = rad(ctx, [(0, '#2b1a0f', a), (.55, '#2b1a0f', round(a * .5, 3)), (1, '#2b1a0f', 0)])
    core = rad(ctx, [(0, '#2b1a0f', round(a * 1.2, 3)), (1, '#2b1a0f', 0)])
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{f}"/>'
            f'<ellipse cx="{cx}" cy="{cy - ry * .15:.1f}" rx="{rx * .62:.1f}" ry="{ry * .45:.1f}" fill="{core}"/>')


def rim(ctx, cx, cy, rx, ry, b, wall=10, inside=None):
    lip = lin(ctx, [(0, lt(b, .22)), (1, lt(b, .04))], 0, 0, 0, 1)
    fill = inside or lin(ctx, [(0, dk(b, .42)), (.6, dk(b, .2)), (1, dk(b, .08))], 0, 0, 0, 1)
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{lip}"/>'
            f'<ellipse cx="{cx}" cy="{cy + wall * .12:.1f}" rx="{rx - wall}" ry="{ry - wall * .32:.1f}" fill="{fill}"/>')


def place(svg, X, Y, s=1.0):
    return f'<g transform="translate({X} {Y}) scale({s}) translate(-400 -{G})">{svg}</g>'


def bez(p, t):
    u = 1 - t
    return tuple(u ** 3 * p[0][i] + 3 * u * u * t * p[1][i] + 3 * u * t * t * p[2][i] + t ** 3 * p[3][i] for i in (0, 1))


def bez_tan(p, t):
    u = 1 - t
    return tuple(3 * u * u * (p[1][i] - p[0][i]) + 6 * u * t * (p[2][i] - p[1][i]) + 3 * t * t * (p[3][i] - p[2][i]) for i in (0, 1))


def leaf(ctx, x, y, ang, L, bend, ca, cb, w=.17, rib=True):
    W = L * w
    d = (f'M0,0 C{W:.1f},{-L * .25:.1f} {W * .9 + bend:.1f},{-L * .7:.1f} {bend:.1f},{-L:.1f} '
         f'C{-W * .7 + bend:.1f},{-L * .72:.1f} {-W:.1f},{-L * .28:.1f} 0,0 Z')
    g = lin(ctx, [(0, ca), (1, cb)])
    out = f'<g transform="translate({x:.1f} {y:.1f}) rotate({ang:.1f})"><path d="{d}" fill="{g}"/>'
    if rib:
        out += (f'<path d="M0,-4 Q{bend * .45:.1f},{-L * .5:.1f} {bend * .95:.1f},{-L * .94:.1f}" fill="none" '
                f'stroke="{lt(cb, .35)}" stroke-width="{max(1.2, L / 140):.1f}" stroke-opacity=".55"/>')
    return out + '</g>'


# --------------------------------------------------------------- objects --
def mug(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    x0, x1, top, bot = 245, 495, 300, G
    cx, rx, ry = (x0 + x1) / 2, (x1 - x0) / 2, 22
    o = [shadow(ctx, cx + 45, bot + 2, 205, 24)]
    hd = f'M{x1 - 10},{top + 60} C{x1 + 110},{top + 42} {x1 + 120},{top + 226} {x1 - 10},{top + 234}'
    o.append(f'<path d="{hd}" fill="none" stroke="{cyl(ctx, b)}" stroke-width="36" stroke-linecap="round"/>')
    if GLAZES[gk]['gloss']:
        o.append(f'<path d="{hd}" fill="none" stroke="{lt(b, .35)}" stroke-width="5" stroke-linecap="round" stroke-opacity=".35" transform="translate(-4 -7)"/>')
    body = (f'M{x0},{top} L{x0},{bot - 36} Q{x0},{bot} {x0 + 36},{bot} L{x1 - 36},{bot} '
            f'Q{x1},{bot} {x1},{bot - 36} L{x1},{top} A{rx},{ry} 0 0 1 {x0},{top} Z')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (x0, top - ry, x1, bot), gk, seed))
    o.append(gloss_rect(ctx, cid, x0 + 46, top + 24, bot - 80, 28, gk))
    o.append(foot(ctx, cid, x0, x1, bot - 50, bot, seed + 3, gk))
    o.append(rim(ctx, cx, top, rx, ry, b, 12))
    return ''.join(o)


def tumbler(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    top, bot, rx, ry = 320, G, 100, 19
    body = (f'M300,{top} C292,410 284,520 302,{bot - 26} Q308,{bot} 336,{bot} L464,{bot} '
            f'Q492,{bot} 498,{bot - 26} C516,520 508,410 500,{top} A{rx},{ry} 0 0 1 300,{top} Z')
    o = [shadow(ctx, 430, bot + 2, 150, 22)]
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (286, top - ry, 514, bot), gk, seed))
    o.append(gloss_rect(ctx, cid, 322, top + 26, bot - 70, 24, gk))
    o.append(foot(ctx, cid, 286, 514, bot - 44, bot, seed + 3, gk))
    o.append(rim(ctx, 400, top, rx, ry, b, 10))
    return ''.join(o)


def tumblers(ctx, gk, seed=1, bare=False):
    return place(tumbler(ctx, gk, seed), 312, 585, .86) + place(tumbler(ctx, gk, seed + 40), 482, 628, 1)


def teapot(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    o = [shadow(ctx, 430, G + 2, 215, 25)]
    spout = ('M292,505 C255,500 230,470 214,420 L190,364 Q188,352 200,350 L208,350 '
             'Q216,352 218,362 C234,402 252,425 292,432 Z')
    o.append(f'<path d="{spout}" fill="{lin(ctx, [(0, dk(b, .25)), (.5, lt(b, .1)), (1, dk(b, .2))], 0, 0, 1, 1)}"/>')
    o.append(f'<ellipse cx="203" cy="351" rx="9" ry="3.5" transform="rotate(-18 203 351)" fill="{dk(b, .55)}"/>')
    body = ('M268,402 C244,452 248,548 322,592 Q346,610 372,610 L428,610 Q454,610 478,592 '
            'C552,548 556,452 532,402 C510,362 460,350 400,350 C340,350 290,362 268,402 Z')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{sphere(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (246, 350, 554, 610), gk, seed))
    o.append(gloss_ell(ctx, cid, 322, 440, 34, 66, 22, gk))
    o.append(foot(ctx, cid, 246, 554, G - 36, G, seed + 3, gk))
    o.append(f'<ellipse cx="400" cy="362" rx="88" ry="15" fill="{dk(b, .45)}"/>')
    lid = 'M320,362 C324,322 358,306 400,306 C442,306 476,322 480,362 A80,13 0 0 1 320,362 Z'
    o.append(f'<path d="{lid}" fill="{sphere(ctx, b)}"/>')
    o.append(f'<path d="M384,309 C380,288 390,280 400,280 C410,280 420,288 416,309 Z" fill="{sphere(ctx, b)}"/>')
    cane = [(300, 394), (292, 214), (508, 214), (500, 394)]
    cd = f'M{cane[0][0]},{cane[0][1]} C{cane[1][0]},{cane[1][1]} {cane[2][0]},{cane[2][1]} {cane[3][0]},{cane[3][1]}'
    o.append(f'<path d="{cd}" fill="none" stroke="#86643f" stroke-width="13" stroke-linecap="round"/>')
    o.append(f'<path d="{cd}" fill="none" stroke="#c7a273" stroke-width="4" stroke-linecap="round" stroke-opacity=".75" transform="translate(-3 -2)"/>')
    for t in (.28, .5, .72):
        x, y = bez(cane, t)
        tx, ty = bez_tan(cane, t)
        n = math.hypot(tx, ty)
        px, py = -ty / n * 8, tx / n * 8
        o.append(f'<line x1="{x - px:.1f}" y1="{y - py:.1f}" x2="{x + px:.1f}" y2="{y + py:.1f}" stroke="#5a4028" stroke-width="3"/>')
    for x in (300, 500):
        o.append(f'<ellipse cx="{x}" cy="394" rx="13" ry="9" fill="{lt(b, .08)}"/>')
    return ''.join(o)


def dripper_set(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    o = [shadow(ctx, 425, G + 2, 160, 22)]
    top, bot = 505, G
    cup = (f'M304,{top} L304,{bot - 26} Q304,{bot} 330,{bot} L470,{bot} Q496,{bot} 496,{bot - 26} '
           f'L496,{top} A96,18 0 0 1 304,{top} Z')
    cid = clip(ctx, cup)
    o.append(f'<path d="{cup}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (304, top, 496, bot), gk, seed))
    o.append(foot(ctx, cid, 304, 496, bot - 36, bot, seed + 3, gk))
    hd = 'M528,334 C606,330 606,432 486,430'
    o.append(f'<path d="{hd}" fill="none" stroke="{cyl(ctx, b)}" stroke-width="24" stroke-linecap="round"/>')
    band = 'M280,500 L280,512 A120,22 0 0 0 520,512 L520,500 A120,22 0 0 1 280,500 Z'
    o.append(f'<path d="{band}" fill="{cyl(ctx, dk(b, .08))}"/>')
    o.append(f'<ellipse cx="400" cy="500" rx="120" ry="22" fill="{lin(ctx, [(0, dk(b, .1)), (1, lt(b, .1))], 0, 0, 0, 1)}"/>')
    cone = 'M250,290 C262,360 330,452 344,496 L456,496 C470,452 538,360 550,290 A150,27 0 0 1 250,290 Z'
    cc = clip(ctx, cone)
    o.append(f'<path d="{cone}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cc, (250, 263, 550, 496), gk, seed + 9))
    o.append(gloss_rect(ctx, cc, 292, 312, 430, 22, gk))
    if bare:
        o.append(rim(ctx, 400, 290, 150, 27, b, 11))
    else:
        paper = lin(ctx, [(0, '#d8cdbb'), (1, '#f4eee4')], 0, 0, 0, 1)
        o.append(rim(ctx, 400, 290, 150, 27, b, 11, paper))
        o.append(f'<ellipse cx="400" cy="300" rx="70" ry="10" fill="{rad(ctx, [(0, "#5c3b25"), (1, "#3a2416")])}"/>')
        o.append(f'<path d="M261,292 A139,23.5 0 0 1 539,292 L539,277 A139,23.5 0 0 0 261,277 Z" '
                 f'fill="{lin(ctx, [(0, "#fbf8f2"), (1, "#e6ddcf")], 0, 0, 0, 1)}"/>')
    return ''.join(o)


def bowl(ctx, gk, seed=1, rx=175, depth=145, bare=False):
    b = GLAZES[gk]['base']
    cx, fh = 400, 14
    bot = G - fh
    rimY = bot - depth
    ry = rx * .2
    body = (f'M{cx - rx},{rimY} C{cx - rx},{rimY + depth * .8:.1f} {cx - rx * .5:.1f},{bot} {cx - rx * .3:.1f},{bot} '
            f'L{cx + rx * .3:.1f},{bot} C{cx + rx * .5:.1f},{bot} {cx + rx},{rimY + depth * .8:.1f} {cx + rx},{rimY} '
            f'A{rx},{ry:.1f} 0 0 1 {cx - rx},{rimY} Z')
    o = [shadow(ctx, cx + 30, G + 2, rx * 1.05, rx * .14)]
    fx0, fx1 = cx - rx * .27, cx + rx * .27
    fc = b if gk == 'bisque' else GLAZES['raw']['base']
    o.append(f'<path d="M{fx0:.1f},{bot - 6} L{fx1:.1f},{bot - 6} L{fx1 - 4:.1f},{G - 3} Q{fx1 - 5:.1f},{G} {fx1 - 10:.1f},{G} '
             f'L{fx0 + 10:.1f},{G} Q{fx0 + 5:.1f},{G} {fx0 + 4:.1f},{G - 3} Z" fill="{cyl(ctx, fc)}"/>')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (cx - rx, rimY - ry, cx + rx, bot), gk, seed))
    o.append(gloss_ell(ctx, cid, cx - rx * .55, rimY + depth * .42, rx * .14, depth * .28, 18, gk))
    inside = lin(ctx, [(0, dk(b, .3)), (.5, dk(b, .06)), (1, lt(b, .12))], 0, 0, 0, 1)
    o.append(rim(ctx, cx, rimY, rx, ry, b, 9, inside))
    return ''.join(o)


def pebble_bowls(ctx, gk, seed=1, bare=False):
    return (place(bowl(ctx, gk, seed, 175, 145), 360, 598, 1)
            + place(bowl(ctx, gk, seed + 21, 175, 140), 562, 630, .68)
            + place(bowl(ctx, gk, seed + 11, 175, 150), 212, 642, .5))


def plates(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    edge = dk(b, .1) if gk == 'bisque' else GLAZES['raw']['base']
    cx, rx, ry, th, step = 400, 250, 74, 12, 16
    tops = [520 + 2 * step, 520 + step, 520]
    o = [shadow(ctx, cx + 30, tops[0] + th + 30, 280, 86, .26)]
    for cy in tops:
        band = (f'M{cx - rx},{cy} L{cx - rx},{cy + th} A{rx},{ry} 0 0 0 {cx + rx},{cy + th} '
                f'L{cx + rx},{cy} A{rx},{ry} 0 0 1 {cx - rx},{cy} Z')
        o.append(f'<path d="{band}" fill="{cyl(ctx, edge)}"/>')
        o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{lin(ctx, [(0, lt(b, .1)), (1, dk(b, .12))], 0, 0, 0, 1)}"/>')
    cy = tops[-1]
    cid = clip_ell(ctx, cx, cy, rx, ry)
    o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{rad(ctx, [(0, lt(b, .14)), (.7, b), (1, dk(b, .1))], cx=.45, cy=.4, r=.65)}"/>')
    o.append(f'<ellipse cx="{cx}" cy="{cy + 5}" rx="{rx * .63:.1f}" ry="{ry * .6:.1f}" '
             f'fill="{lin(ctx, [(0, dk(b, .12)), (1, lt(b, .08))], 0, 0, 0, 1)}" stroke="{lt(b, .25)}" stroke-width="2.5" stroke-opacity=".7"/>')
    o.append(speckle(ctx, cid, (cx - rx, cy - ry, cx + rx, cy + ry), gk, seed, .9))
    o.append(gloss_ell(ctx, cid, cx - 95, cy - 32, 70, 16, -8, gk))
    o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 1}" ry="{ry - .5}" fill="none" stroke="{lt(b, .3)}" stroke-width="2" stroke-opacity=".6"/>')
    return ''.join(o)


def lemon(ctx, x, y, s=1.0, rot=0):
    skin = rad(ctx, [(0, '#f8e27a'), (.55, '#e8c13a'), (1, '#b48514')], cx=.42, cy=.4, r=.7, fx=.32, fy=.28)
    nub = '#d2a92a'
    return (f'<ellipse cx="{x + 8 * s:.1f}" cy="{y + 28 * s:.1f}" rx="{46 * s:.1f}" ry="{11 * s:.1f}" fill="#2b1a0f" opacity=".24" filter="url(#{blur(ctx, 5)})"/>'
            f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">'
            f'<ellipse cx="-50" cy="0" rx="10" ry="7" fill="{nub}"/><ellipse cx="50" cy="0" rx="10" ry="7" fill="{nub}"/>'
            f'<ellipse cx="0" cy="0" rx="52" ry="37" fill="{skin}"/>'
            f'<ellipse cx="-16" cy="-15" rx="16" ry="7" fill="#fff" opacity=".45" filter="url(#{blur(ctx, 3)})"/></g>')


def platter(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    cx, cy, rx, ry, th = 400, 535, 290, 102, 15
    o = [shadow(ctx, cx + 30, cy + th + 34, 300, 96, .26)]
    band = (f'M{cx - rx},{cy} L{cx - rx},{cy + th} A{rx},{ry} 0 0 0 {cx + rx},{cy + th} '
            f'L{cx + rx},{cy} A{rx},{ry} 0 0 1 {cx - rx},{cy} Z')
    o.append(f'<path d="{band}" fill="{cyl(ctx, dk(b, .1))}"/>')
    cid = clip_ell(ctx, cx, cy, rx, ry)
    o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{rad(ctx, [(0, lt(b, .16)), (.7, b), (1, dk(b, .12))], cx=.45, cy=.4, r=.65)}"/>')
    o.append(f'<ellipse cx="{cx}" cy="{cy + 6}" rx="{rx - 38}" ry="{ry - 15}" '
             f'fill="{lin(ctx, [(0, dk(b, .14)), (1, lt(b, .06))], 0, 0, 0, 1)}" stroke="{lt(b, .25)}" stroke-width="2.5" stroke-opacity=".7"/>')
    o.append(speckle(ctx, cid, (cx - rx, cy - ry, cx + rx, cy + ry), gk, seed, .8))
    o.append(gloss_ell(ctx, cid, cx - 120, cy - 50, 80, 14, -10, gk))
    if not bare:
        o.append(leaf(ctx, 300, 500, -112, 120, 10, '#4d7340', '#86a85d', .22))
        o.append(leaf(ctx, 290, 512, -70, 100, -8, '#557c45', '#90b066', .22))
        o.append(lemon(ctx, 340, 522, 1, -14))
        o.append(lemon(ctx, 520, 512, .9, -28))
        o.append(lemon(ctx, 448, 552, 1.02, 8))
    return ''.join(o)


def cellar(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    cx, rx, fh, depth = 400, 168, 14, 176
    bot = G - fh
    rimY = bot - depth
    ry = rx * .22
    body = (f'M{cx - rx},{rimY} C{cx - rx - 6},{rimY + depth * .62:.1f} {cx - rx * .62:.1f},{bot} {cx - rx * .28:.1f},{bot} '
            f'L{cx + rx * .28:.1f},{bot} C{cx + rx * .62:.1f},{bot} {cx + rx + 6},{rimY + depth * .62:.1f} {cx + rx},{rimY} '
            f'A{rx},{ry:.1f} 0 0 1 {cx - rx},{rimY} Z')
    o = [shadow(ctx, cx + 30, G + 2, rx * 1.1, 24)]
    fx0, fx1 = cx - rx * .26, cx + rx * .26
    fc = b if gk == 'bisque' else GLAZES['raw']['base']
    o.append(f'<path d="M{fx0:.1f},{bot - 6} L{fx1:.1f},{bot - 6} L{fx1 - 4:.1f},{G - 3} Q{fx1 - 5:.1f},{G} {fx1 - 10:.1f},{G} '
             f'L{fx0 + 10:.1f},{G} Q{fx0 + 5:.1f},{G} {fx0 + 4:.1f},{G - 3} Z" fill="{cyl(ctx, fc)}"/>')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (cx - rx - 6, rimY - ry, cx + rx + 6, bot), gk, seed))
    o.append(gloss_ell(ctx, cid, cx - rx * .55, rimY + depth * .45, 22, 48, 16, gk))
    o.append(foot(ctx, cid, cx - rx - 6, cx + rx + 6, bot - 34, bot, seed + 3, gk))
    o.append(rim(ctx, cx, rimY, rx, ry, b, 16))
    if not bare:
        irx, iry, icy = rx - 16, ry - 16 * .32, rimY + 16 * .12
        sc = clip_ell(ctx, cx, icy, irx, iry)
        salt = lin(ctx, [(0, '#e3ddd2'), (1, '#fbf9f4')], 0, 0, 0, 1)
        o.append(f'<g clip-path="url(#{sc})"><ellipse cx="{cx}" cy="{icy + 10:.1f}" rx="{irx - 14:.1f}" ry="{iry:.1f}" fill="{salt}"/>')
        r = random.Random(seed + 77)
        for _ in range(70):
            x = r.uniform(cx - irx + 24, cx + irx - 24)
            y = r.uniform(icy - iry * .1, icy + iry * .9)
            w = r.uniform(3, 7)
            o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{w * .8:.1f}" transform="rotate({r.uniform(0, 90):.0f} {x:.1f} {y:.1f})" '
                     f'fill="{r.choice(["#ffffff", "#f1ede6", "#d9d2c6"])}"/>')
        o.append('</g>')
        sp = 'M432,{0} L590,{1}'.format(rimY + 4, rimY - 176)
        o.append(f'<path d="{sp}" stroke="#ad7d4d" stroke-width="15" stroke-linecap="round"/>')
        o.append(f'<path d="{sp}" stroke="#dcb383" stroke-width="4" stroke-linecap="round" stroke-opacity=".8" transform="translate(-4 -2)"/>')
        o.append(f'<ellipse cx="436" cy="{rimY + 6}" rx="20" ry="7" fill="#f6f3ed"/>')
    return ''.join(o)


def branch(ctx, pts, r, n=9, size=1.0):
    cols = ['#a3a27b', '#8e9068', '#b9b28d']
    d = f'M{pts[0][0]},{pts[0][1]} C{pts[1][0]},{pts[1][1]} {pts[2][0]},{pts[2][1]} {pts[3][0]},{pts[3][1]}'
    o = [f'<path d="{d}" fill="none" stroke="#7d6b4c" stroke-width="3" stroke-linecap="round"/>']
    for k in range(n):
        t = .22 + .76 * k / (n - 1)
        x, y = bez(pts, t)
        tx, ty = bez_tan(pts, t)
        ang = math.degrees(math.atan2(ty, tx))
        side = 1 if k % 2 else -1
        a = ang + side * 44
        L = r.uniform(16, 22) * size * (1.15 - .4 * t)
        lx, ly = x + math.cos(math.radians(a)) * L * .9, y + math.sin(math.radians(a)) * L * .9
        o.append(f'<ellipse cx="{lx:.1f}" cy="{ly:.1f}" rx="{L:.1f}" ry="{L * .36:.1f}" transform="rotate({a:.0f} {lx:.1f} {ly:.1f})" fill="{cols[k % 3]}"/>')
    x, y = pts[3]
    tx, ty = bez_tan(pts, 1)
    a = math.degrees(math.atan2(ty, tx))
    o.append(f'<ellipse cx="{x + math.cos(math.radians(a)) * 10:.1f}" cy="{y + math.sin(math.radians(a)) * 10:.1f}" rx="13" ry="5" transform="rotate({a:.0f} {x + math.cos(math.radians(a)) * 10:.1f} {y + math.sin(math.radians(a)) * 10:.1f})" fill="{cols[0]}"/>')
    return ''.join(o)


def moon_vase(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    o = [shadow(ctx, 430, 608, 200, 26)]
    body = ('M368,274 L368,300 C262,318 236,402 238,454 C242,556 318,608 400,608 '
            'C482,608 558,556 562,454 C564,402 538,318 432,300 L432,274 Z')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{sphere(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (236, 270, 564, 608), gk, seed))
    o.append(gloss_ell(ctx, cid, 318, 404, 40, 78, 28, gk))
    o.append(foot(ctx, cid, 236, 564, G - 40, 608, seed + 3, gk))
    o.append(f'<ellipse cx="400" cy="274" rx="38" ry="9" fill="{lin(ctx, [(0, lt(b, .25)), (1, b)], 0, 0, 0, 1)}"/>')
    o.append(f'<ellipse cx="400" cy="275" rx="26" ry="5.5" fill="{dk(b, .55)}"/>')
    if not bare:
        r = random.Random(seed + 9)
        o.append(branch(ctx, [(397, 279), (388, 210), (350, 140), (290, 96)], r))
        o.append(branch(ctx, [(403, 279), (412, 200), (430, 130), (468, 64)], r, 10))
        o.append(branch(ctx, [(400, 279), (410, 236), (470, 196), (548, 176)], r, 8, .9))
    return ''.join(o)


def bud_vase(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    o = [shadow(ctx, 425, G + 2, 120, 20)]
    body = (f'M384,238 L384,298 C384,330 328,336 326,384 L326,{G - 30} Q326,{G} 356,{G} L444,{G} '
            f'Q474,{G} 474,{G - 30} L474,384 C472,336 416,330 416,298 L416,238 Z')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (326, 234, 474, G), gk, seed))
    o.append(gloss_rect(ctx, cid, 344, 390, G - 90, 24, gk))
    o.append(foot(ctx, cid, 326, 474, G - 44, G, seed + 3, gk))
    o.append(f'<ellipse cx="400" cy="238" rx="22" ry="6" fill="{lin(ctx, [(0, lt(b, .25)), (1, b)], 0, 0, 0, 1)}"/>')
    o.append(f'<ellipse cx="400" cy="238.5" rx="12" ry="3.5" fill="{dk(b, .55)}"/>')
    if not bare:
        stem = [(400, 240), (396, 170), (410, 120), (432, 78)]
        o.append(f'<path d="M400,240 C396,170 410,120 432,78" fill="none" stroke="#5f7a46" stroke-width="3.5" stroke-linecap="round"/>')
        x, y = bez(stem, .35)
        o.append(leaf(ctx, x, y, -48, 64, 8, '#4d7340', '#86a85d', .2))
        x, y = bez(stem, .55)
        o.append(leaf(ctx, x, y, 38, 52, -6, '#557c45', '#90b066', .2))
        fx, fy = 432, 74
        for i in range(8):
            a = i * 45 + 10
            o.append(f'<ellipse cx="{fx}" cy="{fy - 24}" rx="10" ry="23" transform="rotate({a} {fx} {fy})" fill="#f6efe4" stroke="#e1d4c1" stroke-width="1.5"/>')
        o.append(f'<circle cx="{fx}" cy="{fy}" r="11" fill="{rad(ctx, [(0, "#f0c25a"), (1, "#c98d24")])}"/>')
    return ''.join(o)


def planter(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    o = [shadow(ctx, 430, G + 2, 195, 24)]
    o.append(f'<ellipse cx="400" cy="430" rx="156" ry="27" fill="{lin(ctx, [(0, lt(b, .22)), (1, lt(b, .04))], 0, 0, 0, 1)}"/>')
    if bare:
        o.append(f'<ellipse cx="400" cy="433" rx="142" ry="22" fill="{dk(b, .35)}"/>')
    else:
        o.append(f'<ellipse cx="400" cy="433" rx="142" ry="22" fill="{lin(ctx, [(0, "#2b1f17"), (1, "#4a372a")], 0, 0, 0, 1)}"/>')
        greens = [('#3f6a3c', '#6f9a57'), ('#4e7c45', '#86ad63'), ('#36603a', '#5f8a4e')]
        spec = [(-78, 150, -34, -20), (-55, 205, -26, -30), (-32, 255, -16, -25), (-12, 295, -6, -15),
                (10, 305, 4, 18), (32, 262, 14, 26), (55, 210, 24, 30), (76, 150, 32, 22)]
        spec.sort(key=lambda s: -abs(s[0]))
        for i, (a, L, dx, bend) in enumerate(spec):
            ca, cb = greens[i % 3]
            o.append(leaf(ctx, 400 + dx, 440, a, L, bend, ca, cb, .16))
    body = f'M256,454 L284,{G - 24} Q288,{G} 312,{G} L488,{G} Q512,{G} 516,{G - 24} L544,454 A144,25 0 0 1 256,454 Z'
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (256, 440, 544, G), gk, seed))
    o.append(gloss_rect(ctx, cid, 300, 476, G - 60, 24, gk))
    o.append(foot(ctx, cid, 256, 544, G - 40, G, seed + 3, gk))
    band = 'M244,430 L244,454 A156,27 0 0 0 556,454 L556,430 A156,27 0 0 1 244,430 Z'
    bc = clip(ctx, band)
    o.append(f'<path d="{band}" fill="{cyl(ctx, lt(b, .04))}"/>')
    o.append(speckle(ctx, bc, (244, 430, 556, 481), gk, seed + 1))
    return ''.join(o)


def candle(ctx, gk, seed=1, bare=False):
    b = GLAZES[gk]['base']
    x0, x1, top, bot = 282, 518, 440, G
    rx, ry = 118, 22
    o = []
    if not bare:
        o.append(f'<circle cx="400" cy="370" r="230" fill="{rad(ctx, [(0, "#ffd98a", .5), (.45, "#ffd98a", .14), (1, "#ffd98a", 0)])}"/>')
    o.append(shadow(ctx, 430, bot + 2, 170, 24))
    body = (f'M{x0},{top} L{x0},{bot - 28} Q{x0},{bot} {x0 + 28},{bot} L{x1 - 28},{bot} '
            f'Q{x1},{bot} {x1},{bot - 28} L{x1},{top} A{rx},{ry} 0 0 1 {x0},{top} Z')
    cid = clip(ctx, body)
    o.append(f'<path d="{body}" fill="{cyl(ctx, b)}"/>')
    o.append(speckle(ctx, cid, (x0, top - ry, x1, bot), gk, seed))
    o.append(gloss_rect(ctx, cid, x0 + 26, top + 22, bot - 62, 24, gk))
    o.append(foot(ctx, cid, x0, x1, bot - 42, bot, seed + 3, gk))
    o.append(rim(ctx, 400, top, rx, ry, b, 10))
    if not bare:
        wc = clip_ell(ctx, 400, top + 1.2, rx - 10, ry - 3.2)
        wax = lin(ctx, [(0, '#e6d7bb'), (1, '#f8f0e1')], 0, 0, 0, 1)
        o.append(f'<g clip-path="url(#{wc})"><ellipse cx="400" cy="{top + 13}" rx="{rx - 12}" ry="{ry - 5}" fill="{wax}"/>'
                 f'<ellipse cx="400" cy="{top + 13}" rx="34" ry="5.5" fill="#dcc79e" opacity=".75"/></g>')
        o.append(f'<path d="M400,{top + 12} Q403,{top - 2} 399,{top - 14}" fill="none" stroke="#2a1f19" stroke-width="3" stroke-linecap="round"/>')
        fl = (f'M399,{top - 98} C411,{top - 70} 419,{top - 48} 413,{top - 30} C408,{top - 17} 390,{top - 17} 386,{top - 30} '
              f'C380,{top - 48} 387,{top - 70} 399,{top - 98} Z')
        ff = rad(ctx, [(0, '#fffdf2'), (.45, '#ffe39a'), (.8, '#ffb347'), (1, '#ff8a2b', .85)], cx=.5, cy=.72, r=.62)
        o.append(f'<path d="{fl}" fill="{ff}"/>')
        o.append(f'<ellipse cx="399" cy="{top - 26}" rx="5" ry="8" fill="#6f93d6" opacity=".45"/>')
    return ''.join(o)


# -------------------------------------------------------------- scenes --
def backdrop(ctx, W, H, hz, wall, table, grain=False, seed=3):
    gw = lin(ctx, [(0, lt(wall, .32)), (1, wall)], 0, 0, 0, 1)
    gt = lin(ctx, [(0, dk(table, .05)), (1, lt(table, .14))], 0, 0, 0, 1)
    glow = rad(ctx, [(0, '#ffffff', .55), (1, '#ffffff', 0)])
    o = [f'<rect width="{W}" height="{H}" fill="{gw}"/>',
         f'<ellipse cx="{W * .28:.0f}" cy="{H * .22:.0f}" rx="{W * .6:.0f}" ry="{H * .5:.0f}" fill="{glow}"/>',
         f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="{gt}"/>',
         f'<rect y="{hz}" width="{W}" height="3" fill="{dk(table, .14)}" opacity=".35"/>']
    if grain:
        r = random.Random(seed)
        lines = []
        for _ in range(16):
            y = r.uniform(hz + 12, H - 6)
            d = f'M0,{y:.1f}'
            x = 0
            while x < W:
                x2 = x + r.uniform(90, 200)
                d += f' Q{(x + x2) / 2:.0f},{y + r.uniform(-5, 5):.1f} {x2:.0f},{y + r.uniform(-2, 2):.1f}'
                x = x2
            lines.append(f'<path d="{d}" fill="none" stroke="{dk(table, .2)}" stroke-width="{r.uniform(1, 2.2):.1f}" opacity=".22"/>')
        o.extend(lines)
    return ''.join(o)


def write_svg(path, W, H, ctx, body, title):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img">'
           f'<title>{title}</title><defs>{"".join(ctx.defs)}</defs>{body}</svg>\n')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(svg)
    return len(svg)


PRODUCTS = [
    # id, name, draw fn, backdrop, glazes, rough bbox in object space (x0, y0, x1, y1)
    ('ember-mug', 'Ember Mug', mug, 'sky', ['terracotta', 'oat', 'charcoal'], (245, 278, 625, 636)),
    ('tide-tumblers', 'Tide Tumblers', tumblers, 'sand', ['tide', 'sage', 'chalk'], (214, 319, 596, 653)),
    ('hearth-teapot', 'Hearth Teapot', teapot, 'rose', ['charcoal', 'sage', 'oat'], (188, 214, 560, 636)),
    ('brew-pour-over', 'Brew Pour-over Set', dripper_set, 'mist', ['chalk', 'terracotta', 'tide'], (250, 253, 606, 636)),
    ('pebble-bowls', 'Pebble Bowls', pebble_bowls, 'stone', ['oat', 'sage', 'blush'], (124, 416, 681, 655)),
    ('dune-plates', 'Dune Dinner Plate', plates, 'sky', ['sand', 'chalk', 'charcoal'], (150, 446, 650, 680)),
    ('shore-platter', 'Shore Serving Platter', platter, 'cream', ['tide', 'chalk', 'sand'], (110, 433, 690, 680)),
    ('pinch-salt-cellar', 'Pinch Salt Cellar', cellar, 'mist', ['blush', 'oat', 'moss'], (226, 240, 600, 636)),
    ('moon-vase', 'Moon Vase', moon_vase, 'rose', ['oat', 'charcoal', 'blush'], (236, 60, 564, 636)),
    ('reed-bud-vase', 'Reed Bud Vase', bud_vase, 'cream', ['moss', 'chalk', 'tide'], (320, 22, 480, 636)),
    ('fern-planter', 'Fern Planter', planter, 'stone', ['terracotta', 'sand', 'charcoal'], (200, 130, 600, 636)),
    ('glow-candle', 'Glow Candle', candle, 'sand', ['sage', 'charcoal', 'blush'], (270, 335, 530, 636)),
]


def fit(bbox):
    """Scale and position so the object fills the 800 x 800 frame."""
    x0, y0, x1, y1 = bbox
    s = min(600 / (x1 - x0), 580 / (y1 - y0), 1.45)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    X = 400 - (cx - 400) * s
    Y = 425 - (cy - G) * s
    return round(X, 1), round(Y, 1), round(s, 3), round(Y - 50 * s)



def main():
    total = 0
    count = 0
    for pid, name, fn, bd, glazes, bbox in PRODUCTS:
        seed = sum(map(ord, pid))
        wall, table = BACKDROPS[bd]
        X, Y, sc, hz = fit(bbox)
        for gk in glazes:
            ctx = Ctx()
            body = backdrop(ctx, 800, 800, hz, wall, table) + place(fn(ctx, gk, seed), X, Y, sc)
            total += write_svg(os.path.join(OUT, 'products', f'{pid}-{gk}.svg'), 800, 800, ctx, body, f'{name}, {gk} glaze')
            count += 1

    # hero
    ctx = Ctx()
    body = backdrop(ctx, 1000, 1000, 720, '#eadccb', '#d5bf9f', grain=True)
    body += place(moon_vase(ctx, 'oat', 5), 330, 760, 1.15)
    body += place(teapot(ctx, 'charcoal', 6), 690, 772, 1.0)
    body += place(mug(ctx, 'terracotta', 7), 215, 892, .78)
    body += place(bowl(ctx, 'sage', 8), 805, 908, .62)
    body += lemon(ctx, 585, 930, .95, -10)
    total += write_svg(os.path.join(OUT, 'hero.svg'), 1000, 1000, ctx, body, 'Stoneware vase, teapot, mug and bowl on an oak table')
    count += 1

    # category tiles
    cats = {
        'drinkware': (('#dde5ea', '#c9d4db'), [(teapot, 'sage', 470, 620, 1.1), (mug, 'oat', 240, 760, .82), (tumbler, 'tide', 630, 780, .7)]),
        'tableware': (('#f0e0d9', '#e0c9bf'), [(plates, 'chalk', 400, 530, 1.0), (bowl, 'blush', 285, 765, .72), (cellar, 'moss', 620, 775, .52)]),
        'decor': (('#eee2cd', '#ddcaab'), [(moon_vase, 'charcoal', 305, 650, 1.0), (bud_vase, 'chalk', 590, 620, .95), (candle, 'blush', 610, 780, .58)]),
    }
    for key, ((wall, table), items) in cats.items():
        ctx = Ctx()
        body = backdrop(ctx, 800, 1000, 570, wall, table)
        for i, (fn, gk, X, Y, s) in enumerate(items):
            body += place(fn(ctx, gk, 30 + i), X, Y, s)
        total += write_svg(os.path.join(OUT, f'category-{key}.svg'), 800, 1000, ctx, body, f'{key.title()} pieces')
        count += 1

    # studio shelves with bisque-fired pieces
    ctx = Ctx()
    W, H = 1200, 800
    body = backdrop(ctx, W, H, 800, '#e8ddd0', '#e8ddd0')
    sh_blur = blur(ctx, 10)
    for g in (350, 720):
        body += f'<rect x="70" y="{g + 30}" width="1060" height="20" fill="#2b1a0f" opacity=".16" filter="url(#{sh_blur})"/>'
        for bx in (170, 1030):
            body += f'<path d="M{bx},{g + 34} L{bx + 18},{g + 34} L{bx + 18},{g + 96} Z" fill="#6f5236"/>'
        body += f'<rect x="60" y="{g - 4}" width="1080" height="14" fill="#c49c72"/>'
        body += f'<rect x="60" y="{g + 10}" width="1080" height="24" fill="{lin(ctx, [(0, "#9c744d"), (1, "#7f5d3d")], 0, 0, 0, 1)}"/>'
    top_row = [(mug, 175, .42), (tumbler, 325, .44), (moon_vase, 490, .4), (bowl, 690, .44), (bud_vase, 870, .42), (teapot, 1020, .38)]
    for i, (fn, X, s) in enumerate(top_row):
        body += place(fn(ctx, 'bisque', 50 + i, bare=True), X, 350, s)
    bottom_row = [(plates, 'bisque', 215, .38), (planter, 'sage', 445, .42), (dripper_set, 'bisque', 650, .42),
                  (cellar, 'bisque', 830, .36), (candle, 'bisque', 995, .42)]
    for i, (fn, gk, X, s) in enumerate(bottom_row):
        body += place(fn(ctx, gk, 60 + i, bare=(fn is not planter)), X, 720, s)
    total += write_svg(os.path.join(OUT, 'studio.svg'), W, H, ctx, body, 'Bisque-fired pieces drying on studio shelves')
    count += 1

    # glaze sample tiles for the about page
    for gk, g in GLAZES.items():
        if gk in ('raw', 'bisque'):
            continue
        ctx = Ctx()
        b = g['base']
        d = 'M0,0 H400 V400 H0 Z'
        cid = clip(ctx, d)
        body = (f'<rect width="400" height="400" fill="{lin(ctx, [(0, lt(b, .18)), (.55, b), (1, dk(b, .22))], 0, 0, 1, 1)}"/>'
                + speckle(ctx, cid, (0, 0, 400, 400), gk, sum(map(ord, gk)), 1.15)
                + (f'<ellipse cx="120" cy="95" rx="150" ry="60" transform="rotate(-35 120 95)" fill="#fff" opacity="{.22 * g["gloss"]:.2f}" filter="url(#{blur(ctx, 22)})"/>' if g['gloss'] else ''))
        total += write_svg(os.path.join(OUT, 'glazes', f'{gk}.svg'), 400, 400, ctx, body, f'{gk} glaze sample')
        count += 1

    # favicon / mark
    fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           '<rect width="64" height="64" rx="16" fill="#b4532f"/>'
           '<path d="M27 14h10v6c8 2 13 9 13 17 0 9-8 15-18 15s-18-6-18-15c0-8 5-15 13-17z" fill="#f7f1e8"/>'
           '<path d="M32 30c3 4 5 7 5 10a5 5 0 0 1-10 0c0-3 2-6 5-10z" fill="#b4532f"/></svg>\n')
    with open(os.path.join(OUT, 'favicon.svg'), 'w', encoding='utf-8') as f:
        f.write(fav)
    count += 1
    print(f'{count} files, {total / 1024:.0f} KiB of SVG')


if __name__ == '__main__':
    main()
