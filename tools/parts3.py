"""World War II wave: Tiger I, Panther, T-34-85, M4 Sherman, KV-2, Churchill, their guns and extras. Same sockets as the WW1 kit, so eras mix.
New here: 'wide' turrets (they need Turret_Adapter on a WW1 hull), 'Top' sockets on turret roofs, road wheels as separate spinning meshes."""
import math
from meshlib import *
from parts import part, gunpart, mgmount, src, link, spoked, roller, octo, riser, FAR, PARTS, TANKS
from parts2 import edge_rivets, ringmount, cosd, sind, aim, hub, BEASTS

lohi = lambda a, b: (min(a, b), max(a, b))
def sbox(b, s, x0, x1, y0, y1, z0, z1, mat='paint'):
    """Box on the side s = -1 | 1, x given for the right-hand side."""
    a, c = lohi(s*x0, s*x1); b.box((a, y0, z0), (c, y1, z1), mat)
def weld(b, *pts, r=.013):
    for a, c in zip(pts, pts[1:]): b.cyl(a, c, r, n=5, mat='paint')


# ---------------------------------------------------------------- markings (their own 'white' material, so team tints leave them alone)
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abfgcd'}
def digits(b, text, pos, n, h=.3, up=(0, 0, 1), d=.006):
    w, t, gap = h*.52, h*.17, h*.16; wd = [t if c == '1' else w for c in text]; b.push(frame(pos, n, up)); x = -(sum(wd)+gap*(len(text)-1))/2
    B = {'a': (0, h-t, w, h), 'd': (0, 0, w, t), 'g': (0, h/2-t/2, w, h/2+t/2), 'f': (0, h/2, t, h), 'b': (w-t, h/2, w, h), 'e': (0, 0, t, h/2), 'c': (w-t, 0, w, h/2)}
    for i, ch in enumerate(text):
        for k, s in enumerate(SEG[ch]): q = B[s]; o = x-(w-t if ch == '1' else 0); b.box((o+q[0], q[1]-h/2, -.03), (o+q[2], q[3]-h/2, d+k*.0004), 'white')
        x += wd[i]+gap
    b.pop()
def star(b, pos, n, R=.25, up=(0, 0, 1), d=.006):
    b.push(frame(pos, n, up)); P = [(R*(1 if i % 2 == 0 else .382)*sind(36*i), R*(1 if i % 2 == 0 else .382)*cosd(36*i)) for i in range(10)]
    b.mesh([(0, 0, d)]+[(x, y, d) for x, y in P]+[(x, y, -.02) for x, y in P], [(0, 1+i, 1+(i+1) % 10) for i in range(10)]+[(1+i, 11+i, 11+(i+1) % 10, 1+(i+1) % 10) for i in range(10)]+[tuple(range(11, 21))], 'white'); b.pop()


# ---------------------------------------------------------------- running gear
def link2(b, w, p, kind):
    b.box((-w/2, -p*.46, -.004), (w/2, p*.46, .03), 'track'); b.cyl((-w*.49, p/2, .01), (w*.49, p/2, .01), .021, n=6, mat='track')
    if kind == 'DE':
        b.box((-w/2, -p*.36, .03), (w/2, -p*.18, .055), 'track'); b.box((-w/2, p*.12, .03), (w/2, p*.28, .055), 'track')
        for s in (-1, 1): b.prism([(-p*.25, 0), (p*.25, 0), (0, -.075)], s*w*.17-.014, s*w*.17+.014, 'track')
    elif kind == 'SU':
        for y in (-p*.38, p*.30): b.box((-w/2, y, .03), (w/2, y+p*.09, .048), 'track')
        for x in (-w*.5, -w*.2, w*.13, w*.43): b.box((x, -p*.3, .03), (x+w*.07, p*.3, .048), 'track')
        b.prism([(-p*.28, 0), (p*.28, 0), (0, -.085)], -.03, .03, 'track')
    elif kind == 'US':
        b.box((-w*.46, -p*.36, .03), (w*.46, p*.36, .046), 'rubber'); b.loft([[(-w*.46, -p*.12, .046), (0, p*.05, .046), (w*.46, -p*.12, .046), (w*.46, p*.12, .046), (0, p*.29, .046), (-w*.46, p*.12, .046)], [(-w*.46, -p*.08, .066), (0, p*.09, .066), (w*.46, -p*.08, .066), (w*.46, p*.08, .066), (0, p*.25, .066), (-w*.46, p*.08, .066)]], 'rubber')
        for s in (-1, 1): b.box((s*w*.5-.02, -p*.3, -.03), (s*w*.5+.02, p*.3, .03), 'track')
    else:
        b.box((-w/2, -p*.08, .03), (w/2, p*.10, .068), 'track')
        for s in (-1, 1): b.box((s*w*.33-.05, -p*.4, .03), (s*w*.33+.05, p*.4, .042), 'track'); b.box((s*w*.2-.016, -p*.36, -.045), (s*w*.2+.016, p*.36, 0), 'track')


def roadwheel(b, R, w, style):
    tyre = style != 'steel'; r = R*.85 if tyre else R
    if tyre: b.ring(r-.01, R, w/2, 28, 'rubber')
    b.lathe_wheel([(R*.10, -w*.66), (R*.21, -w*.60), (R*.24, -w*.24), (R*.52, -w*.14), (r-.03, -w*.40), (r, -w*.44), (r, w*.44), (r-.03, w*.40), (R*.52, w*.14), (R*.24, w*.24), (R*.21, w*.60), (R*.10, w*.66)], 24, 'paint')
    for s in (-1, 1):
        k = {'DE': 12, 'SU': 6, 'US': 6, 'steel': 8}[style]; b.rcircle((s*w*.40, 0, 0), (s, 0, 0), r*.90, k, .015)
        b.rcircle((s*w*.60, 0, 0), (s, 0, 0), R*.15, 6, .012)
        if style in ('SU', 'US', 'steel'):       # spoke ribs
            for i in range(6): b.push(Rx(60*i)); b.box((s*w*.30-w*.14, -.016, R*.22), (s*w*.30+w*.10, .016, r-.02)); b.pop()


def toothed(b, R, w, teeth=17):
    b.lathe_wheel([(R*.25, -w*.55), (R*.42, -w*.5), (R*.62, -w*.33), (R*.62, w*.33), (R*.42, w*.5), (R*.25, w*.55)], 20, 'paint')
    for s in (-1, 1):
        b.push(T(s*w*.36, 0, 0)); b.ring(R*.55, R, .022, teeth*2, 'steel')
        for i in range(teeth): b.push(Rx(360*i/teeth)); b.loft([[(-.018, -.045, R-.012), (.018, -.045, R-.012), (.018, .045, R-.012), (-.018, .045, R-.012)], [(-.013, -.018, R+.045), (.013, -.018, R+.045), (.013, .018, R+.045), (-.013, .018, R+.045)]], 'steel'); b.pop()
        for i in range(8): b.rivet((s*.022, R*.76*cosd(45*i), R*.76*sind(45*i)), (s, 0, 0), .017)
        b.pop()


def gear(C, x, wheels, front):
    """Copies for sprocket, idler and every road wheel. wheels = [(y, z, dx), ...]"""
    a, i = (C[0], C[1]) if front else (C[1], C[0]); out = []
    for s, n in ((-1, 'L'), (1, 'R')):
        out += [(f'Sprocket_{n}', 'Sprocket', (s*x, a[0], a[1])), (f'Idler_{n}', 'Idler', (s*x, i[0], i[1]))]
        out += [(f'Wheel_{n}{k+1}', 'Wheel', (s*(x+dx), y, z)) for k, (y, z, dx) in enumerate(wheels)]
    return out
def sources(b, C, front, w, pitch, kind, wheel, R, ww, style):
    a, i = (C[0], C[1]) if front else (C[1], C[0])
    src(b, 'Link', 0); link2(b, w, pitch, kind); b.pop()
    src(b, 'Idler', 1); (spoked(b, i[2]-.045, w*.34, 6, 'paint') if style != 'DE' else roadwheel(b, i[2]-.045, w*.34, 'steel')); b.pop()
    src(b, 'Sprocket', 2); toothed(b, a[2]-.05, w); b.pop()
    src(b, 'Wheel', 3); roadwheel(b, R, ww, style); b.pop()


def tub(b, C, x, w, half, deck, belly, yf, yr, zn, wheels, fend, drive=True, arms=True):
    """Lower hull between the tracks, flat fender deck on top (the upper hull is its own part)."""
    xi = x-w/2-.07; b.center = V((0, 0, .7))
    P = [(yf, zn), (yf-.42, belly), (yr+.30, belly), (yr, zn-.05), (yr, deck-.01), (yf-.10, deck-.01)]; b.prism(P, -xi, xi)
    for s in (-1, 1):
        for a, c in zip(P, P[1:]+P[:1]): weld(b, (s*xi, *a), (s*xi, *c))
        f1, f0 = fend; sbox(b, s, xi-.02, half, f0, f1, deck-.035, deck); sbox(b, s, half-.02, half, f0, f1, deck-.075, deck)
        for y, d in ((f1, 1), (f0, -1)):      # mudguards
            q = [(y, deck), (y, deck-.03), (y+d*.26, deck-.15), (y+d*.30, deck-.13)]; b.prism(q, *lohi(s*(xi+.02), s*half))
        for y, z, dx in wheels:
            b.cyl((s*(xi-.02), y+.16, z+.08), (s*(xi+.05), y+.16, z+.08), .085, n=12, mat='paint')
            if arms: b.prism([(y+.20, z+.12), (y+.18, z+.02), (y-.03, z-.05), (y-.04, z+.05)], *lohi(s*(xi+.01), s*(xi+.055)), 'steel')
            b.cyl((s*xi, y, z), (s*(x+dx), y, z), .045, n=8)
        for (yy, zz, r) in C[:2]: b.cyl((s*(xi-.02), yy, zz), (s*(x-w*.2), yy, zz), r*.42, n=16, mat='paint'); b.cyl((s*xi, yy, zz), (s*(x+w*.4), yy, zz), .06, n=10)
        # tow shackles
        b.tube([(s*xi*.72, yf-.09, zn-.02), (s*xi*.72, yf+.07, zn-.06), (s*xi*.72, yf-.10, zn-.16)], .028); b.tube([(s*xi*.72, yr+.02, zn+.12), (s*xi*.72, yr-.12, zn+.06), (s*xi*.72, yr+.02, zn-.02)], .028)
    return xi


def base3(name, scheme, C, x, w, half, deck, belly, yf, yr, zn, wheels, R, ww, style, front, pitch, kind, fend, mud, extra=None):
    def build(b):
        xi = tub(b, C, x, w, half, deck, belly, yf, yr, zn, wheels, fend)
        if extra: extra(b, xi)
        sources(b, C, front, w, pitch, kind, None, R, ww, style)
    part(name, 'Base', scheme, mud=mud, wellWidth=0, riser=None, sponsonFollowsHull=True, track=dict(circles=C, pitch=pitch, x=x), copies=gear(C, x, wheels, front),
         sockets=[('Hull_High', 'Hull', (0, 0, deck), 0), ('Sponson_L', 'SponsonL', (-half, 0, deck+.02), 0), ('Sponson_R', 'SponsonR', (half, 0, deck+.02), 0), ('Tail', 'Tail', (0, yr-.02, .80), 0)])(build)
def belt(f, r, y0, y1, z, R): return [f, r, (y0, z, R), (y1, z, R)]


# Tiger I: eight axles, overlapping wheels
TI_W = [(2.02-.56*i, .465, .17 if i % 2 == 0 else -.15) for i in range(8)]
def ti_x(b, xi):
    for s in (-1, 1):
        for i in range(4): sbox(b, s, 1.745, 1.80, -2.4+i*1.2, -1.24+i*1.2, 1.09, 1.20)      # side skirts, bolted in sections
        b.lathe([(.24, 0), (.24, .04), (.14, .07)], (s*(xi+.02), 2.72, .74), (s, 0, 0), 18)
    for i in range(5): b.push(T(-.60+i*.30, 2.95, .50) @ Rx(-128)); link2(b, .26, .15, 'DE'); b.pop()       # spare links on the nose
base3('Base_Tiger', 'tiger', belt((2.72, .74, .40), (-2.68, .64, .35), 2.02, -1.90, .465, .40), 1.385, .72, 1.78, 1.24, .47, 3.02, -3.02, .86, TI_W, .39, .20, 'DE', True, .165, 'DE', (2.95, -2.95), .5, ti_x)

PA_W = [(2.10-.565*i, .495, .15 if i % 2 == 0 else -.14) for i in range(8)]
def pa_x(b, xi):
    for s in (-1, 1):
        for i in range(5): sbox(b, s, 1.665, 1.685, -2.55+i*1.02, -1.56+i*1.02, .86, 1.24); [b.rivet((s*1.685, -2.45+i*1.02+k*.40, 1.19), (s, 0, 0), .016) for k in range(3)]
base3('Base_Panther', 'panther', belt((2.82, .80, .40), (-2.72, .68, .33), 2.10, -1.855, .495, .43), 1.29, .66, 1.68, 1.29, .54, 3.28, -3.05, .98, PA_W, .42, .18, 'DE', True, .165, 'DE', (3.0, -3.0), .55, pa_x)

T3_W = [(y, .48, 0) for y in (1.95, 1.0, .12, -.76, -1.64)]
def t3_x(b, xi):
    b.cyl((-xi, 2.86, .93), (xi, 2.86, .93), .075, n=12, mat='paint')
    for s in (-1, 1): b.lathe([(.27, 0), (.27, .05), (.18, .09)], (s*(xi+.01), -2.52, .655), (s, 0, 0), 20)
base3('Base_T34', 'soviet', belt((2.58, .70, .30), (-2.52, .655, .34), 1.95, -1.64, .48, .415), 1.23, .50, 1.50, 1.10, .42, 2.90, -2.88, .92, T3_W, .405, .34, 'SU', False, .175, 'SU', (2.75, -2.75), .6, t3_x)

SH_Y = (1.42, .02, -1.38); SH_W = [(y+d, .335, 0) for y in SH_Y for d in (.36, -.36)]
def sh_x(b, xi):
    # cast transmission housing: the Sherman's round chin
    b.lathe([(.30, -xi), (.345, -xi*.55), (.345, xi*.55), (.30, xi)], (0, 2.52, .84), (1, 0, 0), 24)
    for x in (-xi*.36, xi*.36): b.lathe([(.365, -.025), (.365, .025)], (x, 2.52, .84), (1, 0, 0), 24)
    for s in (-1, 1):
        for y in SH_Y:      # volute-spring bogies with their return rollers
            b.prism([(y-.17, .84), (y+.17, .84), (y+.20, .58), (y+.10, .44), (y-.10, .44), (y-.20, .58)], *lohi(s*(xi-.02), s*1.24)); b.prism([(y-.44, .40), (y-.10, .60), (y+.10, .60), (y+.44, .40), (y+.40, .30), (y, .44), (y-.40, .30)], *lohi(s*1.17, s*1.225), 'steel')
            b.prism([(y-.44, .40), (y-.10, .60), (y+.10, .60), (y+.44, .40), (y+.40, .30), (y, .44), (y-.40, .30)], *lohi(s*.875, s*.93), 'steel')
            for d in (-.09, .09): b.rline((s*1.24, y+d, .60), (s*1.24, y+d, .80), (s, 0, 0), .09, .015)
            sbox(b, s, 1.0, 1.10, y-.30, y-.10, .84, .90, 'steel'); b.cyl((s*.90, y-.26, 1.0), (s*1.20, y-.26, 1.0), .095, n=14); sbox(b, s, .95, 1.15, y+.06, y+.30, .98, 1.04, 'steel')
base3('Base_Sherman', 'olive', belt((2.30, .86, .34), (-2.36, .68, .29), 1.78, -1.74, .335, .27), 1.05, .42, 1.31, 1.31, .44, 2.60, -2.72, .90, SH_W, .26, .22, 'US', True, .155, 'US', (2.35, -2.60), .5, sh_x)

KV_W = [(2.02-.80*i, .365, 0) for i in range(6)]
def kv_x(b, xi):
    for s in (-1, 1):
        for y in (1.5, 0, -1.5): b.cyl((s*xi, y, .96), (s*1.48, y, .96), .12, n=16, mat='paint')
        for i, (y, l) in enumerate(((1.35, .9), (.2, 1.0), (-1.1, 1.0), (-2.2, .6))): sbox(b, s, 1.30, 1.62, y-l/2, y+l/2, 1.20, 1.44); b.hatch((s*1.62, y, 1.32), (s, 0, 0), l*.7, .16)
        for y in (2.2, -.42): b.prism([(y-.02, 1.20), (y+.02, 1.20), (y+.02, 1.40), (y-.02, 1.40)], *lohi(s*1.0, s*1.28), 'steel')
base3('Base_KV', 'soviet', belt((2.78, .76, .33), (-2.78, .74, .37), 2.02, -1.98, .365, .30), 1.27, .68, 1.665, 1.20, .43, 3.08, -3.12, .88, KV_W, .29, .42, 'steel', False, .165, 'SU', (2.95, -2.95), .65, kv_x)


CH_C = [(3.18, 1.00, .44), (-3.18, .94, .46), (2.25, .33, .265), (-2.35, .33, .265)]
@part('Base_Churchill', 'Base', 'scc15', mud=.7, wellWidth=1.76, riser='Riser_Churchill', track=dict(circles=CH_C, pitch=.20, x=1.28), copies=[],
      sockets=[('Hull_Low', 'Hull', (0, 0, .54), 0), ('Hull_High', 'Hull', (0, 0, 1.62), 0), ('Sponson_L', 'SponsonL', (-1.63, .55, 1.06), 0), ('Sponson_R', 'SponsonR', (1.63, .55, 1.06), 0), ('Tail', 'Tail', (0, -3.3, .85), 0)])
def base_ch(b):
    b.center = V((0, 0, .8)); xi, xo = .90, 1.60; rim = [(y, z) for y, z in belt_outline(CH_C, .12, 32) if z > .56]; core = convex(rim+[(2.75, .56), (-2.85, .56)])
    b.prism([(2.95, .54), (2.4, .34), (-2.7, .34), (-3.25, .60), (-3.25, 1.0), (-3.1, 1.0), (-3.1, .54)], -.91, .91)
    for s in (-1, 1):
        b.prism(core, s*(xi+.05), s*(xo-.05), 'steel'); b.prism(core, s*xi, s*(xi+.055)); b.prism(core, s*(xo-.055), s*xo)
        for y, z in belt_nodes([(y, z, r-.17) for y, z, r in CH_C], .22):
            if z > .62: b.rivet((s*xo, y, z), (s, 0, 0), .021)
        b.rline((s*xo, 2.6, .62), (s*xo, -2.7, .62), (s, 0, 0), .2, .02)
        for i in range(11):      # eleven little bogies a side
            y = 2.2-i*.445; b.cyl((s*1.10, y, .20), (s*1.18, y, .20), .13, n=14); b.cyl((s*1.38, y, .20), (s*1.46, y, .20), .13, n=14); b.cyl((s*1.08, y, .20), (s*1.48, y, .20), .04, n=8)
            b.prism([(y-.07, .58), (y+.07, .58), (y+.05, .16), (y-.05, .16)], *lohi(s*1.24, s*1.32), 'steel')
            for d in (-.045, .045): b.lathe([(.045, 0), (.045, .22)], (s*1.28, y+d*1.6, .30), (0, 0, 1), 8, 'steel')
        for a, c in ((2.95, 1.35), (1.33, -.55), (-.57, -2.9)):      # track covers
            sbox(b, s, .93, 1.66, c, a, 1.505, 1.535); sbox(b, s, 1.635, 1.66, c, a, 1.42, 1.51); b.rline((s*1.66, c+.06, 1.465), (s*1.66, a-.06, 1.465), (s, 0, 0), .2, .014)
        b.prism([(2.95, 1.535), (2.95, 1.505), (3.45, 1.40), (3.62, 1.20), (3.65, 1.21), (3.48, 1.425)], *lohi(s*.93, s*1.66))
        # square escape door with a round vision port
        b.hatch((s*xo, 1.0, 1.05), (s, 0, 0), .62, .60); b.lathe([(.12, 0), (.12, .05), (.08, .06)], (s*(xo+.02), 1.0, 1.12), (s, 0, 0), 16)
        # air intake box
        b.loft([[(s*1.58, -1.75, .74), (s*1.58, -.75, .74), (s*1.58, -.75, 1.36), (s*1.58, -1.75, 1.36)], [(s*1.80, -1.70, .80), (s*1.80, -.80, .80), (s*1.80, -.80, 1.30), (s*1.80, -1.70, 1.30)]]); b.louvre((s*1.80, -1.25, 1.05), (s, 0, 0), .74, .38, 5)
        hub(b, s, xo, 3.18, 1.0, .20); hub(b, s, xo, -3.18, .94, .26)
        b.tube([(s*.6, 2.78, .52), (s*.6, 2.98, .48), (s*.6, 2.7, .42)], .032)
    src(b, 'Link', 0); link2(b, .56, .20, 'UK'); b.pop()
part('Riser_Churchill', 'Riser', 'scc15', 512)(lambda b: riser(b, .86, -2.9, 2.6, 1.08))


# ---------------------------------------------------------------- HULLS
def levels(b, L, welds=True):
    """Welded armour box from horizontal slices (z, y front, y rear, half width [, half width front])."""
    R = [[(-(l[4] if len(l) > 4 else l[3]), l[1], l[0]), ((l[4] if len(l) > 4 else l[3]), l[1], l[0]), (l[3], l[2], l[0]), (-l[3], l[2], l[0])] for l in L]
    b.loft(R)
    if welds:
        for i in range(4): weld(b, *[r[i] for r in R])
        for r in R[1:]: weld(b, *r, r[0])
def periscope(b, x, y, z, yaw=0, w=.18):
    b.push(T(x, y, z) @ Rz(yaw)); b.loft([[(-w/2, -.07, -.03), (w/2, -.07, -.03), (w/2, .07, -.03), (-w/2, .07, -.03)], [(-w/2, -.07, .055), (w/2, -.07, .055), (w/2, .05, .055), (-w/2, .05, .055)]]); b.box((-w*.38, .04, .008), (w*.38, .072, .042), 'dark'); b.pop()
def roundhatch(b, x, y, z, r=.27, hinge=0):
    b.lathe([(r+.03, -.03), (r+.03, .012), (r, .012), (r, .035), (r*.85, .045), (.02, .05)], (x, y, z), (0, 0, 1), 24); b.push(T(x, y, z) @ Rz(hinge)); b.box((-.09, r-.04, .0), (.09, r+.06, .05)); b.tube([(-.06, -.08, .045), (-.06, -.08, .075), (.06, -.08, .075), (.06, -.08, .045)], .010, 6, 'steel'); b.pop()
def ball(b, x, y, z, R=.24, depth=.34):
    """Cast bulge that carries a bow machine gun on sloped armour; the socket sits on its front."""
    b.lathe([(R, -depth), (R, -.10), (R*.97, -.04), (R*.86, .0)], (x, y, z), (0, 1, 0), 22)
def cable(b, pts, r=.017): b.tube(pts, r, 6, 'steel'); [b.lathe([(.035, -.03), (.035, .03)], p, (0, 0, 1), 8, 'steel') for p in (pts[0], pts[-1])]
def spade(b, p, s, L=1.0): b.cyl((p[0], p[1], p[2]), (p[0], p[1]+L*.75, p[2]), .017, n=6, mat='wood'); b.box((p[0]-.09, p[1]+L*.72, p[2]-.012), (p[0]+.09, p[1]+L, p[2]+.012), 'steel')
def exhaust(b, x, y, z, h, r=.13):
    b.lathe([(r*.5, -.04), (r, 0), (r, h), (r*.55, h+.05)], (x, y, z), (0, 0, 1), 16, 'steel'); b.tube([(x, y, z+h+.02), (x, y, z+h+.13), (x, y-.10, z+h+.18)], .05, 10)
def grille(b, y, z, w, l, k, x=0): b.louvre((x, y, z), (0, 0, 1), w, l, k, (0, 1, 0))
def socks(turret, deck, side, lamp, nose, *more): return [('Turret', 'Turret', turret, 0), ('Deck', 'Deck', deck, 0), ('Side_L', 'Side', (-side[0], *side[1:]), 90), ('Side_R', 'Side', side, -90), ('Lamp', 'Lamp', lamp, 0), ('Nose', 'Nose', nose, 0), *more]


@part('Hull_Tiger', 'Hull', 'tiger', bottomWidth=3.12, sideX=1.78, wideRing=True, sockets=socks((0, -.05, .72), (0, -2.35, .69), (1.56, -1.75, .40), (-1.15, 1.72, .67), (0, 2.80, .10), ('MG_1', 'MG', (.62, 1.98, .38), 0)))
def hull_ti(b):
    b.center = V((0, 0, .4)); levels(b, [(0, 1.93, -3.02, 1.56), (.66, 1.82, -3.10, 1.56)])
    P = [(1.85, 0), (2.92, 0), (2.94, .03), (1.85, .22)]; b.prism(P, -1.0, 1.0); weld(b, (-1.0, 2.94, .03), (1.0, 2.94, .03)); weld(b, (-1.0, 1.90, .22), (1.0, 1.90, .22))
    ringmount(b, -.05, .66, .98)
    # driver's plate: slit visor left, ball mount right
    b.push(frame((-.62, 1.875, .40), (0, 1, .16))); b.box((-.30, -.11, -.02), (.30, .11, .045)); b.box((-.22, -.018, 0), (.22, .018, .05), 'dark'); b.box((-.34, .10, -.02), (.34, .15, .07)); b.pop()
    b.lathe([(.27, -.12), (.27, .02), (.22, .07)], (.62, 1.90, .38), (0, 1, .1), 24); b.rcircle((.62, 1.915, .38), (0, 1, .1), .25, 10, .015)
    for s in (-1, 1):
        roundhatch(b, s*1.12, 1.32, .66, .25, 180); periscope(b, s*1.12, 1.66, .66); grille(b, -1.80, .66, .62, .70, 6, s*1.10); grille(b, -2.62, .66, .62, .62, 5, s*1.10)
        b.lathe([(.30, 0), (.30, .02), (.26, .03)], (s*1.10, -2.22, .66), (0, 0, 1), 20)
        cable(b, [(s*1.585, 1.5, .30), (s*1.585, .6, .20), (s*1.585, -.9, .20), (s*1.585, -1.0, .32)]); b.box(*zip(lohi(s*1.55, s*1.60), (.55, .65), (.16, .24)), 'steel')
        # twin exhausts behind sheet shields
        exhaust(b, s*.52, -3.24, .02, .46, .12); b.loft([[(s*.52-.19, -3.12, -.12), (s*.52-.19, -3.40, -.12), (s*.52+.19, -3.40, -.12), (s*.52+.19, -3.12, -.12)], [(s*.52-.19, -3.12, .36), (s*.52-.19, -3.40, .36), (s*.52+.19, -3.40, .36), (s*.52+.19, -3.12, .36)]])
        b.hatch((s*1.18, -3.07, .30), (0, -1, -.12), .46, .34)
        b.lathe([(.055, 0), (.07, .04), (.07, .16), (.045, .18)], (s*1.36, 1.52, .69), (0, 1, .05), 12)
    b.hatch((0, -2.20, .66), (0, 0, 1), .90, 1.20, (0, 1, 0)); b.lathe([(.12, 0), (.12, .05), (.03, .07)], (0, -2.72, .68), (0, 0, 1), 12)
    spade(b, (.30, 1.98, .235), 1, .85); b.cyl((-.25, 2.05, .22), (-.25, 2.75, .10), .018, n=6, mat='wood')
    for s in (-1, 1): digits(b, '131', (s*1.56, 1.05, .42), (s, 0, 0), .22) if False else None


@part('Hull_Panther', 'Hull', 'panther', bottomWidth=3.3, sideX=1.68, wideRing=True, sockets=socks((0, .22, .74), (0, -2.35, .71), (1.50, -1.60, .30), (-1.28, 2.50, .18), (0, 3.10, .02), ('MG_1', 'MG', (.58, 2.88, .46), 0)))
def hull_pa(b):
    b.center = V((0, 0, .4)); levels(b, [(0, 3.36, -3.0, 1.655), (.05, 3.32, -3.03, 1.655), (.68, 2.38, -3.28, 1.24)]); ringmount(b, .22, .68, 1.0)
    ball(b, .58, 2.88, .46, .21, .42); n = V((0, .67, .74)).normalized()
    b.push(frame((-.55, 2.80, .40), n)); b.box((-.24, -.10, -.02), (.24, .10, .03)); b.box((-.15, -.015, 0), (.15, .015, .036), 'dark'); b.pop()
    for s in (-1, 1):
        b.hatch((s*.62, 1.90, .68), (0, 0, 1), .56, .46, (0, 1, 0)); periscope(b, s*.62, 2.24, .68); periscope(b, s*.98, 2.16, .68, -s*35)
        b.lathe([(.36, 0), (.36, .03), (.31, .04)], (s*.72, -2.12, .68), (0, 0, 1), 24); b.push(T(s*.72, -2.12, .70)); [(b.push(Rz(30*i)), b.box((-.30, -.008, 0), (.30, .008, .035), 'steel'), b.pop()) for i in range(6)]; b.pop()
        for y in (-1.45, -2.78): grille(b, y, .68, .62, .34, 4, s*.74)
        # armoured stowage bins and flame-damper exhausts on the undercut tail
        b.loft([[(s*.72-.26, -3.10, .02), (s*.72+.26, -3.10, .02), (s*.72+.26, -3.10, .56), (s*.72-.26, -3.10, .56)], [(s*.72-.26, -3.52, .10), (s*.72+.26, -3.52, .10), (s*.72+.26, -3.60, .50), (s*.72-.26, -3.60, .50)]])
        for z in (.22, .38): b.box((s*.72-.27, -3.58, z), (s*.72+.27, -3.10, z+.03), 'steel')
        exhaust(b, s*.17, -3.36, -.05, .62, .075)
        # gun-cleaning tube and tools along the sloped side
        t = V((s*.415, 0, .63)).normalized(); up = V((s*.63, 0, -.415)).normalized()*-1
        if s < 0: b.cyl((s*1.50, -1.9, .36), (s*1.50, .3, .36), .085, n=14, mat='paint'); [b.lathe([(.092, 0), (.092, .03)], (s*1.50, y, .36), (0, 1, 0), 14, 'steel') for y in (-1.8, -.8, .2)]
        else: spade(b, (1.50, -.2, .33), 1, 1.0); cable(b, [(1.53, -.4, .24), (1.53, -1.9, .24), (1.45, -2.4, .34)])
    b.hatch((0, -2.05, .68), (0, 0, 1), .62, 1.0, (0, 1, 0))
    for i in range(4): b.push(T(-.45, 0, 0) if False else Matrix()); b.pop()


@part('Hull_T34', 'Hull', 'soviet', bottomWidth=2.9, sideX=1.50, wideRing=True, sockets=socks((0, .42, .62), (0, -1.85, .59), (1.32, -.9, .30), (-.80, 2.35, .42), (0, 2.80, .04), ('MG_1', 'MG', (.50, 2.62, .32), 0)))
def hull_t3(b):
    b.center = V((0, 0, .3)); levels(b, [(0, 3.02, -2.95, 1.46), (.04, 2.98, -2.95, 1.44), (.56, 2.02, -2.40, 1.06)]); ringmount(b, .42, .56, .96)
    n = V((0, .52, .96)).normalized(); up = V((0, -.96, .52))
    # driver's hatch on the glacis, ball mount beside it
    b.push(frame((-.42, 2.50, .305), n, up)); b.box((-.30, -.32, -.03), (.30, .32, .055)); b.box((-.20, .10, .02), (-.03, .26, .10)); b.box((.03, .10, .02), (.20, .26, .10)); b.box((-.17, .245, .05), (-.06, .265, .085), 'dark'); b.box((.06, .245, .05), (.17, .265, .085), 'dark')
    for x in (-.2, .2): b.cyl((x-.06, .34, .02), (x+.06, .34, .02), .035, n=8)
    b.pop(); ball(b, .50, 2.62, .32, .23, .45)
    for s in (-1, 1):
        b.push(frame((s*.92, 2.42, .36), n, up)); b.pop()
        b.tube([(s*.75, 2.86, .06), (s*.75, 3.02, .10), (s*.75, 2.80, .16)], .03)
        nS = V((s*.52, 0, .38)).normalized()
        for y in (.9, -.1): b.tube([(s*1.27, y, .27), (s*1.36, y, .33), (s*1.36, y-.5, .33), (s*1.27, y-.5, .27)], .013, 6)
        grille(b, -1.55, .56, .22, .95, 7, s*.84)
        b.lathe([(.13, -.10), (.13, .06), (.09, .06), (.085, -.02)], (s*.55, -2.72, .30), (0, -.8, .35), 16, 'steel'); b.lathe([(.18, -.05), (.18, .02), (.14, .03)], (s*.55, -2.68, .28), (0, -.52, .55), 16)
    b.hatch((0, -1.25, .56), (0, 0, 1), 1.10, .62, (0, 1, 0)); grille(b, -1.98, .56, 1.30, .50, 6)
    nr = V((0, -.52, .55)).normalized(); b.push(frame((0, -2.68, .285), nr)); b.lathe([(.27, -.02), (.27, .02), (.23, .035), (.02, .04)], (0, 0, 0), (0, 0, 1), 24); b.rcircle((0, 0, .02), (0, 0, 1), .25, 10, .014); b.pop()
    # two spare track links on the glacis, a wartime habit
    for i in range(2): b.push(frame((.02+i*.0, 2.80-i*.17, .15+i*.092), n, up) @ T(0, 0, .01)); link2(b, .46, .17, 'SU'); b.pop()


@part('Hull_Sherman', 'Hull', 'olive', bottomWidth=2.6, sideX=1.31, wideRing=True, sockets=socks((0, .10, .74), (0, -2.20, .71), (1.30, -1.40, .45), (-1.02, 2.40, .28), (0, 2.60, -.05), ('MG_1', 'MG', (.70, 2.50, .42), 0)))
def hull_sh(b):
    b.center = V((0, 0, .4)); levels(b, [(0, 2.70, -2.62, 1.30), (.68, 1.98, -2.74, 1.30)]); ringmount(b, .10, .68, .95)
    ball(b, .70, 2.50, .42, .21, .42); n = V((0, .68, .72)).normalized(); up = V((0, -.72, .68))
    for s in (-1, 1):
        b.hatch((s*.72, 1.66, .68), (0, 0, 1), .62, .50, (0, 1, 0)); periscope(b, s*.72, 1.72, .705, 0, .2)
        b.push(frame((s*.70, 2.10, .585), n, up)); b.box((-.33, -.20, -.12), (.33, .16, .06)); b.pop()       # hatch hoods
        # headlamps with brush guards
        b.lathe([(.03, -.10), (.08, -.05), (.085, .03)], (s*1.02, 2.50, .33), (0, 1, 0), 14); b.lathe([(.075, .02), (.04, .045), (.01, .05)], (s*1.02, 2.50, .33), (0, 1, 0), 14, 'brass')
        for x in (-.12, .12): b.tube([(s*1.02+x, 2.42, .22), (s*1.02+x, 2.66, .22), (s*1.02+x, 2.66, .42), (s*1.02+x, 2.36, .46)], .012, 6)
        b.tube([(s*1.02-.12, 2.66, .42), (s*1.02+.12, 2.66, .42)], .012, 6)
        star(b, (s*1.30, .10, .36), (s, 0, 0), .25); grille(b, -1.55, .68, .55, .42, 4, s*.88)
        b.lathe([(.075, -.05), (.075, .03), (.05, .035)], (s*.95, -1.05, .68), (0, 0, 1), 12); b.lathe([(.05, 0), (.07, .03), (.07, .10), (.03, .12)], (s*1.12, -2.70, .50), (0, -1, 0), 10)
    grille(b, -2.15, .68, 1.9, .62, 8); b.louvre((0, -2.675, .28), (0, -1, -.18), 1.5, .30, 4)
    star(b, (0, 2.36, .325), n, .20, up)
    cable(b, [(-1.32, 1.6, .14), (-1.33, .8, .10), (-1.33, -1.3, .10), (-1.32, -1.9, .18)]); spade(b, (.55, -1.35, .70), 1, .9)
    for i in range(3): b.push(frame((-.36, 2.42+.0, .27), n, up) @ T(.0, -.05-i*.0, 0)); b.pop()


@part('Hull_KV', 'Hull', 'soviet', bottomWidth=2.24, sideX=1.665, wideRing=True, sockets=socks((0, .30, .64), (0, -2.10, .61), (1.12, -1.2, .42), (.72, 2.42, .14), (0, 3.00, .0), ('MG_1', 'MG', (-.52, 2.12, .36), 0)))
def hull_kv(b):
    b.center = V((0, 0, .3)); w = 1.12; levels(b, [(0, 1.98, -2.90, w), (.42, 1.93, -2.95, w), (.58, 1.55, -2.55, w-.03)]); ringmount(b, .30, .58, .99)
    P = [(1.9, 0), (3.10, 0), (3.08, .03), (1.94, .20)]; b.prism(P, -.90, .90); weld(b, (-.9, 3.08, .03), (.9, 3.08, .03)); weld(b, (-.9, 1.98, .20), (.9, 1.98, .20))
    # driver in the middle, bow gun to one side
    b.push(frame((.02, 1.955, .27), (0, 1, .1))); b.box((-.22, -.11, -.02), (.22, .11, .07)); b.box((-.13, -.014, 0), (.13, .014, .076), 'dark'); b.box((-.24, .10, 0), (.24, .14, .11)); b.pop()
    ball(b, -.52, 2.12, .36, .20, .30); roundhatch(b, .50, 1.34, .58, .25, 180); b.lathe([(.09, 0), (.10, .06), (.10, .12)], (.45, 2.12, .20), (0, 1, .1), 12); b.lathe([(.09, 0), (.05, .02)], (.45, 2.24, .212), (0, 1, .1), 12, 'brass')
    for s in (-1, 1):
        for y in (1.2, -.3, -1.8): b.rivet((s*w, y, .30), (s, 0, 0), .025)
        b.lathe([(.36, 0), (.36, .035), (.30, .05)], (s*.52, -1.25, .57), (0, 0, 1), 24) if s > 0 else b.hatch((s*.52, -1.25, .58), (0, 0, 1), .66, .66, (0, 1, 0))
        b.lathe([(.09, -.05), (.10, .05), (.08, .10), (.06, .10)], (s*.66, -1.72, .60), (0, -.7, .5), 14, 'steel')
        cable(b, [(s*1.14, 1.4, .12), (s*1.15, .5, .33), (s*1.15, -1.7, .33), (s*1.14, -2.4, .14)])
    grille(b, -2.12, .58, 1.7, .46, 5); b.louvre((0, -2.93, .20), (0, -1, 0), 1.6, .20, 3)
    for x in (-.55, 0, .55): b.lathe([(.12, 0), (.12, .02)], (x, -2.75, .505), (0, -.4, 1), 14)


@part('Hull_Churchill', 'Hull', 'scc15', bottomWidth=1.70, sideX=.85, wideRing=True, sockets=socks((0, .55, 1.20), (0, -2.45, 1.15), (.85, -1.6, 1.0), (.62, 2.40, 1.10), (0, 2.75, .10), ('MG_1', 'MG', (-.42, 2.62, .74), 0)))
def hull_ch(b):
    b.center = V((0, 0, .5)); w = .85; levels(b, [(0, 2.92, -3.15, w), (.36, 2.62, -3.30, w), (1.06, 2.56, -3.30, w), (1.14, 2.42, -3.20, w-.04)]); ringmount(b, .55, 1.14, .92)
    for x in (-w+.07, w-.07): b.rline((x, 2.605, .42), (x, 2.57, 1.02), (0, 1, .08), .15, .02)
    b.rline((-w+.2, 2.60, .43), (w-.2, 2.60, .43), (0, 1, .08), .16, .02); b.rline((-w+.2, 2.57, 1.01), (w-.2, 2.57, 1.01), (0, 1, .08), .16, .02)
    # round driver's port, Besa on the other side
    b.lathe([(.26, -.06), (.26, .03), (.23, .06)], (.40, 2.585, .72), (0, 1, .07), 24); b.lathe([(.16, .05), (.16, .09), (.13, .11)], (.40, 2.585, .72), (0, 1, .07), 20); b.box((.31, 2.68, .735), (.49, 2.705, .765), 'dark'); b.rcircle((.40, 2.63, .72), (0, 1, .07), .21, 8, .014)
    b.lathe([(.25, -.06), (.25, .02), (.21, .05)], (-.42, 2.58, .74), (0, 1, .05), 22)
    for s in (-1, 1):
        b.hatch((s*.38, 1.96, 1.14), (0, 0, 1), .56, .52, (0, 1, 0)); periscope(b, s*.38, 2.32, 1.14)
        b.tube([(s*.42, -1.2, 1.14), (s*.42, -1.2, 1.18), (s*.42, -2.9, 1.18)], .06, 10); b.lathe([(.075, 0), (.075, .55)], (s*.42, -2.3, 1.18), (0, 1, 0), 12, 'steel')
    grille(b, -1.05, 1.14, 1.3, .36, 4); b.hatch((0, -1.95, 1.14), (0, 0, 1), .56, 1.2, (0, 1, 0)); grille(b, -2.95, 1.14, 1.3, .34, 4)
    b.hatch((0, -3.305, .72), (0, -1, 0), 1.1, .46)


# ---------------------------------------------------------------- TURRETS (all 'wide')
def wrace(b, R=.93): b.lathe([(R, 0), (R, .06)], (0, 0, 0), (0, 0, 1), 32, 'steel')
def blob(rx, yf, yr, z, p=2.6, n=32, nar=0, flat=0):
    """Rounded casting outline: nar narrows the front, p squares it off."""
    c, h = (yf+yr)/2, (yf-yr)/2; out = []
    for i in range(n):
        a = 2*math.pi*(i+.5)/n; x, y = math.cos(a), math.sin(a); X = math.copysign(abs(x)**(2/p), x); Y = math.copysign(abs(y)**(2/p), y); out.append((X*rx*(1-nar*(Y+1)/2), c+Y*h, z))
    return out
def cupola(b, x, y, z, r, h, k=8, slits=True):
    b.lathe([(r+.04, -.05), (r+.02, .03), (r, .05), (r, h), (r*.9, h+.03), (r*.78, h+.035)], (x, y, z), (0, 0, 1), 28); roundhatch(b, x, y, z+h+.02, r*.70, 90)
    for i in range(k):
        a = 360*i/k+22.5; d = aim(a); b.push(frame(V((x, y, z+h*.62))+d*r, d))
        if slits: b.box((-r*.20, -.022, -.02), (r*.20, .022, .012)); b.box((-r*.15, -.010, 0), (r*.15, .010, .016), 'dark')
        b.pop()
def rail(b, a, c, off, r=.012): a, c, o = V(a), V(c), V(off); b.tube([a, a+o, c+o, c], r, 6)


@part('Turret_Tiger', 'Turret', 'tiger', wide=True, sockets=[('Gun_1', 'Gun', (0, 1.42, .42), 0), ('MG_1', 'MG', (.44, 1.42, .44), 0), ('Top', 'Top', (0, -.30, .87), 0)])
def turret_ti(b):
    b.center = V((0, 0, .4)); wrace(b, .95); Q = [(-.86, 1.10), (.86, 1.10), (1.05, .55), (1.06, -.12)]+[(1.06*cosd(a), -.12+1.06*sind(a)) for a in range(-15, -180, -15)]+[(-1.06, -.12), (-1.05, .55)]
    b.loft([[(x, y, .05) for x, y in Q], [(x, y, .80 if y > .5 else .86) for x, y in Q]])
    # the wide slab mantlet
    b.loft([[(-.80, 1.08, .10), (.80, 1.08, .10), (.80, 1.08, .76), (-.80, 1.08, .76)], [(-.80, 1.26, .10), (.80, 1.26, .10), (.80, 1.26, .76), (-.80, 1.26, .76)], [(-.62, 1.40, .15), (.62, 1.40, .15), (.62, 1.40, .70), (-.62, 1.40, .70)]])
    b.lathe([(.30, 0), (.30, .04), (.26, .06)], (-.0, 1.36, .42), (0, 1, 0), 24)
    for x in (-.52, -.42): b.lathe([(.035, 0), (.035, .02)], (x, 1.38, .50), (0, 1, 0), 10, 'dark')
    cupola(b, -.50, -.28, .86, .36, .24, 6); b.hatch((.46, .12, .86), (0, 0, 1), .50, .42, (0, 1, 0)); b.lathe([(.14, 0), (.14, .05), (.09, .08)], (.40, -.55, .86), (0, 0, 1), 16); b.lathe([(.10, 0), (.12, .04), (.02, .06)], (0, .62, .83), (0, 0, 1), 14)
    # stowage bin wrapped round the back
    B = [(1.10*cosd(a), -.12+1.10*sind(a)) for a in range(-135, -44, 15)]+[(.70, -1.52), (.40, -1.66), (-.40, -1.66), (-.70, -1.52)]; b.loft([[(x, y, .24) for x, y in B], [(x, y, .72) for x, y in B]]); b.box((-.62, -1.60, .70), (.62, -1.15, .745)); b.box((-.05, -1.69, .54), (.05, -1.62, .74), 'steel')
    for s in (-1, 1):
        digits(b, '131', (s*1.062, .20, .46), (s, 0, 0), .30)
        for i in range(3): a = -18-14*i; d = aim(a if s > 0 else 180-a); b.push(frame(V((0, -.12, .44))+d*1.065, d)); link2(b, .20, .15, 'DE'); b.pop() if False else b.pop()
        # smoke dischargers
        b.box(*zip(lohi(s*1.0, s*1.10), (.62, .92), (.60, .64)), 'steel')
        for i in range(3): b.lathe([(.05, 0), (.05, .19), (.036, .19), (.034, .12)], (s*1.09, .68+i*.095, .64), (s*.55, .45, .5), 10, 'steel')
    b.lathe([(.06, 0), (.06, .03), (.03, .04)], (-1.03, .86, .50), (-1, .2, 0), 10)


@part('Turret_Panther', 'Turret', 'panther', wide=True, sockets=[('Gun_1', 'Gun', (0, 1.46, .40), 0), ('MG_1', 'MG', (.42, 1.42, .42), 0), ('Top', 'Top', (.05, -.25, .84), 0)])
def turret_pa(b):
    b.center = V((0, 0, .4)); wrace(b, .95); L = lambda k, z, yf, yr: [(-.86*k, yf, z), (.86*k, yf, z), (1.16*k, -.10, z), (1.02*k, yr, z), (-1.02*k, yr, z), (-1.16*k, -.10, z)]
    A, B = L(1, .05, 1.12, -1.28), L(.72, .83, 1.00, -1.12); b.loft([A, B])
    for i in range(6): weld(b, A[i], B[i])
    weld(b, *B, B[0])
    # rolled mantlet
    b.lathe([(.26, -.80), (.31, -.76), (.31, .76), (.26, .80)], (0, 1.12, .40), (1, 0, 0), 28); b.lathe([(.27, 0), (.27, .11), (.23, .13)], (0, 1.34, .40), (0, 1, 0), 24)
    for x in (-.50,): b.lathe([(.04, 0), (.04, .03)], (x, 1.415, .46), (0, 1, .1), 10, 'dark')
    cupola(b, -.42, -.42, .83, .35, .20, 7, False)
    for i in range(7): a = 360*i/7+20; b.push(T(-.42, -.42, 1.03) @ Rz(a-90)); periscope(b, 0, .30, .01, 0, .15); b.pop()
    b.lathe([(.16, 0), (.16, .04), (.12, .07)], (.36, .52, .83), (0, 0, 1), 16); b.lathe([(.07, 0), (.07, .06), (.05, .07)], (.55, -.62, .83), (0, 0, 1), 10)
    n = V((0, -.78, .16)).normalized(); b.push(frame((0, -1.21, .44), n)); b.lathe([(.27, -.03), (.27, .03), (.23, .05), (.02, .055)], axis=(0, 0, 1), n=24); b.box((-.10, .22, .0), (.10, .32, .06)); b.pop()
    for s in (-1, 1):
        m = V((s*.78, 0, .32)).normalized(); X = lambda z, y: s*((1.16-(.30*(abs(y+.10)/1.22) if y > -.1 else .14*abs(y+.10)/1.18))*(1-.28*(z-.05)/.78)+.004)
        nn = V((s*.78, s*0-.09, .325)).normalized(); c = V((X(.42, -.60), -.60, .42)); digits(b, '215', c, nn, .28); rail(b, (X(.72, .3), .3, .72), (X(.72, .7), .7, .72), (s*.05, 0, .02))


@part('Turret_T34_85', 'Turret', 'soviet', wide=True, sockets=[('Gun_1', 'Gun', (0, 1.42, .38), 0), ('Top', 'Top', (.0, -.18, .83), 0)])
def turret_t3(b):
    b.center = V((0, 0, .4)); wrace(b, .92); b.loft([blob(1.0, 1.10, -1.20, .05, 3.0, 32, .18), blob(1.08, 1.15, -1.42, .20, 3.2, 32, .22), blob(1.05, 1.12, -1.39, .46, 3.2, 32, .22), blob(.95, 1.02, -1.28, .74, 3.0, 32, .22), blob(.82, .88, -1.12, .82, 2.8, 32, .2)])
    b.loft([[(x, 1.0, z) for x, z in q] for q in ([(-.42, .08), (.42, .08), (.40, .66), (-.40, .66)],)]+[[(x, 1.34, z) for x, z in [(-.33, .13), (.33, .13), (.30, .61), (-.30, .61)]], [(x, 1.42, z) for x, z in [(-.24, .18), (.24, .18), (.22, .56), (-.22, .56)]]])
    cupola(b, -.40, -.18, .80, .33, .22, 5); roundhatch(b, .40, .05, .82, .24, 180)
    for y in (-.72,): 
        for s in (-1, 1): b.lathe([(.20, -.05), (.20, .06), (.15, .12), (.02, .14)], (s*.23, y, .80), (0, 0, 1), 20)
    periscope(b, .34, .50, .82); periscope(b, -.30, .52, .82)
    for s in (-1, 1):
        rail(b, (s*1.0, .10, .60), (s*1.0, -.50, .60), (s*.07, 0, .03)); rail(b, (s*.98, -.62, .60), (s*.90, -1.05, .60), (s*.07, 0, .03))
        digits(b, '342', (s*1.068, -.18, .36), (s, .0, .12), .26, d=.02)
        b.tube([(s*.80, .72, .60), (s*.88, .80, .66), (s*.80, .84, .60)], .02, 6)
    rail(b, (-.30, -1.30, .55), (.30, -1.30, .55), (0, -.07, .02)); weld(b, *[V(p)*V((1.004, 1.004, 1)) for p in blob(1.066, 1.136, -1.406, .33, 3.2, 32, .22)], r=.009)


@part('Turret_Sherman', 'Turret', 'olive', wide=True, sockets=[('Gun_1', 'Gun', (0, 1.27, .40), 0), ('MG_1', 'MG', (.36, 1.24, .40), 0), ('Top', 'Top', (0, -.32, .84), 0)])
def turret_sh(b):
    b.center = V((0, 0, .4)); wrace(b, .90); b.loft([blob(.94, .98, -1.02, .05, 2.3), blob(1.02, 1.03, -1.12, .22, 2.4), blob(1.0, 1.0, -1.10, .48, 2.4), blob(.90, .88, -.98, .72, 2.4), blob(.72, .68, -.80, .82, 2.3)])
    b.loft([[(-.46, -.85, .26), (.46, -.85, .26), (.46, -.85, .70), (-.46, -.85, .70)], [(-.44, -1.36, .30), (.44, -1.36, .30), (.44, -1.36, .68), (-.44, -1.36, .68)]])      # radio bustle
    b.loft([[(-.62, .74, .12), (.62, .74, .12), (.62, .74, .68), (-.62, .74, .68)], [(-.60, 1.08, .12), (.60, 1.08, .12), (.60, 1.08, .68), (-.60, 1.08, .68)], [(-.50, 1.20, .17), (.50, 1.20, .17), (.50, 1.20, .63), (-.50, 1.20, .63)]])
    b.lathe([(.25, 0), (.25, .05), (.21, .08)], (0, 1.18, .40), (0, 1, 0), 22)
    for x in (-.54, .54): b.rline((x, 1.10, .2), (x, 1.10, .6), (0, 1, 0), .13, .017)
    cupola(b, .42, -.28, .80, .34, .16, 6); b.hatch((-.40, -.18, .82), (0, 0, 1), .48, .42, (0, 1, 0)); periscope(b, .30, .38, .81); periscope(b, -.38, .36, .81); b.lathe([(.16, -.03), (.17, .04), (.10, .09), (.02, .10)], (0, -.72, .80), (0, 0, 1), 16)
    for s in (-1, 1): star(b, (s*1.012, -.10, .37), (s, 0, .10), .21); b.tube([(s*.72, .60, .72), (s*.80, .66, .78), (s*.70, .72, .70)], .02, 6)
    b.lathe([(.05, 0), (.06, .05), (.03, .10)], (-.30, -1.12, .69), (0, 0, 1), 10); b.lathe([(.12, 0), (.12, .04), (.09, .06)], (-1.0, -.48, .44), (-1, -.15, .1), 14)


@part('Turret_KV2', 'Turret', 'soviet', wide=True, sockets=[('Gun_1', 'Gun', (0, 1.42, .70), 0), ('MG_1', 'MG', (-.45, -1.40, .82), 180), ('Top', 'Top', (0, .0, 1.44), 0)])
def turret_kv(b):
    b.center = V((0, 0, .7)); wrace(b, .97); pl = lambda w, f, r, c, z: [(-w+c, f, z), (w-c, f, z), (w, f-c*1.1, z), (w, r+.10, z), (w-.10, r, z), (-w+.10, r, z), (-w, r+.10, z), (-w, f-c*1.1, z)]
    A, B, C = pl(1.10, 1.18, -1.38, .30, .05), pl(1.02, 1.08, -1.32, .28, 1.36), pl(.96, 1.02, -1.26, .26, 1.42); b.loft([A, B, C])
    for i in range(8): weld(b, A[i], B[i], C[i])
    weld(b, *B, B[0])
    b.loft([[(-.50, 1.0, .34), (.50, 1.0, .34), (.50, 1.0, 1.06), (-.50, 1.0, 1.06)], [(-.50, 1.18, .34), (.50, 1.18, .34), (.50, 1.18, 1.06), (-.50, 1.18, 1.06)], [(-.36, 1.38, .42), (.36, 1.38, .42), (.36, 1.38, .98), (-.36, 1.38, .98)]]); b.lathe([(.27, 0), (.27, .05), (.24, .07)], (0, 1.36, .70), (0, 1, 0), 24)
    for x in (-.45, .45):
        for z in (.42, .70, .98): b.rivet((x, 1.18, z), (0, 1, 0), .024)
    b.hatch((.30, -1.355, .66), (0, -1, .04), .72, .86); b.lathe([(.24, -.02), (.24, .035), (.20, .05)], (-.45, -1.35, .82), (0, -1, .04), 20)
    roundhatch(b, .42, -.42, 1.42, .27, 180); periscope(b, -.45, -.10, 1.42, 90); periscope(b, .45, .20, 1.42, -90); periscope(b, -.40, .60, 1.42); periscope(b, .40, .62, 1.42); periscope(b, -.42, -.80, 1.42, 180); b.lathe([(.12, 0), (.14, .06), (.02, .10)], (0, -.85, 1.42), (0, 0, 1), 16)
    for s in (-1, 1):
        for z in (.50, .92): rail(b, (s*1.055, .45 if z > .6 else -.35, z), (s*1.055, .10 if z > .6 else -.75, z), (s*.07, 0, 0), .015)
        b.box(*zip(lohi(s*1.03, s*1.085), (-.06, .06), (.84, .90))); b.box(*zip(lohi(s*1.05, s*1.090), (-.045, .045), (.862, .878)), 'dark'); b.lathe([(.05, 0), (.05, .03), (.02, .04)], (s*1.06, 0, .72), (s, 0, .06), 10)
        for y in (.62, -1.1): b.tube([(s*.90, y, 1.40), (s*.96, y+.0, 1.50), (s*.90, y+.12, 1.40)], .02, 6)
        star(b, (s*1.046, -.48, 1.10), (s, 0, .06), .14)


@part('Turret_Churchill', 'Turret', 'scc15', wide=True, sockets=[('Gun_1', 'Gun', (0, 1.20, .42), 0), ('MG_1', 'MG', (-.34, 1.16, .44), 0), ('Top', 'Top', (0, -.30, .87), 0)])
def turret_ch(b):
    b.center = V((0, 0, .4)); wrace(b, .90); b.loft([blob(1.0, 1.06, -1.16, .05, 5.5, 36, .06), blob(.97, 1.04, -1.12, .74, 5.5, 36, .06), blob(.90, .96, -1.04, .85, 5, 36, .06)])
    b.box((-.52, .92, .16), (.52, 1.12, .70)); b.box((-.44, 1.11, .20), (.44, 1.125, .66), 'dark'); b.box((-.40, 1.08, .24), (.40, 1.16, .62)); b.box((-.58, .90, .68), (.58, 1.18, .73)); b.lathe([(.22, 0), (.22, .05), (.18, .07)], (0, 1.13, .42), (0, 1, 0), 22)
    cupola(b, .38, -.30, .85, .34, .16, 8); b.hatch((-.40, -.12, .85), (0, 0, 1), .46, .62, (0, 1, 0)); periscope(b, .34, .50, .85); periscope(b, -.34, .52, .85); b.lathe([(.18, 0), (.18, .05), (.12, .08)], (0, .22, .85), (0, 0, 1), 18)
    b.box((-.66, -1.52, .18), (.66, -1.12, .64)); b.box((-.69, -1.55, .60), (.69, -1.12, .655)); [b.box((x-.03, -1.565, .44), (x+.03, -1.53, .60), 'steel') for x in (-.4, .4)]
    for s in (-1, 1):
        for y in (.72, -.86): b.rivet((s*.97, y, .20), (s, 0, 0), .025); b.rivet((s*.95, y, .64), (s, 0, 0), .025)
        for i in range(3): b.push(T(s*1.0, .36-i*.24, .42) @ Rz(-90*s) @ Rx(90) @ Rz(90)); link2(b, .40, .20, 'UK'); b.pop()      # spare track as extra armour


@part('Turret_Adapter', 'Adapter', 'olive', 512, height=.30)
def adapter(b):
    """Collar that lifts a wide turret clear of a WW1 hull's cabs and hatches."""
    b.lathe([(.68, 0), (.68, .06), (.74, .08), (.90, .24), (.97, .24), (.97, .30)], axis=(0, 0, 1), n=32)
    for i in range(12): a = 30*i; b.rivet(aim(a)*.82+V((0, 0, .16)), aim(a, -1), .022); b.push(T() @ Rz(a+15)); b.prism([(.70, .07), (.94, .07) if False else (.72, .02), (.95, .24), (.80, .20)], -.015, .015); b.pop()


# ---------------------------------------------------------------- GUNS
def collar(b, R=.24, L=.30, r=.15, n=22): b.lathe([(R, -.08), (R, .03), (R*.94, .06), (r+.03, L), (r, L+.03)], axis=(0, 1, 0), n=n); b.group('Barrel')
def brake(L, r, k=2, l=.40):
    """Baffled muzzle brake profile, ending at L."""
    p = []; s = L-l
    for i in range(k): a = s+i*l/k; p += [(r*1.25, a), (r*1.9, a+l/k*.10), (r*1.9, a+l/k*.38), (r*1.15, a+l/k*.42), (r*1.15, a+l/k*.96)]
    return p+[(r*1.8, L-.02), (r*1.8, L), (r*.68, L), (r*.64, L-.12)]
@gunpart('Gun_KwK36_88', 'Gun', 'tiger')
def g_88(b):
    collar(b, .27, .34, .165); L = 3.92; b.lathe([(.145, .1), (.145, 1.15), (.125, 1.25), (.115, 2.2), (.10, 2.25), (.078, 3.46)]+brake(L, .078, 2, .44), axis=(0, 1, 0), n=20, mat='steel'); b.lathe([(.155, 1.10), (.155, 1.18)], axis=(0, 1, 0), n=20)
@gunpart('Gun_KwK42_75', 'Gun', 'panther')
def g_42(b):
    collar(b, .25, .26, .13); L = 3.55; b.lathe([(.115, .1), (.115, .9), (.098, 1.0), (.090, 2.0), (.066, 3.15)]+brake(L, .066, 2, .36), axis=(0, 1, 0), n=20, mat='steel')
@gunpart('Gun_ZiS85', 'Gun', 'soviet')
def g_85(b):
    collar(b, .22, .34, .135); b.lathe([(.12, .1), (.12, .95), (.10, 1.02), (.088, 1.7), (.066, 3.12), (.078, 3.14), (.078, 3.22), (.045, 3.22), (.043, 3.1)], axis=(0, 1, 0), n=20, mat='steel')
@gunpart('Gun_M3_75', 'Gun', 'olive')
def g_m3(b):
    collar(b, .24, .22, .12); b.lathe([(.105, .05), (.105, .42), (.088, .48), (.062, 1.66), (.070, 1.67), (.070, 1.74), (.039, 1.74), (.037, 1.6)], axis=(0, 1, 0), n=18, mat='steel')
@gunpart('Gun_M10_152', 'Gun', 'soviet')
def g_152(b):
    collar(b, .27, .30, .20); b.lathe([(.185, .1), (.185, .85), (.205, .87), (.205, .97), (.165, 1.0), (.145, 1.62), (.170, 1.66), (.170, 1.86), (.082, 1.86), (.078, 1.6)], axis=(0, 1, 0), n=22, mat='steel')
    b.lathe([(.22, .1), (.22, .55), (.19, .60)], axis=(0, 1, 0), n=22)
@gunpart('Gun_QF75', 'Gun', 'scc15')
def g_qf(b):
    collar(b, .21, .18, .12); L = 2.12; b.lathe([(.10, .05), (.10, .5), (.08, .56), (.060, 1.84)]+brake(L, .060, 1, .26), axis=(0, 1, 0), n=18, mat='steel')
@gunpart('Gun_17pdr', 'Gun', 'olive')
def g_17(b):         # the Firefly's gun
    collar(b, .24, .30, .14); L = 3.40; b.lathe([(.12, .1), (.12, .8), (.10, .9), (.066, 3.02), (.066, 3.08), (.125, 3.12), (.14, 3.18), (.14, 3.24), (.10, 3.27), (.10, 3.30), (.13, 3.32), (.13, 3.38), (.10, L), (.044, L), (.042, 3.2)], axis=(0, 1, 0), n=20, mat='steel')
@gunpart('Gun_D25_122', 'Gun', 'soviet')
def g_122(b):        # the IS-2's gun
    collar(b, .27, .32, .18); L = 3.75; b.lathe([(.16, .1), (.16, 1.2), (.135, 1.28), (.125, 2.1), (.095, 3.30)]+brake(L, .095, 2, .42), axis=(0, 1, 0), n=20, mat='steel')


# ---------------------------------------------------------------- MACHINE GUNS
def ballmount(b, R=.17): b.lathe([(R, -.08), (R, .02), (R*.9, .05), (R*.72, .10), (R*.45, .135), (.03, .15)], axis=(0, 1, 0), n=18); b.group('Barrel')
def holes(b, r, y0, y1, k):
    for j in range(k):
        for i in range(6): a = 60*i+30*(j % 2); d = V((cosd(a), 0, sind(a))); b.push(frame(d*r+V((0, y0+(y1-y0)*j/max(1, k-1), 0)), d, (0, 1, 0))); b.box((-.008, -.018, -.01), (.008, .018, .0025), 'dark'); b.pop()
@gunpart('MG_MG34', 'MG', 'tiger')
def m_34(b): ballmount(b); b.lathe([(.034, .10), (.034, .62), (.024, .64), (.024, .68), (.042, .74), (.042, .77), (.014, .77), (.012, .70)], axis=(0, 1, 0), n=14, mat='steel'); holes(b, .034, .20, .58, 6)
@gunpart('MG_DT', 'MG', 'soviet')
def m_dt(b): ballmount(b, .18); b.lathe([(.040, .10), (.040, .22), (.022, .24), (.022, .60), (.030, .61), (.046, .72), (.046, .74), (.012, .74), (.012, .62)], axis=(0, 1, 0), n=14, mat='steel'); b.cyl((0, .14, -.055), (0, .50, -.045), .013, n=8)
@gunpart('MG_M1919', 'MG', 'olive')
def m_19(b): ballmount(b); b.lathe([(.036, .10), (.036, .60), (.026, .62), (.026, .70), (.012, .70), (.011, .62)], axis=(0, 1, 0), n=14, mat='steel'); holes(b, .036, .18, .55, 7)
@gunpart('MG_Besa', 'MG', 'scc15')
def m_be(b):
    ballmount(b, .18); p = [(.036, .10)]
    for i in range(7): y = .16+i*.05; p += [(.036, y), (.046, y+.008), (.046, y+.022), (.036, y+.03)]
    b.lathe(p+[(.026, .53), (.024, .64), (.050, .74), (.050, .76), (.013, .76), (.012, .64)], axis=(0, 1, 0), n=14, mat='steel')


# ---------------------------------------------------------------- TURRET-ROOF WEAPONS ('Top' sockets; origin: roof, group Barrel swings)
def pintle(b, h=.30): b.lathe([(.12, -.02), (.12, .02), (.05, .04), (.035, h-.06), (.05, h-.04), (.05, h)], axis=(0, 0, 1), n=12, mat='steel'); b.box((-.05, -.08, h-.02), (.05, .10, h+.03), 'steel'); b.group('Barrel')
@part('Top_M2Browning', 'Top', 'olive', 512, moving='Barrel')
def t_m2(b):
    pintle(b, .34); z = .43; b.box((-.05, -.48, z-.07), (.05, .22, z+.06), 'steel'); b.lathe([(.05, .22), (.05, .58), (.028, .60), (.028, 1.22), (.036, 1.23), (.036, 1.28), (.015, 1.28), (.014, 1.2)], (0, 0, z), (0, 1, 0), 14, 'steel'); holes_z(b, z)
    for s in (-1, 1): b.tube([(s*.03, -.48, z), (s*.09, -.56, z), (s*.09, -.60, z+.05)], .016, 6)
    b.box((-.27, -.14, z-.10), (-.06, .12, z+.09), 'paint'); b.box((-.09, -.05, z+.06), (.04, .02, z+.085), 'brass')
def holes_z(b, z): b.push(T(0, 0, z)); holes(b, .05, .28, .54, 5); b.pop()
@part('Top_MG34AA', 'Top', 'tiger', 512, moving='Barrel')
def t_34(b):
    pintle(b, .36); z = .44; b.box((-.03, -.30, z-.05), (.03, .10, z+.04), 'steel'); b.lathe([(.034, .10), (.034, .66), (.024, .68), (.042, .78), (.042, .81), (.014, .81), (.012, .7)], (0, 0, z), (0, 1, 0), 14, 'steel'); b.push(T(0, 0, z)); holes(b, .034, .20, .60, 6); b.pop()
    b.loft([[(-.02, -.30, z-.05), (.02, -.30, z-.05), (.02, -.30, z+.02), (-.02, -.30, z+.02)], [(-.025, -.62, z-.10), (.025, -.62, z-.10), (.025, -.62, z+.02), (-.025, -.62, z+.02)]], 'wood'); b.lathe([(.075, -.05), (.075, .05)], (-.10, .02, z-.01), (0, 1, 0), 14, 'steel')
@part('Top_DShK', 'Top', 'soviet', 512, moving='Barrel')
def t_ds(b):
    pintle(b, .34); z = .43; b.box((-.05, -.42, z-.07), (.05, .22, z+.06), 'steel'); p = [(.04, .22)]
    for i in range(9): y = .26+i*.055; p += [(.030, y), (.046, y+.008), (.046, y+.024), (.030, y+.032)]
    b.lathe(p+[(.026, .76), (.024, 1.20), (.055, 1.24), (.055, 1.32), (.040, 1.36), (.016, 1.36), (.014, 1.2)], (0, 0, z), (0, 1, 0), 14, 'steel'); b.box((.06, -.16, z-.12), (.24, .12, z+.08), 'paint')
    for s in (-1, 1): b.tube([(s*.04, -.42, z-.02), (s*.14, -.60, z-.02), (s*.14, -.66, z+.06)], .016, 6)
@part('Top_Calliope', 'Top', 'olive', moving='Barrel')
def t_ca(b):
    """T34 Calliope: a rack of 60 rockets above the turret."""
    z0 = .52
    for s in (-1, 1): b.tube([(s*.10, 0, 0), (s*.55, .05, z0-.05)], .035, 8); b.tube([(s*.10, 0, 0), (s*.55, -.5, z0-.05)], .03, 8)
    b.box((-.16, -.20, -.02), (.16, .20, .03), 'steel'); b.group('Barrel'); L0, L1 = -1.15, 1.15; p = .125
    def tube(x, z): b.lathe([(.040, L1-.12), (.043, L1), (.058, L1), (.058, L0), (.043, L0), (.040, L0+.12)], (x, 0, z), (0, 1, 0), 8, 'paint'); b.lathe([(.045, L1-.10), (.03, L1-.03), (.006, L1+.01)], (x, 0, z), (0, 1, 0), 8, 'brass')
    for r in range(2):
        for i in range(18): tube((i-8.5)*p, z0+.10+(2+r)*p)
    for r in range(2):
        for s in (-1, 1):
            for i in range(6): tube(s*(.27+i*p), z0+.10+r*p) if i < 6 else None
    for y in (-.75, .05, .80): b.box((-1.15, y-.03, z0+.10+2*p-.075), (1.15, y+.03, z0+.10+2*p-.055), 'steel'); b.box((-1.15, y-.03, z0+.10+4*p-.07), (1.15, y+.03, z0+.10+4*p-.045), 'steel'); [b.box((s*1.14-.02, y-.03, z0+.02), (s*1.14+.02, y+.03, z0+.10+4*p-.045), 'steel') for s in (-1, 1)]; b.box((-1.15, y-.03, z0+.0), (1.15, y+.03, z0+.03), 'steel')
    b.box((-.60, -.55, z0-.07), (.60, .10, z0+.0), 'steel')


# ---------------------------------------------------------------- EXTRAS
@part('Extra_Jerrycans', 'Side', 'olive', 512)
def x_jer(b):
    b.box((-.60, -.01, -.22), (.60, .20, -.19), 'steel'); b.box((-.60, .18, -.22), (.60, .20, -.02), 'steel')
    for i in range(5):
        x = -.46+i*.23; b.loft([[(x-.085, .01, z), (x+.085, .01, z), (x+.085, .175, z), (x-.085, .175, z)] for z in (-.19, .20)]+[[(x-.055, .03, .23), (x+.055, .03, .23), (x+.055, .155, .23), (x-.055, .155, .23)]])
        b.tube([(x, .04, .225), (x, .04, .265), (x, .15, .265), (x, .15, .225)], .011, 6); b.box((x-.05, .172, -.10), (x+.05, .182, .10)); b.lathe([(.022, 0), (.022, .03)], (x-.05, .05, .215), (0, 0, 1), 8, 'steel')
@part('Extra_Log', 'Side', 'soviet', 512)
def x_log(b):
    b.lathe([(.10, 0), (.125, .03), (.118, .9), (.13, 1.8), (.12, 2.42), (.10, 2.45)], (-1.22, .15, 0), (1, 0, 0), 12, 'wood')
    for x in (-.8, .8): b.lathe([(.138, 0), (.138, .05)], (x, .15, 0), (1, 0, 0), 14, 'steel'); b.box((x-.0, -.03, -.03), (x+.05, .10, .03), 'steel')
    b.cyl((.35, .24, .06), (.42, .33, .12), .035, n=8, mat='wood')
@part('Extra_SideDrum', 'Side', 'soviet', 512)
def x_sdr(b):
    b.lathe([(.18, 0), (.21, .02), (.21, .30), (.222, .31), (.222, .34), (.21, .35), (.21, .72), (.222, .73), (.222, .76), (.21, .77), (.21, 1.08), (.18, 1.10)], (-.55, .24, 0), (1, 0, 0), 20)
    for x in (-.32, .28): b.lathe([(.228, 0), (.228, .045)], (x, .24, 0), (1, 0, 0), 20, 'steel'); b.box((x, -.03, -.16), (x+.045, .18, -.10), 'steel')
    b.lathe([(.04, 0), (.04, .035)], (-.1, .24, .205), (0, 0, 1), 10, 'steel'); b.tube([(.45, .24, .20), (.45, .24, .26), (.55, .12, .24), (.60, -.02, .10)], .013, 6)
@part('Extra_HedgerowCutter', 'Nose', 'olive', 512)
def x_hed(b):          # Normandy "rhino" teeth
    b.box((-.95, .16, -.12), (.95, .26, -.02), 'steel')
    for s in (-1, 1): b.box((s*.5-.05, -.25, -.12), (s*.5+.05, .20, -.02), 'steel')
    for i in range(6):
        x = -.85+i*.34; b.prism([(.22, .02), (.22, -.12), (.62, -.10), (.86, .10), (.80, .12), (.56, .02)], x-.045, x+.045, 'steel'); b.prism([(.24, .02), (.24, .26), (.29, .26), (.50, .02)], x-.02, x+.02, 'steel')
    weld(b, (-.95, .26, -.02), (.95, .26, -.02))
@part('Extra_DozerBlade', 'Nose', 'olive')
def x_doz(b):
    y0 = 1.35; P = [(y0+.16, .52), (y0+.02, .32), (y0-.04, .02), (y0+.02, -.32), (y0+.18, -.62)]; Q = [(y-.05, z) for y, z in P]; w = 1.62
    for a, c, d, e in zip(P, P[1:], Q, Q[1:]): b.prism([a, c, e, d], -w, w)
    b.box((-w, y0+.13, -.70), (w, y0+.20, -.58), 'steel')
    for i in range(7): b.lathe([(.022, 0), (.022, .015)], (-1.4+i*.467, y0+.20, -.64), (0, 1, 0), 8, 'steel')
    for x in (-w, -.55, .55, w): b.prism([(y-.05, z) for y, z in P]+[(y0-.16, -.50), (y0-.20, .30)], x-.025, x+.025)
    for s in (-1, 1): b.prism([(-.20, .05), (-.20, -.07), (y0-.06, -.36), (y0-.06, -.22)], s*.52, s*.60); b.cyl((s*.30, -.1, .14), (s*.30, y0-.45, .10), .06, n=12, mat='paint'); b.cyl((s*.30, y0-.5, .10), (s*.30, y0-.05, .08), .032, n=10); b.cyl((s*.48, -.12, -.01), (s*.64, -.12, -.01), .06, n=10)
@part('Extra_TrackArmour', 'Nose', 'tiger', 512)
def x_trk(b):          # spare links laid over the nose plate
    b.cyl((-.62, .06, .02), (.62, .06, .02), .018, n=6)
    for i in range(5): b.push(T(-.50+i*.25, .10, -.06) @ Rx(-75) @ Rz(90) @ T(0, 0, .01)); link2(b, .34, .23, 'DE'); b.pop()
@part('Extra_Headlamp', 'Lamp', 'tiger', 512)
def x_hl(b):           # slit blackout driving lamp
    b.box((-.04, -.05, -.06), (.04, .05, .03), 'steel'); b.cyl((0, 0, .0), (0, 0, .10), .018)
    b.loft([[(-.09, -.12, .10), (.09, -.12, .10), (.07, -.12, .18), (-.07, -.12, .18)], [(-.13, .02, .09), (.13, .02, .09), (.10, .02, .23), (-.10, .02, .23)], [(-.13, .10, .09), (.13, .10, .09), (.11, .10, .22), (-.11, .10, .22)]]); b.box((-.10, .09, .11), (.10, .105, .15), 'brass'); b.box((-.14, .06, .155), (.14, .16, .17))
@part('Extra_Antenna', 'Lamp', 'olive', 512)
def x_ant(b):
    b.lathe([(.05, -.06), (.05, .02), (.035, .04), (.045, .07), (.035, .10), (.045, .13), (.02, .18)], axis=(0, 0, 1), n=12, mat='rubber'); b.cyl((0, 0, .16), (0, -.04, 1.0), .010, .007, n=6); b.cyl((0, -.04, 1.0), (0, -.20, 2.0), .007, .004, n=5)
    n = 6; f = lambda t: .035*math.sin(t*6)*t
    for i in range(n): t, u = i/n, (i+1)/n; o = .003; q = [(f(t), -.17-t*.46, 1.86-.10*t), (f(u), -.17-u*.46, 1.86-.10*u), (f(u), -.17-u*.46, 1.66+.08*u), (f(t), -.15-t*.46, 1.64+.08*t)]; b.loft([[(x-o, y, z) for x, y, z in q], [(x+o, y, z) for x, y, z in q]])
@part('Extra_SpareWheel', 'Deck', 'panther', 512)
def x_spw(b):
    b.box((-.75, -.36, 0), (.75, .36, .04), 'steel')
    for x in (-.40,): b.push(T(x, 0, .13) @ Ry(90)); roadwheel(b, .34, .16, 'DE'); b.pop()
    for i in range(2): b.box((.05, -.33+i*.34, .04), (.70, -.02+i*.34, .28), 'wood'); [b.box((x, -.34+i*.34, .04), (x+.04, -.01+i*.34, .29), 'steel') for x in (.14, .56)]
    b.lathe([(.09, 0), (.10, .02), (.10, 1.24), (.09, 1.26)], (.06, .17 if False else -.16, .37), (1, 0, 0), 12, 'canvas') if False else b.lathe([(.08, 0), (.095, .02), (.095, .62), (.08, .64)], (.06, -.16, .37), (1, 0, 0), 12, 'canvas')


# ---------------------------------------------------------------- eras and presets
WW2 = [n for n, p in PARTS.items() if p['build'].__module__ == __name__]
for n, p in PARTS.items(): p['era'] = 'WW2' if n in WW2 else 'WW1'

TANKS.update({
 'Tiger': dict(base='Base_Tiger', hull='Hull_Tiger', turret='Turret_Tiger', gun='Gun_KwK36_88', mg='MG_MG34', extras={}),
 'Panther': dict(base='Base_Panther', hull='Hull_Panther', turret='Turret_Panther', gun='Gun_KwK42_75', mg='MG_MG34', extras={'Lamp': 'Extra_Headlamp', 'Top': 'Top_MG34AA'}),
 'T34_85': dict(base='Base_T34', hull='Hull_T34', turret='Turret_T34_85', gun='Gun_ZiS85', mg='MG_DT', extras={'Side_L': 'Extra_SideDrum', 'Side_R': 'Extra_SideDrum'}),
 'Sherman': dict(base='Base_Sherman', hull='Hull_Sherman', turret='Turret_Sherman', gun='Gun_M3_75', mg='MG_M1919', extras={'Top': 'Top_M2Browning'}),
 'KV2': dict(base='Base_KV', hull='Hull_KV', turret='Turret_KV2', gun='Gun_M10_152', mg='MG_DT', extras={}),
 'Churchill': dict(base='Base_Churchill', hull='Hull_Churchill', turret='Turret_Churchill', gun='Gun_QF75', mg='MG_Besa', extras={}),
})
BEASTS.update({
 'Calliope': dict(base='Base_Sherman', hull='Hull_Sherman', turret='Turret_Sherman', gun='Gun_M3_75', mg='MG_M1919', extras={'Top': 'Top_Calliope', 'Nose': 'Extra_HedgerowCutter', 'Side_L': 'Extra_Jerrycans'}),
 'Time_Traveller': dict(base='Base_MarkIV', hull='Hull_MarkIV', turret='Turret_Tiger', gun='Gun_KwK36_88', mg='MG_MG34', extras={'Tail': 'Extra_SteeringWheels', 'Lamp': 'Extra_Antenna'}),
 'Dome_Panther': dict(base='Base_Panther', hull='Hull_Panther', turret='Turret_Fiat2000', sponson='Sponson_KWagen', gun='Gun_17pdr', mg='MG_MG34', extras={'Nose': 'Extra_Ram'}),
 'Siege_Tower': dict(base='Base_Tiger', hull='Hull_SaintChamond', turret='Turret_KV2', gun='Gun_M10_152', mg='MG_DT', extras={'Top': 'Top_DShK', 'Deck': 'Extra_FuelDrums'}),
 'Bulldozer': dict(base='Base_KV', hull='Hull_KV', turret='Turret_Churchill', gun='Gun_D25_122', mg='MG_Besa', extras={'Nose': 'Extra_DozerBlade', 'Side_R': 'Extra_Log', 'Deck': 'Extra_SpareWheel'}),
 'Pocket_Tiger': dict(base='Base_RenaultFT', hull='Hull_RenaultFT', turret='Turret_T34_85', gun='Gun_KwK36_88', mg='MG_MG34', extras={'Top': 'Top_M2Browning', 'Tail': 'Extra_TailSkid'}),
})
