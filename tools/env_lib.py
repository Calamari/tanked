"""Pre-fractured modelling on top of meshlib. A *group* is one breakable chunk.
Faces with material 'core' are the hidden crack surfaces: they are left out of the bake and share one brick/rubble strip."""
import random, math, bmesh
import meshlib
from meshlib import *

meshlib.MATS[:] = ['plaster', 'plasterIn', 'roof', 'trim', 'core', 'stone', 'stonetrim', 'wood', 'paintwood', 'clothA', 'clothB', 'trunk', 'leaf', 'dates',
                   'clay', 'metal', 'brass', 'dark', 'tile', 'spiceR', 'spiceY', 'spiceG', 'sack', 'rug', 'white', 'rock', 'straw', 'fruit',
                   'brick', 'rubblestone', 'slate', 'rooftile', 'timber', 'boards', 'boardIn', 'glass', 'stained', 'cobble', 'foliage', 'foliageB', 'bark', 'hay', 'flower', 'flowerB', 'flag', 'iron', 'grape']
MATS = meshlib.MATS


def clip(poly, n, d, tag):
    """Keep the part of a convex polygon [(x, y, edge_tag)] where n.p <= d."""
    out = []
    for i, (x, y, t) in enumerate(poly):
        x2, y2, _ = poly[(i+1) % len(poly)]; a = n[0]*x+n[1]*y-d; b = n[0]*x2+n[1]*y2-d
        if a <= 1e-7:
            out.append((x, y, t))
            if b > 1e-7 and a < -1e-7: k = a/(a-b); out.append((x+(x2-x)*k, y+(y2-y)*k, tag))
            elif b > 1e-7: out[-1] = (x, y, tag)
        elif b < -1e-7: k = a/(a-b); out.append((x+(x2-x)*k, y+(y2-y)*k, t))
    return out if len(out) > 2 and area(out) > 1e-4 else []


def area(p): return abs(sum(p[i][0]*p[(i+1) % len(p)][1]-p[(i+1) % len(p)][0]*p[i][1] for i in range(len(p))))/2
def edges(h):
    for i in range(len(h)):
        (x, y), (x2, y2) = h[i][:2], h[(i+1) % len(h)][:2]; n = (y2-y, x-x2); yield n, n[0]*x+n[1]*y      # CCW -> outward


def subtract(poly, hole, tag):
    out = []; E = list(edges(hole))
    for i, (n, d) in enumerate(E):
        p = clip(poly, (-n[0], -n[1]), -d, tag)
        for m, e in E[:i]: p = p and clip(p, m, e, 'int')
        if p: out.append(p)
    return out


def arch(cx, y0, w, h, n=6, point=.0):
    r = w/2; s = h-r*(1+point); p = [(cx-r, y0), (cx+r, y0)]
    return p+[(cx+r*math.cos(math.pi*i/(2*n)*1.0), y0+s+r*(1+point)*math.sin(math.pi*i/(2*n))) for i in range(2*n+1)]
def rect(cx, y0, w, h): return [(cx-w/2, y0), (cx+w/2, y0), (cx+w/2, y0+h), (cx-w/2, y0+h)]


class Env(Builder):
    def __init__(self, seed=1):
        super().__init__(); self.groups = []; self.cls = {}; self.rng = random.Random(seed); self.k = 0; self.kind = 'Adobe'
    def chunk(self, kind=None, name=None):
        self.k += 1; n = name or f'C{self.k:02d}'; self.group(n); self.cls[n] = kind or self.kind; return n
    def use(self, n): self.cur = self.groups.index(n)

    def face(self, pts, mat, n):
        """Single polygon wound to face direction n (both in local space)."""
        m = self.stack[-1]; p = [V(q) for q in pts]; c = V()
        for i in range(len(p)): c += p[i].cross(p[(i+1) % len(p)])
        if c.dot(V(n)) < 0: p.reverse()
        if c.length < 1e-7: return
        f = self.bm.faces.new([self.bm.verts.new(m @ q) for q in p]); f.material_index = MATS.index(mat); f[self.g] = self.cur
        if m.to_3x3().determinant() < 0: f.normal_flip()

    def wall(self, M, W, H, t, holes=(), cell=1.35, skin='plaster', inner='plasterIn', kind=None, bottom='core', ends=None, holeskin=None, outline=None):
        """Slab in a local frame: x along, y up, outer face at z=0, inner at z=-t. Voronoi-cracked, holes cut out."""
        R = self.rng; ends = ends or skin; o = outline or [(-W/2, 0, bottom), (W/2, 0, ends), (W/2, H, skin), (-W/2, H, ends)]
        nx, ny = max(1, round(W/cell)), max(1, round(H/cell)); S = []
        for j in range(ny):
            for i in range(nx):
                S.append(((-W/2)+W*(i+.5+(.25 if j % 2 else -.25)*(nx > 1)+R.uniform(-.2, .2))/nx, H*(j+.5+R.uniform(-.22, .22))/ny))
        cells = []
        for a in S:
            p = o
            for b in S:
                if a is b or not p: continue
                n = (b[0]-a[0], b[1]-a[1]); p = clip(p, n, (n[0]*(a[0]+b[0])+n[1]*(a[1]+b[1]))/2, 'core')
            ps = [p] if p else []
            for h in holes: ps = [q for x in ps for q in subtract(x, h, holeskin or skin)]
            if ps: cells.append([a, ps])
        big = [c for c in cells if sum(map(area, c[1])) > .16*cell*cell]
        for c in cells:
            if c not in big:
                q = c[1][0]; m = (sum(v[0] for v in q)/len(q), sum(v[1] for v in q)/len(q)); min(big, key=lambda b: min((v[0]-m[0])**2+(v[1]-m[1])**2 for z in b[1] for v in z))[1].extend(c[1])
        self.push(M); out = []
        for s, ps in big:
            g = self.chunk(kind); out.append((g, ps))
            for p in ps:
                self.face([(x, y, 0) for x, y, _ in p], skin, (0, 0, 1)); self.face([(x, y, -t) for x, y, _ in p], inner, (0, 0, -1))
                for (n, _), (x, y, tag), (x2, y2, _) in zip(edges(p), p, p[1:]+p[:1]):
                    if tag != 'int': self.face([(x, y, 0), (x2, y2, 0), (x2, y2, -t), (x, y, -t)], tag, (n[0], n[1], 0))
        self.pop(); return dict(M=M, chunks=out, t=t)

    def on(self, w, x, y):
        """Select the wall chunk at a point, so trim breaks off together with the wall behind it."""
        def score(ps):
            return min(max(max((n[0]*x+n[1]*y-d)/math.hypot(*n) for n, d in edges(p)), 0) for p in ps)
        self.use(min(w['chunks'], key=lambda c: score(c[1]))[0])

    def surround(self, w, hole, wd=.11, out=.045, mat='trim', skip_bottom=True):
        self.push(w['M'])
        for i in range(len(hole)):
            a, b = V((*hole[i], 0)), V((*hole[(i+1) % len(hole)], 0)); d = b-a
            if d.length < .01 or (skip_bottom and i == 0 and hole[0][1] < .05): continue
            n = V((d.y, -d.x, 0)).normalized(); m = (a+b)/2+n*wd/2; self.on(w, m.x, m.y); e = d.normalized()*.015
            self.loft([[a-e, b+e, b+e+n*wd, a-e+n*wd], [q+V((0, 0, out)) for q in (a-e, b+e, b+e+n*wd, a-e+n*wd)]], mat)
        self.pop()

    def leaf(self, w, hole, parts=2, mat='paintwood', depth=.16):
        """Plank door / shutters filling an opening."""
        x0, x1 = min(p[0] for p in hole), max(p[0] for p in hole); self.push(w['M'])
        for k in range(parts):
            a, b = x0+(x1-x0)*k/parts, x0+(x1-x0)*(k+1)/parts; self.chunk('Wood'); n = max(2, round((b-a)/.22))
            for i in range(n):
                p = clip(clip([(x, y, 's') for x, y in hole], (1, 0), a+(b-a)*(i+1)/n-.004, 's'), (-1, 0), -(a+(b-a)*i/n+.004), 's')
                if p: self.loft([[(x, y, z) for x, y, _ in p] for z in (-depth-.05, -depth+(.0 if i % 2 else .008))], mat)
            y0, y1 = min(p[1] for p in hole), max(p[1] for p in hole)
            for y in (y0+(y1-y0)*.16, y0+(y1-y0)*.55): self.box((a+.02, y-.05, -depth-.01), (b-.02, y+.05, -depth+.035), mat)
            self.cyl(((b-.1) if k == 0 else a+.1, y0+(y1-y0)*.42, -depth), ((b-.1) if k == 0 else a+.1, y0+(y1-y0)*.42, -depth+.07), .025, mat='brass', n=8)
        self.pop()

    def lattice(self, w, hole, mat='paintwood', depth=.12, step=.17):
        x0, x1, y0, y1 = min(p[0] for p in hole), max(p[0] for p in hole), min(p[1] for p in hole), max(p[1] for p in hole); self.push(w['M']); self.chunk('Wood')
        self.loft([[(*p, z) for p in hole] for z in (-depth-.06, -depth-.045)], 'dark')
        for ax, lo, hi in ((0, x0, x1), (1, y0, y1)):
            n = max(2, round((hi-lo)/step))
            for i in range(n+1):
                c = lo+(hi-lo)*i/n; r = .035 if i in (0, n) else .015; N = [0, 0]; N[ax] = 1
                p = clip(clip([(*q, 's') for q in hole], N, min(hi, c+r), 's'), [-v for v in N], -max(lo, c-r), 's')
                if p: self.loft([[(x, y, z) for x, y, _ in p] for z in (-depth-.05, -depth+(.012 if ax else .0))], mat)
        self.pop()

    def solid(self, rings, n, skin, kind=None, seeds=None, core='core'):
        """3D Voronoi fracture of a convex loft into about n chunks."""
        t = Builder(); t.loft(rings, skin); m = self.stack[-1]; vs = [v.co for v in t.bm.verts]; R = self.rng
        lo = [min(v[i] for v in vs) for i in range(3)]; hi = [max(v[i] for v in vs) for i in range(3)]
        if not seeds:
            seeds = []; vol = lambda p: all((p-f.calc_center_median()).dot(f.normal) < 0 for f in t.bm.faces); t.bm.normal_update()
            while len(seeds) < n:
                best = max((p for p in (V([R.uniform(lo[i], hi[i]) for i in range(3)]) for _ in range(60)) if vol(p)), key=lambda p: min([(p-s).length for s in seeds] or [0]), default=None)
                if best is not None: seeds.append(best)
        for a in seeds:
            bm = t.bm.copy()
            for b in seeds:
                if a is b or not bm.faces: continue
                r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:]+bm.edges[:]+bm.faces[:], plane_co=(V(a)+V(b))/2, plane_no=V(b)-V(a), clear_outer=True, dist=1e-6)
                e = [x for x in r['geom_cut'] if isinstance(x, bmesh.types.BMEdge)]
                if len(e) > 2:
                    f = bmesh.ops.contextual_create(bm, geom=e)['faces']
                    for x in f: x.material_index = MATS.index(core)
            bm.normal_update()
            if bm.faces:
                self.chunk(kind); c = sum((v.co for v in bm.verts), V())/len(bm.verts)
                for f in bm.faces: self.face([v.co for v in f.verts], MATS[f.material_index], f.calc_center_median()-c)
            bm.free()
        t.bm.free()

    def shell(self, prof, t, sectors, rows, pos=(0, 0, 0), sub=3, skin='tile', inner='plasterIn', kind=None, a0=0, top='core', bottom='core', one=False):
        """Revolved hollow shell (dome, pot, well), prof = [(r, z)]; rows = profile index ranges; split into sectors."""
        P = [V((r, 0, z)) for r, z in prof]; N = []
        for i in range(len(P)):
            d = P[min(i+1, len(P)-1)]-P[max(i-1, 0)]; n = V((d.z, 0, -d.x)).normalized(); N.append(V((max(P[i].x-n.x*t, .0), 0, P[i].z-n.z*t)))
        rot = lambda p, a: V((p.x*math.cos(a), p.x*math.sin(a), p.z))+V(pos)
        for ri, (i0, i1) in enumerate(rows):
            for s in range(sectors):
                self.chunk(kind); off = (ri % 2)*.5; ang = [a0+2*math.pi*(s+off+k/sub)/sectors for k in range(sub+1)]
                for i in range(i0, i1):
                    for a, b in zip(ang, ang[1:]):
                        for Q, mt, sg in ((P, skin, 1), (N, inner, -1)):
                            q = [rot(Q[i], a), rot(Q[i], b), rot(Q[i+1], b), rot(Q[i+1], a)]
                            if Q[i+1].x < .004: q = q[:3]
                            elif Q[i].x < .004: q = [q[0], q[2], q[3]]
                            mid = rot((P[i]+P[i+1])/2, (a+b)/2)-rot((N[i]+N[i+1])/2, (a+b)/2); self.face(q, mt, mid*sg)
                    for a, sg in ((ang[0], -1), (ang[-1], 1)):
                        if sectors > 1: self.face([rot(P[i], a), rot(P[i+1], a), rot(N[i+1], a), rot(N[i], a)], 'core', V((-math.sin(a), math.cos(a), 0))*sg)
                for i, d, last in ((i0, -1, i0 == 0), (i1, 1, i1 == len(P)-1)):
                    for a, b in zip(ang, ang[1:]):
                        if P[i].x > .004:
                            dr = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)])*d; self.face([rot(P[i], a), rot(P[i], b), rot(N[i], b), rot(N[i], a)], (top if d > 0 else bottom) if last else 'core', rot(dr, (a+b)/2)-V(pos))


def F(x, y, z, yaw):
    """Wall frame at the foot of a wall whose outside faces direction yaw (0 = +Y, 90 = -X, -90 = +X)."""
    a = math.radians(yaw); return frame((x, y, z), (-math.sin(a), math.cos(a), 0))
def flat(x, y, z): return T(x, y, z)
