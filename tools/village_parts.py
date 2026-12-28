"""French village assets, WW1 era. Origin: ground centre, front = +Y, metres. Each chunk() is one breakable piece."""
import bpy, os
from env_lib import *
from env_parts import crate, tuft

ASSETS = {}
def asset(name, tex=512, **p):
    def d(fn): ASSETS[name] = dict(name=name, tex=tex, build=fn, theme='village', **p); return fn
    return d
FONT = '/usr/share/fonts/liberation/LiberationSerif-Bold.ttf'
STONE = dict(stone='D3C7A8', stone2='BDAF8C')


# -------------------------------------------------------------- walls: openings, trim, timber
def win(x, y, w=.95, h=1.35, **k): return dict(k='win', x=x, y=y, w=w, h=h, **k)
def door(x, w=1.1, h=2.2, **k): return dict(k='door', x=x, y=0, w=w, h=h, **k)
def hole(o): return arch(o['x'], o['y'], o['w'], o['h'], 5, o.get('point', 0)) if o.get('arch') else rect(o['x'], o['y'], o['w'], o['h'])
def holes(L): return [hole(o) for o in L]

def band(b, w, poly, out=.04, mat='stonetrim', back=-.01):
    """Convex shape lying on a wall. It is cut along the wall's cracks, so it breaks with the wall."""
    b.push(w['M']); P = [(x, y, 's') for x, y in poly]
    for g, ps in w['chunks']:
        b.use(g)
        for p in ps:
            q = P
            for n, d in edges(p):
                q = q and clip(q, n, d, 's')
            if q: b.loft([[(x, y, z) for x, y, _ in q] for z in (back, out)], mat)
    b.pop()
def strip(b, w, p, q, wd=.16, out=.035, mat='timber'):
    d = (V((*q, 0))-V((*p, 0))).normalized()*wd/2; n = V((-d.y, d.x, 0)); p, q = V((*p, 0)), V((*q, 0))
    band(b, w, [(v.x, v.y) for v in (p-n, q-n, q+n, p+n)], out, mat)
def bar(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def quoins(b, w, W, H, mat='stonetrim', h=.38, y0=0):
    for s in (-1, 1):
        for i in range(int((H-y0)/h)):
            l = .48 if i % 2 else .3; a, c = sorted((s*W/2, s*(W/2-l))); band(b, w, bar(a, y0+i*h+.01, c, y0+(i+1)*h-.01), .035, mat)

def casement(b, w, h, nx=2, ny=3, mat='white', glass='glass', dep=.14):
    """Glazed window: one breakable piece."""
    P = [(x, y, 's') for x, y in h]; x0, x1, y0, y1 = min(p[0] for p in h), max(p[0] for p in h), min(p[1] for p in h), max(p[1] for p in h)
    b.push(w['M']); b.chunk('Wood'); b.loft([[(x, y, z) for x, y in h] for z in (-dep-.03, -dep)], glass)
    for ax, lo, hi, n in ((0, x0, x1, nx), (1, y0, y1, ny)):
        for i in range(n+1):
            c = lo+(hi-lo)*i/n; r = .055 if i in (0, n) else (.035 if ax == 0 and i*2 == n else .018); N = [0, 0]; N[ax] = 1
            p = clip(clip(P, N, min(hi, c+r), 's'), [-v for v in N], -max(lo, c-r), 's')
            if p: b.loft([[(x, y, z) for x, y, _ in p] for z in (-dep-.01, -dep+(.045 if r > .02 else .025))], mat)
    b.pop(); return b.groups[b.cur]
def shutters(b, w, o):
    b.push(w['M']); W, H = o['w']/2, o['h']
    for s in (-1, 1):
        x = o['x']+s*(o['w']/2+.06+W/2); y = o['y']; b.on(w, o['x']+s*(o['w']/2+.1), y+H/2); b.box((x-W/2, y, .03), (x+W/2, y+H, .062), 'paintwood')
        for t in (.12, .5, .88): b.box((x-W/2+.03, y+H*t-.045, .06), (x+W/2-.03, y+H*t+.045, .085), 'paintwood')
        for e in (-1, 1): b.box((x+e*(W/2-.03)-.03, y, .06), (x+e*(W/2-.03)+.03, y+H, .08), 'paintwood')
    b.pop()
def blooms(b, x0, x1, y, z, up=(0, 1, 0), n=8, r=.09):
    """Geraniums: small leafy and red knobs in a row."""
    R = b.rng
    for i in range(n):
        x = x0+(x1-x0)*(i+.5)/n; q = V((x+R.uniform(-.03, .03), y, z+R.uniform(-.05, .05))); b.lathe([(r*.5, -.03), (r*1.1, r*.6), (r*.5, r*1.4)], q, up, 5, 'foliage'); b.lathe([(r*.3, 0), (r*.75, r*.45), (r*.2, r)], q+V(up)*r*(.9+R.random()*.6), up, 5, 'flower' if i % 4 else 'flowerB')
def dress(b, w, L, sur='stonetrim', wd=.13):
    for o in L:
        h = hole(o); x, y, W, H = o['x'], o['y'], o['w'], o['h']; a, c = x-W/2, x+W/2; dr = o['k'] == 'door'
        if o.get('arch'):
            b.surround(w, h, wd, .05, sur, dr)
            if not dr: band(b, w, bar(a-.16, y-.11, c+.16, y), .09, sur)
        elif sur:
            band(b, w, bar(a-wd-.04, y+H, c+wd+.04, y+H+.2), .05, sur)
            for e, f in ((a-wd, a), (c, c+wd)): band(b, w, bar(e, y, f, y+H), .04, sur)
            if not dr: band(b, w, bar(a-.17, y-.11, c+.17, y), .09, sur)
        if dr: b.leaf(w, h, o.get('parts', 1), o.get('mat', 'paintwood'), .14)
        elif o.get('bare'): continue
        else:
            casement(b, w, h, o.get('nx', 2), o.get('ny', 3), o.get('mat', 'white'), o.get('glass', 'glass'))
            if o.get('box'): b.push(w['M']); b.box((a-.02, y-.02, .03), (c+.02, y+.17, .24), 'timber'); blooms(b, a, c, y+.17, .14); b.pop()
        if o.get('shut'): shutters(b, w, o)
def colombage(b, w, x0, x1, y0, y1, bays, mid=.5, brace=(0, -1), wd=.17):
    """Exposed timber frame: sills, posts, rails and corner braces."""
    bw = (x1-x0)/bays; ym = y0+(y1-y0)*mid; e = wd/2; dx = [x0+e+(x1-x0-wd)*i/bays for i in range(bays+1)]
    for i in brace:
        i %= bays; a, c = dx[i], dx[i+1]; a, c = (a, c) if i < bays/2 else (c, a); strip(b, w, (c, y0), (a, ym), wd*.8, .03); strip(b, w, (a, ym), (c, y1), wd*.8, .03) if bays > 3 else None
    for y in (y0+e, ym, y1-e): band(b, w, bar(x0, y-e, x1, y+e), .042, 'timber')
    for x in dx: band(b, w, bar(x-e, y0, x+e, y1), .038, 'timber')


# -------------------------------------------------------------- roofs
def plane(b, pts, t=.18, kind='Roof', skin='rooftile', cell=1.6, inner='boardIn', edge='timber', core='core'):
    """Fractured roof slab. pts: planar convex outline seen from outside, counter-clockwise, first edge = eave."""
    p = [V(q) for q in pts]; n = (p[1]-p[0]).cross(p[2]-p[0]).normalized(); M = frame((p[0]+p[1])/2, n); I = M.inverted(); q = [(I@v).to_2d() for v in p]
    W = max(v.x for v in q)-min(v.x for v in q); H = max(v.y for v in q); return b.wall(M, W, H, t, (), cell, skin, inner, kind, outline=[(v.x, v.y, edge if i == 0 else core) for i, v in enumerate(q)])
def caps(b, w, p, q, r=.13, step=.5, mat='rooftile'):
    """Ridge or hip tiles, each held by the roof piece below it."""
    p, q = V(p), V(q); n = max(1, round((q-p).length/step)); I = w['M'].inverted()
    for i in range(n):
        a, c = p.lerp(q, i/n), p.lerp(q, (i+1)/n); m = I@((a+c)/2); b.on(w, m.x, m.y); b.cyl(a, c+(c-a)*.06, r*1.06, r*.94, 7, mat)
def hiproof(b, W, D, z, zr, ov=.35, t=.18, skin='rooftile', ridge=None, cell=1.7, cap=.13, kind='Roof'):
    """Four slopes. z = eave height of the outer edge, ridge along X."""
    x, y = W/2+ov, D/2+ov; k = max(0, x-y) if ridge is None else ridge/2; A = [(x, y, z), (-x, y, z), (-x, -y, z), (x, -y, z)]; r, l = (k, 0, zr), (-k, 0, zr)
    q = [plane(b, ([A[0], A[1], l, r] if k > .01 else [A[0], A[1], r])[::1], t, kind, skin, cell), plane(b, [A[1], A[2], l], t, kind, skin, cell), plane(b, [A[2], A[3], r, l] if k > .01 else [A[2], A[3], r], t, kind, skin, cell), plane(b, [A[3], A[0], r], t, kind, skin, cell)]
    if cap:
        for i, e in enumerate((r, l, l, r)): caps(b, q[0 if i < 2 else 2], V(A[i])+V((0, 0, .0)), V(e), cap, mat=skin)
        if k > .01: caps(b, q[0], V(l), V(r), cap*1.1, mat=skin)
    return q
def eave_z(H, over, slope, t, tw): return H-(over+tw/2)*slope+t*.5*math.sqrt(1+slope*slope)
def body(b, W, D, H, t, z=0, f=(), k=(), l=(), r=(), skin='plaster', inner='plasterIn', kind='Brick', cell=1.5, gable=None):
    """Four walls. gable = (height where the slope starts, ridge height) for the side walls."""
    d = D/2-t; o = [(-d, 0, 'core'), (d, 0, 'core'), (d, gable[0], skin), (0, gable[1], skin), (-d, gable[0], skin)] if gable else None; hh = gable[1] if gable else H
    w = dict(f=b.wall(F(0, D/2, z, 0), W, H, t, holes(f), cell, skin, inner, kind), b=b.wall(F(0, -D/2, z, 180), W, H, t, holes(k), cell, skin, inner, kind),
             l=b.wall(F(-W/2, 0, z, 90), 2*d, hh, t, holes(l), cell, skin, inner, kind, outline=o), r=b.wall(F(W/2, 0, z, -90), 2*d, hh, t, holes(r), cell, skin, inner, kind, outline=o))
    return w
def floor(b, W, D, t, z, cell=2.2): return b.wall(flat(0, -(D-2*t)/2, z), W-2*t+.02, D-2*t+.02, .2, (), cell, skin='boardIn', inner='boardIn', kind='Wood', ends='core', bottom='core')
def gabled(b, W, D, H, pitch, t=.34, z=0, roof='rooftile', ov=.4, gov=.3, rt=.18, rcell=1.6, **kw):
    """Walls plus a pitched roof with its ridge along X."""
    a = math.radians(pitch); tan, c, s = math.tan(a), math.cos(a), math.sin(a); ym = D/2-t/2; zr = H+ym*tan
    w = body(b, W, D, H, t, z, gable=(H+t/2*tan+.05, zr+.05), **kw); w['roof'] = []; w['ridge'] = z+zr
    for g in (0, 180):
        b.push(T(0, 0, z)@Rz(g)); n = V((0, s, c)); u = V((0, -c, s)); lo = V((0, ym, H))-u*((ov+t/2)/c)+n*rt; L = (ym+ov+t/2)/c+rt/2*s/c; X = V((W/2+gov, 0, 0))
        r = plane(b, [lo+X, lo-X, lo-X+u*L, lo+X+u*L], rt, 'Roof', roof, rcell); w['roof'].append(r)
        b.push(r['M'])
        for i in range(int(W/.75)): x = -W/2+W*(i+.5)/int(W/.75); b.on(r, x, .2); b.box((x-.05, .06, -rt-.12), (x+.05, .75, -rt+.02), 'timber')
        for e in (-1, 1): b.pop(); band(b, r, bar(*((-W/2-gov-.03, 0, -W/2-gov+.09, L) if e < 0 else (W/2+gov-.09, 0, W/2+gov+.03, L))), .03, 'timber', -rt-.06); b.push(r['M'])
        b.pop()
        if g == 0: top = (lo+u*L); caps(b, r, V((-W/2-gov, 0, top.z-.02)), V((W/2+gov, 0, top.z-.02)), .15, mat=roof)
        b.pop()
    return w
def chimney(b, x, y, z0, z1, w=.75, d=.55, mat='brick', pots=2):
    q = lambda e, z: [(x-w/2-e, y-d/2-e, z), (x+w/2+e, y-d/2-e, z), (x+w/2+e, y+d/2+e, z), (x-w/2-e, y+d/2+e, z)]; m = (z0+z1)/2
    b.chunk('Brick'); b.loft([q(0, z0), q(0, m)], mat); b.chunk('Brick'); b.loft([q(0, m), q(0, z1-.25)], mat); b.loft([q(.06, z1-.25), q(.06, z1-.1), q(0, z1)], 'stonetrim')
    for i in range(pots): b.lathe([(.10, 0), (.08, .28), (.10, .34)], (x+(i-(pots-1)/2)*w*.45, y, z1-.02), (0, 0, 1), 8, 'clay')
def dormer(b, x, yf, z0, yb, w=1.1, h=1.15, roof='rooftile', side='boards', pk=.55):
    """Roof window. yf = its face, yb = where its back meets the roof slope."""
    b.chunk('Wood'); b.box((x-w/2, yb, z0), (x+w/2, yf, z0+h), side); b.prism_y = None
    b.loft([[(x-w/2, y, z0+h), (x+w/2, y, z0+h), (x, y, z0+h+pk)] for y in (yb, yf)], side); W = dict(M=F(x, yf+.13, z0, 0), chunks=[])
    b.box((x-w/2-.04, yf, z0-.08), (x+w/2+.04, yf+.12, z0+.02), 'stonetrim')
    b.push(F(x, yf, z0, 0)); a, y0, y1 = w/2-.14, .1, h-.04; b.box((-w/2, .02, -.02), (w/2, h, .015), 'white'); b.box((-a, y0, 0), (a, y1, .022), 'glass'); b.box((-.025, y0, .01), (.025, y1, .045), 'white')
    for i in (1, 2): b.box((-a, y0+(y1-y0)*i/3-.012, .01), (a, y0+(y1-y0)*i/3+.012, .035), 'white')
    b.pop()
    for s in (-1, 1): b.loft([[(x+s*(w/2+.16), y, z0+h-.16*pk*2/w-.02), (x, y, z0+h+pk), (x, y, z0+h+pk+.11), (x+s*(w/2+.16), y, z0+h-.16*pk*2/w+.08)] for y in (yb-.1, yf+.2)], roof)


# -------------------------------------------------------------- lettering, flags, plants
def text(b, M, s, size, mat='white', depth=.03, width=None):
    """Raised letters, centred on the frame's origin."""
    cu = bpy.data.curves.new('txt', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2; cu.space_character = 1.08
    if os.path.exists(FONT): cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new('txt', cu); me = o.to_mesh(); vs = [v.co.copy() for v in me.vertices]; k = min(1, width/(max(v.x for v in vs)-min(v.x for v in vs))) if width else 1; me.calc_loop_triangles(); ed = {}; b.push(M)
    for t in me.loop_triangles:
        q = [V((vs[i].x*k, vs[i].y*k, depth)) for i in t.vertices]; b.face(q, mat, (0, 0, 1)); c = (q[0]+q[1]+q[2])/3
        for i in range(3): e = tuple(sorted((t.vertices[i], t.vertices[(i+1) % 3]))); ed.setdefault(e, []).append((q[i], q[(i+1) % 3], c))
    for L in ed.values():      # outline edges get a side wall
        if len(L) == 1: p, q, c = L[0]; n = V(((q-p).y, -(q-p).x, 0)); n = -n if n.dot(c-p) > 0 else n; lo = V((0, 0, depth)); b.face([p, q, q-lo, p-lo], mat, n)
    b.pop(); o.to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
def tricolore(b, base, tip, w=1.5, h=1.0, a=0):
    """French flag on its pole; the wave is modelled."""
    base, tip = V(base), V(tip); b.chunk('Wood'); b.cyl(base, tip, .035, .025, 7, 'wood'); b.lathe([(.05, 0), (.06, .06), (.01, .14)], tip, tip-base, 7, 'brass'); b.chunk('Cloth'); d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0)); u = (tip-base).normalized(); n = 9
    pt = lambda i, v: tip-u*(.05+v*h)+d*(w*i/n+.02)+s*(.10*math.sin(i*1.15+v*.8)*i/n)-V((0, 0, .16*(i/n)**1.5))
    for i in range(n): b.loft([[pt(i, 0), pt(i+1, 0), pt(i+1, 1), pt(i, 1)], [p+s*.018 for p in (pt(i, 0), pt(i+1, 0), pt(i+1, 1), pt(i, 1))]], ('flag', 'white', 'flower')[i//3])
def blob(b, c, r, mat='foliage', sc=(1, 1, 1), leaves=40, box=False, ll=.3, fine=False, mat2=None):
    """Leafy clump: a lumpy core with small leaves standing off it."""
    t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=3 if fine else 2, radius=1); R = b.rng; ph = [R.uniform(0, 6) for _ in range(3)]; P = []
    for v in t.verts:
        q = v.co.copy()
        if box: q = V([math.copysign(abs(x)**.45, x) for x in q])
        q *= 1+.13*math.sin(q.x*4+ph[0])*math.sin(q.y*4+ph[1])+.09*math.sin(q.z*5+ph[2]); P.append(V(c)+V([q[i]*r*sc[i] for i in range(3)]))
    b.mesh(P, [[v.index for v in f.verts] for f in t.faces], mat); F_ = [[v.index for v in f.verts] for f in t.faces]; t.free()
    for i in range(leaves):
        f = R.choice(F_); m = sum((P[j] for j in f), V())/3; n = (m-V(c)).normalized(); s = n.cross(V((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1)))).normalized(); l = ll*R.uniform(.7, 1.2); d = (n*.55+s*.8).normalized(); e = d.cross(n).normalized()*l*.3; o = m-n*.03
        b.mesh([o, o+d*l*.5+e, o+d*l*.5-e, o+d*l+V((0, 0, -.04)), o+d*l*.5+n*.03], [(0, 1, 4), (1, 3, 4), (3, 2, 4), (2, 0, 4), (0, 2, 3, 1)], (mat2 or mat) if i % 3 == 0 else mat)
def trunk(b, p, q, r0, r1, n=4, mat='bark', bend=.0, kind='Palm', sides=9):
    p, q = V(p), V(q); s = V((bend, bend*.6, 0)); c = lambda t: p.lerp(q, t)+s*math.sin(t*math.pi)
    for i in range(n): b.chunk(kind); a, d = i/n, (i+1)/n; m = (a+d)/2; b.loft([[c(t)+V((math.cos(2*math.pi*k/sides), math.sin(2*math.pi*k/sides), 0))*(r0+(r1-r0)*t+(.10*r0/.25 if t == 0 else 0))*(1+.07*math.sin(k*2.6+t*3)) for k in range(sides)] for t in (a, m, d)], mat)


# ============================================================== houses
@asset('Cottage', 1024, plaster='DDD0B2', brick='A65A40', stone='C9BC9C', paintwood='4F7C8A', rooftile='A9563A')
def cottage(b):
    """Single-storey farm cottage: render on a brick base, steep tiled roof."""
    W, D, H = 8.0, 5.8, 2.75; f = [door(-.3), win(-2.6, .95, shut=True, box=True), win(2.3, .95, shut=True, box=True)]; k = [win(-2.2, 1.0, shut=True), door(1.4, 1.0, 2.1)]; g = [win(0, 3.35, .7, .95), win(-1.3, 1.0, .8, 1.2)]
    w = gabled(b, W, D, H, 47, f=f, k=k, l=g, r=g[:1], roof='rooftile'); floor(b, W, D, .34, H)
    for s, L in (('f', f), ('b', k), ('l', g), ('r', g[:1])): dress(b, w[s], L, 'brick'); X = W if s in 'fb' else D-.68; band(b, w[s], bar(-X/2, 0, X/2, .5), .045, 'brick')
    for s in 'fb': quoins(b, w[s], W, H, 'brick', .3, .5)
    chimney(b, 2.7, 0, 5.15, 7.0); chimney(b, -3.2, 0, 5.3, 6.8, .6, .5, pots=1)
    for x in (-1.7, 1.2): dormer(b, x, 2.25, 3.35, .75)
    b.push(w['f']['M']); b.on(w['f'], .3, .1); b.box((-.45, 0, 0), (1.05, .14, .5), 'stonetrim'); b.pop()
    b.push(w['f']['M'])      # climbing rose beside the door
    for i in range(9): y = .25+i*.27; x = 1.15+.13*math.sin(i*1.7)-(.0 if i < 7 else (i-6)*.35); b.on(w['f'], x, y); blob(b, (x, min(y, 2.45), .08), .2, 'foliage', (1, 1, .55), 5, ll=.16); b.lathe([(.02, 0), (.06, .04), (.02, .08)], (x+.07, min(y, 2.45)+.05, .19), (0, 0, 1), 5, 'flower')
    b.pop()


@asset('House_Timber', 1024, plaster='E4D8BC', brick='9E5640', stone='C6B897', paintwood='7A2E26', rooftile='8E4630')
def timber(b):
    """Half-timbered house whose upper floor leans out over the street."""
    W, D, H1, H2, j = 6.8, 6.0, 2.75, 2.6, .4; f1 = [door(-1.9, 1.2), win(.2, .85, 1.3, 1.45, nx=3), win(2.1, .85, 1.3, 1.45, nx=3)]; k1 = [win(1.5, 1.0), door(-1.4)]; s1 = [win(0, 1.05, .9, 1.2)]
    a = body(b, W, D, H1, .36, 0, f1, k1, s1, s1, 'rubblestone', kind='Stone')
    for s, L in (('f', f1), ('b', k1), ('l', s1), ('r', s1)): dress(b, a[s], L, 'timber', .12)
    W2, D2 = W+2*j*.5, D+2*j; b.wall(flat(0, -D2/2, H1+.2), W2, D2, .2, (), 2.1, skin='boardIn', inner='boardIn', kind='Wood', ends='timber', bottom='timber')
    b.push(T(0, 0, 0))
    for i in range(9):      # joist ends carrying the overhang
        x = -W/2+.2+(W-.4)*i/8
        for w, s in ((a['f'], 1), (a['b'], -1)): b.push(w['M']); b.on(w, x, H1-.1); b.loft([[(x+e, H1-.42, 0), (x+e, H1, 0), (x+e, H1, j*.95), (x+e, H1-.14, j*.95)] for e in (-.07, .07)], 'timber'); b.pop()
    b.pop(); f2 = [win(x, .85, .8, 1.15, box=x != 0) for x in (-2.05, 0, 2.05)]; g2 = [win(-1.3, .85, .75, 1.1), win(1.3, .85, .75, 1.1), win(0, 3.4, .7, .9)]
    w = gabled(b, W2, D2, H2, 52, .28, H1+.2, f=f2, k=f2[:1]+f2[2:], l=g2, r=g2, kind='Wood', ov=.45, gov=.4); floor(b, W2, D2, .28, H1+.2+H2)
    for s, L in (('f', f2), ('b', f2[:1]+f2[2:]), ('l', g2), ('r', g2)):
        X = W2 if s in 'fb' else D2-.56; colombage(b, w[s], -X/2, X/2, 0, H2, 6 if s in 'fb' else 5, .3)
        if s in 'lr':
            for y in (3.2, 4.45): band(b, w[s], bar(-X/2, y-.08, X/2, y+.08), .04, 'timber')
            for x in (-.55, .55, -1.6, 1.6): band(b, w[s], bar(x-.07, H2, x+.07, 7), .036, 'timber')
        dress(b, w[s], L, 'timber', .1)
    chimney(b, -2.2, -.7, 7.4, 10.4, .8, .6, 'brick'); dormer(b, .9, 2.45, 6.65, .6, 1.2, 1.2)


@asset('House_Town', 1024, plaster='D8CDB4', stone='D6CBAF', stone2='C2B593', brick='A8583E', paintwood='6F8F86', slate='4D5866')
def town(b):
    """Two-storey brick and stone town house with a slate mansard roof."""
    W, D, H, t = 7.4, 6.6, 6.0, .38; f = [door(0, 1.2, 2.5), win(-2.35, .95, 1.0, 1.6, shut=True), win(2.35, .95, 1.0, 1.6, shut=True)]+[win(x, 3.75, 1.0, 1.55, shut=True, box=x == 0) for x in (-2.35, 0, 2.35)]
    k = [win(x, y, 1.0, 1.45) for x in (-2, 2) for y in (1.0, 3.85)]+[door(0)]; g = [win(0, 3.85, .9, 1.4), win(1.4, 1.0, .9, 1.4)]
    w = body(b, W, D, H, t, 0, f, k, g, g, 'brick', cell=1.55); [floor(b, W, D, t, z) for z in (3.1, H)]
    for s, L in (('f', f), ('b', k), ('l', g), ('r', g)):
        X = W if s in 'fb' else D-2*t; dress(b, w[s], L); band(b, w[s], bar(-X/2, 0, X/2, .6), .06); band(b, w[s], bar(-X/2, 3.15, X/2, 3.35), .06); quoins(b, w[s], W, H, y0=.6) if s in 'fb' else None
    cornice(b, W, D, H, .35, .28); mansard(b, W, D, H+.33, 2.3, .85, 1.0)
    for x in (-1.75, 1.75): dormer(b, x, 3.42, H+.65, 1.6, 1.15, 1.25, 'slate', 'slate')
    for s in (-1, 1): chimney(b, s*3.1, -.6, H+.9, H+4.4, .55, .95, 'brick', 2)
    b.push(w['f']['M']); b.on(w['f'], 0, .1); b.box((-.95, 0, 0), (.95, .16, .62), 'stonetrim'); b.pop()


def cornice(b, W, D, z, h, out, mat='stonetrim'):
    """Moulded stone band on top of the walls, two pieces per side."""
    for a, X, Y in ((0, W, D), (90, D, W), (180, W, D), (270, D, W)):
        b.push(Rz(a))
        for s in (-1, 1):
            b.chunk('Stone'); o, y = X/2, Y/2; lo = lambda e, zz: [(q[0]*s, q[1], zz) for q in ((0, y+e), (o+e, y+e), (o-.4, y-.4), (0, y-.4))]; b.loft([lo(.02, z-.02), lo(out*.4, z+h*.35), lo(out, z+h*.65), lo(out, z+h)], mat)
        b.pop()
def mansard(b, W, D, z, h1, inn, h2, skin='slate', cell=1.6):
    x, y = W/2+.12, D/2+.12; u, v = x-inn, y-inn; z1 = z+h1; A = [(x, y), (-x, y), (-x, -y), (x, -y)]; B = [(u, v), (-u, v), (-u, -v), (u, -v)]; L = []
    for i in range(4): j = (i+1) % 4; L.append(plane(b, [(*A[i], z), (*A[j], z), (*B[j], z1), (*B[i], z1)], .2, skin=skin, cell=cell, edge='core'))
    for i in range(4): caps(b, L[i], (*A[i], z), (*B[i], z1), .09, .55, 'iron'); j = (i+1) % 4; caps(b, L[i], (*B[i], z1), (*B[j], z1), .10, .7, 'iron')
    hiproof(b, 2*u, 2*v, z1-.02, z1+h2, .02, .18, skin, cap=.08)
    return L


def shopfront(b, w, x0, x1, H, bays, dr, mat='paintwood'):
    """Painted timber shopfront over an open bay: panes, stall boards, door, fascia for the sign."""
    n = len(bays); b.push(w['M'])
    for i, (a, c) in enumerate(bays):
        b.chunk('Wood')
        if i == dr: b.box((a, 0, -.16), (c, H, -.1), 'glass'); [b.box((q, 0, -.18), (q+.12, H, -.04), mat) for q in (a, c-.12, (a+c)/2-.06)]; b.box((a, 0, -.17), (c, .75, -.05), mat); b.box((a, H-.5, -.18), (c, H-.38, -.04), mat); b.cyl(((a+c)/2+.12, 1.05, -.06), ((a+c)/2+.12, 1.05, .03), .03, n=7, mat='brass'); continue
        b.box((a, .6, -.14), (c, H, -.1), 'glass'); b.box((a, 0, -.2), (c, .62, -.02), mat); b.box((a+.15, .12, -.03), (c-.15, .5, .01), mat); b.box((a, .6, -.2), (c, .68, .04), mat)
        for q in (a, c-.1): b.box((q, .6, -.18), (q+.1, H, -.03), mat)
        b.box((a, H-.55, -.16), (c, H-.47, -.06), mat); m = max(2, round((c-a)/.7)); [b.box((a+(c-a)*k/m-.02, .65, -.15), (a+(c-a)*k/m+.02, H, -.07), mat) for k in range(1, m)]
    b.pop()
def signboard(b, w, x0, x1, y, h, s, size, mat='paintwood', col='white'):
    b.push(w['M']); b.chunk('Wood'); b.box((x0, y, 0), (x1, y+h, .09), mat); b.box((x0-.06, y+h, 0), (x1+.06, y+h+.09, .2), mat); b.box((x0-.03, y-.05, 0), (x1+.03, y, .12), mat); text(b, T((x0+x1)/2, y+h*.48, .085), s, size, col, .025, (x1-x0)*.9); b.pop()
def awning(b, w, x0, x1, y, depth, drop, parts=2, n=12):
    b.push(w['M']); m = n//parts
    for k in range(parts):
        b.chunk('Cloth')
        for i in range(k*m, (k+1)*m):
            u, v = x0+(x1-x0)*i/n, x0+(x1-x0)*(i+1)/n; pr = [(-.02, 0), (depth*.5, -drop*.52), (depth, -drop), (depth+.03, -drop-.22)]
            for (z0, a), (z1, c) in zip(pr, pr[1:]): b.loft([[(x, y+a, z0), (x, y+c, z1), (x, y+c-.02, z1-.012), (x, y+a-.02, z0-.012)] for x in (u, v)], 'clothA' if i % 2 else 'clothB')
        q = x0 if k == 0 else x1; q += .04 if k == 0 else -.04
        if k in (0, parts-1): b.tube([(q, y-drop-.45, 0), (q, y-drop-.02, depth)], .018, 6, 'iron')
    b.pop()


@asset('Cafe', 1024, plaster='E1CFA6', brick='A8583E', paintwood='6E1F22', clothA='8E2A2A', clothB='EADFC8', slate='4D5866', **STONE)
def cafe(b):
    W, D, H, t = 9.6, 6.8, 6.1, .38; sf = dict(k='win', x=0, y=0, w=8.4, h=2.75, bare=True); f = [sf]+[win(x, 3.95, 1.0, 1.55, shut=True, box=True) for x in (-3.1, 0, 3.1)]
    k = [win(x, 3.95, 1.0, 1.45) for x in (-2.6, 2.6)]+[door(1), win(-2, 1.0)]; g = [win(-1.4, 3.95, .95, 1.45), win(1.4, 3.95, .95, 1.45)]; gl = g+[win(0, .7, 1.8, 1.85, nx=3)]
    w = body(b, W, D, H, t, 0, f, k, gl, gl, cell=1.6); [floor(b, W, D, t, z) for z in (3.2, H)]
    for s, L in (('f', f[1:]), ('b', k), ('l', gl), ('r', gl)):
        X = W if s in 'fb' else D-2*t; dress(b, w[s], L); band(b, w[s], bar(-X/2, 3.4, X/2, 3.55), .06); quoins(b, w[s], W, H) if s == 'b' else None
        if s != 'f': band(b, w[s], bar(-X/2, 0, X/2, .55), .05)
    shopfront(b, w['f'], -4.2, 4.2, 2.75, [(-4.2, -2.5), (-2.5, -.75), (-.75, .75), (.75, 2.5), (2.5, 4.2)], 2)
    signboard(b, w['f'], -4.3, 4.3, 2.72, .58, 'CAFÉ  DU  COMMERCE', .46, col='brass'); awning(b, w['f'], -4.3, -.9, 2.66, 1.7, .5); awning(b, w['f'], .9, 4.3, 2.66, 1.7, .5)
    cornice(b, W, D, H, .35, .28); mansard(b, W, D, H+.33, 2.2, .85, 1.0)
    for x in (-3.1, 0, 3.1): dormer(b, x, 3.52, H+.65, 1.7, 1.15, 1.2, 'slate', 'slate')
    for s in (-1, 1): chimney(b, s*4.2, -.5, H+.9, H+4.2, .55, 1.0, 'brick', 3)


@asset('Bakery', 1024, plaster='E8DEC6', brick='A65A40', paintwood='2F5D50', clothA='2F5D50', clothB='EFE6D2', rooftile='9A4C32', **STONE)
def bakery(b):
    W, D, H, t = 6.2, 6.4, 5.4, .36; f = [dict(k='win', x=0, y=0, w=5.2, h=2.6, bare=True), win(-1.5, 3.55, .95, 1.35, shut=True, box=True), win(1.5, 3.55, .95, 1.35, shut=True, box=True)]
    k = [door(-1.2), win(1.2, 1.0), win(-1.4, 3.6), win(1.4, 3.6)]; g = [win(0, 3.6, .9, 1.3), win(0, 6.4, .7, .9)]
    w = gabled(b, W, D, H, 45, t, f=f, k=k, l=g, r=g, cell=1.5); [floor(b, W, D, t, z) for z in (3.0, H)]
    for s, L in (('f', f[1:]), ('b', k), ('l', g), ('r', g)): X = W if s in 'fb' else D-2*t; dress(b, w[s], L, 'brick'); band(b, w[s], bar(-X/2, 3.12, X/2, 3.26), .05, 'brick'); quoins(b, w[s], W, H, 'brick', .3, 3.26 if s == 'f' else 0) if s in 'fb' else None
    shopfront(b, w['f'], -2.6, 2.6, 2.6, [(-2.6, -.6), (-.6, .7), (.7, 2.6)], 1); signboard(b, w['f'], -2.75, 2.75, 2.52, .52, 'BOULANGERIE', .44, col='brass'); awning(b, w['f'], -2.7, 2.7, 2.48, 1.3, .42)
    b.push(w['f']['M'])      # loaves in the window, hanging pretzel sign
    b.chunk('Wood')
    for s in (-1, 1):
        for i in range(5): x = s*1.65+(i-2)*.3; b.lathe([(.02, -.24), (.075, -.12), (.08, .1), (.02, .24)], (x, .82, -.32), (.2, .15, 1), 7, 'straw')
        b.box((s*1.65-.85, .7, -.62), (s*1.65+.85, .75, -.09), 'wood')
    b.chunk('Metal'); b.tube([(2.95, 3.3, 0), (2.95, 3.3, .95)], .025, 6, 'iron'); b.tube([(2.95, 2.95, 0), (2.95, 3.28, .6)], .018, 6, 'iron'); b.loft([[(2.95+e, 3.1+.2*math.sin(q), .68+.27*math.cos(q)) for q in [2*math.pi*i/14 for i in range(14)]] for e in (-.03, .03)], 'brass'); b.tube([(2.95, 3.28, .68), (2.95, 3.22, .68)], .02, 6, 'iron'); b.pop()
    chimney(b, 1.9, -.6, 7.3, 10.2, .9, .8, 'brick', 1)


@asset('House_Ruin', 1024, plaster='CDBFA0', brick='9B4C36', paintwood='6F8F86', rooftile='8E4630', **STONE)
def ruin(b):
    """A house that has already been hit: jagged walls, half a floor, charred beams."""
    W, D, H, t = 7.6, 6.4, 5.8, .38; f = [door(-.2, 1.2, 2.4), win(-2.4, .95), win(2.4, .95), win(-2.4, 3.7), win(0, 3.7), win(2.4, 3.7)]; k = [win(-2, 1.0), win(2, 1.0), win(-2, 3.75), win(2, 3.75)]; g = [win(0, 1.0), win(0, 3.75)]
    for o in f+k+g: o['bare'] = True
    w = body(b, W, D, H, t, 0, f, k, g, g, 'brick', cell=1.15); fl = floor(b, W, D, t, 3.0, 1.5); lim = dict(f=lambda x: 2.2+.62*(x+3.8) if x < 1 else 5.2-.6*(x-1), b=lambda x: 1.7+.5*abs(x-1), l=lambda x: 3.3-.65*x, r=lambda x: 3.2+.5*x)
    bad = []
    for s in lim: bad += cull(b, w[s], lambda x, y, s=s: y > lim[s](x)+b.rng.uniform(-.4, .4))
    cull(b, fl, lambda x, y: x > -.4+.4*math.sin(y*3))
    for s, L in (('f', f), ('b', k), ('l', g), ('r', g)): dress(b, w[s], [dict(o, k='win') for o in L]); X = W if s in 'fb' else D-2*t; band(b, w[s], bar(-X/2, 0, X/2, .5), .05); quoins(b, w[s], W, H) if s in 'fb' else None
    for p, q in (((-2.9, -2.7, 3.05), (.9, 1.6, .15)), ((-1.2, 2.6, 3.05), (2.2, -.6, .15)), ((2.4, -2.6, .10), (.6, .9, .55))): b.chunk('Wood'); b.cyl(p, q, .1, n=6, mat='dark')
    R = b.rng
    for i in range(5):
        b.chunk('Brick'); x, y = ((1.6, .6), (-1.6, -.9), (2.4, 3.9), (.4, -1.8), (-2.6, 4.0))[i]; r = (1.25, 1.1, .9, 1.0, .7)[i]; b.lathe([(r, 0), (r*.75, r*.22), (r*.3, r*.42), (.02, r*.46)], (x, y, 0), (0, 0, 1), 9, 'rubblestone')
        for m in range(9): a = R.uniform(0, 6.3); d = r*R.uniform(.1, .95); brickbat(b, x+d*math.cos(a), y+d*math.sin(a), r*.42*(1-d/r)+.03, R.uniform(.1, .2))
def brickbat(b, x, y, z, s, m=None):
    R = b.rng; b.push(T(x, y, z)@Rz(R.uniform(0, 180))@Rx(R.uniform(-40, 40))); b.box((-s, -s*.55, -s*.4), (s, s*.55, s*.4), m or R.choice(('brick', 'brick', 'stonetrim', 'rooftile'))); b.pop()
def cull(b, w, bad):
    """Remove wall pieces for a ruined outline."""
    out = []
    for g, ps in list(w['chunks']):
        A = sum(map(area, ps)); x, y = (sum(area(p)*sum(v[i] for v in p)/len(p) for p in ps)/A for i in (0, 1))
        if bad(x, y): w['chunks'].remove((g, ps)); out.append(g); k = b.groups.index(g); bmesh.ops.delete(b.bm, geom=[f for f in b.bm.faces if f[b.g] == k], context='FACES')
    return out


# ============================================================== landmarks
def lan(x, y=1.7, w=.95, h=2.9): return win(x, y, w, h, arch=True, point=.5, glass='stained', nx=2, ny=4, mat='iron')
@asset('Church', 1024, plaster='D9CDB0', slate='465260', paintwood='5A3A26', **STONE)
def church(b):
    """Nave with buttresses. The tower is an asset of its own and stands 9.1 m in front of the nave's centre."""
    b.kind = 'Stone'; L_, D, H = 13.0, 8.6, 5.6
    b.push(Rz(-90)); sd = [lan(x) for x in (-4.6, -1.5, 1.6, 4.7)]; east = [lan(0, 2.0, 1.7, 4.2)]; west = [dict(k='win', x=0, y=0, w=2.2, h=3.4, bare=True, arch=True, point=.3)]
    w = gabled(b, L_, D, H, 54, .5, f=sd, k=sd, r=east, l=west, skin='stone', kind='Stone', cell=1.9, roof='slate', rcell=2.0, gov=.02, rt=.2)
    for s, o in (('f', sd), ('b', sd), ('r', east), ('l', west)): dress(b, w[s], o); X = L_ if s in 'fb' else D-1; band(b, w[s], bar(-X/2, 0, X/2, .7), .08); band(b, w[s], bar(-X/2, 1.35, X/2, 1.5), .07)
    for s in 'fb':      # buttresses between the windows
        b.push(w[s]['M'])
        for x in (-6.1, -3.05, .05, 3.15, 6.1): b.chunk('Stone'); b.loft([[(x+e, 0, 0), (x+e, 4.6, 0), (x+e, 4.0, .45), (x+e, 2.4, .5), (x+e, 2.0, .85), (x+e, 0, .85)] for e in (-.3, .3)], 'stone')
        b.pop()
    b.pop()


@asset('Church_Tower', 1024, plaster='D9CDB0', slate='465260', paintwood='5A3A26', collapse=.72, **STONE)
def tower(b):
    """Tower with belfry and tall slate spire. Knock out enough of its foot and the whole thing topples."""
    b.kind = 'Stone'; W, y0, t = 5.0, 0, .55; b.push(T(0, y0, 0)); portal = door(0, 1.9, 3.3, arch=True, point=.35, parts=2); hi = [lan(0, 5.0, .8, 2.3)]
    def ring(z, H, W, f, k, l, r, cell=1.7): return body(b, W, W, H, t, z, f, k, l, r, 'stone', kind='Stone', cell=cell)
    inn = [dict(k='win', x=0, y=0, w=2.2, h=3.4, bare=True, arch=True, point=.3)]; a = ring(0, 7.6, W, [portal]+hi, inn, hi, hi); dress(b, a['f'], [portal]+hi, wd=.26); [dress(b, a[s], hi) for s in 'lr']
    for s in 'flr': X = W if s == 'f' else W-2*t; band(b, a[s], bar(-X/2, 0, X/2, .7), .08); band(b, a[s], bar(-X/2, 4.35, X/2, 4.55), .08)
    for sx in (-1, 1):
        b.push(T(sx*(W/2-.3), W/2, 0)); b.chunk('Stone'); b.loft([[(e, 0, 0), (e, 0, 6.6), (e, .3, 6.0), (e, .35, 3.6), (e, .7, 3.1), (e, .7, 0)] for e in (-.32, .32)], 'stone'); b.pop()
    cornice(b, W, W, 7.6, .35, .2); bel = [dict(k='win', x=x, y=.7, w=.95, h=2.7, arch=True, point=.4, bare=True) for x in (-.95, .95)]; c = ring(7.95, 4.6, W-.2, bel, bel, bel, bel, 1.5)
    for s in 'fblr':
        dress(b, c[s], bel, wd=.12); b.push(c[s]['M'])
        for o in bel:      # sound louvres
            b.chunk('Wood')
            for i in range(7): y = .85+i*.31; b.loft([[(o['x']+e, y, -.12), (o['x']+e, y+.05, -.12), (o['x']+e, y+.21, -.42), (o['x']+e, y+.16, -.42)] for e in (-.46, .46)], 'timber')
        b.pop()
    cornice(b, W-.2, W-.2, 12.55, .4, .3); z = 12.95; S = (W-.2)/2+.32; n = 2.0; q = [(1, 1), (-1, 1), (-1, -1), (1, -1)]; lo = []; up = []
    for i in range(4): (ax, ay), (cx, cy) = q[i], q[(i+1) % 4]; lo.append(plane(b, [(ax*S, ay*S, z-.02), (cx*S, cy*S, z-.02), (cx*n, cy*n, z+1.1), (ax*n, ay*n, z+1.1)], .2, skin='slate', cell=1.6, edge='core'))
    for i in range(4): (ax, ay), (cx, cy) = q[i], q[(i+1) % 4]; up.append(plane(b, [(ax*n, ay*n, z+1.08), (cx*n, cy*n, z+1.08), (0, 0, z+9.4)], .2, skin='slate', cell=1.7, edge='core'))
    for i in range(4): caps(b, lo[i], (q[i][0]*S, q[i][1]*S, z), (q[i][0]*n, q[i][1]*n, z+1.1), .09, .6, 'iron'); caps(b, up[i], (q[i][0]*n, q[i][1]*n, z+1.1), (0, 0, z+9.4), .08, 1.2, 'iron')
    b.chunk('Metal'); b.lathe([(.16, -.35), (.1, .1), (.16, .22), (.03, .35), (.03, 1.5)], (0, 0, z+9.3), (0, 0, 1), 8, 'iron'); b.box((-.45, -.03, z+10.1), (.45, .03, z+10.17), 'iron')      # cross arm, Gallic cockerel
    ck = [(-.42, .30), (-.30, .10), (-.05, .02), (.15, .06), (.28, .22), (.34, .42), (.46, .44), (.36, .52), (.34, .62), (.24, .58), (.14, .36), (-.08, .30), (-.22, .42), (-.44, .52)]
    for u, v in (((0, 1, 2, 3, 4), ()), ((4, 5, 8, 9, 10), ()), ((5, 6, 7), ()), ((0, 1, 11, 12, 13), ()), ((1, 2, 3, 4, 10, 11), ())): b.loft([[(ck[i][0], e, z+10.75+ck[i][1]) for i in u] for e in (-.02, .02)], 'brass')
    b.chunk('Wood'); b.box((-W/2+t-.05, -.12, 11.6), (W/2-t+.05, .12, 11.85), 'timber'); b.chunk('Metal'); b.lathe([(.62, 0), (.55, .1), (.42, .45), (.36, .8), (.22, .98), (.05, 1.02)], (0, 0, 10.4), (0, 0, 1), 14, 'brass'); b.cyl((0, 0, 11.35), (0, 0, 11.65), .06, n=7, mat='iron')
    b.pop(); b.chunk('Stone'); b.box((-1.7, y0+W/2, 0), (1.7, y0+W/2+.9, .16), 'stonetrim')


@asset('TownHall', 1024, plaster='E2D6BA', brick='A8583E', paintwood='38566B', slate='465260', stone='DBD0B4', stone2='CBBE9C')
def mairie(b):
    """Mairie: stone front, clock turret, flags."""
    W, D, H, t = 11.4, 7.4, 6.8, .45; b.kind = 'Stone'; f = [door(0, 1.7, 2.9, arch=True, parts=2)]+[win(x, 1.0, 1.05, 1.95, arch=True) for x in (-4.3, -2.3, 2.3, 4.3)]+[win(x, 4.3, 1.05, 1.9) for x in (-4.3, -2.3, 2.3, 4.3)]+[win(0, 3.95, 1.4, 2.25, nx=2)]
    k = [win(x, y, 1.0, 1.7) for x in (-4, 0, 4) for y in (1.1, 4.3)]; g = [win(x, y, 1.0, 1.7) for x in (-1.6, 1.6) for y in (1.1, 4.3)]
    w = body(b, W, D, H, t, 0, f, k, g, g, 'stone', kind='Stone', cell=1.75); [floor(b, W, D, t, z, 2.4) for z in (3.6, H)]
    for s, L in (('f', f), ('b', k), ('l', g), ('r', g)): X = W if s in 'fb' else D-2*t; dress(b, w[s], L); band(b, w[s], bar(-X/2, 0, X/2, .7), .08); band(b, w[s], bar(-X/2, 3.62, X/2, 3.84), .08); quoins(b, w[s], W, H, y0=.7) if s in 'fb' else None
    b.push(w['f']['M'])      # balcony over the door
    for x in (-1.1, 0, 1.1):
        b.on(w['f'], x, 3.5); b.loft([[(x+e, 3.05, 0), (x+e, 3.7, 0), (x+e, 3.7, .85), (x+e, 3.5, .85)] for e in (-.1, .1)], 'stonetrim')
    b.chunk('Stone'); b.box((-1.5, 3.68, -.02), (1.5, 3.84, 1.0), 'stonetrim'); b.chunk('Metal')
    for p, q in (((-1.45, .05), (-1.45, .95)), ((-1.45, .95), (1.45, .95)), ((1.45, .95), (1.45, .05))):
        for y in (3.86, 4.7): b.cyl((p[0], y, p[1]), (q[0], y, q[1]), .022, n=5, mat='iron')
        m = round(math.dist(p, q)/.2); [b.cyl((p[0]+(q[0]-p[0])*i/m, 3.84, p[1]+(q[1]-p[1])*i/m), (p[0]+(q[0]-p[0])*i/m, 4.7, p[1]+(q[1]-p[1])*i/m), .011, n=4, mat='iron') for i in range(m+1)]
    b.pop(); cornice(b, W, D, H, .45, .35); mansard(b, W, D, H+.42, 2.3, .95, .9, cell=1.8)
    # clock gable in the middle of the front
    b.push(T(0, 2.75, 0)); c = body(b, 3.2, 1.9, 3.9, .3, H+.44, skin='stone', kind='Stone', cell=1.6); fr = c['f']; M = fr['M']
    signboard(b, fr, -1.5, 1.5, .18, .56, 'MAIRIE', .52, 'stonetrim', 'dark'); b.push(M); b.chunk('Wood'); cy = 2.35; b.lathe([(1.02, 0), (1.02, .05), (.98, .06)], (0, cy, 0), (0, 0, 1), 24, 'white'); n = 24
    for i in range(n): a0, a1 = 2*math.pi*i/n, 2*math.pi*(i+1)/n; b.loft([[(R*math.cos(x), cy+R*math.sin(x), z) for R, x in ((.98, a0), (1.14, a0), (1.14, a1), (.98, a1))] for z in (0, .11)], 'brass')
    for i in range(12): d = V((math.cos(i*math.pi/6), math.sin(i*math.pi/6), 0)); n_ = V((-d.y, d.x, 0))*.03; b.loft([[V((0, cy, z))+d*r+s*n_ for r, s in ((.7 if i % 3 == 0 else .78, -1), (.9, -1), (.9, 1), (.7 if i % 3 == 0 else .78, 1))] for z in (.05, .072)], 'dark')
    for ang, l, wd in ((118, .5, .05), (20, .78, .035)): d = V((math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0)); n_ = V((-d.y, d.x, 0))*wd; b.loft([[V((0, cy, z))+d*r+s*n_ for r, s in ((-.14, -1), (l*.8, -1), (l, 0), (l*.8, 1), (-.14, 1))] for z in (.06, .095)], 'dark')
    b.pop(); cornice(b, 3.2, 1.9, H+4.34, .3, .22); z = H+4.62; L4 = [(1.82, 1.17), (-1.82, 1.17), (-1.82, -1.17), (1.82, -1.17)]; u4 = [(.55, .45), (-.55, .45), (-.55, -.45), (.55, -.45)]
    ro = [plane(b, [(*L4[i], z), (*L4[(i+1) % 4], z), (*u4[(i+1) % 4], z+1.9), (*u4[i], z+1.9)], .16, skin='slate', cell=1.6, edge='core') for i in range(4)]; [caps(b, ro[i], (*L4[i], z), (*u4[i], z+1.9), .08, .7, 'iron') for i in range(4)]
    b.chunk('Wood'); b.box((-.62, -.52, z+1.82), (.62, .52, z+1.98), 'iron')
    for sx in (-1, 1):
        for sy in (-1, 1): b.box((sx*.46-.05, sy*.36-.05, z+1.95), (sx*.46+.05, sy*.36+.05, z+2.9), 'white')
    b.loft([[(sx*(.68-e), sy*(.58-e*.85), zz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for e, zz in ((0, z+2.88), (0, z+2.96), (.35, z+3.35), (.62, z+3.95))], 'slate'); b.lathe([(.2, 0), (.17, .12), (.1, .3), (.03, .36)], (0, 0, z+2.35), (0, 0, 1), 10, 'brass')
    tricolore(b, (0, 0, z+3.8), (0, 0, z+6.6), 1.9, 1.25, .3); b.pop()
    for s in (-1, 1): tricolore(b, (s*.9, D/2+.95, 4.68), (s*1.45, D/2+2.1, 6.3), 1.15, .8, 0 if s > 0 else math.pi)
    for i in range(3): b.chunk('Stone'); b.box((-1.9+i*.25, D/2, i*.13), (1.9-i*.25, D/2+1.35-i*.4, (i+1)*.13), 'stonetrim')
    for s in (-1, 1): chimney(b, s*4.6, -1.2, H+1.4, H+4.6, .6, .9, 'brick', 2)


@asset('MarketHall', 1024, rooftile='A9563A', paintwood='5B4630', ram=2.2, **STONE)
def halle(b):
    """Open timber market hall. A tank can drive in between the posts."""
    b.kind = 'Wood'; X = (-6.6, -2.2, 2.2, 6.6); Y = (-3.2, 3.2); H = 3.9; P = {}
    for x in X:
        for y in Y:
            b.chunk('Stone'); b.loft([[(x+i*r, y+j*r, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((.36, 0), (.36, .3), (.27, .62))], 'stonetrim')
            b.chunk('Wood'); b.box((x-.17, y-.17, .6), (x+.17, y+.17, H), 'timber')
            for d in ((1, 0), (-1, 0), (0, -1 if y > 0 else 1)):      # curved braces
                if abs(x+d[0]) > 6.7: continue
                e = V((d[1], d[0], 0))*.07; o = V((x, y, 0)); u = V((*d, 0)); A = [(.15, H-1.35), (.35, H-1.0), (.8, H-.3), (1.25, H-.02), (.95, H-.02), (.15, H-1.0)]; b.loft([[o+u*a+e*s+V((0, 0, z)) for a, z in A] for s in (-1, 1)], 'timber')
    for y in Y:
        for i in range(3): b.chunk(); b.box((X[i]-(.17 if i == 0 else 0), y-.16, H), (X[i+1]+(.17 if i == 2 else 0), y+.16, H+.32), 'timber')
    for x in X: b.chunk(); b.box((x-.15, Y[0]+.1, H), (x+.15, 0, H+.3), 'timber'); b.chunk(); b.box((x-.15, 0, H), (x+.15, Y[1]-.1, H+.3), 'timber')
    for x in X[1:3]: b.chunk(); b.box((x-.13, -.13, H+.28), (x+.13, .13, H+4.0), 'timber'); [b.loft([[(x+e, s*.1, H+.7), (x+e, s*1.75, H+1.45), (x+e, s*1.75, H+1.65), (x+e, s*.1, H+1.0)] for e in (-.09, .09)], 'timber') for s in (-1, 1)]
    sl = 4.2/3.2; z = eave_z(H+.37, 1.1, sl, .2, .3); hiproof(b, 14.2, 6.7, z, z+(6.7/2+1.1)*sl, 1.1, .2, cell=2.2, ridge=6.6)
    for x, s in ((-4.4, 1), (4.4, -1)):      # benches of produce along the back
        b.chunk('Wood'); b.box((x-1.5, -2.6, .72), (x+1.5, -1.7, .8), 'wood'); [b.box((x+q-.05, -2.5, 0), (x+q+.05, -1.8, .74), 'wood') for q in (-1.3, 1.3)]
        for i in range(4):
            b.chunk('Wood'); q = x-1.1+i*.74; b.lathe([(.22, 0), (.29, .16), (.27, .17), (.2, .05)], (q, -2.15, .8), (0, 0, 1), 9, 'straw'); m = ('fruit', 'foliage', 'spiceY', 'flower')[i]
            for a in range(6): b.lathe([(.03, 0), (.075, .05), (.03, .11)], (q+.13*math.cos(a*1.05), -2.15+.13*math.sin(a*1.05), .93), (0, 0, 1), 6, m)


@asset('Windmill', 1024, plaster='E9E2CF', brick='9E5640', paintwood='6E2B22', slate='5A4A3C', **STONE)
def mill(b):
    """Tower mill. The sails are separate pieces hanging on the hub."""
    b.kind = 'Stone'; pr = [(2.75, 0), (2.6, 1.3), (2.45, 2.7), (2.3, 4.1), (2.15, 5.5), (2.02, 6.9), (1.95, 7.7)]
    b.shell(pr, .45, 8, [(0, 1), (1, 2), (2, 3), (3, 4), (4, 6)], sub=3, skin='plaster', kind='Stone'); w = {}
    def pick(a, z):      # chunk of the tower wall at an angle and height
        r = 0 if z < 1.3 else 1 if z < 2.7 else 2 if z < 4.1 else 3 if z < 5.5 else 4; s = int(((a/360*8)-(r % 2)*.5) % 8); b.use(b.groups[1+r*8+s])
    for a, z, W, H, dr in ((90, 0, 1.15, 2.1, True), (90, 3.4, .75, 1.0, False), (210, 2.9, .75, 1.0, False), (330, 2.9, .75, 1.0, False), (90, 5.8, .7, .9, False), (270, 5.0, .7, .9, False)):
        r = 2.75-.105*(z+(0 if dr else H/2)); d = (math.cos(math.radians(a)), math.sin(math.radians(a)), 0); pick(a, z+.6 if dr else z+H/2); b.push(frame((d[0]*r, d[1]*r, z), d)); k = .0
        b.box((-W/2-.14, 0 if dr else -.1, -.35), (W/2+.14, H+.16, .1), 'brick'); b.box((-W/2, .02, 0), (W/2, H, .12), 'paintwood' if dr else 'glass')
        if dr: [b.box((-W/2+.04, y, .1), (W/2-.04, y+.12, .15), 'paintwood') for y in (.35, 1.0, 1.7)]
        else: b.box((-.025, 0, .1), (.025, H, .14), 'white'); [b.box((-W/2, H*i/3-.015, .1), (W/2, H*i/3+.015, .13), 'white') for i in (1, 2)]
        b.pop()
    b.wall(flat(0, -2.2, 7.84), 4.4, 4.4, .16, (), 2.4, 'boardIn', 'boardIn', 'Wood', outline=[(2.2*math.cos(math.pi/6*i), 2.2+2.2*math.sin(math.pi/6*i), 'timber') for i in range(12)]); cap = [(2.28, 7.62), (2.22, 7.8), (1.75, 8.8), (1.05, 9.9), (.0, 11.0)]
    b.shell(cap, .16, 6, [(0, 2)], sub=4, skin='slate', inner='boardIn', kind='Roof'); b.shell(cap, .16, 3, [(2, 4)], sub=8, skin='slate', inner='boardIn', kind='Roof', a0=math.pi/6); b.chunk('Metal'); b.lathe([(.14, 0), (.1, .15), (.03, .3), (.02, .9)], (0, 0, 10.9), (0, 0, 1), 8, 'iron')
    c = V((0, 2.75, 8.6)); ax = V((0, 1, .12)).normalized(); b.chunk('Wood'); b.cyl(c-ax*2.6, c+ax*.35, .2, .24, 9, 'timber'); b.lathe([(.34, -.12), (.38, .15), (.2, .4), (.02, .46)], c+ax*.1, ax, 10, 'iron')
    b.push(frame(c+ax*.22, ax)); L = 6.2
    for i in range(4):
        b.push(Rz(90*i+28)); b.chunk('Wood'); b.box((.1, -.09, -.08), (L*.5, .09, .08), 'timber'); sail(b, 1.1, L*.5); b.chunk('Wood'); b.box((L*.5, -.07, -.06), (L, .07, .06), 'timber'); sail(b, L*.5, L); b.pop()
    b.pop(); b.chunk('Stone'); b.box((-.9, 2.6, 0), (.9, 3.5, .16), 'stonetrim')
def sail(b, x0, x1):
    n = round((x1-x0)/.42)
    for i in range(n+1): x = x0+(x1-x0)*i/n-(.03 if i == n else 0); b.box((x-.02, 0, .04), (x+.02, 1.05, .075), 'wood')
    for y in (.52, 1.02): b.box((x0, y, .05), (x1, y+.04, .085), 'wood')
    b.box((x0+.03, .1, .078), (x1-.03, .98, .09), 'white')


@asset('Barn', 1024, rooftile='8E4A34', plaster='CDBFA0', paintwood='6A4B33', ram=0, **STONE)
def barn(b):
    """Stone and board barn with big double doors on both long sides."""
    W, D, H1, H = 11.0, 7.6, 1.5, 4.0; big = dict(k='door', x=0, y=0, w=3.4, h=H1); o = [big]; w = body(b, W, D, H1, .45, 0, o, o, (), (), 'rubblestone', kind='Stone', cell=1.6); top = dict(k='win', x=0, y=0, w=3.4, h=2.0, bare=True); lo = [dict(k='win', x=0, y=1.9, w=1.2, h=1.2, bare=True)]
    u = gabled(b, W, D, H-H1, 44, .3, H1, f=[top], k=[top], l=lo, r=lo, skin='boards', inner='boardIn', kind='Wood', cell=1.9, ov=.55, gov=.45, rcell=2.0)
    for s in 'fb':
        b.push(u[s]['M']@T(0, -H1, .02)); 
        for e in (-1, 1):
            b.chunk('Wood'); a, c = sorted((e*.02, e*1.7)); b.box((a, .06, -.12), (c, 3.5, -.05), 'boards')
            for y in (.35, 1.75, 3.15): b.box((a+.04, y, -.06), (c-.04, y+.2, .0), 'paintwood')
            for y0, y1 in ((.5, 1.8), (1.9, 3.2)): d = V((c-a-.1, y1-y0, 0)).normalized()*.09; n = V((-d.y, d.x, 0)); p, q = V((a+.05, y0, 0)), V((c-.05, y1, 0)); (p, q) = (p, q) if e > 0 else (V((c-.05, y0, 0)), V((a+.05, y1, 0))); d = (q-p).normalized()*.09; n = V((-d.y, d.x, 0)); b.loft([[v+V((0, 0, z)) for v in (p-n, q-n, q+n, p+n)] for z in (-.06, -.015)], 'paintwood')
        b.pop(); X = W/2
        for x in (-X+.12, -3.6, -1.85, 1.85, 3.6, X-.12): band(b, u[s], bar(x-.12, 0, x+.12, H-H1), .06, 'timber')
        band(b, u[s], bar(-X, 0, X, .2), .07, 'timber'); band(b, u[s], bar(-2.0, 2.0, 2.0, 2.24), .09, 'timber')
    for s in 'lr':
        X = D/2-.3; [band(b, u[s], bar(x-.1, 0, x+.1, 9), .06, 'timber') for x in (-X+.1, -1.75, 0, 1.75, X-.1)]; [band(b, u[s], bar(-X, y, X, y+.2), .065, 'timber') for y in (0, 2.4)]; b.leaf(u[s], hole(lo[0]), 2, 'paintwood', .05)
    for x, y, z in ((-3.8, -1.4, 0), (-3.8, .4, 0), (-3.7, -.5, 1.1), (3.7, -1.2, 0)): b.chunk('Straw'); bale(b, x, y, z)
def bale(b, x, y, z, a=0, l=1.5, w=1.0, h=1.1):
    b.push(T(x, y, z)@Rz(a)); e = .08; b.loft([[(sx*(l/2-k), sy*(w/2-k), zz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, zz in ((e, 0), (0, e), (0, h-e), (e, h))], 'hay'); [b.box((q-.02, -w/2-.012, .0), (q+.02, w/2+.012, h+.012), 'wood') for q in (-l*.25, l*.25)]; b.pop()


@asset('StoneBridge', 1024, base=-2.4, **STONE)
def bridge(b):
    """Stone arch bridge, 8.4 m wide and 12.4 m long. The roadway lies flush with the ground, the arch hangs into the stream bed.
    'Deck' pieces ignore tank contact but not shells."""
    L, W, n = 12.4, 8.4, 8; ar = lambda y: -2.4 if abs(y) > 4.0 else -2.4+1.75*math.sqrt(max(0, 1-(y/4.0)**2)); top = .05; ys = [-L/2, -4.0, -2.6, -1.25, 0, 1.25, 2.6, 4.0, L/2]
    for i in range(n):
        y0, y1 = ys[i], ys[i+1]; solid_end = i in (0, n-1); q = [y0, (y0+y1)/2, y1] if not solid_end else [y0, y1]; z = [-2.4]*2 if solid_end else [ar(v) for v in q]
        for s in (-1, 1):
            b.chunk('Deck'); xs = s*W/2; f = b.face
            f([(0, y0, top), (xs, y0, top), (xs, y1, top), (0, y1, top)], 'cobble', (0, 0, 1))
            for (a, za), (c, zc) in zip(zip(q, z), zip(q[1:], z[1:])):
                f([(xs, a, za), (xs, c, zc), (xs, c, top), (xs, a, top)], 'stone', (s, 0, 0)); f([(0, a, za), (0, c, zc), (0, c, top), (0, a, top)], 'core', (-s, 0, 0)); d = V((0, c-a, zc-za)); f([(0, a, za), (xs, a, za), (xs, c, zc), (0, c, zc)], 'stone', (0, d.z, -d.y))
            for y, za, sg, e in ((y0, z[0], -1, i == 0), (y1, z[-1], 1, i == n-1)): f([(0, y, za), (xs, y, za), (xs, y, top), (0, y, top)], 'stone' if e or (i == 1 and sg < 0) or (i == n-2 and sg > 0) or solid_end else 'core', (0, sg, 0))
            if not solid_end:      # arch stones
                for (a, za), (c, zc) in zip(zip(q, z), zip(q[1:], z[1:])): k = V((0, a, 0)).normalized()*.0; b.loft([[(xs+s*e, a, za), (xs+s*e, c, zc), (xs+s*e, c*1.03, zc+.42), (xs+s*e, a*1.03, za+.42)] for e in (-.05, .07)], 'stonetrim')
    for s in (-1, 1):
        w = b.wall(F(s*(W/2+.02), 0, top-.04, -90 if s > 0 else 90), L, .95, .38, (), 1.6, 'stone', 'stone', 'Stone', bottom='stone', ends='stone'); b.push(w['M'])
        m = 8
        for i in range(m): x = -L/2+L*(i+.5)/m; b.on(w, x, .9); b.box((x-L/m/2+.01, .92, -.45), (x+L/m/2-.01, 1.1, .07), 'stonetrim')
        b.pop()
        for y in (-1, 1): b.chunk('Stone'); X = s*(W/2-.17); Y = y*(L/2+.1); b.box((X-.36, Y-.36, -.02), (X+.36, Y+.36, 1.3), 'stone'); b.loft([[(X+i*r, Y+j*r, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((.44, 1.3), (.44, 1.42), (.1, 1.72))], 'stonetrim')


@asset('Fountain', 512, **STONE)
def fountain(b):
    b.kind = 'Stone'; pr = [(2.2, 0), (2.2, .18), (2.02, .22), (2.02, .62), (2.14, .7), (2.14, .84)]; b.shell(pr, .3, 8, [(0, 5)], sub=2, skin='stone', inner='stone', top='stonetrim', bottom='stone', a0=math.pi/8)
    b.chunk(); b.lathe([(1.78, .0), (1.78, .56)], (0, 0, 0), (0, 0, 1), 16, 'glass'); b.chunk(); b.loft([[(r*x, r*y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((.5, 0), (.5, 1.0), (.58, 1.06), (.58, 1.2), (.42, 1.3))], 'stonetrim')
    b.chunk(); b.lathe([(.34, 1.28), (.22, 1.5), (.2, 2.1), (.3, 2.2), (.85, 2.45), (.88, 2.55), (.8, 2.55), (.2, 2.42)], n=14, axis=(0, 0, 1), mat='stonetrim'); b.chunk(); b.lathe([(.16, 2.4), (.13, 2.95), (.24, 3.05), (.1, 3.2), (.2, 3.42), (.05, 3.65), (.01, 3.8)], n=10, axis=(0, 0, 1), mat='stonetrim')
    for i in range(4): a = math.pi/2*i; d = V((math.cos(a), math.sin(a), 0)); b.use(b.groups[-3]); b.tube([d*.5+V((0, 0, .95)), d*.78+V((0, 0, .98)), d*.86+V((0, 0, .88))], .04, 6, 'iron')


@asset('Monument', 512, stone='B9B3A4', stone2='A8A192')
def poilu(b):
    """Stone soldier on a plinth."""
    b.kind = 'Stone'; q = lambda r, z: [(r*x, r*y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for s in (-1, 1): b.chunk(); b.box((min(0, s*1.5), -1.5, 0), (max(0, s*1.5), 1.5, .28), 'stonetrim')
    b.chunk(); b.loft([q(1.05, .28), q(1.05, .6)], 'stonetrim'); b.solid([q(.78, .6), q(.7, 2.3)], 3, 'stonetrim'); b.chunk(); b.loft([q(.74, 2.28), q(.88, 2.42), q(.88, 2.58)], 'stonetrim'); text(b, frame((0, .755, 1.62), (0, 1, .06)), 'POUR LA FRANCE', .2, 'dark', .015, 1.25)
    m = 'stonetrim'; z = 2.58; b.chunk(); [b.lathe([(.12, 0), (.105, .1), (.10, .45), (.15, .8), (.16, .95)], (s*.15, .05*s, z), (0, 0, 1), 9, m) for s in (-1, 1)]; [b.box((s*.15-.09, .05*s-.1, z), (s*.15+.09, .05*s+.22, z+.1), m) for s in (-1, 1)]
    b.lathe([(.36, .68), (.29, 1.0), (.24, 1.12), (.30, 1.4), (.27, 1.56), (.1, 1.66)], (0, 0, z), (0, 0, 1), 12, m); b.chunk(); b.lathe([(.08, 0), (.125, .08), (.13, .22), (.1, .3)], (0, 0, z+1.62), (0, 0, 1), 10, m); b.lathe([(.205, 0), (.2, .02), (.15, .08), (.13, .15), (.03, .2)], (0, .01, z+1.8), (0, .08, 1), 12, m); b.box((-.02, -.12, z+1.9), (.02, .12, z+2.03), m)
    b.use(b.groups[-2]); [b.tube([(s*.29, 0, z+1.5), (s*.36, .1, z+1.2), (s*.12, .34, z+1.12)], .075, 8, m) for s in (-1, 1)]; b.cyl((0, .36, z+.05), (0, .3, z+1.75), .03, .02, 6, m); b.box((-.04, .3, z+.05), (.04, .42, z+.5), m); b.box((-.2, -.42, z+1.0), (.2, -.22, z+1.45), m)


@asset('Calvary', 512, **STONE)
def calvaire(b):
    """Wayside cross."""
    b.kind = 'Stone'; q = lambda r, z: [(r*x, r*y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b.chunk(); b.loft([q(.95, 0), q(.95, .22)], 'stonetrim'); b.chunk(); b.loft([q(.65, .22), q(.65, .48)], 'stonetrim'); b.chunk(); b.loft([q(.36, .48), q(.3, 1.4), q(.38, 1.46), q(.38, 1.58)], 'stone'); b.chunk(); b.loft([q(.15, 1.56), q(.12, 2.7)], 'stonetrim'); b.chunk(); b.loft([q(.12, 2.7), q(.11, 3.75)], 'stonetrim'); b.box((-.62, -.1, 3.05), (.62, .1, 3.27), 'stonetrim'); b.ring(.0, .0, 0, 3) if False else None
    for i in range(5): a = i*1.3; blob(b, (.75*math.cos(a), .75*math.sin(a), .26), .16, leaves=4, ll=.15); b.lathe([(.02, 0), (.07, .05), (.02, .1)], (.75*math.cos(a), .75*math.sin(a), .4), (0, 0, 1), 5, 'flower')


# ============================================================== nature
@asset('Tree_Plane', 512, foliage='567A34')
def plane_tree(b):
    """Plane tree for squares: pale trunk, broad crown."""
    trunk(b, (0, 0, -.05), (.1, .05, 3.0), .3, .2, 4, 'bark', .05); top = V((.1, .05, 2.9)); R = b.rng; tips = []
    for i in range(5): a = i*1.257+.3; d = V((math.cos(a), math.sin(a), 0)); e = top+d*1.5+V((0, 0, 1.35+.3*(i % 2))); b.chunk('Palm'); b.cyl(top-V((0, 0, .1)), e, .13, .06, 7, 'bark'); tips.append(e)
    b.chunk('Palm'); b.cyl(top-V((0, 0, .1)), top+V((0, 0, 2.6)), .15, .06, 7, 'bark'); tips += [top+V((0, 0, 2.0)), top+V((0, 0, 3.0))]
    for i, e in enumerate(tips): b.chunk('Leaf'); blob(b, e+V((0, 0, .25)), 1.28 if i < 5 else 1.4, sc=(1, 1, .8), leaves=120, ll=.5, mat2='foliageB')
@asset('Tree_Poplar', 512, foliage='5F7F3A')
def poplar(b):
    """Tall poplar for lining roads."""
    trunk(b, (0, 0, -.05), (0, 0, 9.5), .22, .06, 7, 'bark', .06)
    for i in range(9): t = i/8; z = 1.9+t*9.6; r = (.62+.5*math.sin(math.pi*min(1, t*.85+.12)))*(1 if t < .8 else 1.25-(t-.8)*3.1); b.chunk('Leaf'); blob(b, (.12*math.cos(i*2.4), .12*math.sin(i*2.4), z), r, sc=(1, 1, 1.35), leaves=75, ll=.45, mat2='foliageB')
@asset('Tree_Apple', 512, foliage='4E7433')
def apple(b):
    trunk(b, (0, 0, -.05), (.12, 0, 1.5), .16, .11, 2, 'bark', .06); R = b.rng
    for i in range(4):
        a = i*1.57+.5; e = V((.12+1.0*math.cos(a), 1.0*math.sin(a), 2.35+.25*(i % 2))); b.chunk('Palm'); b.cyl((.12, 0, 1.4), e, .08, .04, 6, 'bark'); b.chunk('Leaf'); blob(b, e+V((0, 0, .1)), .85, sc=(1, 1, .8), leaves=85, ll=.34, mat2='foliageB')
        for k in range(5): d = V((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-.8, .5))).normalized(); b.lathe([(.03, -.07), (.08, 0), (.03, .07)], e+V((0, 0, .1))+V((d.x, d.y, d.z*.8))*.88, (0, 0, 1), 6, 'flower')
    b.chunk('Leaf'); blob(b, (.1, 0, 3.0), .9, leaves=85, ll=.34, mat2='foliageB')
@asset('Tree_Blasted', 512)
def blasted(b):
    """Shell-torn trunk, as on every photograph of the front."""
    trunk(b, (0, 0, -.05), (.35, .1, 3.7), .3, .16, 5, 'bark', .1); R = b.rng
    for i in range(6): a = i*1.05; b.mesh([V((.35+.14*math.cos(a+s), .1+.14*math.sin(a+s), 3.6)) for s in (-.5, .5)]+[V((.35+.05*math.cos(a), .1+.05*math.sin(a), 3.6)), V((.35+.17*math.cos(a), .1+.17*math.sin(a), 3.9+.35*R.random()))], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'timber')
    for p, q, r in (((.2, .1, 2.0), (1.15, .5, 2.9), .09), ((.3, .1, 2.7), (-.5, -.4, 3.5), .08), ((.25, 0, 2.4), (.5, -.9, 2.8), .06)): b.chunk('Palm'); b.cyl(p, q, r, r*.5, 6, 'bark')
@asset('Hedge', 512, foliage='456B2F')
def hedge(b):
    for i in range(4): b.chunk('Leaf'); blob(b, (-1.5+i, 0, .66), .56, sc=(1, .72, 1.18), leaves=110, box=True, ll=.22, mat2='foliageB')
@asset('Vines', 512, foliage='5C7F33')
def vines(b):
    """One row of grape vines on wires."""
    for i in range(5): b.chunk('Wood'); x = -2.6+i*1.3; b.cyl((x, 0, -.05), (x, 0, 1.5), .045, n=6, mat='wood'); [b.cyl((x, 0, z), (min(x+1.3, 2.6), 0, z), .009, n=3, mat='iron') for z in (.8, 1.35)] if i < 4 else None
    for i in range(4):
        x = -1.95+i*1.3; b.chunk('Leaf'); b.tube([(x, 0, -.03), (x+.06, .03, .4), (x-.03, 0, .85)], .035, 5, 'bark')
        for s in (-1, 1): blob(b, (x+s*.32, 0, 1.08), .42, sc=(1, .6, .85), leaves=26, ll=.22, mat2='foliageB'); b.lathe([(.02, 0), (.075, -.05), (.06, -.13), (.01, -.24)], (x+s*.3, .2, .92), (0, 0, 1), 6, 'grape'); b.lathe([(.02, 0), (.075, -.05), (.06, -.13), (.01, -.24)], (x+s*.2, -.2, .88), (0, 0, 1), 6, 'grape')
@asset('Poppies', 512, foliage='5F7D3A')
def poppies(b):
    """Patch of poppies. Tanks roll over it."""
    R = b.rng
    for k in range(3):
        b.chunk('Leaf'); cx, cy = 1.0*math.cos(k*2.1), .9*math.sin(k*2.1)
        for i in range(34): r = 1.0*math.sqrt(R.random()); a = R.uniform(0, 6.3); o = V((cx+r*math.cos(a), cy+r*math.sin(a), -.03)); l = R.uniform(.2, .45); s = V((math.cos(a*3), math.sin(a*3), 0))*.035; tp = o+V((R.uniform(-.12, .12), R.uniform(-.12, .12), l)); b.mesh([o-s, o+s, o+V((-s.y, s.x, 0)), tp], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'foliage' if i % 2 else 'foliageB'); (b.lathe([(.015, -.02), (.075, .035), (.02, .03)], tp, (R.uniform(-.4, .4), R.uniform(-.4, .4), 1), 5, 'flower') if i % 3 == 0 else None)


# ============================================================== farm, street and war props
@asset('Haystack', 512, loose=True)
def haystack(b):
    b.kind = 'Straw'; pr = [(1.35, 0), (1.6, .7), (1.55, 1.3), (1.1, 2.2), (.5, 2.9), (.0, 3.25)]
    b.solid([[(max(r, .06)*math.cos(2*math.pi*i/12), max(r, .06)*math.sin(2*math.pi*i/12), z) for i in range(12)] for r, z in ((1.42, 0), (1.55, .7), (1.45, 1.4), (1.0, 2.3), (.06, 3.2))], 9, 'hay', 'Straw', core='hay'); b.chunk('Straw'); b.cyl((0, 0, 2.6), (0, 0, 3.7), .04, n=6, mat='wood'); R = b.rng
    for i in range(50): a = R.uniform(0, 6.3); z = R.uniform(.1, 2.6); r = 1.5-.03*z if z < 1.2 else 1.5-(z-1.2)*.68; d = V((math.cos(a), math.sin(a), R.uniform(-.7, .3))); s = V((-d.y, d.x, 0))*.02; o = V((math.cos(a)*r, math.sin(a)*r, z)); b.mesh([o-s, o+s, o+V((0, 0, .03)), o+d*.24], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)], 'hay')
@asset('HayWagon', 512, paintwood='4F6B7A')
def wagon(b):
    b.kind = 'Wood'; b.chunk(); b.box((-.8, -1.7, .85), (.8, 0, .97), 'wood'); b.box((-.08, -1.6, .7), (.08, 0, .86), 'timber'); b.chunk(); b.box((-.8, 0, .85), (.8, 1.7, .97), 'wood'); b.box((-.08, 0, .7), (.08, 2.0, .86), 'timber')
    for y, r in ((-1.1, .62), (1.15, .5)):
        b.chunk(); b.cyl((-.95, y, r), (.95, y, r), .06, n=7, mat='timber'); b.box((-.6, y-.08, r), (.6, y+.08, .86), 'timber')
        for s in (-1, 1): b.chunk(); b.push(T(s*.98, y, r)); b.ring(r-.09, r, .045, 18, 'wood'); b.ring(r-.012, r+.012, .05, 18, 'iron'); b.lathe([(.11, -.13), (.11, .13)], axis=(1, 0, 0), n=9, mat='wood'); [(b.push(Rx(36*i)), b.box((-.022, -.028, .08), (.022, .028, r-.07), 'wood'), b.pop()) for i in range(10)]; b.pop()
    for s in (-1, 1): b.chunk(); [b.loft([[(s*(.78+k*(z-.95)), -1.7, z), (s*(.78+k*(z-.95)), 1.7, z), (s*(.78+k*(z-.95)+.0+k*.12), 1.7, z+.12), (s*(.78+k*(z-.95)+k*.12), -1.7, z+.12)], [(s*(.83+k*(z-.95)), -1.7, z), (s*(.83+k*(z-.95)), 1.7, z), (s*(.83+k*(z-.95)+k*.12), 1.7, z+.12), (s*(.83+k*(z-.95)+k*.12), -1.7, z+.12)]], 'paintwood') for k in (.35,) for z in (1.0, 1.25, 1.5)]; [b.box((s*.84-.04, y-.04, .85), (s*.84+.04, y+.04, 1.25), 'paintwood') for y in (-1.5, 0, 1.5)]
    b.chunk(); [b.tube([(s*.25, 1.7, .8), (s*.42, 2.9, .5), (s*.42, 3.6, .06)], .045, 7, 'wood') for s in (-1, 1)]
    for y, z, r in ((-1.05, 1.3, .72), (0, 1.32, .76), (1.05, 1.28, .70), (-.45, 1.95, .7), (.5, 1.92, .66)): b.chunk('Straw'); blob(b, (0, y, z), r, 'hay', (1.2, 1.0, .72), 60, ll=.3)
def barrel(b, x, y, z, s=1.0, lie=None):
    """Upright, or lying along direction lie."""
    ax = V(lie) if lie else V((0, 0, 1)); b.chunk('Crate'); p = V((x, y, z)); h = .92*s; f = lambda t: (.29+.075*math.sin(math.pi*t))*s; b.lathe([(f(i/6), h*i/6) for i in range(7)], p, ax, 12, 'wood')
    for t in (.06, .27, .73, .94): b.lathe([(f(t)+.012, h*t-.03), (f(t)+.012, h*t+.03)], p, ax, 12, 'iron')
@asset('Barrels', 512, loose=True)
def barrels(b):
    """Wine barrels: a lying stack and two standing."""
    for i in range(3): barrel(b, -1.28+i*.73, -.46, .365, 1, (0, 1, 0))
    for i in range(2): barrel(b, -.915+i*.73, -.46, .985, 1, (0, 1, 0))
    barrel(b, 1.15, .1, 0); barrel(b, 1.35, -.72, 0, .9); barrel(b, -.55, -.46, 1.605, 1, (0, 1, 0)) 
@asset('CafeTables', 512, paintwood='2F5D50', clothA='A83232', clothB='EFE6D2', loose=True)
def tables(b):
    for i, (x, y) in enumerate(((-1.25, 0), (1.25, .25))):
        b.chunk('Crate'); b.lathe([(.27, 0), (.25, .03), (.04, .07), (.03, .68), (.1, .71)], (x, y, 0), (0, 0, 1), 9, 'iron'); b.lathe([(.42, .7), (.42, .735)], (x, y, 0), (0, 0, 1), 16, 'white'); b.lathe([(.045, .735), (.05, .9), (.018, .99), (.018, 1.08)], (x+.1, y+.08, 0), (0, 0, 1), 7, 'glass'); b.lathe([(.03, .735), (.035, .83), (.028, .83)], (x-.14, y-.05, 0), (0, 0, 1), 7, 'flower')
        for a in (20, 200) if i == 0 else (80, 260):
            b.chunk('Crate'); b.push(T(x, y, 0)@Rz(a)@T(0, .78, 0)); b.box((-.2, -.2, .43), (.2, .2, .46), 'paintwood'); [b.cyl((s*.18, -.18, 0), (s*.18, -.17, .44), .014, n=4, mat='iron') for s in (-1, 1)]; [b.tube([(s*.18, .22, 0), (s*.18, .18, .44), (s*.17, .25, .9)], .014, 4, 'iron') for s in (-1, 1)]; [b.box((-.18, .2+.02*k, .6+k*.12), (.18, .225+.02*k, .68+k*.12), 'paintwood') for k in range(3)]; b.pop()
@asset('StreetLamp', 512)
def lamp(b):
    b.kind = 'Metal'; b.chunk(); b.lathe([(.22, 0), (.22, .1), (.13, .22), (.11, .7), (.13, .76), (.06, .85), (.05, 2.0)], n=10, axis=(0, 0, 1), mat='iron'); b.chunk(); b.lathe([(.05, 2.0), (.04, 3.2), (.09, 3.28), (.05, 3.36)], n=8, axis=(0, 0, 1), mat='iron'); b.tube([(-.32, 0, 3.0), (.32, 0, 3.0)], .018, 5, 'iron')
    b.chunk(); q = lambda r, z: [(r*x, r*y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b.loft([q(.1, 3.34), q(.2, 3.82)], 'white'); b.loft([q(.25, 3.82), q(.23, 3.88), q(.1, 4.04), q(.03, 4.2)], 'iron'); [b.cyl((x*.1, y*.1, 3.34), (x*.205, y*.205, 3.83), .016, n=4, mat='iron') for x in (-1, 1) for y in (-1, 1)]
@asset('Signpost', 512, paintwood='E9E2CF')
def signpost(b):
    b.kind = 'Wood'; b.chunk(); b.cyl((0, 0, -.05), (0, 0, 1.6), .065, n=8, mat='white'); b.chunk(); b.cyl((0, 0, 1.6), (0, 0, 2.95), .06, .05, 8, 'white')
    for s, z, t in ((1, 2.6, 'PARIS 112'), (-1, 2.2, 'VERDUN 87')): b.chunk(); b.loft([[(s*.05, y, z-.15), (s*1.2, y, z-.15), (s*1.4, y, z), (s*1.2, y, z+.15), (s*.05, y, z+.15)] for y in (-.02, .04)], 'paintwood'); text(b, frame((s*.66, .04, z), (0, 1, 0)), t, .2, 'dark', .012, 1.05); text(b, frame((s*.66, -.02, z), (0, -1, 0)), t, .2, 'dark', .012, 1.05)
@asset('Wall_Stone', 512, **STONE)
def wall_s(b):
    w = b.wall(F(0, .22, 0, 0), 5.0, 1.45, .44, (), 1.2, 'rubblestone', 'rubblestone', 'Stone'); b.push(w['M'])
    for i in range(7): x = -2.5+5*(i+.5)/7; b.on(w, x, 1.4); b.loft([[(x+s*.35, 1.43, .06), (x+s*.35, 1.6, .0), (x+s*.35, 1.6, -.44), (x+s*.35, 1.43, -.5)] for s in (-1, 1)], 'stonetrim')
    b.pop()
@asset('Wall_Stone_Broken', 512, **STONE)
def wall_b(b):
    w = b.wall(F(0, .22, 0, 0), 5.0, 1.45, .44, (), .95, 'rubblestone', 'rubblestone', 'Stone'); cull(b, w, lambda x, y: y > 1.5-.55*(x+1.2) if x > -1.2 else False); R = b.rng; b.chunk('Stone')
    for i in range(16): brickbat(b, R.uniform(.2, 2.6), R.uniform(-.75, .85), .08, R.uniform(.09, .2), 'rubblestone')
@asset('Fence', 512, paintwood='E4DCC8')
def fence(b):
    for k in range(2):
        b.chunk('Wood'); a = -2+k*2.0
        for x in (a+.06, a+1.0) + ((a+1.94,) if k else ()): b.box((x-.05, -.05, -.05), (x+.05, .05, 1.0), 'paintwood')
        for z in (.3, .75): b.box((a, .04, z), (a+2, .08, z+.08), 'paintwood')
        for i in range(10): x = a+.1+i*.2; b.loft([[(x-.055, y, .1), (x+.055, y, .1), (x+.055, y, .95), (x, y, 1.05), (x-.055, y, .95)] for y in (.08, .105)], 'paintwood')
@asset('BarbedWire', 512)
def wire(b):
    """Knife-rest obstacle wrapped in barbed wire."""
    b.kind = 'Metal'; b.chunk('Wood'); b.cyl((-1.9, 0, .72), (1.9, 0, .72), .05, n=7, mat='wood')
    for x in (-1.6, 0, 1.6): b.chunk('Wood'); [b.cyl((x+s*.04, -s*.62, -.03), (x+s*.04, s*.62, 1.42), .045, n=6, mat='wood') for s in (-1, 1)]
    for k in range(2):
        b.chunk('Metal'); n = 44; P = [V((-1.85+k*1.85+1.85*i/n, .5*math.cos(i*.9), .72+.5*math.sin(i*.9))) for i in range(n+1)]; b.tube(P, .011, 3, 'iron')
        for p in P[::2]: b.cyl(p-V((.05, .03, .05)), p+V((.05, .03, .05)), .007, n=3, mat='iron'); 
@asset('Sandbag_Wall', 512, sack='9C8B68')
def bags(b):
    """Curved sandbag breastwork."""
    for r in range(5):
        n = 7 if r % 2 == 0 else 6
        for i in range(n):
            a = math.radians((i-(n-1)/2)*15); x, y = 3.0*math.sin(a), 3.0*math.cos(a)-2.8; b.chunk('Sand'); b.push(T(x, y, r*.225)@Rz(-math.degrees(a)+b.rng.uniform(-3, 3)))
            b.loft([[(u*k, v*k, h) for u, v in ((-.41, -.14), (-.3, -.24), (.3, -.24), (.41, -.14), (.41, .14), (.3, .24), (-.3, .24), (-.41, .14))] for k, h in ((.82, 0), (1, .07), (1, .16), (.8, .235))], 'sack'); b.pop()
@asset('FieldGun', 512, paintwood='5C6650')
def gun75(b):
    """Abandoned French 75 mm field gun."""
    b.kind = 'Metal'; m = 'paintwood'
    for s in (-1, 1): b.chunk('Wood'); b.push(T(s*.75, 0, .66)); b.ring(.56, .66, .045, 20, m); b.ring(.645, .67, .05, 20, 'iron'); b.lathe([(.12, -.14), (.12, .14)], axis=(1, 0, 0), n=10, mat=m); [(b.push(Rx(30*i)), b.box((-.02, -.03, .1), (.02, .03, .58), m), b.pop()) for i in range(12)]; b.pop()
    b.chunk(); b.cyl((-.75, 0, .66), (.75, 0, .66), .06, n=8, mat=m); b.loft([[(-.16, y, z-.1), (.16, y, z-.1), (.16, y, z+.1), (-.16, y, z+.1)] for y, z in ((.15, .74), (-1.2, .5), (-2.5, .14))], m); b.box((-.3, -2.75, .0), (.3, -2.62, .32), m)
    b.chunk(); b.box((-.15, -.7, .86), (.15, 1.05, 1.0), m); b.cyl((0, -.85, 1.09), (0, 1.75, 1.13), .095, .06, 12, m); b.cyl((0, 1.74, 1.13), (0, 1.8, 1.131), .062, .062, 12, m); b.cyl((0, 1.795, 1.131), (0, 1.81, 1.131), .04, n=10, mat='dark'); b.box((-.13, -1.0, .97), (.13, -.75, 1.22), 'iron')
    for s in (-1, 1): b.chunk(); b.loft([[(min(s*.14, s*.78), .32+d, .42), (max(s*.14, s*.78), .32+d, .42), (max(s*.14, s*.78), .27+d, 1.2), (max(s*.14, s*.6), .2+d, 1.5), (min(s*.14, s*.6), .2+d, 1.5), (min(s*.14, s*.78), .27+d, 1.2)] for d in (0, .025)], m)
    b.use(b.groups[-1]); b.box((-.15, .27, .45), (.15, .32, .85), m)
@asset('Rubble_Brick', 512, brick='9B4C36', **STONE)
def rubble_b(b):
    """Low heap to leave where a building collapsed. Tanks can drive over it."""
    b.chunk('Brick'); R = b.rng; b.lathe([(2.3, -.05), (1.7, .14), (.9, .32), (.02, .4)], (0, 0, 0), (0, 0, 1), 14, 'rubblestone')
    for i in range(60): r = 2.2*math.sqrt(R.random()); a = R.uniform(0, 6.28); brickbat(b, r*math.cos(a), r*math.sin(a), .34*(1-r/2.5)+.03, R.uniform(.1, .24))
    for i in range(4): a = i*1.7; b.cyl((math.cos(a)*1.6, math.sin(a)*1.4, .1), (math.cos(a+2.2)*.7, math.sin(a+2.2)*.8, .55), .07, n=6, mat='timber')
