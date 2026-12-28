"""Desert town assets. Origin: ground centre, front = +Y, metres. Each chunk() is one breakable piece."""
from env_lib import *

ASSETS = {}
def asset(name, tex=512, **p):
    def d(fn): ASSETS[name] = dict(name=name, tex=tex, build=fn, **p); return fn
    return d


# -------------------------------------------------------------- building blocks
def shell_house(b, W, D, H, t=.36, par=.65, z=0, F_=(), B_=(), L_=(), R_=(), roofholes=(), cell=1.4, roofcell=1.7):
    top = H+par-z if par else H-z
    w = dict(f=b.wall(F(0, D/2, z, 0), W, top, t, F_, cell), b=b.wall(F(0, -D/2, z, 180), W, top, t, B_, cell),
             l=b.wall(F(-W/2, 0, z, 90), D-2*t, top, t, L_, cell), r=b.wall(F(W/2, 0, z, -90), D-2*t, top, t, R_, cell))
    w['roof'] = b.wall(flat(0, -(D-2*t)/2, H), W-2*t, D-2*t, .24, roofholes, roofcell, skin='roof', ends='core', holeskin='core', bottom='core')
    return w
def vigas(b, w, W, y, n, r=.075, out=.38):
    """Roof beam ends poking through the wall."""
    b.push(w['M'])
    for i in range(n):
        x = -W/2+W*(i+.5)/n; b.on(w, x, y); b.cyl((x, y, -.1), (x, y, out), r, r*.92, n=8, mat='wood')
    b.pop()
def merlons(b, w, W, y, n, t=.36, h=.34):
    b.push(w['M'])
    for i in range(n):
        x = -W/2+W*(i+.5)/n; s = W/n*.27; b.on(w, x, y-.05)
        b.loft([[(x-s, y-.02, .01), (x+s, y-.02, .01), (x+s, y-.02, -t-.01), (x-s, y-.02, -t-.01)], [(x-s, y+h*.55, .01), (x+s, y+h*.55, .01), (x+s, y+h*.55, -t-.01), (x-s, y+h*.55, -t-.01)]], 'plaster')
        b.box((x-s*.5, y+h*.5, -t-.01), (x+s*.5, y+h, .01), 'plaster')
    b.pop()
def awning(b, w, x, y, W, depth, drop, n=8, parts=2):
    """Striped cloth on two wooden arms."""
    b.push(w['M'])
    for k in range(parts):
        b.chunk('Cloth'); a, c = x-W/2+W*k/parts, x-W/2+W*(k+1)/parts; m = n//parts
        for i in range(m):
            u, v = a+(c-a)*i/m, a+(c-a)*(i+1)/m; mt = 'clothA' if (i+k*m) % 2 else 'clothB'; pr = [(-.02, 0), (depth*.5, -drop*.58), (depth, -drop), (depth+.02, -drop-.24)]
            for (z0, h0), (z1, h1) in zip(pr, pr[1:]): b.loft([[(q, y+h0, z0), (q, y+h1, z1), (q, y+h1-.025, z1-.005), (q, y+h0-.025, z0-.005)] for q in (u, v)], mt)
        q = a+.06 if k == 0 else c-.06; b.tube([(q, y-drop-.1, .0), (q, y-drop-.02, depth-.03)], .028, 6, 'wood')
    b.pop()


@asset('House_Small', 1024, plaster='C9A673', trim='3E7C86', band=.75)
def h_small(b):
    door = arch(-1.35, 0, 1.25, 2.25); win = arch(1.35, 1.05, .9, 1.2); sw = rect(0, 1.25, .75, .8)
    w = shell_house(b, 6.2, 5.2, 3.1, F_=[door, win], L_=[sw], R_=[sw], B_=[rect(1.2, 1.3, .8, .75)])
    b.surround(w['f'], door); b.surround(w['f'], win, skip_bottom=False)
    for s in 'lr': b.surround(w[s], sw, .09); b.lattice(w[s], sw)
    b.lattice(w['b'], rect(1.2, 1.3, .8, .75)); b.leaf(w['f'], door); b.lattice(w['f'], win)
    vigas(b, w['f'], 6.2, 2.86, 8); vigas(b, w['b'], 6.2, 2.86, 8)
    for s, W in (('f', 6.2), ('b', 6.2), ('l', 4.48), ('r', 4.48)): merlons(b, w[s], W, 3.75, 5 if W > 5 else 3)
    b.chunk('Ceramic'); b.lathe([(.14, 0), (.27, .22), (.25, .42), (.11, .58), (.15, .64)], (1.9, -1.2, 3.1), (0, 0, 1), 12, 'clay')


@asset('House_Dome', 1024, plaster='DCCDB0', trim='2F6FA3', band=.6)
def h_dome(b):
    door = arch(0, 0, 1.3, 2.3, point=.25); win = arch(0, 1.15, .7, 1.05, point=.25); wf = arch(1.75, 1.15, .65, 1.0, point=.25); wg = arch(-1.75, 1.15, .65, 1.0, point=.25)
    ring = [(1.86*math.cos(2*math.pi*(i+.5)/16), 2.39+1.86*math.sin(2*math.pi*(i+.5)/16)) for i in range(16)]
    w = shell_house(b, 5.6, 5.5, 3.0, par=.4, F_=[door, wf, wg], L_=[win], R_=[win], roofholes=[ring], roofcell=1.8)
    b.surround(w['f'], door, .14, .06); b.leaf(w['f'], door)
    for h in (wf, wg): b.surround(w['f'], h, .08); b.lattice(w['f'], h)
    for s in 'lr': b.surround(w[s], win, .09); b.lattice(w[s], win)
    pr = [(2.2, 2.98), (2.2, 3.55), (2.12, 3.95), (1.92, 4.45), (1.58, 4.95), (1.10, 5.35), (.55, 5.60), (.0, 5.70)]
    b.shell(pr, .24, 8, [(0, 3), (3, 5)], skin='plaster', sub=3); b.shell(pr, .24, 4, [(5, 7)], skin='plaster', sub=4)
    b.lathe([(.16, 0), (.10, .12), (.13, .22), (.05, .34), (.02, .75)], (0, 0, 5.62), (0, 0, 1), 10, 'brass')


@asset('House_Large', 1024, plaster='BF8F63', trim='E6D9BC', band=1.0)
def h_large(b):
    W, D, t, H1, H2 = 8.4, 6.6, .4, 3.2, 6.3
    door = arch(-2.1, 0, 1.4, 2.45); w1 = [arch(.6, 1.1, .85, 1.25), arch(2.6, 1.1, .85, 1.25)]; bal = rect(1.6, H1+.02, 1.3, 2.15); w2 = arch(-2.4, 4.25, .9, 1.2)
    sd = rect(1.7, H1+.02, 1.1, 2.1); sw = [arch(-1.6, 1.1, .8, 1.2), arch(-1.6, 4.2, .8, 1.2)]
    f = b.wall(F(0, D/2, 0, 0), W, H2+.6, t, [door, *w1, bal, w2], 1.5); k = b.wall(F(0, -D/2, 0, 180), W, H2+.6, t, [arch(2, 4.2, .8, 1.2), arch(-2, 4.2, .8, 1.2), arch(0, 1.2, .8, 1.1)], 1.6)
    l = b.wall(F(-W/2, 0, 0, 90), D-2*t, H2+.6, t, sw, 1.5); r = b.wall(F(W/2, 0, 0, -90), D-2*t, H2+.6, t, [sd]+sw, 1.5)
    for h in (H1, H2): b.wall(flat(0, -(D-2*t)/2, h), W-2*t, D-2*t, .26, (), 1.9, skin='roof', ends='core', bottom='core')
    b.surround(f, door, .14); b.leaf(f, door)
    for h in w1+[w2]: b.surround(f, h, .1); b.lattice(f, h)
    for w in (l, r):
        for h in sw: b.surround(w, h, .1); b.lattice(w, h)
    for h in (arch(2, 4.2, .8, 1.2), arch(-2, 4.2, .8, 1.2), arch(0, 1.2, .8, 1.1)): b.surround(k, h, .1); b.lattice(k, h)
    b.surround(r, sd, .1); b.leaf(r, sd, 1)
    vigas(b, f, W, H2-.2, 9); vigas(b, k, W, H2-.2, 9)
    for w, L in ((f, W), (k, W), (l, D-2*t), (r, D-2*t)): merlons(b, w, L, H2+.6, 6 if L > 7 else 4, t)
    # projecting lattice balcony (mashrabiya)
    b.push(f['M'])
    b.chunk('Wood')
    for x in (.75, 1.6, 2.45): b.loft([[(x+s, H1-.5, 0), (x+s, H1-.06, 0), (x+s, H1-.06, 1.0), (x+s, H1-.2, .95)] for s in (-.05, .05)], 'wood')
    b.box((.6, H1-.08, -.02), (2.6, H1+.02, 1.08), 'wood')
    for x0, x1 in ((.62, 1.6), (1.6, 2.58)):
        b.chunk('Wood'); b.box((x0, H1+.02, .98), (x1, H1+1.0, 1.04), 'paintwood')
        for y in (H1+1.0, H1+2.1): b.box((x0, y-.04, .96), (x1, y+.05, 1.06), 'paintwood')
        for i in range(6): x = x0+(x1-x0)*(i+.5)/6; b.box((x-.016, H1+1, .99), (x+.016, H1+2.1, 1.03), 'paintwood')
        for i in range(5): y = H1+1.1+i*.2; b.box((x0, y, .995), (x1, y+.03, 1.025), 'paintwood')
        s = x0 if x0 < 1 else x1-.05; b.box((s, H1+.02, 0), (s+.05, H1+1.0, 1.0), 'paintwood')
        for i in range(5): z = .1+i*.2; b.box((s+.01, H1+1, z), (s+.04, H1+2.1, z+.03), 'paintwood')
    b.chunk('Wood'); b.loft([[(.5, H1+2.1, -.02), (2.7, H1+2.1, -.02), (2.7, H1+2.1, 1.2), (.5, H1+2.1, 1.2)], [(.5, H1+2.5, -.02), (2.7, H1+2.5, -.02), (2.7, H1+2.2, 1.2), (.5, H1+2.2, 1.2)]], 'wood')
    b.pop()
    # outside staircase up the right-hand side
    n = 12; run = .36; ys = 2.75
    for c in range(4):
        b.chunk('Adobe')
        for i in range(3): s = c*3+i; y = ys-s*run; b.box((W/2, y-run, 0), (W/2+1.15, y, (s+1)*H1/n), 'plaster')
    b.chunk('Adobe'); b.box((W/2, ys-n*run-.95, 0), (W/2+1.15, ys-n*run, H1), 'plaster')


@asset('Shop', 1024, plaster='D2B48A', trim='8C3B2A', band=.9, clothA='A63A2B', clothB='E8DCC0')
def h_shop(b):
    W, D, H = 10.2, 5.4, 3.5; A = [arch(x, 0, 2.3, 2.6, point=.15) for x in (-3.2, 0, 3.2)]
    w = shell_house(b, W, D, H, F_=A, B_=[rect(-3, 1.4, .8, .8), rect(3, 1.4, .8, .8)], L_=[arch(0, 1.2, .8, 1.1)], R_=[arch(0, 1.2, .8, 1.1)], cell=1.5, par=.7)
    for a in A: b.surround(w['f'], a, .15, .05)
    b.leaf(w['f'], A[2], 2)
    for s in 'lr': b.surround(w[s], arch(0, 1.2, .8, 1.1), .1); b.lattice(w[s], arch(0, 1.2, .8, 1.1))
    for x in (-3, 3): b.lattice(w['b'], rect(x, 1.4, .8, .8))
    for x in (-3.2, 0): awning(b, w['f'], x, 3.05, 2.9, 1.7, .65)
    vigas(b, w['f'], W, 3.32, 12, .06, .3)
    for s, L in (('f', W), ('b', W), ('l', D-.72), ('r', D-.72)): merlons(b, w[s], L, H+.7, 7 if L > 6 else 3)
    for x in (-3.2, 0):   # counters with goods
        b.chunk('Wood'); b.box((x-.95, 2.75, 0), (x+.95, 3.35, .85), 'wood'); b.box((x-1.02, 2.7, .85), (x+1.02, 3.42, .92), 'wood')
        for i, m in enumerate(('spiceR', 'spiceY', 'spiceG')): b.chunk('Cloth'); sack(b, x-.6+i*.6, 3.05, .91, .23, .26, m)


def sack(b, x, y, z, r, h, m='spiceY'):
    b.lathe([(r*.8, 0), (r, h*.35), (r*.92, h*.85), (r*1.02, h), (r*.86, h*1.02)], (x, y, z), (0, 0, 1), 10, 'sack'); b.lathe([(r*.84, 0), (r*.45, h*.45), (.01, h*.75)], (x, y, z+h*.98), (0, 0, 1), 10, m)


# -------------------------------------------------------------- landmark
@asset('ClockTower', 1024, plaster='D6BC8C', trim='7E4A34', band=0, stone='D2B27C', stone2='A8693F')
def clock(b):
    b.kind = 'Stone'
    def ring(W, z, H, t, holes=(), cell=1.6, skin='stone'):
        return [b.wall(F(0, W/2, z, 0), W, H, t, holes, cell, skin), b.wall(F(0, -W/2, z, 180), W, H, t, holes, cell, skin),
                b.wall(F(-W/2, 0, z, 90), W-2*t, H, t, holes, cell, skin), b.wall(F(W/2, 0, z, -90), W-2*t, H, t, holes, cell, skin)]
    def cornice(W, z, h, out):
        """Moulded band, eight pieces."""
        for i in range(4):
            b.push(Rz(90*i))
            for s in (-1, 1):
                b.chunk('Stone'); o = W/2; q = o+out; x0, x1, X1 = (0, o, q) if s > 0 else (-o, 0, 0)
                a = [(-o if s < 0 else 0, o-.45, z), (o if s > 0 else 0, o-.45, z)]
                lo = lambda e, zz: [((-o-e) if s < 0 else 0, o+e, zz), (0 if s < 0 else o+e, o+e, zz), (0 if s < 0 else o-.45, o-.45, zz), ((-o+.45) if s < 0 else 0, o-.45, zz)]
                b.loft([lo(0, z), lo(out*.5, z+h*.4), lo(out, z+h*.7), lo(out, z+h)], 'stonetrim')
            b.pop()
    door = arch(0, 0, 1.5, 2.6, point=.2)
    p = ring(5.4, 0, 1.0, .75, [rect(0, 0, 1.5, 1.0)], 1.8, 'stonetrim')
    s = ring(4.8, 1.0, 9.0, .5, [arch(0, 0, 1.5, 1.7, point=.2), arch(0, 3.6, .6, 1.7), arch(0, 6.6, .6, 1.7)], 1.65)
    b.leaf(s[0], arch(0, -1.0, 1.5, 2.7, point=.2), 2, depth=.2)
    for w in s:
        b.surround(w, arch(0, 0, 1.5, 1.7, point=.2), .16, .06, 'stonetrim')
        for y in (3.6, 6.6): b.surround(w, arch(0, y, .6, 1.7), .12, .05, 'stonetrim', False); b.lattice(w, arch(0, y, .6, 1.7))
    for w in s[1:]: b.leaf(w, arch(0, -1.0, 1.5, 2.7, point=.2), 1, depth=.2)
    cornice(4.8, 10.0, .5, .32)
    c = ring(4.9, 10.5, 3.4, .5, (), 1.75)
    for w in c:   # clock faces: dial splits with the wall behind it into quarters
        b.push(w['M']); cy = 1.7
        for q in range(4):
            b.chunk('Wood'); a = [math.pi/2*(q+i/6) for i in range(7)]; mid = V((math.cos(a[3]), math.sin(a[3]), 0))
            b.loft([[(0, cy, z)]+[(1.3*math.cos(t), cy+1.3*math.sin(t), z) for t in a] for z in (0.0, .07)], 'white')
            for t0, t1 in zip(a, a[1:]): b.loft([[(R*math.cos(t), cy+R*math.sin(t), z) for R, t in ((1.26, t0), (1.46, t0), (1.46, t1), (1.26, t1))] for z in (0, .14)], 'brass')
            for i in range(3):
                t = math.pi/2*q+math.pi/6*(i+.0 if i else 0); d = V((math.cos(t), math.sin(t), 0)); n = V((-d.y, d.x, 0)); L = .30 if i == 0 else .2
                b.loft([[V((0, cy, z))+d*r+n*k for r, k in ((1.2-L, -.035), (1.2, -.045), (1.2, .045), (1.2-L, .035))] for z in (.06, .085)], 'dark')
        for ang, L, wd in ((150, .72, .06), (32, 1.05, .045)):
            t = math.radians(ang); d = V((math.cos(t), math.sin(t), 0)); n = V((-d.y, d.x, 0)); b.loft([[V((0, cy, z))+d*r+n*k for r, k in ((-.18, -wd), (L*.75, -wd), (L, 0), (L*.75, wd), (-.18, wd))] for z in (.07, .11)], 'dark')
        b.cyl((0, cy, .06), (0, cy, .15), .08, n=12, mat='brass'); b.pop()
    cornice(4.9, 13.9, .45, .35)
    b.wall(flat(0, -2.0, 14.35), 4.0, 4.0, .3, (), 1.9, skin='roof', ends='core', bottom='core')
    bh = arch(0, .5, 2.1, 2.6, point=.2); g = ring(4.4, 14.35, 3.5, .5, [bh], 1.5)
    for w in g: b.surround(w, bh, .14, .05, 'stonetrim', False)
    cornice(4.4, 17.85, .4, .3)
    pr = [(1.95, 18.2), (2.12, 18.7), (2.1, 19.2), (1.86, 19.85), (1.42, 20.45), (.85, 21.0), (.35, 21.45), (.0, 21.8)]
    b.shell(pr, .22, 8, [(0, 3)], skin='tile', a0=0); b.shell(pr, .22, 4, [(3, 7)], skin='tile', sub=6)
    b.lathe([(.2, 0), (.12, .15), (.2, .32), (.06, .5), (.12, .66), (.02, 1.4)], (0, 0, 21.65), (0, 0, 1), 10, 'brass')
    b.wall(flat(0, -1.7, 17.95), 3.4, 3.4, .1, (), 1.8, skin='wood', inner='wood', kind='Wood', ends='wood', bottom='wood')
    b.chunk('Metal'); b.lathe([(.62, 0), (.55, .1), (.42, .45), (.36, .8), (.22, .98), (.05, 1.02)], (0, 0, 16.2), (0, 0, 1), 16, 'brass'); b.cyl((0, 0, 17.2), (0, 0, 17.9), .06, n=8, mat='metal'); b.lathe([(.1, 0), (.12, .12), (.02, .3)], (0, 0, 16.05), (0, 0, 1), 8, 'metal')


# -------------------------------------------------------------- Egyptian market
def stall(b, goods):
    W, D = 3.4, 2.3; b.kind = 'Wood'; P = {}
    for x in (-1, 1):
        for y in (-1, 1): P[x, y] = b.chunk('Wood'); h = 2.45 if y > 0 else 2.95; b.cyl((x*W/2, y*D/2, 0), (x*W/2, y*D/2, h), .055, n=8, mat='wood')
    for y, h in ((1, 2.42), (-1, 2.92)): b.chunk('Wood'); b.cyl((-W/2-.15, y*D/2, h), (W/2+.15, y*D/2, h), .045, n=8, mat='wood')
    n = 10
    for k in range(2):
        b.chunk('Cloth')
        for i in range(k*n//2, (k+1)*n//2):
            x0, x1 = -W/2-.2+(W+.4)*i/n, -W/2-.2+(W+.4)*(i+1)/n; pr = [(-D/2-.12, 2.74), (-D/2-.1, 2.99), (-D*.12, 2.60), (D*.25, 2.46), (D/2+.1, 2.49), (D/2+.32, 2.40), (D/2+.36, 2.14)]
            for (y0, z0), (y1, z1) in zip(pr, pr[1:]): b.loft([[(x, y0, z0), (x, y1, z1), (x, y1-.004, z1-.03), (x, y0-.004, z0-.03)] for x in (x0, x1)], 'clothA' if i % 2 else 'clothB')
    for s in (-1, 1): b.chunk('Wood'); b.box((min(0, s*W*.46), .35, 0), (max(0, s*W*.46), .95, .78), 'wood'); b.box((min(0, s*W*.48), .28, .78), (max(0, s*W*.48), 1.05, .85), 'wood'); [b.box((s*W*.23*k-.03 if k else s*.03-.03, .93, .02), (s*W*.23*k+.03 if k else s*.03+.03, .98, .77), 'wood') for k in (0, 1, 2)]
    goods(b, W)
@asset('Stall_Spices', 512, clothA='B4472E', clothB='EADFC4')
def st1(b):
    def g(b, W):
        for i in range(6): b.chunk('Cloth'); sack(b, -1.32+i*.53, .66, .84, .22, .24, ('spiceR', 'spiceY', 'spiceG')[i % 3])
        for x in (-1.25, -.6, 1.1): b.chunk('Cloth'); sack(b, x, -.35, 0, .33, .55, 'spiceY' if x < 0 else 'spiceR')
    stall(b, g)
@asset('Stall_Fruit', 512, clothA='2F6F73', clothB='EADFC4')
def st2(b):
    def g(b, W):
        for i in range(4):
            x = -1.17+i*.78; b.chunk('Wood'); m = ('fruit', 'spiceY', 'dates', 'spiceG')[i]
            b.box((x-.33, .36, .84), (x+.33, .98, .88), 'wood')
            for y in (.36, .95): b.box((x-.33, y, .86), (x+.33, y+.03, 1.06), 'wood')
            for q in (-.33, .3): b.box((x+q, .38, .86), (x+q+.03, .96, 1.06), 'wood')
            for a in range(4):
                for c in range(4): b.lathe([(.03, 0), (.078, .045), (.078, .10), (.03, .15)], (x-.225+a*.15, .455+c*.14, .96+.05*((a+c) % 2)), (0, 0, 1), 6, m)
    stall(b, g)
@asset('Stall_Pottery', 512, clothA='C98A2B', clothB='7A2F2A')
def st3(b):
    def g(b, W):
        for i in range(5): b.chunk('Ceramic'); s = (.8, 1, .7, .95, .85)[i]; b.lathe([(.09*s, 0), (.19*s, .16*s), (.17*s, .32*s), (.08*s, .44*s), (.12*s, .5*s)], (-1.25+i*.62, .66, .84), (0, 0, 1), 12, 'clay')
        for x in (-1.2, -.3, 1.05): amphora(b, x, -.4, 1 if x < 0 else .8)
        b.chunk('Cloth'); b.box((-.5, -1.19, 1.05), (1.3, -1.15, 2.93), 'rug')
    stall(b, g)
def amphora(b, x, y, s=1.0):
    b.chunk('Ceramic'); b.lathe([(.12*s, 0), (.27*s, .3*s), (.29*s, .52*s), (.2*s, .78*s), (.10*s, .9*s), (.10*s, 1.02*s), (.15*s, 1.08*s)], (x, y, 0), (0, 0, 1), 14, 'clay')
    for d in (-1, 1): b.tube([(x+d*.1*s, y, .98*s), (x+d*.23*s, y, .92*s), (x+d*.2*s, y, .74*s)], .022*s, 6, 'clay')


@asset('Market_Gate', 1024, stone='D9BC86', stone2='C79E62', trim='2F6FA3')
def gate(b):
    b.kind = 'Stone'; H = 7.2; sq = lambda x, w, d, z: [(x-w/2, -d/2, z), (x+w/2, -d/2, z), (x+w/2, d/2, z), (x-w/2, d/2, z)]
    for s in (-1, 1):
        X = s*5.6; k = len(b.groups); b.solid([sq(X, 3.6, 2.2, 0), sq(X-s*.0, 2.9, 1.6, H)], 15, 'stone')
        for i in range(2):   # cavetto cornice
            b.chunk('Stone'); a, c = (X-1.45, X) if i == 0 else (X, X+1.45); lo = lambda e, z: [(a-(e if i == 0 else 0), -.8-e, z), (c+(e if i else 0), -.8-e, z), (c+(e if i else 0), .8+e, z), (a-(e if i == 0 else 0), .8+e, z)]
            b.loft([lo(.07, H-.02), lo(.07, H+.14), lo(.03, H+.16), lo(.10, H+.42), lo(.32, H+.66), lo(.32, H+.8)], 'stonetrim')
        for y in (-1, 1):   # tall flag masts
            b.chunk('Wood'); b.cyl((X+s*.0, y*1.12, 0), (X, y*1.02, 9.6), .09, .05, n=8, mat='wood')
            b.chunk('Cloth'); b.loft([[(X+.05, y*1.02+q, 9.5), (X+1.1, y*1.02+.12+q, 9.35), (X+1.0, y*1.02+q, 9.05), (X+.05, y*1.03+q, 8.8)] for q in (-.012, .012)], 'clothA')
    for i in range(3): b.chunk('Stone'); x0 = -4.35+i*2.9; b.box((x0, -.75, 5.1), (x0+2.9, .75, 6.05), 'stone')
    for i in range(3):
        b.chunk('Stone'); x0 = -4.05+i*2.7; b.loft([[(x0, -.75-e, z), (x0+2.7, -.75-e, z), (x0+2.7, .75+e, z), (x0, .75+e, z)] for e, z in ((.04, 6.05), (.04, 6.15), (.06, 6.35), (.28, 6.55), (.28, 6.68))], 'stonetrim')
    b.chunk('Metal')     # winged sun over the passage
    for y in (-1, 1):
        b.push(T(0, y*.75, 5.58)@Rz(0 if y > 0 else 180)); b.lathe([(.36, -.02), (.36, .08), (.26, .12)], axis=(0, 1, 0), n=20, mat='brass')
        for s in (-1, 1):
            for r in range(3): b.loft([[(s*.3, q, .22-r*.16), (s*(2.3-r*.45), q, .30-r*.2), (s*(2.2-r*.45), q, .16-r*.2), (s*.3, q, .08-r*.16)] for q in (-.02, .07-r*.015)], 'tile' if r % 2 == 0 else 'brass')
        b.pop()


@asset('Market_Arcade', 1024, stone='D9BC86', stone2='C79E62', trim='2F6FA3', clothA='A63A2B', clothB='E8DCC0')
def arcade(b):
    b.kind = 'Stone'; W = 9.0
    for x in (-3.9, -1.3, 1.3, 3.9):
        for y in (-1.5, 1.5):
            b.chunk(); b.lathe([(.46, 0), (.46, .16), (.36, .2), (.37, 1.25)], (x, y, 0), (0, 0, 1), 14, 'stone')
            b.chunk(); b.lathe([(.37, 1.25), (.33, 2.35), (.35, 2.36), (.35, 2.5)], (x, y, 0), (0, 0, 1), 14, 'stone')
            b.chunk(); b.lathe([(.31, 2.5), (.36, 2.65), (.52, 3.0), (.62, 3.08), (.56, 3.12)], (x, y, 0), (0, 0, 1), 14, 'trim'); b.box((x-.36, y-.36, 3.1), (x+.36, y+.36, 3.25), 'stonetrim')
    for y in (-1.5, 1.5):
        for i in range(3): b.chunk(); x0 = -4.4+i*2.6+(0 if i == 0 else .5); x1 = -4.4+(i+1)*2.6+(.5 if i < 2 else 1.0); b.box((x0, y-.33, 3.25), (x1, y+.33, 3.7), 'stone')
    for i in range(6): b.chunk(); x0 = -4.6+i*9.2/6; b.box((x0, -2.0, 3.7), (x0+9.2/6, 0, 3.92), 'stone'); b.chunk(); b.box((x0, 0, 3.7), (x0+9.2/6, 2.0, 3.92), 'stone')
    for i in range(6):
        for y in (-1, 1): b.use(b.groups[-12+i*2+(y > 0)]); x0 = -4.6+i*9.2/6; b.loft([[(x0, y*(2.0+e), z), (x0+9.2/6, y*(2.0+e), z), (x0+9.2/6, y*1.7, z), (x0, y*1.7, z)] for e, z in ((.02, 3.72), (.05, 3.95), (.25, 4.15), (.25, 4.25))], 'stonetrim')


@asset('Obelisk', 512, stone='C98F6B', stone2='C08560')
def obelisk(b):
    b.kind = 'Stone'; q = lambda r, z: [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)]
    for s in (-1, 1): b.chunk(); b.box((min(0, s*1.25), -1.25, 0), (max(0, s*1.25), 1.25, .45), 'stonetrim')
    b.solid([q(.95, .45), q(.95, 1.2)], 3, 'stone', seeds=[(-.5, -.3, .8), (.5, -.4, .85), (0, .6, .8)])
    R = b.rng; b.solid([q(.62, 1.2), q(.42, 8.6), q(.01, 9.5)], 6, 'stone', seeds=[(R.uniform(-.25, .25), R.uniform(-.25, .25), 1.9+i*1.45) for i in range(6)])


@asset('Well', 512, plaster='C9A673', stone='C9AE82', stone2='B08F60')
def well(b):
    b.shell([(1.05, 0), (1.05, .72), (1.14, .74), (1.14, .9)], .3, 8, [(0, 3)], skin='stone', inner='stone', kind='Stone', sub=2, top='stonetrim')
    for s in (-1, 1): b.chunk('Wood'); b.box((s*.98-.07, -.08, .85), (s*.98+.07, .08, 2.5), 'wood')
    b.chunk('Wood'); b.cyl((-1.1, 0, 2.1), (1.1, 0, 2.1), .08, n=10, mat='wood'); b.cyl((-.3, 0, 2.1), (.3, 0, 2.1), .13, n=10, mat='straw'); b.cyl((0, .12, 1.35), (0, .12, 2.1), .018, n=6, mat='straw'); b.lathe([(.14, 0), (.19, .32), (.16, .32)], (0, .12, 1.05), (0, 0, 1), 10, 'wood')
    for s in (-1, 1): b.chunk('Wood'); b.loft([[(-1.35, s*.95, 2.35), (1.35, s*.95, 2.35), (1.35, 0, 2.85), (-1.35, 0, 2.85)], [(-1.35, s*.95, 2.42), (1.35, s*.95, 2.42), (1.35, 0, 2.93), (-1.35, 0, 2.93)]], 'straw')
    for s in (-1, 1): b.chunk('Wood'); b.prism([(-.8, 2.44), (.8, 2.44), (0, 2.86)], s*1.0-.05, s*1.0+.05, 'wood')


# -------------------------------------------------------------- walls, props
@asset('Wall_Straight', 512, plaster='C9A673', trim='C9A673', band=.5)
def wl(b): 
    w = b.wall(F(0, .2, 0, 0), 5.0, 1.9, .4, (), 1.2, inner='plaster'); b.push(w['M'])
    for i in range(5): x = -2+i; b.on(w, x, 1.88); b.loft([[(x-.5, 1.88, .05), (x+.5, 1.88, .05), (x+.5, 1.88, -.45), (x-.5, 1.88, -.45)], [(x-.5, 2.1, -.12), (x+.5, 2.1, -.12), (x+.5, 2.1, -.28), (x-.5, 2.1, -.28)]], 'plaster')
    b.pop()
@asset('Wall_Broken', 512, plaster='C9A673', trim='C9A673', band=.5)
def wb(b): b.wall(F(0, .2, 0, 0), 5.0, 1.9, .4, (), 1.1, inner='plaster', outline=[(-2.5, 0, 'core'), (2.5, 0, 'plaster'), (2.5, .5, 'core'), (1.3, .95, 'core'), (-.6, 1.75, 'core'), (-1.6, 1.95, 'plaster'), (-2.5, 1.95, 'plaster')])
@asset('Sandbags', 512)
def sb(b):
    for r in range(4):
        for i in range(5 if r % 2 == 0 else 4):
            b.chunk('Sand'); x = -1.52+i*.76+(.38 if r % 2 else 0); z = r*.235; e = b.rng.uniform(-.03, .03)
            b.loft([[(x+u*k, e+v*k*(.9 if abs(u) > .3 else 1), z+h) for u, v in ((-.4, -.14), (-.3, -.24), (.3, -.24), (.4, -.14), (.4, .14), (.3, .24), (-.3, .24), (-.4, .14))] for k, h in ((.82, 0), (1, .07), (1, .17), (.8, .245))], 'sack')
@asset('Crates', 512)
def cr(b):
    for x, y, z, s, a in ((-.5, 0, 0, .95, 4), (.55, .1, 0, .85, -9), (-.35, .05, .95, .75, 16)):
        b.push(T(x, y, z)@Rz(a)); h = s/2
        for f in range(2):
            b.chunk('Wood'); sg = -1 if f else 1
            b.box((-h+.02, min(0, sg*(h-.02)), .02), (h-.02, max(0, sg*(h-.02)), s-.02), 'wood')
            for e in (-1, 1): b.box((e*h-.05*(e > 0)-.0, min(sg*h, sg*(h-.09)), 0), (e*h+.05*(e < 0), max(sg*h, sg*(h-.09)), s), 'wood')
            for z0 in (0, s-.1): b.box((-h, min(sg*h, sg*(h-.04)), z0), (h, max(sg*h, sg*(h-.04)), z0+.1), 'wood')
        b.pop()
@asset('Amphorae', 512)
def am(b):
    for x, y, s in ((-.45, 0, 1.1), (.2, .25, .95), (.55, -.3, .8), (-.1, -.5, .7)): amphora(b, x, y, s)
@asset('Cart', 512, clothA='2F6F73')
def cart(b):
    b.chunk('Wood'); b.cyl((-.95, -.1, .55), (.95, -.1, .55), .06, n=8, mat='wood'); b.box((-.62, -1.15, .6), (0, 1.1, .7), 'wood'); b.box((-.1, -1.1, .55), (.0, 1.1, .62), 'wood')
    b.chunk('Wood'); b.box((0, -1.15, .6), (.62, 1.1, .7), 'wood')
    for s in (-1, 1):
        b.chunk('Wood'); x = s*.85; b.push(T(x, -.1, .55)); b.ring(.44, .55, .045, 20, 'wood'); b.lathe([(.1, -.1), (.1, .1)], axis=(1, 0, 0), n=10, mat='wood')
        for i in range(8): b.push(Rx(45*i)); b.box((-.025, -.025, .08), (.025, .025, .46), 'wood'); b.pop()
        b.pop(); b.chunk('Wood'); [b.box((s*.6-.02, -1.12, z), (s*.6+.02, 1.08, z+.13), 'wood') for z in (.7, .88)]; [b.box((s*.6-.035, y-.03, .68), (s*.6+.035, y+.03, 1.05), 'wood') for y in (-1, 0, 1)]
        b.chunk('Wood'); b.tube([(s*.42, .9, .62), (s*.38, 2.5, .28), (s*.38, 2.7, 0.02)], .04, 8, 'wood')
    b.chunk('Cloth'); b.lathe([(.2, -.8), (.26, -.75), (.26, .75), (.2, .8)], (-.3, -.1, .94), (0, 1, 0), 12, 'rug'); b.chunk('Cloth'); b.lathe([(.2, -.7), (.25, -.65), (.25, .65), (.2, .7)], (.27, -.1, .94), (0, 1, 0), 12, 'clothA')
@asset('Rock_Large', 512)
def rk(b):
    R = b.rng; b.solid([[(r*1.0*math.cos(2*math.pi*i/9)*1.5*q[i], r*math.sin(2*math.pi*i/9)*1.15*q[i], z) for i in range(9)] for q in [[1+.12*math.sin(i*2.3) for i in range(9)]] for r, z in ((1.55, 0), (1.62, .6), (1.2, 1.7), (.55, 2.5))], 6, 'rock', 'Stone', core='rock')
    for x, y, s, a in ((1.75, .75, .62, 20), (-1.5, -1.0, .5, 70)):
        b.push(T(x, y, 0)@Rz(a)); b.solid([[(k*s*math.cos(2*math.pi*i/7)*(1.5+.3*math.sin(i*1.9)), k*s*math.sin(2*math.pi*i/7)*(1.2+.25*math.cos(i*2.7)), z*s) for i in range(7)] for k, z in ((1, 0), (1.05, .7), (.6, 1.8))], 2, 'rock', 'Stone', core='rock'); b.pop()


# -------------------------------------------------------------- palms
def palm(b, x0, y0, H, lean, az, nf=20, L=3.5):
    ax = V((math.cos(az), math.sin(az), 0)); c = lambda t: V((x0, y0, 0))+ax*lean*t*t+V((0, 0, H*t)); n = max(5, round(H/.95)); rr = lambda t: .25-.10*t+.12*max(0, .12-t)*4
    for i in range(n):
        b.chunk('Palm')
        for j in range(3):
            t0, t1 = (i+j/3)/n, (i+(j+1)/3)/n; p, q = c(t0), c(t1); b.lathe([(rr(t0)*.9, 0), (rr(t0)*1.13, (q-p).length*.8), (rr(t1)*.92, (q-p).length)], p, q-p, 9, 'trunk')
    top = c(1); b.chunk('Palm'); hub = b.groups[b.cur]; b.lathe([(.16, -.1), (.26, .1), (.2, .35), (.04, .55)], top, (0, 0, 1), 9, 'trunk')
    for i in range(3): a = az+2.1*i; d = V((math.cos(a), math.sin(a), 0)); b.tube([top+d*.1, top+d*.42-V((0, 0, .1))], .025, 6, 'straw'); b.lathe([(.04, 0), (.15, -.15), (.13, -.42), (.03, -.6)], top+d*.45-V((0, 0, .02)), (0, 0, 1), 7, 'dates')
    for k in range(5):
        b.chunk('Leaf')
        for i in range(nf//5):
            m = i*5+k; a = m*2.39996+b.rng.uniform(-.15, .15); up = .95-1.25*(m/nf); d = V((math.cos(a), math.sin(a), 0)); side = V((-d.y, d.x, 0)); l = L*b.rng.uniform(.88, 1.08); N = 9
            pt = lambda s: top+V((0, 0, .22))+d*(l*s*(.35+.65*math.cos(up*.8)*1.0))+V((0, 0, l*(math.sin(up)*s*.85-.62*s*s)))
            for j in range(N):
                s, s2 = .04+.94*j/N, .04+.94*(j+1)/N; p, q = pt(s), pt(s2); r = .035*(1-s)+.008; b.loft([[p-side*r, p+side*r, p-V((0, 0, r))], [q-side*r*.8, q+side*r*.8, q-V((0, 0, r*.8))]], 'straw' if j < 2 else 'leaf')
                if j < 1: continue
                for sg in (-1, 1):
                    for h in (0, .5):
                        w = s+(s2-s)*h; o = pt(w); f = (pt(min(1, w+.05))-o).normalized(); ll = (.75*math.sin(math.pi*min(.93, w*.85+.14)))*L/2.7; tip = o+side*sg*ll*.82+f*ll*.55-V((0, 0, ll*.38)); e = f*.052
                        b.mesh([o-e, o+e, o+V((0, 0, .02)), tip], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'leaf')
@asset('Palm_Tall', 512)
def p1(b): palm(b, 0, 0, 7.4, 1.5, .5)
@asset('Palm_Short', 512)
def p2(b): palm(b, 0, 0, 4.0, .5, 2.4, 20, 3.0)
@asset('Palm_Twin', 512)
def p3(b): palm(b, -.3, 0, 6.2, 1.7, 3.0); palm(b, .35, .1, 5.0, 1.6, -.3, 15, 3.0)
@asset('Bush_Dry', 512)
def bu(b):
    for k in range(3):
        b.chunk('Leaf')
        for i in range(16):
            a = b.rng.uniform(0, 6.28); e = b.rng.uniform(.35, 1.35); l = b.rng.uniform(.5, 1.0); o = V((math.cos(k*2.1)*.22, math.sin(k*2.1)*.22, -.02)); d = V((math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))); s = V((-math.sin(a), math.cos(a), 0))*.035
            m = o+d*l*.6; b.mesh([o-s*.5, o+s*.5, o+V((0, 0, .02)), o+d*l], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'straw' if i % 4 == 0 else 'leaf')
            for g in (-1, 1): t = m+(d+s*14*g).normalized()*l*.35; b.mesh([m-d*.04, m+d*.04, m+V((0, 0, .02)), t], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'leaf')
@asset('Rubble', 512, leaveBehind=True)
def rub(b):
    """Low heap to leave where a building collapsed. Tanks can drive over it."""
    b.chunk('Adobe'); R = b.rng
    b.lathe([(2.3, -.05), (1.7, .16), (.9, .34), (.02, .42)], (0, 0, 0), (0, 0, 1), 14, 'rock')
    for i in range(34):
        r = 2.2*math.sqrt(R.random()); a = R.uniform(0, 6.28); s = R.uniform(.14, .42); b.push(T(r*math.cos(a), r*math.sin(a), .36*(1-r/2.5))@Rz(R.uniform(0, 90))@Rx(R.uniform(-35, 35))); q = lambda k, z: [(-s*k, -s*.6*k, z), (s*k*.9, -s*.7*k, z), (s*k, s*.6*k, z), (-s*k*.8, s*.7*k, z)]
        b.loft([q(1, -s*.35), q(.85, s*.35)], ('plaster', 'plaster', 'rock')[i % 3]); b.pop()
    for i in range(4): a = i*1.7; b.cyl((math.cos(a)*1.6, math.sin(a)*1.4, .1), (math.cos(a+2.2)*.7, math.sin(a+2.2)*.8, .55), .06, n=7, mat='wood')


# -------------------------------------------------------------- training targets. loose = pieces fly off one by one instead of toppling as a block
def crate(b, x, y, z, s, a=0, brace=0):
    """One whole crate = one chunk."""
    b.chunk('Crate'); h = s/2; e = s*.1; i = h-.025; b.push(T(x, y, z)@Rz(a)); b.box((-i, -i, .025), (i, i, s-.025), 'wood')
    for sx in (-1, 1):
        for sy in (-1, 1): b.box((min(sx*h, sx*(h-e)), min(sy*h, sy*(h-e)), 0), (max(sx*h, sx*(h-e)), max(sy*h, sy*(h-e)), s), 'wood')
    for k in range(4):
        b.push(Rz(90*k)); o = h-.004
        for z0 in (.004, s-e-.004): b.box((-h+e, i-.02, z0), (h-e, o, z0+e), 'wood')
        if (k+brace) % 2 == 0:
            d = V((s-2*e, 0, s-2*e)); n = V((-d.z, 0, d.x)).normalized()*e*.42; p, q = V((-h+e, 0, e)), V((h-e, 0, s-e)); b.loft([[v+V((0, yy, 0)) for v in (p-n, q-n, q+n, p+n)] for yy in (i-.02, o-.012)], 'wood')
        b.pop()
    b.pop()
@asset('CrateStack_Small', 512, loose=True)
def cs1(b):
    for c in ((-.55, .1, 0, 1.0, 3, 0), (.52, -.05, 0, .95, -7, 1), (0, -1.0, 0, .85, 14, 0), (-.05, .05, 1.0, .9, 9, 1)): crate(b, *c)
@asset('CrateStack_Pyramid', 512, loose=True)
def cs2(b):
    R = b.rng
    for r in range(4):
        for i in range(4-r): crate(b, (i-(3-r)/2)*1.03, R.uniform(-.05, .05), r*.95, .95, R.uniform(-3, 3), i+r)
@asset('CrateStack_Tall', 512, loose=True)
def cs3(b):
    R = b.rng
    for r in range(4):
        for i, (x, y) in enumerate(((-.5, -.5), (.5, -.5), (-.5, .5), (.5, .5))):
            if r < 3 or i in (0, 3): crate(b, x*1.06+R.uniform(-.02, .02), y*1.06+R.uniform(-.02, .02), r*.95, .95, R.uniform(-3, 3), i+r)
    crate(b, 0.02, 0, 3.8, .8, 22)
@asset('Splinters', 512, loose=True, effect=True)
def spl(b):
    """Planks that replace a crate on a direct hit."""
    R = b.rng
    for i in range(8):
        b.chunk('Wood'); l = R.uniform(.3, .48); w = R.uniform(.05, .09); b.push(T((i % 2-.5)*.45, (i//2 % 2-.5)*.45, .12+(i//4)*.42)@Rz(R.uniform(0, 180))@Ry(R.uniform(-30, 30)))
        b.loft([[(-l+R.uniform(0, .12), -w, z), (l-R.uniform(0, .05), -w, z), (l+R.uniform(0, .14), w*.2, z), (l-.06, w, z), (-l-.05, w*.8, z)] for z in (-.018, .018)], 'wood'); b.pop()


def tuft(b, p, d, n=9, l=.2, sp=.5):
    d = V(d).normalized(); u = d.orthogonal().normalized(); w = d.cross(u)
    for i in range(n):
        a = 2.4*i; r = sp*math.sqrt((i+.5)/n); t = (d+(u*math.cos(a)+w*math.sin(a))*r).normalized(); s = t.cross(V((.3, .5, .8))).normalized()*.018; o = V(p)-t*.03; k = t.cross(s).normalized()*.03
        b.mesh([o-s, o+s, o+k, o+t*l*b.rng.uniform(.75, 1.2)], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'straw')
def scarecrow(b, hat, coat, board):
    b.kind = 'Straw'; flat_ = lambda k: Matrix.Diagonal((1, k, 1, 1))
    b.chunk('Wood'); b.cyl((0, 0, -.05), (0, 0, .75), .055, .05, n=8, mat='wood')
    for s in (-1, 1): b.box((min(s*.03, s*.3), -.035, .0), (max(s*.03, s*.3), .035, .08), 'wood')
    b.chunk(); b.cyl((0, 0, .75), (0, 0, 1.62), .05, .045, n=8, mat='wood')          # torso
    b.push(flat_(.66)); b.lathe([(.27, .72), (.30, .9), (.245, 1.05), (.30, 1.32), (.24, 1.48), (.09, 1.55)], n=14, axis=(0, 0, 1), mat=coat); b.lathe([(.262, 1.0), (.262, 1.07)], n=14, axis=(0, 0, 1), mat='rug' if coat == 'clothA' else 'dark'); b.pop()
    for i in range(12):   # ragged hem
        a = 2*math.pi*i/12; c, s = math.cos(a), math.sin(a); c2, s2 = math.cos(a+.5), math.sin(a+.5); m = V((math.cos(a+.25)*.3, math.sin(a+.25)*.2, .55+.07*(i % 3))); o = V((c*.275, s*.181, .75)); q = V((c2*.275, s2*.181, .75)); b.mesh([o, q, (o+q)/2*V((.93, .93, 1)).x+V((0, 0, .02)), m], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], coat)
    tuft(b, (0, 0, .74), (0, 0, -1), 14, .24, .9)
    for s in (-1, 1):
        b.chunk(); b.cyl((s*.05, 0, 1.38), (s*.98, 0, 1.36), .032, n=7, mat='wood'); b.lathe([(.13, 0), (.115, .3), (.13, .58), (.10, .6)], (s*.2, 0, 1.38), (s, 0, -.03), 10, coat); tuft(b, (s*.8, 0, 1.36), (s, 0, -.1), 11, .22, .55)
    b.chunk(); b.lathe([(.07, 0), (.10, .04), (.155, .14), (.165, .24), (.12, .35), (.03, .39)], (0, 0, 1.56), (0, 0, 1), 14, 'sack'); tuft(b, (0, 0, 1.57), (0, .2, -1), 10, .13, 1.3)
    for s in (-1, 1): b.push(frame((s*.06, .15, 1.80), (s*.35, 1, 0))); [b.box((-.032, -.008, -.01), (.032, .008, .014), 'dark') if not r else (b.push(Rz(90)), b.box((-.032, -.008, -.01), (.032, .008, .014), 'dark'), b.pop()) for r in (0, 1)]; b.pop()
    for i in range(5): x = -.07+i*.035; b.push(frame((x, math.sqrt(.155**2-x*x), 1.69+abs(i-2)*.012), (x*5, 1, 0))); b.box((-.012, -.022, -.01), (.012, .022, .012), 'dark'); b.pop()
    b.chunk('Straw' if hat == 'straw' else 'Metal')
    if hat == 'straw': b.lathe([(.36, .0), (.37, .015), (.16, .05), (.14, .2), (.09, .25), (.01, .26)], (0, -.01, 1.86), (0, -.06, 1), 16, 'straw'); b.lathe([(.158, .055), (.153, .1)], (0, -.01, 1.86), (0, -.06, 1), 16, 'clothA')
    else: b.lathe([(.30, .0), (.30, .015), (.19, .06), (.17, .13), (.10, .19), (.01, .205)], (0, 0, 1.84), (0, .05, 1), 18, 'metal')
    if board:
        b.chunk('Wood'); b.push(frame((0, .235, 1.16), (0, 1, 0)))
        for i in range(4): b.box((-.36+i*.18+.004, -.36, -.02), (-.18+i*.18-.004, .36, .012), 'wood')
        for y in (-.24, .24): b.box((-.36, y-.035, -.045), (.36, y+.035, -.015), 'wood')
        for r, m, z in ((.33, 'white', .018), (.24, 'clothA', .024), (.155, 'white', .030), (.075, 'clothA', .036)): b.lathe([(r, 0), (r, z)], (0, 0, 0), (0, 0, 1), 24, m)
        b.pop()
@asset('Scarecrow', 512, loose=True, clothA='A33B2C')
def sc1(b): scarecrow(b, 'straw', 'clothA', False)
@asset('Scarecrow_Target', 512, loose=True, clothA='B5281E', clothB='6B6142')
def sc2(b): scarecrow(b, 'helmet', 'clothB', True)
