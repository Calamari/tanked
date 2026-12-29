"""The WW1 tank kit. Every part is modelled around its own mount point.
PARTS[name] = dict(slot, build, sockets, tex, origins, copies, ...)
Socket = (name, type, (x,y,z), yaw_deg); yaw 0 looks forward (+Y), -90 looks right (+X)."""
import math
from meshlib import *

PARTS = {}


def part(name, slot, scheme, tex=1024, mud=None, **kw):
    def deco(fn):
        PARTS[name] = dict(name=name, slot=slot, scheme=scheme, tex=tex, mud=mud, build=fn, **kw)
        return fn
    return deco


FAR = 40   # instanced sources (track link, wheels) are baked away from the body
def src(b, name, i):
    b.group(name); b.push(T(FAR*(i+1), 0, .6))


# ---------------------------------------------------------------- BASES
def link(b, w, p, kind):
    b.box((-w/2, -p*.47, 0), (w/2, p*.47, .028), 'track')
    b.cyl((-w*.46, p/2, .012), (w*.46, p/2, .012), .02, n=6, mat='track')
    for s in (-1, 1): b.box((s*w*.2-.018, -p*.38, -.035), (s*w*.2+.018, p*.38, 0), 'track')
    if kind == 'FT':
        b.box((-w/2, -p*.47, .028), (w/2, -p*.33, .06), 'track')
        for s in (-1, 1): b.box((s*w*.3-.03, -p*.33, .028), (s*w*.3+.03, p*.4, .04), 'track')
    elif kind == 'MK':
        b.box((-w/2, p*.3, .02), (w/2, p*.47, .05), 'track')
        for s in (-1, 1):
            for y in (-.2, .08): b.rivet((s*w*.33, y*p, .028), (0, 0, 1), .017)
    else:
        b.box((-w/2, -p*.08, .028), (w/2, p*.08, .065), 'track')
        for s in (-1, 1): b.box((s*w*.34-.05, -p*.4, .028), (s*w*.34+.05, p*.4, .042), 'track')


def spoked(b, R, w, n=8, mat='steel', rim='steel', teeth=0):
    h = w/2; k = 24
    b.ring(R*.80, R, h, k, rim)
    b.lathe_wheel([(R*.17, -h*1.35), (R*.22, -h), (R*.22, h), (R*.17, h*1.35)], 12, 'steel')
    for i in range(n):
        b.push(Rx(360*i/n)); b.box((-h*.45, -.035*R/.5, R*.18), (h*.45, .035*R/.5, R*.84), mat); b.pop()
    for i in range(teeth):
        b.push(Rx(360*(i+.5)/teeth))
        b.loft([[(-h*.4, -.05, R-.02), (h*.4, -.05, R-.02), (h*.4, .05, R-.02), (-h*.4, .05, R-.02)],
                [(-h*.3, -.022, R+.05), (h*.3, -.022, R+.05), (h*.3, .022, R+.05), (-h*.3, .022, R+.05)]], 'steel')
        b.pop()
    for i in range(6):
        a = 2*math.pi*i/6
        for s in (-1, 1): b.rivet((s*h*1.0, R*.9*math.cos(a), R*.9*math.sin(a)), (s, 0, 0), .014)


def roller(b, y, z, r, x0, x1):
    b.cyl((x0, y, z), (x1, y, z), r, n=12)
    for x, s in ((x0, -1), (x1, 1)): b.cyl((x, y, z), (x+s*.025, y, z), r*.4, n=8)


FT_C = [(1.42, .72, .53), (-1.62, .56, .36), (.80, .24, .175), (-1.05, .24, .175), (-.1, .92, .175)]
@part('Base_RenaultFT', 'Base', 'french', mud=.55, wellWidth=1.02, track=dict(circles=FT_C, pitch=.21, x=.70),
      copies=[('Idler_L', 'Idler', (-.70, 1.42, .72)), ('Idler_R', 'Idler', (.70, 1.42, .72)),
              ('Sprocket_L', 'Sprocket', (-.70, -1.62, .56)), ('Sprocket_R', 'Sprocket', (.70, -1.62, .56))],
      sockets=[('Hull_Low', 'Hull', (0, 0, .45), 0), ('Hull_High', 'Hull', (0, 0, 1.33), 0),
               ('Sponson_L', 'SponsonL', (-.88, -.1, .80), 0), ('Sponson_R', 'SponsonR', (.88, -.1, .80), 0),
               ('Tail', 'Tail', (0, -1.88, .62), 0)], riser='Riser_RenaultFT')
def base_ft(b):
    b.center = V((0, 0, .7))
    b.prism([(1.62, .45), (1.35, .33), (-1.7, .33), (-1.88, .5), (-1.88, .8), (-1.82, .8), (-1.8, .45)], -.53, .53)
    for s in (-1, 1):
        b.prism([(1.6, .45), (-1.8, .45), (-1.8, .85), (.9, .95), (1.45, .8)], s*.505, s*.53)
        b.rline((s*.53, 1.3, .5), (s*.53, -1.7, .5), (s, 0, 0), .2)
        # girder with its armoured spring cover
        b.prism([(1.05, .60), (.95, .40), (-1.25, .36), (-1.45, .46), (-1.3, .60), (-.2, .74)], s*.60, s*.80)
        b.prism([(.75, .56), (.7, .43), (-1.0, .40), (-1.05, .52), (-.2, .64)], s*.80, s*.835)
        b.rquad([(s*.835, .7, .43), (s*.835, -1.0, .41), (s*.835, -1.0, .53), (s*.835, .70, .56)], .025, .16, .014)
        b.cyl((s*.5, 1.42, .72), (s*.84, 1.42, .72), .05); b.cyl((s*.5, -1.62, .56), (s*.84, -1.62, .56), .055)
        # idler tension fork
        b.prism([(1.42, .77), (1.42, .67), (.95, .47), (.8, .57)], s*.855, s*.88, 'steel')
        for i in range(9): roller(b, .80-i*.231, .175, .105, s*.62 if s > 0 else -.79, s*.79 if s > 0 else -.62)
        for i in range(5):
            y = .7-i*.36; roller(b, y, .985-.02*i, .05, min(s*.62, s*.78), max(s*.62, s*.78))
            b.box((s*.7-.02, y-.03, .6), (s*.7+.02, y+.03, .97), 'steel')
    b.hatch((0, -1.88, .6), (0, -1, 0), .5, .22)
    src(b, 'Link', 0); link(b, .34, .21, 'FT'); b.pop()
    src(b, 'Idler', 1); spoked(b, .49, .13, 8, 'wood', 'steel'); b.pop()
    src(b, 'Sprocket', 2); spoked(b, .30, .13, 6, 'steel', 'steel', 12); b.pop()


MK_C = [(3.30, 1.52, .62), (2.15, 1.90, .42), (-2.3, 1.62, .50), (-3.38, .98, .60), (-1.7, .87, .80), (.9, .87, .80)]
@part('Base_MarkIV', 'Base', 'british', mud=.9, wellWidth=1.96, track=dict(circles=MK_C, pitch=.20, x=1.30),
      copies=[], riser='Riser_MarkIV',
      sockets=[('Hull_Low', 'Hull', (0, 0, 1.30), 0), ('Hull_High', 'Hull', (0, 0, 2.42), 0),
               ('Sponson_L', 'SponsonL', (-1.62, .35, 1.32), 0), ('Sponson_R', 'SponsonR', (1.62, .35, 1.32), 0),
               ('Tail', 'Tail', (0, -3.2, .85), 0)])
def base_mk(b):
    b.center = V((0, 0, 1.1))
    b.prism([(3.0, 1.30), (2.5, .75), (1.7, .42), (-2.4, .42), (-3.2, .75), (-3.2, 1.30)], -1.0, 1.0)
    b.rquad([(-.98, 3.0, 1.3), (.98, 3.0, 1.3), (.98, 2.5, .75), (-.98, 2.5, .75)])
    b.rquad([(-.98, 1.7, .42), (.98, 1.7, .42), (.98, 2.5, .75), (-.98, 2.5, .75)])
    b.rquad([(-.98, -3.2, .75), (.98, -3.2, .75), (.98, -3.2, 1.3), (-.98, -3.2, 1.3)])
    b.box((-.6, -3.42, .8), (.6, -3.18, 1.22)); b.rquad([(-.6, -3.42, .8), (.6, -3.42, .8), (.6, -3.42, 1.22), (-.6, -3.42, 1.22)], .04, .12, .015)
    for x in (-.6, .6): b.tube([(x*1.3, 2.75, 1.02), (x*1.3, 2.87, .95), (x*1.3, 2.7, .85)], .025)
    core = belt_outline(MK_C, .13, 40); side = belt_outline(MK_C, .10, 40)
    for s in (-1, 1):
        b.prism(core, s*1.03, s*1.57, 'steel')
        b.prism(side, s*.98, s*1.04); b.prism(side, s*1.56, s*1.62)
        # rivets following the plate edge
        rim = belt_nodes([(y, z, r-.16) for y, z, r in MK_C], .15)
        for y, z in rim:
            b.rivet((s*1.62, y, z), (s, 0, 0)); 
            if z > 1.45: b.rivet((s*.98, y, z), (-s, 0, 0))
        # vertical plate straps
        for y, z0, z1 in ((2.2, .62, 2.05), (-1.15, .28, 1.98), (-2.35, .45, 1.85)):
            b.box((s*1.62-.01, y-.055, z0), (s*1.62+.014, y+.055, z1))
            for d in (-.03, .03): b.rline((s*1.634, y+d, z0+.04), (s*1.634, y+d, z1-.04), (s, 0, 0), .15, .016)
        b.box((s*1.62-.01, -1.1, .60), (s*1.62+.012, 2.15, .69)); b.rline((s*1.632, -1.05, .645), (s*1.632, 2.1, .645), (s, 0, 0), .15, .016)
        # mud chutes
        for y in (1.3, .2, -.7):
            b.prism([(y-.22, .52), (y+.22, .52), (y+.12, .27), (y-.12, .27)], s*1.60, s*1.645)
            b.prism([(y-.15, .48), (y+.15, .48), (y+.08, .31), (y-.08, .31)], s*1.63, s*1.648, 'dark')
        b.hatch((s*1.62, -1.75, 1.1), (s, 0, 0), .56, .8)
        for (y, z, r), R in ((MK_C[0], .26), (MK_C[3], .30)):
            b.lathe([(R, 0), (R, .02), (R*.5, .05), (R*.3, .05), (R*.28, .09)], (s*1.615, y, z), (s, 0, 0), 16)
            b.rcircle((s*1.637, y, z), (s, 0, 0), R*.85, 10, .018)
        b.box((s*1.61, 2.75, 1.45), (s*1.66, 3.28, 1.53), 'steel')
    src(b, 'Link', 0); link(b, .50, .20, 'MK'); b.pop()


A7_C = [(2.28, .56, .43), (-2.32, .56, .43), (1.75, .26, .19), (-1.8, .26, .19)]
def octo(w, c, L, s, z): return [(c, L, z), (w, s, z), (w, -s, z), (c, -L, z), (-c, -L, z), (-w, -s, z), (-w, s, z), (-c, L, z)]
@part('Base_A7V', 'Base', 'german', mud=.6, wellWidth=0, sponsonFollowsHull=True, track=dict(circles=A7_C, pitch=.25, x=1.0), riser=None,
      copies=[('Idler_L', 'Idler', (-1.0, 2.28, .56)), ('Idler_R', 'Idler', (1.0, 2.28, .56)),
              ('Sprocket_L', 'Sprocket', (-1.0, -2.32, .56)), ('Sprocket_R', 'Sprocket', (1.0, -2.32, .56))],
      sockets=[('Hull_High', 'Hull', (0, 0, 1.10), 0),
               ('Sponson_L', 'SponsonL', (-1.52, 0, 1.12), 0), ('Sponson_R', 'SponsonR', (1.52, 0, 1.12), 0),
               ('Tail', 'Tail', (0, -3.3, .82), 0)])
def base_a7(b):
    b.center = V((0, 0, .7))
    lo, hi = octo(1.5, .8, 2.98, 2.55, .52), octo(1.52, .8, 3.62, 2.75, 1.06)
    b.loft([lo, hi, octo(1.52, .8, 3.62, 2.75, 1.10)])
    for i in range(8):
        j = (i+1) % 8; b.rquad([lo[i], lo[j], hi[j], hi[i]], .055, .16, .024)
    for y in (-1.35, 1.35):
        for s in (-1, 1): b.box((s*1.50, y-.06, .53), (s*1.53, y+.06, 1.05)); b.rline((s*1.53, y, .58), (s*1.53, y, 1.0), (s, 0, 0), .13, .02)
    for s in (-1, 1):
        for k in range(3):   # three sprung bogies a side
            y = 1.25-k*1.27
            b.prism([(y+.52, .30), (y+.4, .42), (y-.4, .42), (y-.52, .30), (y-.4, .22), (y+.4, .22)], s*1.06, s*1.12, 'steel')
            b.prism([(y+.52, .30), (y+.4, .42), (y-.4, .42), (y-.52, .30), (y-.4, .22), (y+.4, .22)], s*.88, s*.94, 'steel')
            for d in (-.42, -.21, 0, .21, .42): roller(b, y+d, .215, .125, min(s*.94, s*1.06), max(s*.94, s*1.06))
            for d in (-.2, .2): b.cyl((s, y+d, .4), (s, y+d, .56), .07, n=10)
        b.tube([(s*.5, 3.24, .8), (s*.5, 3.45, .76), (s*.5, 3.3, .66)], .03)
        b.tube([(s*.5, -3.24, .8), (s*.5, -3.45, .76), (s*.5, -3.3, .66)], .03)
    b.box((-.6, -2.4, .34), (.6, 2.4, .54), 'steel')
    # deck: tread strips and planking, visible under narrow hulls
    for s in (-1, 1):
        for i in range(11): b.box((s*1.42 if s < 0 else .85, -2.5+i*.48, 1.09), (-.85 if s < 0 else 1.42, -2.12+i*.48, 1.112), 'wood')
    src(b, 'Link', 0); link(b, .50, .25, 'A7'); b.pop()
    src(b, 'Idler', 1); spoked(b, .39, .16, 6); b.pop()
    src(b, 'Sprocket', 2); spoked(b, .37, .16, 6, teeth=12); b.pop()


# risers fill the well when a hull is too wide to sink into it
def riser(b, w, y0, y1, h):
    b.center = V((0, 0, h/2))
    b.box((-w, y0, 0), (w, y1, h-.05)); b.box((-w-.05, y0-.05, h-.06), (w+.05, y1+.05, h))
    for y, n in ((y0, -1), (y1, 1)):
        b.rquad([(-w, y, 0), (w, y, 0), (w, y, h-.06), (-w, y, h-.06)], .05, .15); b.louvre((0, y, h*.5), (0, n, 0), w*1.1, h*.45)
    for s in (-1, 1): b.rquad([(s*w, y0, 0), (s*w, y1, 0), (s*w, y1, h-.06), (s*w, y0, h-.06)], .05, .2)
@part('Riser_RenaultFT', 'Riser', 'french', 512)
def riser_ft(b): riser(b, .49, -1.7, 1.35, .88)
@part('Riser_MarkIV', 'Riser', 'british', 512)
def riser_mk(b): riser(b, .94, -2.9, 2.5, 1.12)


# ---------------------------------------------------------------- HULLS (origin: middle of the floor)
@part('Hull_RenaultFT', 'Hull', 'french', bottomWidth=1.0, sockets=[
    ('Turret', 'Turret', (0, .30, 1.10), 0), ('Deck', 'Deck', (0, -1.15, .96), 0),
    ('Side_L', 'Side', (-.49, -1.1, .72), 90), ('Side_R', 'Side', (.49, -1.1, .72), -90), ('Lamp', 'Lamp', (.30, 1.36, .62), 0)])
def hull_ft(b):
    b.center = V((0, 0, .5)); w = .495
    P = [(1.45, 0), (1.80, .30), (1.12, .70), (1.02, 1.03), (-.45, 1.03), (-1.75, .80), (-1.88, .55), (-1.75, 0)]
    b.prism(P, -w, w)
    q = lambda i, j: [(-w, *P[i]), (w, *P[i]), (w, *P[j]), (-w, *P[j])]
    for i, j in ((0, 1), (1, 2), (2, 3), (4, 5), (5, 6)): b.rquad(q(i, j), .04, .13)
    for s in (-1, 1):
        X = s*w
        b.rline((X, 1.0, .74), (X, 1.0, 1.0), (s, 0, 0), .11); b.rline((X, .9, .98), (X, -.42, .98), (s, 0, 0), .12)
        b.rline((X, -.5, .97), (X, -1.7, .765), (s, 0, 0), .12); b.rline((X, -.38, .92), (X, -.38, .1), (s, 0, 0), .13)
        b.rline((X, 1.1, .64), (X, 1.72, .28), (s, 0, 0), .13)
        b.visor((X, .72, .925), (s, 0, 0), .24, .09)
        b.louvre((X, -1.40, .70), (s, 0, 0), .44, .10, 2)
    # turret race sits on a corbelled octagon
    o = lambda R, z: [(R*math.cos(math.radians(22.5+45*i)), .30+R*math.sin(math.radians(22.5+45*i)), z) for i in range(8)]
    b.loft([o(.56, .84), o(.74, 1.0), o(.74, 1.06)])
    b.lathe([(.66, 0), (.66, .045)], (0, .30, 1.055), (0, 0, 1), 24, 'steel')
    for i in range(8):
        a, c = V(o(.74, 1.03)[i]), V(o(.74, 1.03)[(i+1) % 8]); n = ((a+c)/2-V((0, .3, 1.03))).normalized()
        b.rline(a.lerp(c, .15), a.lerp(c, .85), n, .13, .014)
    # driver: split hood doors on glacis + visor flap
    n = V((0, .40, .68)).normalized(); up = V((0, -.68, .40))
    for s in (-1, 1): b.hatch(V((s*.2, 1.42, .523)), n, .34, .5, up)
    b.visor((0, 1.07, .87), (0, .957, .29), .5, .17)
    n = V((0, -.23, 1.30)).normalized()
    b.louvre((0, -1.0, .933), n, .62, .55, 6, (0, 1, 0))
    b.cyl((0, -1.6, .83), (0, -1.6, .89), .09, n=12, mat='paint'); b.cyl((0, -1.6, .88), (0, -1.6, .91), .06, n=6)
    b.louvre((0, -1.815, .29), (0, -.973, .23), .6, .36, 5)
    for s in (-1, 1): b.tube([(s*.38, 1.62, .13), (s*.38, 1.76, .10), (s*.38, 1.56, .06)], .025)


@part('Hull_MarkIV', 'Hull', 'british', bottomWidth=1.92, sockets=[
    ('Turret', 'Turret', (0, -.55, 1.24), 0), ('MG_1', 'MG', (0, 2.43, .93), 0),
    ('Deck', 'Deck', (0, -2.15, .97), 0), ('Side_L', 'Side', (-.95, -1.6, .65), 90), ('Side_R', 'Side', (.95, -1.6, .65), -90),
    ('Lamp', 'Lamp', (.68, 2.45, .60), 0)])
def hull_mk(b):
    b.center = V((0, 0, .4)); w = .95
    P = [(2.95, 0), (2.50, .55), (2.05, .62), (1.3, .95), (-2.75, .95), (-3.1, .55), (-3.1, 0)]
    b.prism(P, -w, w)
    q = lambda i, j: [(-w, *P[i]), (w, *P[i]), (w, *P[j]), (-w, *P[j])]
    for i, j in ((0, 1), (3, 4), (4, 5), (5, 6)): b.rquad(q(i, j), .05, .15)
    for y in (.45, -1.45): 
        b.box((-w, y-.06, .94), (w, y+.06, .965)); b.rline((-w+.05, y, .965), (w-.05, y, .965), (0, 0, 1), .13, .017)
    for s in (-1, 1): b.rline((s*w, 1.2, .88), (s*w, -2.7, .88), (s, 0, 0), .16); b.rline((s*w, 2.7, .1), (s*w, -3.0, .1), (s, 0, 0), .2)
    # driver's cab
    c = .74; C = [(2.42, .5), (2.36, 1.22), (2.25, 1.32), (1.25, 1.32), (1.15, .9), (1.15, .5)]
    b.prism(C, -c, c)
    b.rquad([(-c, 2.42, .56), (c, 2.42, .56), (c, 2.36, 1.22), (-c, 2.36, 1.22)], .045, .12)
    for s in (-1, 1):
        b.rquad([(s*c, 2.38, .7), (s*c, 1.2, 1.0), (s*c, 1.27, 1.3), (s*c, 2.25, 1.3)], .045, .13, .017)
        b.visor((s*.47, 2.385, 1.03), (0, 1, .08), .3, .2); b.visor((s*c, 1.85, 1.1), (s, 0, 0), .24, .11)
    b.hatch((0, 1.72, 1.32), (0, 0, 1), .55, .5, (0, 1, 0))
    b.lathe([(.12, 0), (.12, .05), (.09, .08)], (-.45, 2.0, 1.31), (0, 0, 1), 12)
    # turret pedestal, reads as a roof hatch when the slot is empty
    b.lathe([(.80, 0), (.74, .06), (.72, .26), (.66, .26), (.66, .295)], (0, -.55, .94), (0, 0, 1), 28)
    b.rcircle((0, -.55, 1.20), (0, 0, 1), .69, 24, .016)
    b.lathe([(.4, 0), (.4, .02), (.36, .03)], (0, -.55, 1.225), (0, 0, 1), 20)
    # roof exhausts with baffles
    for x, y in ((.55, .12), (-.55, .12), (.55, -1.75), (-.55, -1.75)):
        b.tube([(x, y, .94), (x, y, 1.06), (x, y-.28, 1.06)], .045, 10); b.box((x-.09, y-.33, 1.0), (x+.09, y-.31, 1.13), 'steel')
    b.louvre((0, -2.925, .75), (0, -.75, .66), 1.1, .34, 5)
    b.hatch((-.45, -3.1, .29), (0, -1, 0), .55, .42); b.visor((.45, -3.1, .32), (0, -1, 0))


@part('Hull_A7V', 'Hull', 'german', bottomWidth=3.04, sockets=[
    ('Turret', 'Turret', (0, .25, 1.45), 0), ('Gun_1', 'Gun', (0, 3.50, .62), 0),
    ('MG_1', 'MG', (1.52, 1.95, .72), -90), ('MG_2', 'MG', (1.52, -1.95, .72), -90),
    ('MG_3', 'MG', (-1.52, 1.95, .72), 90), ('MG_4', 'MG', (-1.52, -1.95, .72), 90),
    ('MG_5', 'MG', (.48, -3.47, .72), 180), ('MG_6', 'MG', (-.48, -3.47, .72), 180),
    ('Deck', 'Deck', (0, -2.05, 1.42), 0), ('Side_L', 'Side', (-1.52, .75, .95), 90), ('Side_R', 'Side', (1.52, -.75, .95), -90),
    ('Lamp', 'Lamp', (.45, 3.15, 1.27), 0)])
def hull_a7(b):
    b.center = V((0, 0, .7))
    R = [octo(1.52, .8, 3.62, 2.75, 0), octo(1.52, .8, 3.62, 2.75, .24), octo(1.52, .8, 3.36, 2.62, 1.17), octo(1.12, .6, 3.0, 2.35, 1.40)]
    b.loft(R)
    for k in (0, 1, 2):
        for i in range(8):
            j = (i+1) % 8
            if k == 0: 
                m = (V(R[0][i])+V(R[0][j]))/2; m.z = 0; b.rline(V(R[0][i])*.98+V(R[0][j])*.02+V((0, 0, .12)), V(R[0][j])*.98+V(R[0][i])*.02+V((0, 0, .12)), 
                    (V(R[0][j])-V(R[0][i])).cross(V((0, 0, 1))) * (1 if (V(R[0][j])-V(R[0][i])).cross(V((0, 0, 1))).dot(m) > 0 else -1), .17, .025)
            else:
                mid, n = b.rquad([R[k][i], R[k][j], R[k+1][j], R[k+1][i]], .055, .17, .025)
                if k == 1 and i in (0, 6): b.visor(mid+V((0, 0, .15)) + n*.0 - V((n.x, n.y, 0)).normalized()*.15*n.z, n, .3, .14)
    # side plate joints
    for s in (-1, 1):
        for y in (-1.35, 0, 1.35):
            b.box((s*1.50, y-.07, .02), (s*1.545, y+.07, 1.15))
            for d in (-.04, .04): b.rline((s*1.545, y+d, .08), (s*1.545, y+d, 1.1), (s, 0, 0), .15, .021)
        for y in (.68, -.68): b.visor((s*1.52, y-.12*s, .93), (s, 0, 0), .3, .13)
    b.hatch((1.52, 2.42-1.95+.05, .46), (1, 0, 0), .5, .56); b.hatch((-1.52, -.52, .46), (-1, 0, 0), .5, .56)
    n = V((0, .93, .26))
    for s in (-1, 1): b.visor((s*.56, 3.47, .86), n, .26, .14)
    b.visor((0, -3.47, .95), (0, -.93, .26), .3, .13)
    # roof: long grilles, exhaust, turret ring
    for y in (1.75, -1.2): b.louvre((0, y, 1.40), (0, 0, 1), 1.4, .5, 6, (0, 1, 0))
    b.lathe([(.80, 0), (.76, .05), (.66, .05), (.66, .06)], (0, .25, 1.39), (0, 0, 1), 28); b.rcircle((0, .25, 1.44), (0, 0, 1), .71, 22, .018)
    for s in (-1, 1):
        for y in (2.0, -2.0): b.tube([(s*.95, y-.12, 1.38), (s*.95, y-.12, 1.47), (s*.95, y+.12, 1.47), (s*.95, y+.12, 1.38)], .016, 6)


# ---------------------------------------------------------------- TURRETS (origin: ring centre)
@part('Turret_RenaultFT', 'Turret', 'french', sockets=[('Gun_1', 'Gun', (0, .655, .33), 0)])
def turret_ft(b):
    b.center = V((0, 0, .3))
    o = lambda R, z, k=1.0: [(R*math.cos(math.radians(22.5+45*i)), R*k*math.sin(math.radians(22.5+45*i)), z) for i in range(8)]
    b.lathe([(.67, 0), (.67, .05)], (0, 0, 0), (0, 0, 1), 28, 'steel')
    A, B, C = o(.76, .04), o(.66, .60), o(.40, .68)
    b.loft([A, B, C])
    for i in range(8):
        j = (i+1) % 8; b.rquad([A[i], A[j], B[j], B[i]], .045, .11, .017)
        a = math.radians(45*i+45); d = V((math.cos(a), math.sin(a), .18))
        if i in (0, 2, 3, 7): b.visor(V((math.cos(a)*.644, math.sin(a)*.644, .40)), d, .2, .1)
        b.rline(V(B[i]).lerp(V(C[i]), .3), V(B[j]).lerp(V(C[j]), .3), (0, 0, 1), .13, .014)
    # mushroom cupola
    b.lathe([(.24, 0), (.22, .14), (.29, .15), (.27, .20), (.14, .25), (.02, .265)], (0, -.02, .66), (0, 0, 1), 20)
    for i in range(5):
        a = math.radians(90+72*i); b.push(frame((.23*math.cos(a), -.02+.23*math.sin(a), .735), (math.cos(a), math.sin(a), 0)))
        b.box((-.06, -.012, -.02), (.06, .012, .01), 'dark'); b.pop()
    for s in (-1, 1): b.hatch((s*.135, -.655, .32), (0, -1, .18), .25, .42)


@part('Turret_Lincoln', 'Turret', 'british', sockets=[('Gun_1', 'Gun', (0, .83, .36), 0), ('MG_1', 'MG', (0, -.83, .38), 180)])
def turret_li(b):
    b.center = V((0, 0, .3)); R = .84
    b.lathe([(.67, 0), (.67, .05)], (0, 0, 0), (0, 0, 1), 28, 'steel')
    b.lathe([(R, .04), (R, .64), (R*.93, .70), (R*.5, .765), (.02, .775)], (0, 0, 0), (0, 0, 1), 32)
    for z in (.04, .58): b.lathe([(R+.018, 0), (R+.018, .075)], (0, 0, z), (0, 0, 1), 32); b.rcircle((0, 0, z+.037), (0, 0, 1), R+.016, 40, .017, 1)
    for a in (45, 135, 225, 315):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); t = V((-d.y, d.x, 0))
        b.push(frame(d*(R-.004)+V((0, 0, .345)), d)); b.box((-.05, -.235, -.02), (.05, .235, .02)); 
        for x in (-.026, .026): b.rline((x, -.2, .02), (x, .2, .02), (0, 0, 1), .1, .013)
        b.pop()
    for a in (15, 165, 0-60, 240):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0)); b.visor(d*(R-.005)+V((0, 0, .40)), d, .24, .12)
    b.hatch((-.02, -.22, .752), (0, -.10, 1), .5, .42, (0, 1, 0))
    b.lathe([(.13, 0), (.13, .13), (.16, .14), (.13, .18), (.02, .2)], (.3, .32, .72), (0, 0, 1), 14)


@part('Turret_A7V', 'Turret', 'german', sockets=[('Gun_1', 'Gun', (0, .80, .36), 0), ('MG_1', 'MG', (0, -.80, .40), 180)])
def turret_a7(b):
    b.center = V((0, 0, .35))
    r = lambda w, l, c, z: [(w-c, l, z), (w, l-c, z), (w, -l+c, z), (w-c, -l, z), (-w+c, -l, z), (-w, -l+c, z), (-w, l-c, z), (-w+c, l, z)]
    b.lathe([(.67, 0), (.67, .05)], (0, 0, 0), (0, 0, 1), 28, 'steel')
    A, B, C = r(.80, .86, .24, .04), r(.71, .76, .22, .68), r(.60, .64, .2, .76)
    b.loft([A, B, C])
    for i in range(8): b.rquad([A[i], A[(i+1) % 8], B[(i+1) % 8], B[i]], .05, .13, .022)
    for s in (-1, 1):
        for y in (-.27, .27): b.visor((s*.753, y, .42), (s, 0, .14), .34, .17)
        for y in (-1, 1): b.visor((s*.635, y*.69, .42), (s, y, .14), .2, .15)
        b.hatch((s*.29, -.05, .76), (0, 0, 1), .5, .85, (0, 1, 0))
        b.visor((s*.43, .806, .5), (0, 1, .15), .2, .13)
    b.tube([(-.62, .62, .72), (-.62, .62, .84), (.62, .62, .84), (.62, .62, .72)], .014, 6)


# ---------------------------------------------------------------- SPONSONS (right-hand; _L is mirrored). origin: mount face
def shield(b, x, y, r, h):
    b.lathe([(r, 0), (r, h)], (x, y, -h/2), (0, 0, 1), 24)
    for z in (-h/2+.05, h/2-.05): b.rcircle((x, y, z), (0, 0, 1), r, 22, .017, 1)
@part('Sponson_MarkIVMale', 'Sponson', 'british', mirror=True, sockets=[('Gun_1', 'Gun', (.44, 1.0, 0), 0), ('MG_1', 'MG', (.62, -.66, .06), -120)])
def sp_male(b):
    b.center = V((.3, 0, 0)); P = [(-.02, 1.05), (.30, .95), (.82, .45), (.82, -.32), (.42, -1.0), (-.02, -1.15)]
    b.loft([[(x*.8, y*.92, -.50) for x, y in P], [(x, y, -.40) for x, y in P], [(x, y, .40) for x, y in P], [(x*.8, y*.92, .50) for x, y in P]])
    for i in range(1, 5):
        a, c = P[i], P[i+1]
        if i != 1: b.rquad([(*a, -.4), (*c, -.4), (*c, .4), (*a, .4)], .05, .13)
    shield(b, .44, .58, .43, .92)
    b.visor((.82, .05, .17), (1, 0, 0), .26, .11); b.hatch((.21, -1.075, 0), (.36, -1, 0), .32, .6)
    for z in (-.43, .43): b.box((-.02, -1.2, z-.05), (.05, 1.12, z+.05)); 
@part('Sponson_MarkIVFemale', 'Sponson', 'british', mirror=True, sockets=[('MG_1', 'MG', (.36, .80, .08), -28), ('MG_2', 'MG', (.60, -.35, .08), -95)])
def sp_female(b):
    b.center = V((.2, 0, 0)); P = [(-.02, 1.0), (.16, .95), (.55, .50), (.60, -.65), (.30, -1.0), (-.02, -1.05)]
    b.loft([[(x*.7, y*.95, -.42) for x, y in P], [(x, y, -.22) for x, y in P], [(x, y, .36) for x, y in P], [(x*.8, y*.95, .44) for x, y in P]])
    for i in range(1, 5): b.rquad([(*P[i], -.22), (*P[i+1], -.22), (*P[i+1], .36), (*P[i], .36)], .045, .12, .018)
    for y, d, x in ((.80, -28, .30), (-.35, -95, .54)):
        a = math.radians(d); b.lathe([(.25, 0), (.25, .06), (.21, .08)], (x-.01, y-.03, .08), (-math.sin(a), math.cos(a), 0), 20)
    b.visor((.578, .12, .2), (1, .04, 0), .24, .1)
@part('Sponson_A7VU', 'Sponson', 'german', mirror=True, sockets=[('Gun_1', 'Gun', (.46, .92, 0), 0), ('MG_1', 'MG', (.88, -.30, .05), -90)])
def sp_a7(b):
    b.center = V((.4, 0, 0)); P = [(-.02, .98), (.70, .90), (.90, .62), (.90, -.72), (.66, -1.0), (-.02, -1.08)]
    S = lambda k, z: [(x*k if x > 0 else x, y*(k*.3+.7), z) for x, y in P]
    R = [S(.72, -.49), S(1, -.22), S(1, .22), S(.78, .49)]; b.loft(R)
    for i in range(0, 5):
        for k in range(3): b.rquad([R[k][i], R[k][i+1], R[k+1][i+1], R[k+1][i]], .05, .15, .022)
    b.lathe([(.28, 0), (.28, .05), (.24, .07)], (.46, .86, 0), (0, 1, 0), 20)
    b.visor((.90, .3, .06), (1, 0, 0), .3, .13)


# ---------------------------------------------------------------- GUNS / MGs (origin: trunnion on the mount face)
def gunpart(name, slot, scheme, **k): return part(name, slot, scheme, 512, moving='Barrel', **k)
@gunpart('Gun_Puteaux37', 'Gun', 'french')
def g_put(b):
    b.lathe([(.25, -.08), (.25, .02), (.21, .05)], axis=(0, 1, 0), n=20); b.rcircle((0, .03, 0), (0, 1, 0), .225, 12, .015)
    b.box((-.17, -.05, -.16), (.17, .09, .16)); b.lathe([(.14, .06), (.13, .12), (.09, .16)], axis=(0, 1, 0), n=16)
    b.group('Barrel')
    b.lathe([(.075, 0), (.075, .34), (.06, .36), (.045, .37), (.038, .74), (.05, .75), (.05, .80), (.028, .80), (.026, .74)], axis=(0, 1, 0), n=14, mat='steel')
    b.cyl((0, .1, -.085), (0, .42, -.085), .03, n=10); b.cyl((.1, -.02, .10), (.1, .2, .10), .022, n=8)
@gunpart('Gun_6pdr57', 'Gun', 'british')
def g_6pd(b):
    b.cbox((0, 0, 0), (.56, .10, .62)); b.rquad([(-.28, .05, -.31), (.28, .05, -.31), (.28, .05, .31), (-.28, .05, .31)], .04, .13, .017) if False else None
    b.rline((-.24, .05, -.27), (.24, .05, -.27), (0, 1, 0), .12, .016); b.rline((-.24, .05, .27), (.24, .05, .27), (0, 1, 0), .12, .016)
    b.cyl((-.2, .06, 0), (.2, .06, 0), .17, n=18, mat='paint')
    b.box((.17, .04, .06), (.23, .10, .2), 'dark')
    b.group('Barrel')
    b.lathe([(.105, 0), (.105, .42), (.085, .45), (.078, .85), (.062, .88), (.054, 1.36), (.066, 1.37), (.066, 1.44), (.036, 1.44), (.034, 1.36)], axis=(0, 1, 0), n=16, mat='steel')
    b.cyl((0, .1, -.13), (0, .62, -.13), .045, n=12); b.cbox((0, .60, -.09), (.1, .06, .13), 'steel')
@gunpart('Gun_Nordenfelt57', 'Gun', 'german')
def g_nor(b):
    b.lathe([(.36, -.12), (.36, .02), (.32, .05)], axis=(0, 1, 0), n=8); b.rcircle((0, .04, 0), (0, 1, 0), .32, 16, .018)
    b.loft([[(-.24, 0, -.24), (.24, 0, -.24), (.24, 0, .24), (-.24, 0, .24)], [(-.15, .24, -.15), (.15, .24, -.15), (.15, .24, .15), (-.15, .24, .15)]])
    b.group('Barrel')
    b.lathe([(.11, 0), (.11, .5), (.095, .53), (.085, .95), (.066, .98), (.058, 1.46), (.078, 1.49), (.078, 1.58), (.038, 1.58), (.036, 1.5)], axis=(0, 1, 0), n=16, mat='steel')
    for s in (-1, 1): b.cyl((s*.075, .15, .11), (s*.075, .74, .11), .035, n=10)
    b.cbox((0, .72, .09), (.24, .05, .1), 'steel')
def mgmount(b, R=.19, sq=False):
    b.lathe([(R, -.08), (R, .015), (R-.025, .035)], axis=(0, 1, 0), n=8 if sq else 18); b.rcircle((0, .025, 0), (0, 1, 0), R-.035, 8, .014)
    b.lathe([(.12, .02), (.112, .06), (.085, .10), (.05, .118)], axis=(0, 1, 0), n=16, mat='steel'); b.group('Barrel')
@gunpart('MG_Hotchkiss8', 'MG', 'french')
def m_hot(b):
    mgmount(b); p = [(.03, .05), (.03, .12)]
    for i in range(6): y = .13+i*.045; p += [(.03, y), (.058, y+.004), (.058, y+.018), (.03, y+.022)]
    b.lathe(p+[(.026, .41), (.02, .72), (.028, .73), (.028, .79), (.012, .79), (.012, .74)], axis=(0, 1, 0), n=12, mat='steel')
@gunpart('MG_Lewis', 'MG', 'british')
def m_lew(b):
    mgmount(b); b.lathe([(.062, .06), (.062, .66), (.052, .70), (.052, .80), (.036, .80), (.034, .7)], axis=(0, 1, 0), n=14, mat='steel')
    for y in (.2, .42, .64): b.lathe([(.069, 0), (.069, .025)], (0, y, 0), n=14, mat='steel')
    b.cbox((0, .67, .075), (.012, .03, .05), 'steel')
@gunpart('MG_MG08', 'MG', 'german')
def m_08(b):
    mgmount(b, .20, True); b.lathe([(.055, .05), (.07, .1), (.07, .62), (.05, .65), (.028, .66), (.028, .72), (.045, .73), (.052, .81), (.02, .81), (.018, .75)], axis=(0, 1, 0), n=14, mat='steel')
    b.cbox((0, .30, 0), (.27, .018, .22)); b.cyl((0, .2, .06), (0, .2, .1), .02, n=8, mat='brass'); b.cyl((0, .55, -.1), (0, .55, -.05), .018, n=8, mat='brass')


# ---------------------------------------------------------------- EXTRAS
@part('Extra_TailSkid', 'Tail', 'french', 512)
def x_tail(b):
    for s in (-1, 1):
        b.prism([(.05, .12), (-.35, .16), (-.75, .02), (-.95, -.28), (-.90, -.31), (-.62, -.12), (-.3, -.06), (.05, -.14)], s*.36, s*.40)
        b.rline((s*.40, .0, .06), (s*.40, -.65, .0), (s, 0, 0), .12, .016)
        b.cyl((s*.3, .02, 0), (s*.46, .02, 0), .05)
    n = 5; Q = [(-.2, .155), (-.5, .12), (-.75, .03), (-.90, -.15), (-.955, -.29)]
    for a, c in zip(Q, Q[1:]): b.prism([a, c, (c[0]+.02, c[1]-.03), (a[0]+.02, a[1]-.03)], -.40, .40)
    for y in (-.25, -.55): b.cyl((-.37, y, .02), (.37, y, .02), .025)
@part('Extra_UnditchingBeam', 'Deck', 'british', 512)
def x_beam(b):
    for s in (-1, 1):
        for y in (-.42, .42): b.box((s*.8-.03, y-.03, 0), (s*.8+.03, y+.03, .30), 'steel')
        b.box((s*.8-.035, -.6, .28), (s*.8+.035, .6, .34), 'steel')
    b.box((-1.6, -.17, .34), (1.6, .17, .60), 'wood')
    for x in (-1.35, -.45, .45, 1.35):
        b.box((x-.04, -.185, .325), (x+.04, .185, .615), 'steel')
        for y in (-.1, .1): b.rivet((x, y, .615), (0, 0, 1), .02)
    for s in (-1, 1): b.tube([(s*.8, .17, .47), (s*.8, .3, .42), (s*.8, .42, .3)], .02, 6)
@part('Extra_Fascine', 'Deck', 'british', 512)
def x_fas(b):
    b.box((-.9, -.38, 0), (.9, .38, .04), 'steel')
    import random; rnd = random.Random(4); k = 0
    for R, n in ((.12, 5), (.255, 11), (.36, 16)):
        for i in range(n):
            a = 2*math.pi*(i+rnd.random()*.4)/n; y, z = R*math.cos(a), .44+R*math.sin(a); l = .85+rnd.random()*.2; e = rnd.uniform(-.03, .03)
            b.cyl((-l, y, z), (l, y+e, z-e), .062+rnd.random()*.016, n=6, mat='wood')
    for x in (-.5, .5): b.lathe([(.445, 0), (.445, .05)], (x-.025, 0, .44), (1, 0, 0), 18, 'steel')
@part('Extra_Exhaust', 'Side', 'french', 512)
def x_exh(b):   # socket looks outwards, so local X runs along the hull
    for x in (-.32, .32): b.box((x-.025, -.02, -.04), (x+.025, .14, .0), 'steel')
    b.lathe([(.05, -.52), (.105, -.46), (.105, .46), (.05, .52)], (0, .13, .09), (1, 0, 0), 14, 'steel')
    for x in (-.32, .32): b.lathe([(.113, 0), (.113, .04)], (x-.02, .13, .09), (1, 0, 0), 14, 'steel')
    b.tube([(.5, .13, .09), (.72, .13, .09), (.86, .13, .16)], .035, 10); b.tube([(-.5, .13, .09), (-.62, .10, .05), (-.62, -.03, .0)], .035, 10)
@part('Extra_Lamp', 'Lamp', 'german', 512)
def x_lamp(b):
    b.box((-.05, -.05, -.06), (.05, .05, .04), 'steel'); b.cyl((0, 0, .02), (0, 0, .09), .02)
    b.lathe([(.03, -.12), (.07, -.09), (.105, .02), (.115, .05), (.115, .08), (.095, .08), (.09, .06)], (0, 0, .19), (0, 1, 0), 16)
    b.lathe([(.092, .05), (.05, .072), (.01, .078)], (0, 0, .19), (0, 1, 0), 16, 'brass')


# ---------------------------------------------------------------- PRESETS: slot tree, sockets by name
TANKS = {
 'RenaultFT': dict(base='Base_RenaultFT', hull='Hull_RenaultFT', turret='Turret_RenaultFT', gun='Gun_Puteaux37', mg='MG_Hotchkiss8',
                   extras={'Tail': 'Extra_TailSkid', 'Side_R': 'Extra_Exhaust'}),
 'MarkIV': dict(base='Base_MarkIV', hull='Hull_MarkIV', turret=None, sponson='Sponson_MarkIVMale', gun='Gun_6pdr57', mg='MG_Lewis',
                extras={'Deck': 'Extra_UnditchingBeam'}),
 'A7V': dict(base='Base_A7V', hull='Hull_A7V', turret='Turret_A7V', turretGun=False, gun='Gun_Nordenfelt57', mg='MG_MG08', extras={'Lamp': 'Extra_Lamp'}),
}
