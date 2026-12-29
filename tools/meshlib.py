"""Small hard-surface modelling helpers on top of bmesh. Units: metres. +Y = front, +X = right, +Z = up."""
import bmesh, math
from mathutils import Matrix, Vector, geometry
from mathutils.bvhtree import BVHTree

MATS = ['paint', 'steel', 'track', 'wood', 'rubber', 'dark', 'brass', 'canvas', 'white']
V = Vector


def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def Rz(deg): return Matrix.Rotation(math.radians(deg), 4, 'Z')
def Rx(deg): return Matrix.Rotation(math.radians(deg), 4, 'X')
def Ry(deg): return Matrix.Rotation(math.radians(deg), 4, 'Y')


def frame(pos, normal, up=(0, 0, 1)):
    """Local X = right, Y = up, Z = outward normal."""
    n = V(normal).normalized()
    x = V(up).cross(n)
    x = V((1, 0, 0)) if x.length < 1e-4 else x.normalized()
    y = n.cross(x)
    m = Matrix((x, y, n)).transposed().to_4x4()
    m.translation = V(pos)
    return m


class Builder:
    """One bakeable part. Faces carry a group index; groups become separate meshes on export."""
    def __init__(self):
        self.bm = bmesh.new()
        self.groups = ['Body']
        self.g = self.bm.faces.layers.int.new('grp')
        self.cur = 0
        self.stack = [Matrix()]
        self.rivets = []          # pos, normal, radius, group
        self.center = V((0, 0, .5))

    def group(self, name):
        if name not in self.groups: self.groups.append(name)
        self.cur = self.groups.index(name)

    def push(self, m): self.stack.append(self.stack[-1] @ m)
    def pop(self): self.stack.pop()

    def mesh(self, verts, faces, mat='paint'):
        m = self.stack[-1]
        vs = [self.bm.verts.new(m @ V(v)) for v in verts]
        fs = []
        for f in faces:
            fc = self.bm.faces.new([vs[i] for i in f])
            fc.material_index = MATS.index(mat)
            fc[self.g] = self.cur
            fs.append(fc)
        bmesh.ops.recalc_face_normals(self.bm, faces=fs)
        return fs

    def loft(self, rings, mat='paint'):
        n = len(rings[0]); vs = [p for r in rings for p in r]; fs = []
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                fs.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
        fs += [tuple(range(n)), tuple(range((len(rings)-1)*n, len(rings)*n))]
        return self.mesh(vs, fs, mat)

    def prism(self, pts, x0, x1, mat='paint'):
        """Side profile (y,z) extruded along X."""
        return self.loft([[(x, y, z) for y, z in pts] for x in (x0, x1)], mat)

    def plan(self, pts, z0, z1, mat='paint'):
        """Top-view outline (x,y) extruded along Z."""
        return self.loft([[(x, y, z) for x, y in pts] for z in (z0, z1)], mat)

    def box(self, a, b, mat='paint'):
        (x0, y0, z0), (x1, y1, z1) = a, b
        return self.loft([[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)], mat)

    def cbox(self, c, s, mat='paint'):
        return self.box([c[i]-s[i]/2 for i in range(3)], [c[i]+s[i]/2 for i in range(3)], mat)

    def lathe(self, prof, pos=(0, 0, 0), axis=(0, 1, 0), n=16, mat='paint'):
        """Profile of (radius, height) revolved around an axis."""
        q = V((0, 0, 1)).rotation_difference(V(axis).normalized()).to_matrix()
        rings = []
        for r, h in prof:
            r = max(r, .0015)
            rings.append([V(pos) + q @ V((r*math.cos(2*math.pi*(i+.5)/n), r*math.sin(2*math.pi*(i+.5)/n), h)) for i in range(n)])
        return self.loft(rings, mat)

    def ring(self, r0, r1, h, n=24, mat='steel'):
        """Hollow rim around the X axis."""
        P = [(r0, -h), (r1, -h), (r1, h), (r0, h)]
        vs = [(x, r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for r, x in P for i in range(n)]
        return self.mesh(vs, [(k*n+i, k*n+(i+1) % n, ((k+1) % 4)*n+(i+1) % n, ((k+1) % 4)*n+i) for k in range(4) for i in range(n)], mat)

    def cyl(self, p0, p1, r0, r1=None, n=12, mat='steel'):
        d = V(p1) - V(p0)
        return self.lathe([(r0, 0), (r0 if r1 is None else r1, d.length)], p0, d, n, mat)

    def tube(self, pts, r, n=8, mat='steel'):
        for a, b in zip(pts, pts[1:]): self.cyl(a, b, r, n=n, mat=mat)

    def rivet(self, p, n, r=.02):
        m = self.stack[-1]
        self.rivets.append((m @ V(p), (m.to_3x3() @ V(n)).normalized(), r, self.cur))

    def rline(self, a, b, n, sp=.14, r=.02, ends=True):
        a, b = V(a), V(b); k = max(1, round((b-a).length/sp))
        for i in range(k+1):
            if ends or 0 < i < k: self.rivet(a.lerp(b, i/k), n, r)

    def rquad(self, c, inset=.05, sp=.14, r=.02):
        """Rivets around a planar quad face, facing away from self.center."""
        c = [V(p) for p in c]; mid = sum(c, V())/4
        n = (c[1]-c[0]).cross(c[3]-c[0]).normalized()
        if n.dot(mid - self.center) < 0: n = -n
        q = []
        for i in range(4):
            u = (c[(i+1) % 4]-c[i]).normalized(); w = (c[i-1]-c[i]).normalized()
            s = max(.3, u.cross(w).length)
            q.append(c[i] + (u+w)*inset/s)
        for i in range(4):
            a, b = q[i], q[(i+1) % 4]; k = max(1, round((b-a).length/sp))
            for j in range(k): self.rivet(a.lerp(b, j/k), n, r)
        return mid, n

    def rcircle(self, c, axis, R, n, r=.02, normal=None):
        q = V((0, 0, 1)).rotation_difference(V(axis).normalized()).to_matrix()
        for i in range(n):
            a = 2*math.pi*(i+.5)/n; d = q @ V((math.cos(a), math.sin(a), 0))
            self.rivet(V(c)+d*R, axis if normal is None else d, r)

    # --- surface details, placed in a frame() ---
    def visor(self, pos, n, w=.3, h=.13, slit=True, up=(0, 0, 1)):
        self.push(frame(pos, n, up))
        self.box((-w/2, -h/2, -.02), (w/2, h/2, .03))
        if slit: self.box((-w*.36, -.012, 0), (w*.36, .012, .034), 'dark')
        self.cyl((-w*.4, h/2+.008, .02), (w*.4, h/2+.008, .02), .016, n=6)
        for x in (-w*.42, w*.42): self.rivet((x, -h*.33, .03), (0, 0, 1), .013)
        self.pop()

    def hatch(self, pos, n, w, h, up=(0, 0, 1), sp=.16):
        self.push(frame(pos, n, up))
        self.box((-w/2, -h/2, -.03), (w/2, h/2, .028))
        for y in (-h*.32, h*.32):
            self.box((-w/2-.03, y-.025, .0), (-w/2+w*.35, y+.025, .042), 'paint')
            self.cyl((-w/2-.03, y-.05, .025), (-w/2-.03, y+.05, .025), .02, n=6)
        self.tube([(w*.3, -.07, .028), (w*.3, -.07, .07), (w*.3, .07, .07), (w*.3, .07, .028)], .011, 6)
        i = .035
        for a, b in (((-w/2+i, h/2-i), (w/2-i, h/2-i)), ((-w/2+i, -h/2+i), (w/2-i, -h/2+i))):
            self.rline((*a, .028), (*b, .028), (0, 0, 1), sp, .014)
        self.pop()

    def louvre(self, pos, n, w, h, k=5, up=(0, 0, 1)):
        self.push(frame(pos, n, up))
        self.box((-w/2, -h/2, -.02), (w/2, h/2, .012), 'dark')
        for i in range(k):
            y = -h/2 + h*(i+.5)/k; t = h/k*.36
            self.mesh([(-w/2, y-t, .008), (w/2, y-t, .008), (w/2, y+t, .008), (-w/2, y+t, .008),
                       (-w/2, y-t, .045), (w/2, y-t, .045)],
                      [(0, 1, 2, 3), (0, 1, 5, 4), (4, 5, 2, 3), (0, 4, 3), (1, 5, 2)])
        for s in (-1, 1):
            self.box((s*w/2-.018, -h/2-.02, -.02), (s*w/2+.018, h/2+.02, .05))
            self.box((-w/2, s*(h/2+.01)-.012, -.02), (w/2, s*(h/2+.01)+.012, .05))
        self.pop()

    def lathe_wheel(self, prof, n=20, mat='steel'):
        self.lathe(prof, axis=(1, 0, 0), n=n, mat=mat)


def convex(pts):
    pts = sorted(set((round(a, 5), round(b, 5)) for a, b in pts))
    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0]-h[-2][0])*(p[1]-h[-2][1])-(h[-1][1]-h[-2][1])*(p[0]-h[-2][0]) <= 0: h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def belt_outline(circles, inset=0, n=64):
    return convex([(y+(r-inset)*math.cos(2*math.pi*i/n), z+(r-inset)*math.sin(2*math.pi*i/n))
                   for y, z, r in circles for i in range(n)])


def belt_nodes(circles, pitch):
    p = [V(q) for q in belt_outline(circles, 0, 96)]; p.append(p[0])
    L = [0]
    for a, b in zip(p, p[1:]): L.append(L[-1]+(b-a).length)
    n = round(L[-1]/pitch); out = []; k = 0
    for i in range(n):
        s = L[-1]*i/n
        while L[k+1] < s: k += 1
        out.append(p[k].lerp(p[k+1], (s-L[k])/(L[k+1]-L[k])))
    return out


def link_matrices(circles, pitch, x):
    """One matrix per track link: X across, Y along travel, Z outward (belt runs CCW in the YZ plane)."""
    nd = belt_nodes(circles, pitch); ms = []
    for a, b in zip(nd, nd[1:]+nd[:1]):
        d = (b-a).normalized(); c = (a+b)/2
        m = Matrix(((-1, 0, 0), (0, d.x, d.y), (0, d.y, -d.x))).transposed().to_4x4()
        m.translation = V((x, c.x, c.y)); ms.append(m)
    return ms
