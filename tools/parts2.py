"""Second wave of the WW1 tank kit: seven more tanks, their guns, and extras. Same conventions as parts.py.
New here: hulls have a 'Nose' socket, a hull may have a second turret socket (Turret_2), 'Roof' extras sit on an empty turret ring,
and bases with sponsonFollowsHull push their sponsons out to hull.sideX when the hull is wider than the base."""
import math, random
from meshlib import *
from parts import part, gunpart, mgmount, src, link, spoked, roller, octo, riser, shield, PARTS, TANKS

cosd = lambda a: math.cos(math.radians(a)); sind = lambda a: math.sin(math.radians(a))


# ---------------------------------------------------------------- helpers
def edge_rivets(b, pts, n, inset=.06, sp=.16, r=.018):
    """Rivets just inside the outline of a planar face."""
    pts = [V(p) for p in pts]; c = sum(pts, V())/len(pts); q = [p+(c-p).normalized()*inset*1.35 for p in pts]
    for a, d in zip(q, q[1:]+q[:1]):
        if (d-a).length > .1: b.rline(a, d-(d-a).normalized()*min(sp, (d-a).length)*.5, n, sp, r)


def shell(b, S, sp=.17, r=.02, bottom=False, top=True, caps=(True, True)):
    """Armour body from cross-sections (y, [(x, z), ...] right half, bottom to top), every plate riveted."""
    R = [[(x, y, z) for x, z in pr]+[(-x, y, z) for x, z in reversed(pr)] for y, pr in S]
    b.loft(R); n = len(R[0]); keep = b.center
    for A, B in zip(R, R[1:]):
        b.center = sum((V(p) for p in A+B), V())/(2*n)
        for i in range(n):
            j = (i+1) % n
            if (i == n-1 and not bottom) or (i == n//2-1 and not top): continue
            q = [V(A[i]), V(A[j]), V(B[j]), V(B[i])]
            if min((q[k]-q[k-1]).length for k in range(4)) > .17: b.rquad(q, .05, sp, r)
    for ring, d, on in ((R[0], -1 if S[0][0] < S[-1][0] else 1, caps[0]), (R[-1], 1 if S[0][0] < S[-1][0] else -1, caps[1])):
        if on: edge_rivets(b, ring, (0, d, 0), .06, sp, r)
    b.center = keep


def ringmount(b, y, z, R=.76):
    """Turret race; the socket sits at z + .06."""
    b.lathe([(R+.03, -.06), (R, .05), (.66, .05), (.66, .06)], (0, y, z), (0, 0, 1), 28); b.rcircle((0, y, z+.05), (0, 0, 1), .71, 22, .016)
    b.lathe([(.4, .04), (.4, .065), (.36, .072)], (0, y, z), (0, 0, 1), 20)


def wheels(b, C, x, kind, w, pitch, wood=False):
    """Sources for the moving parts, baked away from the body."""
    src(b, 'Link', 0); link(b, w, pitch, kind); b.pop()
    src(b, 'Idler', 1); spoked(b, C[0][2]-.045, .15, 8 if wood else 6, 'wood' if wood else 'steel'); b.pop()
    src(b, 'Sprocket', 2); spoked(b, C[1][2]-.07, .15, 6, teeth=12); b.pop()
def moving(C, x):
    return [('Idler_L', 'Idler', (-x, *C[0][:2])), ('Idler_R', 'Idler', (x, *C[0][:2])), ('Sprocket_L', 'Sprocket', (-x, *C[1][:2])), ('Sprocket_R', 'Sprocket', (x, *C[1][:2]))]


def crawler(b, C, x, w, half, y0, y1, zd, n, r, belly):
    """Tractor-style base: open tracks under a flat deck. zd = deck top, half = deck half width, n rollers a side."""
    in_ = x-w/2-.08; a, c = C[1][0]+C[1][2]+.05, C[0][0]-C[0][2]-.05
    b.box((-in_, y0+.35, belly), (in_, y1-.35, zd-.03))
    for y, d in ((y0+.35, -1), (y1-.35, 1)): b.rquad([(-in_, y, belly), (in_, y, belly), (in_, y, zd-.05), (-in_, y, zd-.05)], .05, .15)
    b.box((-half, y0, zd-.045), (half, y1, zd))
    for s in (-1, 1):
        for y in (y0, y1): pass
        b.rline((s*half, y0+.06, zd-.022), (s*half, y1-.06, zd-.022), (s, 0, 0), .16, .015)
        # roller girder with leaf springs
        for x0, x1 in ((x-w*.34, x-w*.34+.05), (x+w*.34-.05, x+w*.34)):
            b.prism([(c, .075+2*r), (c+.12, .09+r), (c-.1, .10+r*.6), (a+.1, .10+r*.6), (a-.12, .09+r), (a, .075+2*r), (a+.3, .14+2.6*r), (c-.3, .14+2.6*r)], s*x0, s*x1, 'steel')
        for i in range(n):
            y = c-.02-(c-a-.04)*i/(n-1); roller(b, y, .078+r, r, min(s*(x-w*.27), s*(x+w*.27)), max(s*(x-w*.27), s*(x+w*.27)))
        X = x+w*.34
        for k in range(3):
            y = c-(c-a)*(k+.5)/3; L = (c-a)/3*.40
            for j in range(4): b.box((min(s*X, s*(X+.05)), y-L*(1-j*.2), .15+2.5*r+j*.03), (max(s*X, s*(X+.05)), y+L*(1-j*.2), .176+2.5*r+j*.03), 'steel')
            b.box((min(s*X, s*(X+.06)), y-.05, .13+2.5*r), (max(s*X, s*(X+.06)), y+.05, .30+2.5*r), 'steel')
            b.cyl((s*x, y, .1+2*r), (s*x, y, zd-.04), .045, n=8) if zd < 1.2 else None
        for yy, zz in (C[0][:2], C[1][:2]): b.cyl((s*(in_-.02), yy, zz), (s*(x+w/2+.02), yy, zz), .055, n=10)
        for i in range(3):   # return rollers
            y = c-(c-a)*(i+.5)/3; b.cyl((s*(x-w*.25), y, zd-.19), (s*(x+w*.25), y, zd-.19), .05, n=8)
    b.tube([(-.3, y1-.35, belly+.2), (-.3, y1-.2, belly+.16), (-.3, y1-.35, belly+.1)], .028); b.tube([(.3, y1-.35, belly+.2), (.3, y1-.2, belly+.16), (.3, y1-.35, belly+.1)], .028)


def rhomboid(b, C, xi, xo, cut=0, sp=.17):
    """All-round track frame between inner plate xi and outer plate xo (half widths)."""
    core, side = belt_outline(C, .13, 32), belt_outline(C, .10, 32); rim = belt_nodes([(y, z, r-.16) for y, z, r in C], sp)
    for s in (-1, 1):
        b.prism(core, s*(xi+.05), s*(xo-.05), 'steel'); b.prism(side, s*xi, s*(xi+.055)); b.prism(side, s*(xo-.055), s*xo)
        for y, z in rim: b.rivet((s*xo, y, z), (s, 0, 0))
def strap(b, s, x, y, z0, z1, w=.055):
    b.box((min(s*(x-.01), s*(x+.014)), y-w, z0), (max(s*(x-.01), s*(x+.014)), y+w, z1))
    for d in (-.03, .03): b.rline((s*(x+.014), y+d, z0+.05), (s*(x+.014), y+d, z1-.05), (s, 0, 0), .16, .016)
def hub(b, s, x, y, z, R):
    b.lathe([(R, 0), (R, .02), (R*.5, .05), (R*.3, .05), (R*.28, .09)], (s*(x-.005), y, z), (s, 0, 0), 16); b.rcircle((s*(x+.017), y, z), (s, 0, 0), R*.85, 10, .017)


# ---------------------------------------------------------------- BASES
SC_C = [(2.30, .60, .42), (-2.35, .60, .42), (1.75, .26, .195), (-1.85, .26, .195)]
@part('Base_SaintChamond', 'Base', 'ochre', mud=.6, wellWidth=0, riser=None, sponsonFollowsHull=True, track=dict(circles=SC_C, pitch=.25, x=1.0), copies=moving(SC_C, 1.0),
      sockets=[('Hull_High', 'Hull', (0, 0, 1.12), 0), ('Sponson_L', 'SponsonL', (-1.33, 0, 1.12), 0), ('Sponson_R', 'SponsonR', (1.33, 0, 1.12), 0), ('Tail', 'Tail', (0, -2.45, .75), 0)])
def base_sc(b):
    b.center = V((0, 0, .8)); crawler(b, SC_C, 1.0, .42, 1.30, -2.80, 2.75, 1.12, 8, .115, .40)
    for s in (-1, 1):
        b.box((min(s*1.27, s*1.325), -1.2, .74), (max(s*1.27, s*1.325), 1.15, 1.10)); b.rquad([(s*1.325, -1.2, .74), (s*1.325, 1.15, .74), (s*1.325, 1.15, 1.08), (s*1.325, -1.2, 1.08)], .045, .15, .018)
        # electric drive motors at the back, the Saint-Chamond's party trick
        b.cyl((s*.12, -2.62, .72), (s*.62, -2.62, .72), .24, n=20, mat='paint')
        for x in (.18, .54): b.lathe([(.26, 0), (.26, .04)], (s*x-.02, -2.62, .72), (1, 0, 0), 20, 'steel')
    wheels(b, SC_C, 1.0, 'A7', .42, .25)


SN_C = [(1.90, .60, .40), (-1.80, .54, .36), (1.35, .25, .185), (-1.35, .25, .185)]
@part('Base_Schneider', 'Base', 'frenchearly', mud=.6, wellWidth=0, riser=None, sponsonFollowsHull=True, track=dict(circles=SN_C, pitch=.21, x=.76), copies=moving(SN_C, .76),
      sockets=[('Hull_High', 'Hull', (0, 0, 1.10), 0), ('Sponson_L', 'SponsonL', (-1.0, 0, 1.12), 0), ('Sponson_R', 'SponsonR', (1.0, 0, 1.12), 0), ('Tail', 'Tail', (0, -1.95, .70), 0)])
def base_sn(b):
    b.center = V((0, 0, .8)); crawler(b, SN_C, .76, .36, .99, -2.30, 2.25, 1.10, 7, .105, .40)
    for s in (-1, 1):
        # side armour hangs over the upper track run
        b.prism([(2.05, 1.09), (1.6, .80), (-1.5, .80), (-2.05, 1.09)], s*.96, s*.99)
        b.rline((s*.99, 1.5, .85), (s*.99, -1.4, .85), (s, 0, 0), .15, .016); b.rline((s*.99, 1.8, 1.03), (s*.99, -1.8, 1.03), (s, 0, 0), .15, .016)
        for y in (.9, 0, -.9): b.box((min(s*.985, s*1.0), y-.05, .80), (max(s*.985, s*1.0), y+.05, 1.08), 'steel')
    wheels(b, SN_C, .76, 'FT', .36, .21, True)


WH_C = [(2.50, .84, .48), (-2.52, .70, .48), (1.55, .42, .355), (-1.65, .42, .355)]
@part('Base_Whippet', 'Base', 'british', mud=.7, wellWidth=1.42, riser='Riser_Whippet', track=dict(circles=WH_C, pitch=.22, x=1.03), copies=[],
      sockets=[('Hull_Low', 'Hull', (0, 0, .62), 0), ('Hull_High', 'Hull', (0, 0, 1.46), 0), ('Sponson_L', 'SponsonL', (-1.33, -.1, .84), 0), ('Sponson_R', 'SponsonR', (1.33, -.1, .84), 0),
               ('Tail', 'Tail', (0, -2.55, .75), 0)])
def base_wh(b):
    b.center = V((0, 0, .7)); rhomboid(b, WH_C, .72, 1.33, sp=.16)
    b.prism([(2.45, .62), (2.1, .36), (-2.2, .36), (-2.55, .62), (-2.55, .9), (-2.45, .9), (-2.45, .62)], -.73, .73)
    for y, z0, z1, d in ((-2.55, .62, .9, -1),): b.rquad([(-.7, y, z0), (.7, y, z0), (.7, y, z1), (-.7, y, z1)], .04, .14, .016)
    b.rquad([(-.7, 2.45, .62), (.7, 2.45, .62), (.7, 2.1, .36), (-.7, 2.1, .36)], .05, .14, .016)
    for s in (-1, 1):
        # the four big mud chutes that give the Whippet its face
        for y in (1.45, .55, -.35, -1.25):
            b.prism([(y-.33, 1.02), (y+.33, 1.02), (y+.33, .62), (y-.33, .62)], s*1.322, s*1.338, 'dark')
            q = [[(s*1.325, y-.33, 1.0), (s*1.325, y+.33, 1.0), (s*1.325, y+.33, 1.03), (s*1.325, y-.33, 1.03)]]
            b.loft([[(s*1.34, y-.33, .95), (s*1.34, y+.33, .95), (s*1.34, y+.33, .98), (s*1.34, y-.33, .98)], [(s*1.34, y-.33, .62), (s*1.34, y+.33, .62), (s*1.40, y+.33, .60), (s*1.40, y-.33, .60)]])
            for e in (-.35, .35): b.box((min(s*1.32, s*1.365), y+e-.025, .57), (max(s*1.32, s*1.365), y+e+.025, 1.06)); b.rline((s*1.365, y+e, .62), (s*1.365, y+e, 1.0), (s, 0, 0), .12, .013)
        hub(b, s, 1.33, *WH_C[0][:2], .24); hub(b, s, 1.33, *WH_C[1][:2], .28)
        b.box((min(s*1.32, s*1.35), -1.9, .24), (max(s*1.32, s*1.35), 1.8, .32)); b.rline((s*1.35, -1.85, .28), (s*1.35, 1.75, .28), (s, 0, 0), .15, .015)
    src(b, 'Link', 0); link(b, .50, .22, 'MK'); b.pop()


FI_C = [(3.02, .82, .47), (-3.02, .82, .47), (2.25, .27, .205), (-2.25, .27, .205)]
@part('Base_Fiat2000', 'Base', 'italian', mud=.7, wellWidth=0, riser=None, sponsonFollowsHull=True, track=dict(circles=FI_C, pitch=.27, x=1.22), copies=moving(FI_C, 1.22),
      sockets=[('Hull_High', 'Hull', (0, 0, 1.40), 0), ('Sponson_L', 'SponsonL', (-1.52, 0, 1.40), 0), ('Sponson_R', 'SponsonR', (1.52, 0, 1.40), 0), ('Tail', 'Tail', (0, -3.2, .85), 0)])
def base_fi(b):
    b.center = V((0, 0, .9)); crawler(b, FI_C, 1.22, .45, 1.49, -3.55, 3.55, 1.40, 10, .13, .45)
    P = [(3.3, 1.38), (2.5, .72), (-2.5, .72), (-3.3, 1.38)]
    for s in (-1, 1):
        b.prism(P, s*1.465, s*1.515); X = s*1.515
        b.rline((X, 2.42, .78), (X, -2.42, .78), (s, 0, 0), .17, .024); b.rline((X, 3.1, 1.3), (X, -3.1, 1.3), (s, 0, 0), .17, .024)
        b.rline((X, 3.05, 1.24), (X, 2.55, .83), (s, 0, 0), .17, .024); b.rline((X, -3.05, 1.24), (X, -2.55, .83), (s, 0, 0), .17, .024)
        for y in (1.6, .53, -.53, -1.6):
            b.box((min(X, X+s*.018), y-.07, .72), (max(X, X+s*.018), y+.07, 1.37))
            for d in (-.04, .04): b.rline((X+s*.018, y+d, .78), (X+s*.018, y+d, 1.32), (s, 0, 0), .14, .02)
        for y in (1.06, 0, -1.06): b.hatch((X, y, 1.03), (s, 0, 0), .42, .32)
    wheels(b, FI_C, 1.22, 'A7', .45, .27)


LK_C = [(1.98, .66, .40), (-2.0, .60, .40), (1.35, .29, .225), (-1.45, .29, .225)]
@part('Base_LKII', 'Base', 'buntfarben', mud=.5, wellWidth=1.02, riser='Riser_LKII', track=dict(circles=LK_C, pitch=.20, x=.72), copies=moving(LK_C, .72),
      sockets=[('Hull_Low', 'Hull', (0, 0, .48), 0), ('Hull_High', 'Hull', (0, 0, 1.32), 0), ('Sponson_L', 'SponsonL', (-.95, -.1, .80), 0), ('Sponson_R', 'SponsonR', (.95, -.1, .80), 0),
               ('Tail', 'Tail', (0, -2.05, .66), 0)])
def base_lk(b):
    b.center = V((0, 0, .7))
    b.prism([(1.95, .48), (1.7, .34), (-1.85, .34), (-2.05, .5), (-2.05, .85), (-1.98, .85), (-1.96, .48)], -.52, .52)
    outer = [(2.05, .62), (1.55, .36), (-1.6, .33), (-2.1, .58), (-2.0, .98), (-1.4, 1.16), (1.5, 1.22), (2.0, 1.0)]
    for s in (-1, 1):
        b.prism([(1.9, .48), (-1.95, .48), (-1.95, .95), (1.9, 1.0)], s*.505, s*.53)
        b.prism(outer, s*.905, s*.945); X = s*.945; pts = [V((X, y, z)) for y, z in outer]; edge_rivets(b, pts, (s, 0, 0), .05, .13, .016)
        # three access doors and a row of springs
        for y in (1.0, 0, -1.0): b.hatch((X, y, .84), (s, 0, 0), .62, .34)
        for y in (.5, -.5): strap(b, s, .945, y, .40, 1.14, .045)
        b.prism([(1.5, 1.20), (-1.4, 1.14), (-1.4, 1.17), (1.5, 1.235)], s*.52, s*.93)
        b.prism([(2.0, .985), (1.5, 1.20), (1.5, 1.235), (2.03, 1.01)], s*.52, s*.93)
        for i in range(9): roller(b, 1.35-i*.35, .175, .10, s*.60 if s > 0 else -.84, s*.84 if s > 0 else -.60)
        b.prism([(1.4, .34), (-1.5, .34), (-1.4, .24), (1.3, .24)], s*.60, s*.63, 'steel')
        for yy, zz in (LK_C[0][:2], LK_C[1][:2]): b.cyl((s*.5, yy, zz), (s*.96, yy, zz), .06, n=10)
    b.hatch((0, -2.05, .68), (0, -1, 0), .5, .24)
    wheels(b, LK_C, .72, 'FT', .30, .20)


M8_C = [(4.38, 1.62, .68), (2.75, 2.00, .45), (-2.9, 1.74, .56), (-4.45, 1.05, .68), (-2.2, .96, .89), (1.2, .96, .89)]
@part('Base_MarkVIII', 'Base', 'american', mud=.95, wellWidth=1.98, riser='Riser_MarkVIII', track=dict(circles=M8_C, pitch=.255, x=1.385), copies=[],
      sockets=[('Hull_Low', 'Hull', (0, 0, 1.38), 0), ('Hull_High', 'Hull', (0, 0, 2.54), 0), ('Sponson_L', 'SponsonL', (-1.78, .45, 1.42), 0), ('Sponson_R', 'SponsonR', (1.78, .45, 1.42), 0),
               ('Tail', 'Tail', (0, -4.2, .95), 0)])
def base_m8(b):
    b.center = V((0, 0, 1.1)); rhomboid(b, M8_C, 1.0, 1.78, sp=.19)
    b.prism([(3.9, 1.38), (3.3, .80), (2.2, .44), (-3.2, .44), (-4.2, .85), (-4.2, 1.38)], -1.01, 1.01)
    for a, c in (((3.9, 1.38), (3.3, .80)), ((3.3, .80), (2.2, .44)), ((-4.2, .85), (-4.2, 1.38))): b.rquad([(-.97, *a), (.97, *a), (.97, *c), (-.97, *c)], .06, .17)
    for s in (-1, 1):
        for y, z0, z1 in ((3.2, .95, 2.2), (1.75, .40, 2.2), (-.9, .28, 2.1), (-2.3, .35, 2.05), (-3.4, .55, 1.85)): strap(b, s, 1.78, y, z0, z1)
        for z, a, c in ((.72, -3.2, 2.6),): b.box((min(s*1.77, s*1.792), a, z-.045), (max(s*1.77, s*1.792), c, z+.045)); b.rline((s*1.792, a+.05, z), (s*1.792, c-.05, z), (s, 0, 0), .16, .016)
        for y in (2.2, .9, -.2, -1.6):
            b.prism([(y-.28, .56), (y+.28, .56), (y+.16, .27), (y-.16, .27)], s*1.765, s*1.81); b.prism([(y-.20, .52), (y+.20, .52), (y+.1, .31), (y-.1, .31)], s*1.80, s*1.814, 'dark')
        b.hatch((s*1.78, -1.6, 1.32), (s, 0, 0), .62, .95); b.hatch((s*1.78, 2.5, 1.5), (s, 0, 0), .5, .5)
        hub(b, s, 1.78, *M8_C[0][:2], .30); hub(b, s, 1.78, *M8_C[3][:2], .34)
        b.tube([(s*.6, 3.72, 1.14), (s*.6, 3.86, 1.05), (s*.6, 3.6, .96)], .035)
    src(b, 'Link', 0); link(b, .66, .255, 'MK'); b.pop()


C2_C = [(4.30, 1.30, .66), (3.0, 1.55, .45), (-3.6, 1.45, .45), (-4.42, 1.05, .66), (-3.4, .42, .355), (3.1, .42, .355)]
@part('Base_Char2C', 'Base', 'char', mud=.85, wellWidth=1.74, riser='Riser_Char2C', track=dict(circles=C2_C, pitch=.255, x=1.18), copies=[],
      sockets=[('Hull_Low', 'Hull', (0, 0, 1.10), 0), ('Hull_High', 'Hull', (0, 0, 2.10), 0), ('Sponson_L', 'SponsonL', (-1.50, .2, 1.40), 0), ('Sponson_R', 'SponsonR', (1.50, .2, 1.40), 0),
               ('Tail', 'Tail', (0, -4.4, 1.0), 0)])
def base_c2(b):
    b.center = V((0, 0, 1.0)); rim = belt_outline(C2_C, .13, 32); xi, xo = .88, 1.50
    top = [(y, z) for y, z in rim if z > .52]
    core = convex(top+[(3.75, .52), (-3.95, .52)])
    for s in (-1, 1):
        b.prism(core, s*(xi+.05), s*(xo-.05), 'steel'); b.prism(core, s*xi, s*(xi+.055)); b.prism(core, s*(xo-.055), s*xo)
        edge = [(y, z) for y, z in belt_nodes([(y, z, r-.17) for y, z, r in C2_C], .19) if z > .58]
        for y, z in edge: b.rivet((s*xo, y, z), (s, 0, 0), .02)
        b.rline((s*xo, 3.6, .60), (s*xo, -3.8, .60), (s, 0, 0), .19, .02)
        # long row of small road wheels and spring boxes
        for i in range(18): roller(b, 3.15-i*.385, .225, .15, min(s*.99, s*1.37), max(s*.99, s*1.37))
        for x0 in (1.0, 1.32): b.prism([(3.4, .56), (3.3, .28), (-3.6, .28), (-3.7, .56)], s*x0, s*(x0+.04), 'steel')
        for i in range(6):
            y = 2.6-i*1.05; b.box((min(s*1.49, s*1.56), y-.32, .66), (max(s*1.49, s*1.56), y+.32, 1.02)); b.rquad([(s*1.56, y-.32, .66), (s*1.56, y+.32, .66), (s*1.56, y+.32, 1.02), (s*1.56, y-.32, 1.02)], .045, .14, .017)
        for y in (3.15, 2.07, 1.02, -.03, -1.08, -2.13, -3.2): strap(b, s, 1.50, y, 1.06, 1.82)
        hub(b, s, 1.50, *C2_C[0][:2], .32); hub(b, s, 1.50, *C2_C[3][:2], .34)
    b.prism([(4.3, 1.10), (3.9, .62), (3.2, .46), (-3.8, .46), (-4.4, .75), (-4.4, 1.10)], -.89, .89)
    for a, c in (((4.3, 1.10), (3.9, .62)), ((-4.4, .75), (-4.4, 1.10))): b.rquad([(-.86, *a), (.86, *a), (.86, *c), (-.86, *c)], .055, .16)
    for s in (-1, 1): b.tube([(s*.5, 4.08, .85), (s*.5, 4.26, .78), (s*.5, 3.98, .70)], .035)
    src(b, 'Link', 0); link(b, .50, .255, 'A7'); b.pop()


for _n, _s, _w, _a, _c, _h in (('Whippet', 'british', .69, -2.3, 2.2, .84), ('LKII', 'buntfarben', .49, -1.8, 1.7, .84), ('MarkVIII', 'american', .96, -3.6, 3.2, 1.16), ('Char2C', 'char', .84, -3.9, 3.8, 1.0)):
    part('Riser_'+_n, 'Riser', _s, 512)(lambda b, w=_w, y0=_a, y1=_c, h=_h: riser(b, w, y0, y1, h))


# ---------------------------------------------------------------- HULLS
@part('Hull_SaintChamond', 'Hull', 'ochre', bottomWidth=2.5, sideX=1.33, sockets=[
    ('Turret', 'Turret', (0, -.35, 1.37), 0), ('Gun_1', 'Gun', (0, 4.15, .73), 0), ('MG_1', 'MG', (.71, 4.15, .70), 0), ('MG_2', 'MG', (1.33, .95, .74), -90), ('MG_3', 'MG', (-1.33, .95, .74), 90), ('MG_4', 'MG', (0, -3.6, .73), 180),
    ('Deck', 'Deck', (0, -2.1, 1.31), 0), ('Side_L', 'Side', (-1.33, -1.6, .72), 90), ('Side_R', 'Side', (1.33, -1.6, .72), -90), ('Lamp', 'Lamp', (-.62, 3.75, 1.17), 0), ('Nose', 'Nose', (0, 3.4, .22), 0)])
def hull_sc(b):
    b.center = V((0, 0, .7)); w = 1.33
    pr = lambda zb, z2, zt, w=w, wt=.98: [(w-.12, zb), (w, zb+.10), (w, z2), (wt, zt)]
    shell(b, [(-3.6, pr(.45, .88, 1.0)), (-2.9, pr(0, .95, 1.31)), (2.3, pr(0, .95, 1.31)), (4.15, pr(.33, .92, 1.12, 1.02, .82))], .18, .021)
    ringmount(b, -.35, 1.31)
    for s in (-1, 1):
        for y in (1.75, .15, -1.45, -2.6):
            if y > -2.5: b.box((min(s*1.32, s*1.348), y-.06, .12), (max(s*1.32, s*1.348), y+.06, .93)); [b.rline((s*1.348, y+d, .17), (s*1.348, y+d, .89), (s, 0, 0), .15, .018) for d in (-.033, .033)]
        b.visor((s*1.33, 1.42, .72), (s, 0, 0), .28, .12); b.hatch((s*1.33, -.65, .50), (s, 0, 0), .6, .78); b.louvre((s*1.33, -2.2, .45), (s, 0, 0), .8, .42, 5)
        # commander's and driver's cupolas
        b.lathe([(.27, -.05), (.27, .10), (.22, .15), (.02, .17)], (s*.55, 1.75, 1.31), (0, 0, 1), 18); b.rcircle((s*.55, 1.75, 1.34), (0, 0, 1), .27, 12, .014, 1)
        b.push(frame((s*.55, 2.02, 1.365), (0, 1, 0))); b.box((-.1, -.014, -.01), (.1, .014, .008), 'dark'); b.pop()
        n = V((0, .19, 1.85)).normalized(); b.visor((s*.45, 2.75, 1.264), (0, .10, 1), .4, .2, True, (0, -1, 0))
    b.visor((-.70, 4.15, .76), (0, 1, 0), .3, .15)
    b.louvre((0, -1.55, 1.31), (0, 0, 1), 1.3, .45, 6, (0, 1, 0)); b.hatch((-.68, -3.6, .73), (0, -1, 0), .5, .4); b.visor((.62, -3.6, .78), (0, -1, 0), .3, .13)
    b.box((-.42, 4.13, .36), (.42, 4.17, 1.08)); edge_rivets(b, [(-.42, 4.17, .36), (.42, 4.17, .36), (.42, 4.17, 1.08), (-.42, 4.17, 1.08)], (0, 1, 0), .04, .12, .015)
    for s in (-1, 1): b.cyl((s*.5, 3.0, .12), (s*.9, 3.0, .12), .14, n=16)       # nose rollers under the overhang


@part('Hull_Schneider', 'Hull', 'frenchearly', bottomWidth=2.0, sideX=1.0, sockets=[
    ('Turret', 'Turret', (0, .05, 1.28), 0), ('Gun_1', 'Gun', (.61, 2.12, .56), 0), ('MG_1', 'MG', (1.06, -.15, .73), -90), ('MG_2', 'MG', (-1.06, -.15, .73), 90),
    ('Deck', 'Deck', (0, -1.62, 1.37), 0), ('Side_L', 'Side', (-1.0, -1.35, .62), 90), ('Side_R', 'Side', (1.0, -1.35, .62), -90), ('Lamp', 'Lamp', (-.35, 1.95, 1.09), 0), ('Nose', 'Nose', (0, 2.55, .52), 0)])
def hull_sn(b):
    b.center = V((0, 0, .6)); pr = lambda w, zb, z2, zt, t=.79: [(w*.92, zb), (w, zb+.08), (w, z2), (w*t, zt)]
    shell(b, [(-3.0, pr(.34, .32, .84, .94)), (-2.15, pr(1.0, 0, .93, 1.22)), (1.45, pr(1.0, 0, .93, 1.22)), (3.10, pr(.05, .42, .86, .95))], .15, .018, caps=(True, False))
    ringmount(b, .05, 1.22)
    b.prism([(3.14, .40), (3.14, .95), (3.02, .99), (2.98, .40)], -.055, .055, 'steel')          # stem post
    # the 75 sits in a box on the right shoulder
    b.box((.22, 1.1, .20), (.99, 2.12, .90)); edge_rivets(b, [(.22, 2.12, .20), (.99, 2.12, .20), (.99, 2.12, .90), (.22, 2.12, .90)], (0, 1, 0), .045, .12, .016)
    b.rquad([(.22, 1.5, .90), (.99, 1.5, .90), (.99, 2.12, .90), (.22, 2.12, .90)], .045, .13, .016); b.rquad([(.99, 1.5, .20), (.99, 2.12, .20), (.99, 2.12, .90), (.99, 1.5, .90)], .045, .13, .016)
    b.visor((-.55, 1.98, .66), (-.86, 1, 0), .34, .16); b.visor((-.42, 1.62, 1.16), (0, .19, 1), .34, .22, True, (0, -1, 0))
    for s in (-1, 1):
        b.lathe([(.205, -.05), (.205, .04), (.19, .07)], (s*1.0, -.15, .73), (s, 0, 0), 22)
        b.visor((s*1.0, .65, .60), (s, 0, 0), .28, .12)
        for y in (1.15, -.75): strap(b, s, 1.0, y, .10, .90, .05)
        b.louvre((s*1.0, -1.75, .34), (s, 0, 0), .55, .30, 4)
    b.box((-.36, -2.10, 1.18), (.36, -.98, 1.33)); b.rline((-.33, -2.05, 1.33), (-.33, -1.03, 1.33), (0, 0, 1), .13, .014); b.rline((.33, -2.05, 1.33), (.33, -1.03, 1.33), (0, 0, 1), .13, .014)
    for s in (-1, 1): b.louvre((s*.36, -1.54, 1.262), (s, 0, 0), .9, .09, 2); b.hatch((s*.165, -3.0, .56), (0, -1, 0), .29, .36)


@part('Hull_Whippet', 'Hull', 'british', bottomWidth=1.38, sideX=.84, sockets=[
    ('Turret', 'Turret', (0, -1.55, 2.01), 0), ('MG_1', 'MG', (.10, -.60, 1.47), 0), ('MG_2', 'MG', (.84, -1.70, 1.45), -90), ('MG_3', 'MG', (-.84, -1.70, 1.45), 90), ('MG_4', 'MG', (0, -2.50, 1.47), 180),
    ('Deck', 'Deck', (0, .75, 1.13), 0), ('Side_L', 'Side', (-.68, .2, .92), 90), ('Side_R', 'Side', (.68, .2, .92), -90), ('Lamp', 'Lamp', (.38, 2.15, .90), 0), ('Nose', 'Nose', (0, 2.45, .16), 0)])
def hull_wh(b):
    b.center = V((0, .6, .5)); w = .68
    pr = lambda zb, zt: [(w, zb), (w, zt-.17), (w-.17, zt)]
    shell(b, [(-2.62, pr(.12, .72)), (-2.4, pr(0, .92)), (-.7, pr(0, 1.17)), (1.75, pr(0, 1.06)), (2.45, pr(.06, .80)), (2.72, pr(.24, .62))], .15, .017)
    # engine bonnet: radiator, doors, exhausts
    n = V((0, .345, .94)).normalized(); b.louvre((0, 2.10, .945), n, .8, .42, 5, (0, -.94, .345))
    for s in (-1, 1):
        for y in (.95, -.05): b.hatch((s*.34, y, 1.10+.0449*(1.75-y)*.2+.012), (0, .045, 1), .5, .7, (0, 1, 0))
        b.louvre((s*w, 1.2, .74), (s, 0, 0), .7, .16, 2)
        b.lathe([(.05, 0), (.085, .06), (.085, 1.05), (.04, 1.12)], (s*.80, -.40, 1.0), (0, 1, 0), 12, 'steel'); b.tube([(s*.80, .7, 1.0), (s*.80, .95, 1.0), (s*.66, 1.05, .93)], .035, 8)
        b.box((min(s*.6, s*.82), -.12, .95), (max(s*.6, s*.82), -.06, 1.0), 'steel')
    # rear fighting cab
    pl = lambda w, l, c, z: [(w-c, -1.55+l, z), (w, -1.55+l-c, z), (w, -1.55-l+c, z), (w-c, -1.55-l, z), (-w+c, -1.55-l, z), (-w, -1.55-l+c, z), (-w, -1.55+l-c, z), (-w+c, -1.55+l, z)]
    A, B, C, D = pl(.70, .86, .30, .88), pl(.84, .95, .33, 1.05), pl(.84, .95, .33, 1.66), pl(.80, .88, .32, 1.95); b.loft([A, B, C, D]); b.center = V((0, -1.55, 1.4))
    for i in range(8): j = (i+1) % 8; b.rquad([B[i], B[j], C[j], C[i]], .05, .13, .018); b.rquad([C[i], C[j], D[j], D[i]], .045, .13, .016)
    ringmount(b, -1.55, 1.95, .74)
    for s in (-1, 1):
        b.visor((s*.675, -.765, 1.56), (s, 1, 0), .26, .12); b.visor((s*.84, -1.30, 1.55), (s, 0, 0), .24, .11); b.visor((s*.675, -2.335, 1.52), (s, -1, 0), .24, .11)
    b.visor((-.34, -.60, 1.52), (0, 1, 0), .24, .16); b.hatch((0, -2.50, 1.16), (0, -1, 0), .7, .22); b.hatch((0, -2.51, .62), (0, -.74, .67), .5, .24)


@part('Hull_Fiat2000', 'Hull', 'italian', bottomWidth=3.0, sideX=1.52, sockets=[
    ('Turret', 'Turret', (0, .25, 1.32), 0), ('MG_1', 'MG', (1.16, 3.235, .64), -47), ('MG_2', 'MG', (-1.16, 3.235, .64), 47), ('MG_3', 'MG', (1.51, 0, .72), -90), ('MG_4', 'MG', (-1.51, 0, .72), 90),
    ('MG_5', 'MG', (1.16, -3.235, .64), -133), ('MG_6', 'MG', (-1.16, -3.235, .64), 133), ('MG_7', 'MG', (0, -3.58, .66), 180),
    ('Deck', 'Deck', (0, -2.05, 1.27), 0), ('Side_L', 'Side', (-1.51, -1.5, .72), 90), ('Side_R', 'Side', (1.51, 1.5, .72), -90), ('Lamp', 'Lamp', (.72, 2.86, 1.27), 0), ('Nose', 'Nose', (0, 3.55, .16), 0)])
def hull_fi(b):
    b.center = V((0, 0, .6)); R = [octo(1.51, .82, 3.58, 2.88, 0), octo(1.51, .82, 3.58, 2.88, .92), octo(1.24, .68, 3.16, 2.56, 1.26)]; b.loft(R)
    for i in range(8):
        j = (i+1) % 8; b.rquad([R[0][i], R[0][j], R[1][j], R[1][i]], .06, .18, .024); b.rquad([R[1][i], R[1][j], R[2][j], R[2][i]], .055, .18, .022)
    ringmount(b, .25, 1.26, .80)
    # driver's bay between the two front guns
    P = [(3.5, .34), (3.86, .40), (3.80, 1.06), (3.62, 1.16), (3.1, 1.16), (3.1, .34)]; b.prism(P, -.46, .46)
    b.rquad([(-.46, 3.86, .40), (.46, 3.86, .40), (.46, 3.80, 1.06), (-.46, 3.80, 1.06)], .045, .12, .018); b.hatch((0, 3.835, .82), (0, 1, .09), .5, .26); b.visor((0, 3.85, .55), (0, 1, .09), .26, .12)
    for s in (-1, 1):
        b.rquad([(s*.46, 3.6, .42), (s*.46, 3.82, .42), (s*.46, 3.78, 1.04), (s*.46, 3.6, 1.04)], .04, .13, .015)
        for y in (2.0, .75, -.75, -2.0): b.box((min(s*1.50, s*1.532), y-.07, .03), (max(s*1.50, s*1.532), y+.07, .90)); [b.rline((s*1.532, y+d, .09), (s*1.532, y+d, .86), (s, 0, 0), .15, .021) for d in (-.04, .04)]
        b.hatch((s*1.51, -s*1.40+s*.0, .42), (s, 0, 0), .72, .74); b.louvre((s*1.51, s*2.45, .45), (s, 0, 0), .5, .5, 6); b.visor((s*1.51, .45, .72), (s, 0, 0), .26, .12); b.visor((s*1.51, -.45, .72), (s, 0, 0), .26, .12)
    for y, n, h in ((-1.35, 7, .8), (-2.45, 6, .7), (2.2, 6, .6)): b.louvre((0, y, 1.26), (0, 0, 1), 1.5, h, n, (0, 1, 0))
    for s in (-1, 1): b.visor((s*.56, -3.58, .72), (0, -1, 0), .28, .13)


@part('Hull_LKII', 'Hull', 'buntfarben', bottomWidth=1.0, sideX=.82, sockets=[
    ('Turret', 'Turret', (0, -1.12, 1.42), 0), ('Deck', 'Deck', (0, .95, 1.00), 0), ('Side_L', 'Side', (-.82, -1.1, 1.10), 90), ('Side_R', 'Side', (.82, -1.1, 1.10), -90),
    ('Lamp', 'Lamp', (.28, 1.92, .90), 0), ('Nose', 'Nose', (0, 2.12, .18), 0), ('MG_1', 'MG', (0, -2.14, 1.05), 180)])
def hull_lk(b):
    b.center = V((0, .6, .5)); w = .495; pr = lambda zb, zt: [(w, zb), (w, zt-.15), (w-.14, zt)]
    shell(b, [(-2.3, pr(.15, .70)), (-1.95, pr(0, .92)), (-.2, pr(0, 1.03)), (1.8, pr(0, .96)), (2.18, pr(.05, .80)), (2.32, pr(.18, .62))], .13, .016)
    n = V((0, .39, .92)).normalized()
    b.louvre((0, 2.255, .50), (0, .97, .1), .62, .32, 4); b.louvre((0, .05, 1.02), (0, .035, 1), .62, .30, 4, (0, 1, 0))
    for s in (-1, 1):
        b.hatch((s*.19, 1.42, .975), (0, .035, 1), .32, .55, (0, 1, 0)); b.louvre((s*(w-.03), 1.0, .68), (s, 0, 0), .8, .16, 2)
        b.cyl((s*.38, 2.24, .12), (s*.38, 2.45, .12), .04, n=8)
    # fighting compartment, wider than the chassis, with a sloped driver's plate
    P = [(-.18, .87), (-.02, 1.0), (-.32, 1.36), (-2.0, 1.36), (-2.16, .98), (-2.02, .87)]; b.prism(P, -.82, .82); b.center = V((0, -1.1, 1.1))
    for i, j in ((1, 2), (3, 4)): b.rquad([(-.82, *P[i]), (.82, *P[i]), (.82, *P[j]), (-.82, *P[j])], .045, .12, .016)
    for s in (-1, 1):
        edge_rivets(b, [(s*.82, y, z) for y, z in P], (s, 0, 0), .05, .13, .016); b.visor((s*.82, -.55, 1.13), (s, 0, 0), .26, .11)
        b.visor((s*.52, -.17, 1.18), (0, .77, .64), .3, .12); b.hatch((s*.82, -1.75, 1.12), (s, 0, 0), .36, .32)
    b.visor((0, -.17, 1.18), (0, .77, .64), .46, .2)
    ringmount(b, -1.12, 1.36, .76)


@part('Hull_MarkVIII', 'Hull', 'american', bottomWidth=1.94, sideX=.96, sockets=[
    ('Turret', 'Turret', (0, .10, 1.68), 0), ('MG_1', 'MG', (.40, 2.66, 1.27), 0), ('MG_2', 'MG', (-.40, 2.66, 1.27), 0), ('MG_3', 'MG', (.90, -1.0, 1.33), -90), ('MG_4', 'MG', (-.90, -1.0, 1.33), 90), ('MG_5', 'MG', (0, -2.16, 1.30), 180),
    ('Deck', 'Deck', (0, -3.05, 1.02), 0), ('Side_L', 'Side', (-.90, .6, 1.34), 90), ('Side_R', 'Side', (.90, .6, 1.34), -90), ('Lamp', 'Lamp', (.62, 2.2, 1.62), 0), ('Nose', 'Nose', (0, 3.75, .10), 0)])
def hull_m8(b):
    b.center = V((0, 0, .5)); pr = lambda zb, zt, w=.96: [(w, zb), (w, zt)]
    shell(b, [(-4.15, pr(0, .5)), (-3.9, pr(0, 1.0)), (2.75, pr(0, 1.0)), (3.45, pr(0, .55)), (3.95, pr(0, .12))], .18, .02, caps=(True, False))
    pc = lambda z2, zt: [(.90, .90), (.90, z2), (.80, zt)]
    shell(b, [(-2.16, pc(1.50, 1.56)), (-2.0, pc(1.52, 1.62)), (2.3, pc(1.52, 1.62)), (2.66, pc(1.40, 1.48))], .16, .019)
    ringmount(b, .10, 1.62, .78)
    b.box((-.13, 2.64, 1.08), (.13, 2.70, 1.44)); b.visor((0, 2.70, 1.31), (0, 1, 0), .22, .12)
    for s in (-1, 1):
        for y in (1.55, -.2, -1.6): b.box((min(s*.89, s*.918), y-.055, 1.02), (max(s*.89, s*.918), y+.055, 1.50)); [b.rline((s*.918, y+d, 1.07), (s*.918, y+d, 1.46), (s, 0, 0), .13, .016) for d in (-.03, .03)]
        b.visor((s*.90, 2.05, 1.30), (s, 0, 0), .26, .12); b.visor((s*.90, -.55, 1.36), (s, 0, 0), .24, .11)
        b.lathe([(.05, 0), (.11, .07), (.11, 1.15), (.05, 1.22)], (s*.70, -3.75, 1.10), (0, 1, 0), 14, 'steel')
        for y in (-3.45, -2.85): b.box((min(s*.57, s*.83), y-.025, .98), (max(s*.57, s*.83), y+.025, 1.06), 'steel')
        b.hatch((s*.36, 1.55, 1.62), (0, 0, 1), .55, .6, (0, 1, 0)); b.hatch((s*.45, -4.03, .74), (0, -.89, .45), .6, .36)
    b.louvre((0, -3.05, 1.0), (0, 0, 1), .95, 1.2, 8, (0, 1, 0)); b.louvre((0, -1.45, 1.62), (0, 0, 1), 1.1, .5, 5, (0, 1, 0))
    b.lathe([(.12, 0), (.12, .08), (.16, .09), (.12, .14), (.02, .15)], (-.62, -1.80, 1.60), (0, 0, 1), 12)


@part('Hull_Char2C', 'Hull', 'char', bottomWidth=1.70, sideX=.85, sockets=[
    ('Turret', 'Turret', (0, 1.55, 1.62), 0), ('Turret_2', 'Turret', (0, -3.45, 1.13), 0), ('MG_1', 'MG', (.42, 3.12, 1.26), 0), ('MG_2', 'MG', (.85, 2.45, 1.16), -90), ('MG_3', 'MG', (-.85, 2.45, 1.16), 90),
    ('Deck', 'Deck', (0, -1.25, 1.08), 0), ('Side_L', 'Side', (-.85, .4, 1.18), 90), ('Side_R', 'Side', (.85, .4, 1.18), -90), ('Lamp', 'Lamp', (-.55, 2.85, 1.55), 0), ('Nose', 'Nose', (0, 4.55, .22), 0)])
def hull_c2(b):
    b.center = V((0, 0, .5)); w = .85; pr = lambda zb, zt: [(w, zb), (w, zt-.14), (w-.12, zt)]
    shell(b, [(-4.95, pr(.40, .72)), (-4.45, pr(0, 1.07)), (-.50, pr(0, 1.07)), (-.15, pr(0, 1.56)), (3.0, pr(0, 1.56)), (3.12, pr(0, 1.44)), (3.14, pr(0, 1.02)), (4.35, pr(0, .70)), (4.75, pr(.28, .58))], .18, .02)
    ringmount(b, 1.55, 1.56, .75); ringmount(b, -3.45, 1.07, .75)
    b.visor((-.38, 3.125, 1.28), (0, 1, .05), .42, .18); b.hatch((0, 3.75, .87), (0, .256, .967), .8, .7, (0, 1, 0))
    for s in (-1, 1):
        for y in (1.2, -.7, -2.2): b.rline((s*w, y, .90), (s*w, y, .30), (s, 0, 0), .15, .018)
        b.visor((s*w, 1.55, 1.24), (s, 0, 0), .28, .12); b.hatch((s*w, .95, 1.10), (s, 0, 0), .5, .5) if s > 0 else b.louvre((s*w, .95, 1.16), (s, 0, 0), .6, .36, 4)
        # twin silencers along the engine deck
        b.lathe([(.05, 0), (.10, .06), (.10, 1.10), (.05, 1.16)], (s*.70, -2.05, 1.12), (0, 1, 0), 14, 'steel'); b.tube([(s*.70, -.9, 1.12), (s*.70, -.68, 1.12), (s*.6, -.6, 1.0)], .04, 8)
        for y in (-1.8, -1.15): b.box((s*.70-.12, y-.02, 1.0), (s*.70+.12, y+.02, 1.07), 'steel')
    b.louvre((0, -.95, 1.07), (0, 0, 1), .95, .5, 5, (0, 1, 0)); b.louvre((0, -1.75, 1.07), (0, 0, 1), .95, .6, 6, (0, 1, 0)); b.hatch((0, .25, 1.56), (0, 0, 1), .7, .6, (0, 1, 0))
    b.hatch((0, -4.70, .895), (0, -.573, .819), .7, .42, (0, .819, .573))


# ---------------------------------------------------------------- TURRETS
def race(b): b.lathe([(.67, 0), (.67, .05)], (0, 0, 0), (0, 0, 1), 28, 'steel')
def aim(a, slope=0): return V((cosd(a), sind(a), slope))
@part('Turret_Fiat2000', 'Turret', 'italian', sockets=[('Gun_1', 'Gun', (0, .96, .42), 0)])
def turret_fi(b):
    b.center = V((0, 0, .3)); R = .94; H = .84; z0 = .22; race(b)
    P = [(R, .04), (R, z0)]+[(R*cosd(a), z0+H*sind(a)) for a in (12, 24, 36, 48, 60, 72, 82)]+[(.02, z0+H)]
    b.lathe(P, axis=(0, 0, 1), n=32); b.lathe([(R+.02, 0), (R+.02, .08)], (0, 0, .05), (0, 0, 1), 32); b.rcircle((0, 0, .09), (0, 0, 1), R+.018, 38, .019, 1)
    for k in range(8):      # riveted dome segments
        az = 22.5+45*k
        for a in range(6, 72, 8):
            r, z = R*cosd(a), z0+H*sind(a); n = V((cosd(az)*cosd(a)/R, sind(az)*cosd(a)/R, sind(a)/H)).normalized()
            t = V((-sind(az), cosd(az), 0))
            for d in (-.035, .035): b.rivet(V((r*cosd(az), r*sind(az), z))*.997+t*d, n, .017)
    b.box((-.30, .62, .06), (.30, .96, .80)); edge_rivets(b, [(-.30, .96, .06), (.30, .96, .06), (.30, .96, .80), (-.30, .96, .80)], (0, 1, 0), .03, .1, .014)
    b.lathe([(.30, -.03), (.30, .07), (.25, .10), (.02, .11)], (0, -.05, z0+H-.02), (0, 0, 1), 20); b.rcircle((0, -.05, z0+H+.05), (0, 0, 1), .27, 12, .014)
    for a in (0, 180, 225, 315): b.visor(aim(a)*.915+V((0, 0, .38)), aim(a, .22), .26, .13)
    b.hatch((0, -.86, .46), (0, -1, .35), .46, .42)


@part('Turret_LKII', 'Turret', 'buntfarben', sockets=[('Gun_1', 'Gun', (0, .74, .37), 0)])
def turret_lk(b):
    b.center = V((0, 0, .3)); race(b); n = 14
    ring = lambda R, z: [(R*math.cos(2*math.pi*(i+.5)/n+math.pi/2), R*math.sin(2*math.pi*(i+.5)/n+math.pi/2), z) for i in range(n)]
    A, B, C = ring(.82, .04), ring(.76, .60), ring(.44, .74); b.loft([A, B, C])
    for i in range(n):
        j = (i+1) % n; e = (V(A[i])+V(A[j])).normalized(); e.z = .1
        b.rline(V(A[i]).lerp(V(A[j]), .2)+V((0, 0, .05)), V(A[i]).lerp(V(A[j]), .8)+V((0, 0, .05)), e, .12, .015); b.rline(V(B[i]).lerp(V(B[j]), .2)-V((0, 0, .05)), V(B[i]).lerp(V(B[j]), .8)-V((0, 0, .05)), e, .12, .015)
        if i % 2: b.rline(V(A[i])*.995+V((0, 0, .1)), V(B[i])*1.002-V((0, 0, .1)), (V(A[i])*V((1, 1, 0)) if False else V((A[i][0], A[i][1], .1))), .11, .014)
    b.box((-.36, .50, .05), (.36, .74, .70)); edge_rivets(b, [(-.36, .74, .05), (.36, .74, .05), (.36, .74, .70), (-.36, .74, .70)], (0, 1, 0), .03, .11, .014)
    b.hatch((0, 0, .74), (0, 0, 1), .52, .46, (0, 1, 0)); b.lathe([(.07, 0), (.07, .1), (.10, .11), (.02, .16)], (.36, .22, .66), (0, 0, 1), 12)
    for a in (12.8, 167.2, 218.6, 321.4): b.visor(aim(a)*.775+V((0, 0, .38)), aim(a, .1), .22, .11)
    b.hatch((0, -.775, .33), (0, -1, .1), .30, .40)


def strobo(b, z, R, h, k=14):
    """French slotted observation dome."""
    b.lathe([(R, -.04), (R, h), (R*.86, h+.06), (R*.4, h+.11), (.02, h+.12)], (0, 0, z), (0, 0, 1), 28); b.lathe([(R+.03, -.03), (R+.03, .03)], (0, 0, z), (0, 0, 1), 28)
    for i in range(k):
        a = 360*i/k; b.push(frame(aim(a)*(R*.996)+V((0, 0, z+h*.55)), aim(a))); b.box((-.012, -h*.32, -.01), (.012, h*.32, .006), 'dark'); b.pop()
    b.rcircle((0, 0, z+h+.075), (0, 0, 1), R*.72, 10, .013)
def cone(b, R0, R1, h, top, sp=26):
    b.lathe([(R0, .04), (R1, h), (R1*.9, h+.05), (top, h+.09), (.02, h+.09)], axis=(0, 0, 1), n=32); sl = (R0-R1)/h
    for z in (.10, h-.06):
        r = R0+(R1-R0)*(z-.04)/(h-.04)
        for i in range(sp*1): a = 360*(i+.5)/sp; b.rivet(aim(a)*r+V((0, 0, z)), aim(a, sl), .017)
    for a in (45, 135, 225, 315):
        for z in [.18+.1*i for i in range(int((h-.3)/.1)+1)]:
            r = R0+(R1-R0)*(z-.04)/(h-.04); t = V((-sind(a), cosd(a), 0))
            for d in (-.03, .03): b.rivet(aim(a)*r+t*d+V((0, 0, z)), aim(a, sl), .015)


@part('Turret_Char2C', 'Turret', 'char', sockets=[('Gun_1', 'Gun', (0, .90, .42), 0), ('MG_1', 'MG', (0, -.86, .44), 180)])
def turret_c2(b):
    b.center = V((0, 0, .4)); race(b); cone(b, .95, .82, .80, .4, 30); strobo(b, .89, .31, .20)
    b.box((-.36, .55, .08), (.36, .90, .78)); edge_rivets(b, [(-.36, .90, .08), (.36, .90, .08), (.36, .90, .78), (-.36, .90, .78)], (0, 1, 0), .035, .11, .015)
    b.box((-.24, -.86, .2), (.24, -.6, .68)); edge_rivets(b, [(-.24, -.86, .2), (.24, -.86, .2), (.24, -.86, .68), (-.24, -.86, .68)], (0, -1, 0), .03, .11, .013)
    for a in (0, 180): b.visor(aim(a)*.88+V((0, 0, .50)), aim(a, .16), .28, .13)
    b.hatch((.50, -.33, .87), (.12, -.08, 1), .36, .42, (0, 1, 0)); b.lathe([(.08, 0), (.08, .1), (.11, .11), (.02, .16)], (-.52, .25, .84), (0, 0, 1), 12)


@part('Turret_Char2CRear', 'Turret', 'char', sockets=[('Gun_1', 'Gun', (0, .66, .37), 0)])
def turret_c3(b):
    b.center = V((0, 0, .3)); race(b); cone(b, .72, .62, .60, .3, 22); strobo(b, .68, .21, .13, 10)
    b.box((-.28, .40, .06), (.28, .66, .64)); edge_rivets(b, [(-.28, .66, .06), (.28, .66, .06), (.28, .66, .64), (-.28, .66, .64)], (0, 1, 0), .03, .1, .013)
    for a in (0, 180): b.visor(aim(a)*.665+V((0, 0, .38)), aim(a, .16), .22, .11)
    b.hatch((0, -.665, .34), (0, -1, .17), .38, .40)


@part('Turret_Girod', 'Turret', 'french', sockets=[('Gun_1', 'Gun', (0, .70, .34), 0)])
def turret_gi(b):        # smooth cast FT turret
    b.center = V((0, 0, .3)); race(b)
    b.lathe([(.77, .04), (.76, .12), (.72, .40), (.68, .55), (.58, .65), (.42, .70), (.02, .715)], axis=(0, 0, 1), n=36)
    b.loft([[(-.30, .5, .05), (.30, .5, .05), (.24, .5, .62), (-.24, .5, .62)], [(-.30, .70, .07), (.30, .70, .07), (.24, .70, .58), (-.24, .70, .58)]])
    b.lathe([(.25, -.03), (.23, .12), (.30, .13), (.28, .18), (.15, .24), (.02, .25)], (0, -.04, .70), (0, 0, 1), 24)
    for i in range(6): a = 60*i+30; b.push(frame(aim(a)*.24+V((0, -.04, .765)), aim(a))); b.box((-.06, -.012, -.02), (.06, .012, .008), 'dark'); b.pop()
    for a in (0, 45, 135, 180): b.push(frame(aim(a)*.722+V((0, 0, .39)), aim(a, .14))); b.box((-.11, -.05, -.04), (.11, .05, .012)); b.box((-.08, -.011, 0), (.08, .011, .016), 'dark'); b.pop()
    for s in (-1, 1): b.hatch((s*.15, -.715, .34), (s*.2, -1, .14), .27, .42)


# ---------------------------------------------------------------- SPONSONS
@part('Sponson_MarkVIII', 'Sponson', 'american', mirror=True, sockets=[('Gun_1', 'Gun', (.41, 1.10, 0), 0), ('MG_1', 'MG', (.72, -.45, .04), -90)])
def sp_m8(b):
    b.center = V((.3, 0, 0)); P = [(-.02, 1.15), (.24, 1.05), (.72, .52), (.72, -.85), (.45, -1.20), (-.02, -1.25)]
    S = lambda k, z: [(x*k if x > 0 else x, y*(k*.3+.7), z) for x, y in P]; R = [S(.80, -.50), S(1, -.36), S(1, .36), S(.80, .50)]; b.loft(R)
    for i in (2, 3, 4): b.rquad([(*P[i], -.36), (*P[i+1], -.36), (*P[i+1], .36), (*P[i], .36)], .05, .14, .019)
    shield(b, .41, .70, .41, .94); b.visor((.72, .15, .15), (1, 0, 0), .28, .12); b.lathe([(.27, 0), (.27, .03), (.23, .05)], (.70, -.45, .04), (1, 0, 0), 20)
    b.hatch((.225, -1.225, 0), (.1, -1, 0), .34, .58)
@part('Sponson_KWagen', 'Sponson', 'buntfarben', mirror=True, sockets=[('Gun_1', 'Gun', (.45, 1.07, 0), 0), ('MG_1', 'MG', (.78, -.66, .02), -130)])
def sp_kw(b):
    """Big half-drum, after the K-Wagen's 77 mm sponsons."""
    b.center = V((0, 0, 0)); A = [90-22.5*i for i in range(9)]; P = lambda k, z: [(-.02, 1.05*k, z)]+[(1.0*k*cosd(a)+.02, 1.05*k*sind(a), z) for a in A[1:-1]]+[(-.02, -1.05*k, z)]
    R = [P(.82, -.50), P(1, -.40), P(1, .40), P(.80, .50)]; b.loft(R)
    for i in range(3, 8): b.rquad([R[1][i], R[1][i+1], R[2][i+1], R[2][i]], .05, .13, .021)
    shield(b, .45, .64, .44, .96); b.visor((.975, 0.02, .17), (1, 0, 0), .24, .11)
    b.lathe([(.28, -.06), (.28, .03), (.23, .06)], (.75, -.635, .02), (sind(130), cosd(130), 0), 20)


# ---------------------------------------------------------------- GUNS (origin: trunnion on the mount face)
def bore(L, r): return [(r, L), (r*.94, L-.10)]
@gunpart('Gun_Schneider75', 'Gun', 'frenchearly')
def g_sn(b):
    b.lathe([(.31, -.08), (.31, .02), (.27, .05)], axis=(0, 1, 0), n=22); b.rcircle((0, .03, 0), (0, 1, 0), .285, 14, .016)
    b.lathe([(.25, .03), (.24, .10), (.19, .19), (.15, .22)], axis=(0, 1, 0), n=20); b.group('Barrel')
    b.lathe([(.125, 0), (.125, .52), (.105, .55), (.098, .92), (.118, .94), (.118, 1.04), (.056, 1.04), (.052, .94)], axis=(0, 1, 0), n=18, mat='steel')
    b.box((-.10, .1, -.21), (.10, .60, -.09)); b.cyl((0, .60, -.15), (0, .66, -.15), .05, n=10)
@gunpart('Gun_FieldGun75', 'Gun', 'ochre')
def g_75(b):
    b.cbox((0, -.02, 0), (.62, .12, .62)); edge_rivets(b, [(-.31, .04, -.31), (.31, .04, -.31), (.31, .04, .31), (-.31, .04, .31)], (0, 1, 0), .035, .12, .015)
    b.loft([[(-.22, .03, -.24), (.22, .03, -.24), (.22, .03, .2), (-.22, .03, .2)], [(-.15, .26, -.20), (.15, .26, -.20), (.15, .26, .13), (-.15, .26, .13)]]); b.group('Barrel')
    b.lathe([(.11, 0), (.11, .62), (.088, .66), (.072, 1.50), (.09, 1.52), (.09, 1.66), (.044, 1.66), (.042, 1.55)], (0, 0, .02), (0, 1, 0), 18, 'steel')
    b.box((-.085, .1, -.18), (.085, 1.02, -.06), 'paint'); b.lathe([(.05, 0), (.05, .06), (.03, .08)], (0, 1.02, -.12), (0, 1, 0), 10, 'brass')
    for s in (-1, 1): b.cyl((s*.085, 1.55, -.05), (s*.055, 1.55, -.05), .035, n=8)      # muzzle rollers
    b.cbox((0, 1.55, -.055), (.12, .05, .04), 'steel')
@gunpart('Gun_Fiat65', 'Gun', 'italian')
def g_65(b):
    b.box((-.24, -.10, -.30), (.24, .03, .30)); edge_rivets(b, [(-.24, .03, -.30), (.24, .03, -.30), (.24, .03, .30), (-.24, .03, .30)], (0, 1, 0), .03, .11, .014)
    b.cyl((-.21, .04, 0), (.21, .04, 0), .19, n=20, mat='paint'); b.group('Barrel')
    b.lathe([(.12, 0), (.12, .36), (.095, .40), (.085, .90), (.105, .93), (.105, 1.0), (.045, 1.0), (.042, .9)], axis=(0, 1, 0), n=18, mat='steel')
    for s in (-1, 1): b.cyl((s*.10, .1, -.09), (s*.10, .55, -.09), .035, n=10)
@gunpart('Gun_Krupp77', 'Gun', 'german')
def g_77(b):
    b.lathe([(.34, -.12), (.34, .02), (.30, .05)], axis=(0, 1, 0), n=8); b.rcircle((0, .035, 0), (0, 1, 0), .30, 16, .017)
    b.lathe([(.26, .03), (.24, .14), (.17, .24), (.14, .26)], axis=(0, 1, 0), n=20); b.group('Barrel')
    b.lathe([(.12, 0), (.12, .55), (.10, .58), (.092, .98), (.074, 1.02), (.066, 1.42), (.10, 1.50), (.10, 1.62), (.046, 1.62), (.044, 1.5)], axis=(0, 1, 0), n=18, mat='steel')
    b.cyl((0, .1, .145), (0, .80, .145), .05, n=12, mat='paint'); b.cbox((0, .78, .10), (.1, .06, .13), 'steel')
@gunpart('Gun_TrenchMortar', 'Gun', 'german')
def g_mo(b):
    b.lathe([(.33, -.10), (.33, .02), (.29, .05)], axis=(0, 1, 0), n=10); b.rcircle((0, .035, 0), (0, 1, 0), .295, 10, .02)
    for s in (-1, 1): b.prism([(.0, -.2), (.34, -.06), (.40, .06), (.34, .16), (.0, .2)], s*.20, s*.245); b.cyl((s*.19, .27, .05), (s*.275, .27, .05), .055, n=10)
    b.group('Barrel'); b.push(Rx(22))
    b.lathe([(.12, -.02), (.175, .04), (.175, .62), (.20, .64), (.20, .74), (.125, .74), (.12, .62)], axis=(0, 1, 0), n=22, mat='steel')
    for y in (.18, .42): b.lathe([(.192, 0), (.192, .05)], (0, y, 0), n=22, mat='steel')
    b.pop()
@gunpart('Gun_Flamethrower', 'Gun', 'german')
def g_fl(b):
    b.lathe([(.27, -.08), (.27, .02), (.23, .05)], axis=(0, 1, 0), n=20); b.rcircle((0, .03, 0), (0, 1, 0), .245, 12, .015); b.lathe([(.18, .03), (.16, .10), (.08, .15)], axis=(0, 1, 0), n=16)
    b.group('Barrel')
    b.lathe([(.05, 0), (.05, .55), (.034, .60), (.034, .92), (.075, 1.0), (.085, 1.12), (.062, 1.12), (.03, .98)], axis=(0, 1, 0), n=16, mat='steel')
    for y in (.30, .62): b.lathe([(.066, 0), (.066, .05)], (0, y, 0), n=14, mat='brass')
    b.tube([(.09, .06, -.07), (.09, .60, -.07), (.04, .98, -.10), (0, 1.13, -.085)], .014, 6, 'brass'); b.tube([(-.10, .05, .05), (-.10, .45, .05), (-.02, .56, .02)], .02, 6, 'brass')
    b.lathe([(.022, 0), (.03, .03), (.012, .07)], (0, 1.11, -.085), (0, 1, 0), 8, 'steel')
@gunpart('MG_Vickers', 'MG', 'british')
def m_vi(b):
    mgmount(b); p = [(.045, .05)]
    for i in range(7): y = .10+i*.075; p += [(.062, y), (.070, y+.018), (.070, y+.052), (.062, y+.07)]
    b.lathe(p+[(.055, .66), (.03, .67), (.03, .72), (.048, .74), (.034, .81), (.014, .81), (.012, .74)], axis=(0, 1, 0), n=14, mat='steel'); b.cyl((0, .60, -.10), (0, .60, -.05), .02, n=8, mat='brass'); b.cyl((0, .16, .05), (0, .16, .10), .02, n=8, mat='brass')
@gunpart('MG_Fiat14', 'MG', 'italian')
def m_fi(b):
    mgmount(b); b.lathe([(.06, .05), (.082, .08), (.082, .54), (.06, .58), (.026, .59), (.026, .76), (.036, .77), (.036, .81), (.012, .81), (.012, .75)], axis=(0, 1, 0), n=16, mat='steel')
    for y in (.14, .48): b.lathe([(.090, 0), (.090, .03)], (0, y, 0), n=16, mat='brass')
    b.tube([(0, .30, -.075), (0, .30, -.13), (0, .16, -.16)], .016, 6, 'brass')
@gunpart('MG_Browning', 'MG', 'american')
def m_br(b):
    mgmount(b); b.lathe([(.05, .05), (.066, .07), (.066, .64), (.072, .645), (.072, .69), (.05, .70), (.022, .71), (.022, .80), (.011, .80), (.011, .74)], axis=(0, 1, 0), n=16, mat='steel')
    b.cbox((0, .67, .085), (.012, .04, .06), 'steel'); b.cyl((.045, .60, -.045), (.085, .60, -.085), .018, n=8, mat='brass')
@gunpart('MG_Schwarzlose', 'MG', 'german')
def m_sw(b):
    mgmount(b, .20, True); b.lathe([(.06, .05), (.078, .08), (.078, .46), (.06, .49), (.03, .50), (.03, .56), (.075, .72), (.078, .74), (.05, .74), (.012, .60)], axis=(0, 1, 0), n=16, mat='steel')
    b.cyl((0, .14, .06), (0, .14, .11), .022, n=8, mat='brass'); b.cyl((0, .42, -.11), (0, .42, -.05), .016, n=8, mat='brass')


# ---------------------------------------------------------------- EXTRAS
@part('Extra_SteeringWheels', 'Tail', 'british', 512)
def x_whl(b):          # Mark I steering tail
    b.box((-.42, -.10, -.12), (.42, .02, .14)); edge_rivets(b, [(-.42, -.10, -.12), (.42, -.10, -.12), (.42, -.10, .14), (-.42, -.10, .14)], (0, -1, 0), .03, .12, .015)
    for s in (-1, 1):
        b.prism([(-.05, .10), (-.05, -.02), (-1.35, -.17), (-1.42, -.12), (-1.35, -.06)], s*.20, s*.26, 'paint'); b.rline((s*.26, -.15, .03), (s*.26, -1.25, -.11), (s, 0, 0), .16, .014)
        b.push(T(s*.42, -1.35, -.12)); spoked(b, .50, .12, 10, 'steel'); b.pop()
        for i in range(5): b.lathe([(.05, 0), (.05, .03)], (s*.12, -.25-i*.09, .13-i*.012), (0, 1, 0), 10, 'steel')      # pull-down springs
        b.cyl((s*.12, -.05, .15), (s*.12, -1.05, .02), .02, n=8)
    b.cyl((-.52, -1.35, -.12), (.52, -1.35, -.12), .045, n=12); b.cyl((-.24, -.75, -.05), (.24, -.75, -.05), .03, n=8); b.box((-.24, -1.10, -.04), (.24, -1.0, .06), 'steel')
@part('Extra_GrenadeRoof', 'Roof', 'british', 512)
def x_gren(b):         # timber and chicken-wire tent that made grenades roll off
    W, L, z0, z1 = 1.35, 1.25, .34, .98
    for y in (-L, 0, L):
        for s in (-1, 1): b.push(T(0, y, 0)); b.loft([[(s*W, -.03, z0-.03), (s*W, .03, z0-.03), (s*W, .03, z0+.04), (s*W, -.03, z0+.04)], [(0, -.03, z1-.03), (0, .03, z1-.03), (0, .03, z1+.04), (0, -.03, z1+.04)]], 'wood'); b.pop()
    b.box((-.035, -L-.08, z1-.05), (.035, L+.08, z1+.03), 'wood')
    for s in (-1, 1):
        b.box((s*W-.035, -L-.08, z0-.045), (s*W+.035, L+.08, z0+.03), 'wood')
        for y in (-.5, .5): b.cyl((s*.45, y, .0), (s*.62, y*1.2, z1-(z1-z0)*.62/W), .025, n=6); b.lathe([(.07, 0), (.07, .02)], (s*.45, y, 0), (0, 0, 1), 8, 'steel')
        for i in range(1, 9): x = W*i/9; b.cyl((s*x, -L, z1-(z1-z0)*i/9+.045), (s*x, L, z1-(z1-z0)*i/9+.045), .008, n=4)
        for i in range(1, 17): y = -L+2*L*i/17; b.cyl((s*W, y, z0+.045), (0, y, z1+.045), .008, n=4)
@part('Extra_Searchlight', 'Roof', 'french', 512)
def x_sea(b):
    b.lathe([(.67, 0), (.67, .05), (.30, .09), (.16, .12), (.12, .22)], axis=(0, 0, 1), n=24); b.rcircle((0, 0, .05), (0, 0, 1), .60, 16, .016)
    for s in (-1, 1): b.box((s*.42-.03, -.06, .20), (s*.42+.03, .06, .60), 'steel'); b.cyl((s*.36, 0, .58), (s*.50, 0, .58), .05, n=12)
    b.box((-.45, -.06, .17), (.45, .06, .23), 'steel')
    b.lathe([(.10, -.36), (.25, -.32), (.36, -.20), (.36, .20), (.385, .21), (.385, .27), (.34, .27), (.33, .22)], (0, 0, .58), (0, 1, 0), 28); b.lathe([(.335, .20), (.25, .235), (.12, .255), (.01, .26)], (0, 0, .58), (0, 1, 0), 28, 'brass')
    b.rcircle((0, .24, .58), (0, 1, 0), .385, 14, .013, 1)
    for i in range(5): b.box((-.33+i*.15, .262, .28), (-.315+i*.15, .285, .88), 'steel')
    b.lathe([(.07, 0), (.07, .09), (.10, .10), (.02, .14)], (0, -.05, .92), (0, 0, 1), 12)
@part('Extra_FuelDrums', 'Deck', 'german', 512)
def x_drum(b):
    for y in (-.36, .36): b.box((-.82, y-.03, 0), (.82, y+.03, .06), 'steel')
    for i in range(3):
        x = -.54+i*.54; b.lathe([(.22, 0), (.235, .02), (.235, .05), (.22, .06), (.22, .27), (.235, .28), (.235, .32), (.22, .33), (.22, .52), (.235, .53), (.235, .57), (.22, .58), (.22, .82), (.235, .83), (.235, .86), (.21, .87), (.2, .84)], (x, -.43, .27), (0, 1, 0), 18, 'paint')
        b.lathe([(.035, 0), (.035, .03)], (x+.1, .41, .31), (0, 1, 0), 8, 'brass')
    for y in (-.22, .22):
        for i in range(3): x = -.54+i*.54; b.lathe([(.242, 0), (.242, .035)], (x, y, .27), (0, 1, 0), 18, 'steel')
@part('Extra_Stowage', 'Deck', 'british', 512)
def x_stow(b):
    b.box((-.80, -.40, 0), (.80, .40, .035), 'steel')
    for s in (-1, 1): b.tube([(s*.79, -.39, .03), (s*.79, -.39, .24), (s*.79, .39, .24), (s*.79, .39, .03)], .014, 6)
    b.box((-.74, -.34, .035), (-.16, .05, .36), 'wood'); b.box((-.76, -.36, .28), (-.14, .07, .32), 'steel')
    for i in range(3): x = .02+i*.21; b.box((x, -.33, .035), (x+.18, -.02, .37), 'paint'); b.lathe([(.03, 0), (.03, .035)], (x+.05, -.24, .365), (0, 0, 1), 8, 'brass'); b.tube([(x+.10, -.26, .37), (x+.10, -.26, .41), (x+.10, -.10, .41), (x+.10, -.10, .37)], .011, 6)
    b.lathe([(.12, 0), (.135, .03), (.135, 1.41), (.12, 1.44)], (-.72, .22, .165), (1, 0, 0), 14, 'canvas')
    for x in (-.45, .0, .45): b.lathe([(.142, 0), (.142, .04)], (x-.02, .22, .165), (1, 0, 0), 14, 'steel')
    b.lathe([(.12, 0), (.12, .06), (.17, .07), (.15, .11), (.09, .16), (.02, .18)], (-.45, -.14, .30), (0, 0, 1), 16)      # Brodie helmet left on the crate
@part('Extra_WireCutter', 'Nose', 'frenchearly', 512)
def x_wire(b):         # Schneider-style rail that rides over and cuts barbed wire
    P = [(-.25, -.10), (.55, .06), (1.15, .34), (1.22, .46), (1.10, .44), (.50, .20), (-.25, .10)]
    b.prism(P, -.06, .06, 'steel'); b.prism([(.20, .13), (1.12, .46), (1.05, .50), (.20, .22)], -.012, .012, 'steel')
    for s in (-1, 1):
        b.prism([(-.25, .06), (-.25, -.06), (.75, .10), (.78, .18)], s*.30, s*.35, 'steel'); b.box((min(0, s*.35), .62, .09), (max(0, s*.35), .70, .16), 'steel'); b.rline((s*.06, -.1, .0), (s*.06, .95, .30), (s, 0, 0), .15, .014)
        b.box((s*.325-.09, -.30, -.12), (s*.325+.09, -.2, .12))
    for i in range(6): t = i/5; y = .30+t*.72; z = .205+t*.255; b.mesh([(-.01, y-.05, z), (.01, y-.05, z), (.01, y+.05, z+.03), (-.01, y+.05, z+.03), (0, y+.03, z+.10)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)], 'steel')
@part('Extra_Ram', 'Nose', 'german', 512)
def x_ram(b):          # invented, but every player will want one
    A = [(-.46, -.25, -.16), (.46, -.25, -.16), (.46, -.25, .22), (-.46, -.25, .22)]; B = [(-.40, .42, -.10), (.40, .42, -.10), (.40, .42, .18), (-.40, .42, .18)]; C = [(-.10, .92, -.02), (.10, .92, -.02), (.10, .92, .12), (-.10, .92, .12)]
    b.loft([A, B, C]); b.center = V((0, .2, .03))
    for i in range(4): j = (i+1) % 4; b.rquad([A[i], A[j], B[j], B[i]], .045, .13, .019)
    b.loft([[(-.13, .84, -.05), (.13, .84, -.05), (.13, .84, .15), (-.13, .84, .15)], [(-.02, 1.16, .02), (.02, 1.16, .02), (.02, 1.16, .08), (-.02, 1.16, .08)]], 'steel')
    for s in (-1, 1): b.lathe([(.06, 0), (.05, .05), (.004, .28)], (s*.27, .58, .04), (s*.35, 1, 0), 10, 'steel')
    for z in (-.09, .14): b.box((-.47, .02, z), (.47, .08, z+.05), 'steel') if False else None
@part('Extra_Roller', 'Nose', 'french', 512)
def x_roll(b):         # trench-crossing roller
    for s in (-1, 1): b.prism([(-.25, .12), (-.25, -.06), (.80, -.05), (.90, .0), (.80, .06)], s*.42, s*.465); b.rline((s*.465, -.15, .03), (s*.465, .65, .01), (s, 0, 0), .15, .015); b.cyl((s*.36, .78, 0), (s*.50, .78, 0), .05, n=10)
    b.lathe([(.08, 0), (.17, .02), (.19, .05), (.19, .73), (.17, .76), (.08, .78)], (-.39, .78, 0), (1, 0, 0), 20, 'steel')
    for x in (-.2, 0, .2): b.lathe([(.205, 0), (.205, .03)], (x-.015, .78, 0), (1, 0, 0), 20, 'steel')
    b.cyl((-.43, .3, .02), (.43, .3, .02), .035, n=8)
@part('Extra_Pennant', 'Lamp', 'pennant', 512)
def x_pen(b):          # cloth is on the paint mask, so it takes the team colour
    b.box((-.05, -.05, -.06), (.05, .05, .03), 'steel'); b.cyl((0, 0, .0), (0, 0, 1.25), .014, .010, n=8); b.lathe([(.022, 0), (.03, .03), (.004, .09)], (0, 0, 1.24), (0, 0, 1), 8, 'brass')
    n = 9; top = lambda t: (.06*math.sin(t*7)*t, -.01-t*.95, 1.20-.17*t-.03*math.sin(t*5)); bot = lambda t: (.06*math.sin(t*7+.5)*t, -.01-t*.95, .80+.17*t-.03*math.sin(t*5))
    for i in range(n):
        t, u = i/n, (i+1)/n; a, c, d, e = top(t), top(u), bot(u), bot(t); o = .004
        b.loft([[(p[0]-o, p[1], p[2]) for p in (a, c, d, e)], [(p[0]+o, p[1], p[2]) for p in (a, c, d, e)]])
@part('Extra_SpareLinks', 'Side', 'british', 512)
def x_links(b):        # socket looks outwards: local X runs along the hull
    b.box((-.62, -.01, -.24), (.62, .02, -.19), 'steel'); b.box((-.62, .02, -.24), (.62, .13, -.21), 'steel')
    for i in range(5): b.push(T(-.46+i*.23, .055, .03) @ Rx(-90) @ Rz(90)); link(b, .42, .21, 'MK'); b.pop()
    b.box((-.62, .085, .02), (.62, .115, .06), 'steel')
    for s in (-1, 1): b.box((s*.60-.02, -.01, -.02), (s*.60+.02, .115, .10), 'steel')
@part('Extra_Tools', 'Side', 'german', 512)
def x_tools(b):
    for x in (-.35, .35): b.box((x-.03, -.02, -.17), (x+.03, .03, .17), 'steel')
    b.cyl((-.55, .055, .11), (.35, .055, .11), .019, n=8, mat='wood'); b.loft([[(.30, .035, .06), (.30, .075, .06), (.30, .075, .16), (.30, .035, .16)], [(.40, .04, -.0), (.40, .06, -.0), (.40, .06, .22), (.40, .04, .22)], [(.62, .05, .02), (.62, .06, .02), (.62, .06, .20), (.62, .05, .20)]], 'steel')
    b.cyl((-.50, .055, -.03), (.50, .055, -.03), .019, n=8, mat='wood'); b.loft([[(-.52, .04, -.20), (-.49, .04, -.20), (-.49, .06, -.20), (-.52, .06, -.20)], [(-.54, .025, -.03), (-.46, .025, -.03), (-.46, .085, -.03), (-.54, .085, -.03)], [(-.52, .04, .14), (-.49, .04, .14), (-.49, .06, .14), (-.52, .06, .14)]], 'steel')
    b.lathe([(.05, 0), (.05, .55)], (-.1, .06, -.14), (1, 0, 0), 10, 'canvas')


# ---------------------------------------------------------------- existing hulls get a Nose socket (positions only, geometry unchanged)
for _h, _p in (('Hull_RenaultFT', (0, 1.55, .16)), ('Hull_MarkIV', (0, 2.8, .12)), ('Hull_A7V', (0, 3.6, .12))): PARTS[_h]['sockets'].append(('Nose', 'Nose', _p, 0))
for _h, _x in (('Hull_RenaultFT', .495), ('Hull_MarkIV', .95), ('Hull_A7V', 1.52)): PARTS[_h]['sideX'] = _x

TANKS.update({
 'SaintChamond': dict(base='Base_SaintChamond', hull='Hull_SaintChamond', turret=None, gun='Gun_FieldGun75', mg='MG_Hotchkiss8', extras={'Side_R': 'Extra_Tools'}),
 'SchneiderCA1': dict(base='Base_Schneider', hull='Hull_Schneider', turret=None, gun='Gun_Schneider75', mg='MG_Hotchkiss8', extras={'Nose': 'Extra_WireCutter', 'Tail': 'Extra_TailSkid'}),
 'Whippet': dict(base='Base_Whippet', hull='Hull_Whippet', turret=None, mg='MG_Hotchkiss8', extras={}),
 'Fiat2000': dict(base='Base_Fiat2000', hull='Hull_Fiat2000', turret='Turret_Fiat2000', gun='Gun_Fiat65', mg='MG_Fiat14', extras={}),
 'LKII': dict(base='Base_LKII', hull='Hull_LKII', turret='Turret_LKII', gun='Gun_Nordenfelt57', mg='MG_MG08', extras={'Lamp': 'Extra_Lamp'}),
 'MarkVIII': dict(base='Base_MarkVIII', hull='Hull_MarkVIII', turret=None, sponson='Sponson_MarkVIII', gun='Gun_6pdr57', mg='MG_Browning', extras={}),
 'Char2C': dict(base='Base_Char2C', hull='Hull_Char2C', turret='Turret_Char2C', turret2='Turret_Char2CRear', turret2Gun='MG_Hotchkiss8', gun='Gun_FieldGun75', mg='MG_Hotchkiss8', extras={}),
 'MarkI': dict(base='Base_MarkIV', hull='Hull_MarkIV', turret=None, sponson='Sponson_MarkIVMale', gun='Gun_6pdr57', mg='MG_Hotchkiss8', extras={'Turret': 'Extra_GrenadeRoof', 'Tail': 'Extra_SteeringWheels'}),
})

# made-up mixes, to show what the kit can do
BEASTS = {
 'Land_Dreadnought': dict(base='Base_MarkVIII', hull='Hull_Char2C', turret='Turret_Fiat2000', turret2='Turret_LKII', sponson='Sponson_KWagen', gun='Gun_Krupp77', mg='MG_MG08', extras={'Nose': 'Extra_Ram', 'Lamp': 'Extra_Pennant'}),
 'Pocket_Dome': dict(base='Base_RenaultFT', hull='Hull_LKII', turret='Turret_Fiat2000', gun='Gun_TrenchMortar', mg='MG_Schwarzlose', extras={'Tail': 'Extra_SteeringWheels', 'Side_L': 'Extra_SpareLinks'}),
 'Fire_Whippet': dict(base='Base_Whippet', hull='Hull_Whippet', turret='Turret_Girod', gun='Gun_Flamethrower', mg='MG_Vickers', extras={'Deck': 'Extra_FuelDrums', 'Nose': 'Extra_Roller'}),
 'Night_Watch': dict(base='Base_Char2C', hull='Hull_MarkIV', turret=None, sponson='Sponson_MarkVIII', gun='Gun_FieldGun75', mg='MG_Browning', extras={'Turret': 'Extra_Searchlight', 'Deck': 'Extra_Stowage'}),
 'Iron_Boar': dict(base='Base_Whippet', hull='Hull_SaintChamond', turret='Turret_Char2C', gun='Gun_Krupp77', mg='MG_Schwarzlose', extras={'Nose': 'Extra_Ram', 'Deck': 'Extra_FuelDrums', 'Lamp': 'Extra_Lamp'}),
 'Trench_Queen': dict(base='Base_Fiat2000', hull='Hull_Schneider', turret='Turret_Lincoln', sponson='Sponson_KWagen', gun='Gun_Schneider75', mg='MG_Vickers', extras={'Nose': 'Extra_WireCutter', 'Lamp': 'Extra_Pennant', 'Side_R': 'Extra_Tools'}),
}
