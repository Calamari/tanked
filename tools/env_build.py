"""blender -b -P tools/env_build.py -- [--kit=village] <stage> [assets]          (default kit: desert)
stages: check | look <png> <assets> | sheet <png> | bake [assets] | export [assets] | map | blend | render map|street|crash|blast|training|sheet <0-3>"""
import bpy, bmesh, sys, os, json, math, time, random, heapq, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from env_lib import *
import importlib
A = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['none']
KITNAME = next((a[6:] for a in A if a.startswith('--kit=')), 'desert'); A = [a for a in A if not a.startswith('--kit=')]
ASSETS = importlib.import_module('env_parts' if KITNAME == 'desert' else f'{KITNAME}_parts').ASSETS; L = importlib.import_module(f'{KITNAME}_map')
import env_materials as EM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = f'{ROOT}/models/{KITNAME}'; TEX = f'{OUT}/textures'; STUD = .28
KIT = {}; IC = MATS.index('core')
CLASS_COL = dict(plaster='C9A673', plasterIn='9C8058', roof='B89A70', trim='3E7C86', stone='D2B27C', stonetrim='DCC08C', tile='2C8C91', rug='8C2A22')
COLLAPSE_AT = .45        # everything falls once less than this share of the footprint still stands


def reset(): bpy.ops.wm.read_factory_settings(use_empty=True); KIT.clear()


def assemble(name, tex=True):
    """-> (builder, bake mesh with UVs, core faces)"""
    b = Env(zlib.crc32(name.encode()) % 9999); b.center = V((0, 0, 1)); ASSETS[name]['build'](b); bm = b.bm; bm.normal_update()
    core = [([v.co.copy() for v in f.verts], f.normal.copy(), f[b.g]) for f in bm.faces if f.material_index == IC]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == IC], context='FACES'); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0008)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    while len(me.materials) < len(MATS): me.materials.append(None)
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    if tex:
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002, correct_aspect=True, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
        uv = me.uv_layers[0].data; inner = {MATS.index('plasterIn'), MATS.index('boardIn')}
        for f in me.polygons:
            if f.material_index in inner:
                for l in f.loop_indices: uv[l].uv = uv[l].uv*.5
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(margin=.0025, rotate=True, scale=True); bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
        k = .14 if core else 0; n = len(me.loops); a = np.empty(n*2, np.float32); me.uv_layers[0].data.foreach_get('uv', a); a = a.reshape(-1, 2); a[:, 1] = k+.005*(k > 0)+a[:, 1]*(1-k-.005*(k > 0)); me.uv_layers[0].data.foreach_set('uv', a.ravel())
    else: me.uv_layers.new(name='UVMap')
    return b, o, core


def core_uv(pts, n, rnd, half=None):
    """Crack faces share one 6.0 x 0.8 m strip at the bottom of the texture. half: 0 = left part (brick), 1 = right part (wood)."""
    e = max((b-a for a, b in zip(pts, pts[1:]+pts[:1])), key=lambda d: d.length).normalized(); w = n.cross(e); q = [(p.dot(e), p.dot(w)) for p in pts]
    x0, y0 = min(p[0] for p in q), min(p[1] for p in q); W, H = max(p[0] for p in q)-x0, max(p[1] for p in q)-y0; L_ = 6 if half is None else 3; s = min(1, (L_-.1)/max(W, .01), .74/max(H, .01)); ox = 3*(half or 0)+.02+rnd.uniform(0, L_-.06-W*s); oy = rnd.uniform(0, .76-H*s)
    return [((ox+(x-x0)*s)/6, .003+(oy+(y-y0)*s)/.8*.134) for x, y in q]


def mesh_of(name, vs, fs, us, ns, mi, mats):
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.uv_layers.new(name='UVMap').data.foreach_set('uv', [c for f in us for p in f for c in p])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', mi); me.shade_smooth(); me.normals_split_custom_set([n for f in ns for n in f]); me.update(); return me


def flatmats(p):
    r = []
    for k in MATS:
        h = {'plaster': p.get('plaster'), 'paintwood': p.get('paintwood') or p.get('trim'), 'brick': p.get('brick'), 'rubblestone': p.get('stone'), 'flag': '26406F', 'trim': p.get('trim'), 'stone': p.get('stone'), 'clothA': p.get('clothA'), 'clothB': p.get('clothB')}.get(k) or CLASS_COL.get(k) or (EM.K[k][0] if k in EM.K else None) or 'B0A080'; r.append(EM.flat(f'{k}_{h}', lin_(h), .85))
    return r
def lin_(h): return EM.lin(h)


def load(name, tex=True):
    p = ASSETS[name]; has = tex and os.path.exists(f'{TEX}/{name}_Normal.png'); b, o, core = assemble(name, tex); me = o.data; rnd = random.Random(3)
    mats = [EM.final(name, TEX)] if has else flatmats(p); uv = me.uv_layers[0].data; grp = me.attributes['grp'].data; cn = me.corner_normals; D = {g: ([], [], [], [], [], {}) for g in b.groups}; A = ([], [], [], [], [], {})
    for f in me.polygons:
        for d in (D[b.groups[grp[f.index].value]], A):
            vs, fs, us, ns, mi, mp = d; ix = []
            for v in f.vertices:
                if v not in mp: mp[v] = len(vs); vs.append(me.vertices[v].co.copy())
                ix.append(mp[v])
            fs.append(ix); us.append([tuple(uv[l].uv) for l in f.loop_indices]); ns.append([cn[l].vector.copy() for l in f.loop_indices]); mi.append(0 if has else f.material_index)
    for pts, n, g in core:
        vs, fs, us, ns, mi, mp = D[b.groups[g]]; k = len(vs); vs += pts; fs.append(list(range(k, k+len(pts)))); us.append(core_uv(pts, n, rnd, None if not p.get('theme') else int(b.cls[b.groups[g]] in ('Roof', 'Wood')))); ns.append([n]*len(pts)); mi.append(0 if has else IC)
    ch = []
    for g in b.groups:
        vs, fs, us, ns, mi, _ = D[g]
        if not fs: continue
        lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)]); c = (lo+hi)/2; tr = BVHTree.FromPolygons(vs, fs)
        smp = [(Vector(v), None) for v in vs]+[(sum((vs[i] for i in f), Vector())/len(f), nn[0]) for f, nn in zip(fs, ns)]
        vol = 0
        for f in fs:
            for i in range(1, len(f)-1): vol += (vs[f[0]]-c).dot((vs[f[i]]-c).cross(vs[f[i+1]]-c))/6
        ch.append(dict(name=g, kind=b.cls[g], lo=lo, hi=hi, c=c, bvh=tr, smp=smp, vol=max(abs(vol), .004), mesh=mesh_of(f'{name}_{g}', [v-c for v in vs], fs, us, ns, mi, mats), tris=sum(len(f)-2 for f in fs)))
    vs, fs, us, ns, mi, _ = A; intact = mesh_of(f'{name}_Intact', vs, fs, us, ns, mi, mats); bpy.data.objects.remove(o)
    links(ch, p.get('base', 0)); K = KIT[name] = dict(p=p, chunks=ch, intact=intact, itris=sum(len(f)-2 for f in fs)); 
    for c in ch: c['m'] = 99
    cost = solve(K, set(range(len(ch))))[1]; K['floating'] = [ch[i]['name'] for i in range(len(ch)) if i not in cost]
    for i, c in enumerate(ch): c['m'] = cost.get(i, 99)      # a chunk falls once it is held worse than when it was built
    return K


def links(ch, base=0):
    """Who touches whom, and how: 0 = resting on top, 1 = side by side, 2 = hanging below."""
    for c in ch: c['ground'] = c['lo'].z < base+.06; c['links'] = {}
    for i, a in enumerate(ch):
        for j in range(i+1, len(ch)):
            b = ch[j]
            if any(a['lo'][k] > b['hi'][k]+.03 or b['lo'][k] > a['hi'][k]+.03 for k in range(3)): continue
            n = Vector(); hits = 0
            for s, t, sg in ((a, b, 1), (b, a, -1)):
                for p, nn in s['smp']:
                    r = t['bvh'].find_nearest(p, .03)
                    if r[0] is None: continue
                    hits += 1
                    if nn is not None and abs(nn.dot(r[1])) > .7: n += nn*sg*3
            if s_ := a['bvh'].overlap(b['bvh']): hits += 2
            if hits < 2: continue
            if n.length < .5:      # interpenetrating or edge contact: judge by the overlap box
                ov = [min(a['hi'][k], b['hi'][k])-max(a['lo'][k], b['lo'][k]) for k in range(3)]; d = b['c']-a['c']; n = Vector((0, 0, 1 if d.z > 0 else -1)) if ov[2] <= min(ov[0], ov[1])+.02 else Vector((1, 0, 0))
            z = n.normalized().z; up = 0 if z > .35 else (2 if z < -.35 else 1); a['links'][j] = up; b['links'][i] = 2-up


def solve(K, alive):
    """-> (falling, cost). Same algorithm as game/Support.luau."""
    ch = K['chunks']; collapse = K['p'].get('collapse', COLLAPSE_AT); g = [i for i in range(len(ch)) if ch[i]['ground']]
    if sum(ch[i]['vol'] for i in g if i in alive) < collapse*sum(ch[i]['vol'] for i in g): return set(alive), {}
    cost = {i: 0 for i in g if i in alive}; q = [(0, i) for i in cost]
    while q:
        d, i = heapq.heappop(q)
        if d > cost[i]: continue
        for j, w in ch[i]['links'].items():
            if j in alive and d+w <= ch[j]['m'] and d+w < cost.get(j, 1e9): cost[j] = d+w; heapq.heappush(q, (d+w, j))
    return {i for i in alive if i not in cost}, cost


def hit_box(K, lo, hi): return {i for i, c in enumerate(K['chunks']) if c['kind'] != 'Deck' and all(c['lo'][k] < hi[k] and c['hi'][k] > lo[k] for k in range(3))}
def hit_ball(K, p, r): return {i for i, c in enumerate(K['chunks']) if (Vector([min(max(p[k], c['lo'][k]), c['hi'][k]) for k in range(3)])-Vector(p)).length < r}


def check(names):
    bad = 0; print(f"{'asset':15s} chunks tris(chunk/intact) | tank through middle: hit+fall/left | shell at front: hit+fall/left")
    for n in names:
        K = KIT[n]; ch = K['chunks']; al = set(range(len(ch))); f0, _ = solve(K, al); lo = [min(c['lo'][k] for c in ch) for k in range(3)]; hi = [max(c['hi'][k] for c in ch) for k in range(3)]
        rx = K['p'].get('ram', 5.6 if n == 'Market_Gate' else 0); t = hit_box(K, (rx-1.6, -99, .0), (rx+1.6, 99, 2.5)); f, _ = solve(K, al-t); z = 1.2 if hi[2] > 3.2 else min(.5, hi[2]*.4); sx = 5.6 if n == 'Market_Gate' else min(hi[0]*.35, 1.1) if hi[0]-lo[0] > 3 and 'Palm' not in n else 0
        rays = [r[0] for c in ch for x in (sx, sx-.3, sx+.3, sx+.6, sx+.85) if (r := c['bvh'].ray_cast((x, 99, z), (0, -1, 0)))[0]]; rays = rays or [r[0] for c in ch for r in (c['bvh'].ray_cast((c['c'].x, 99, c['c'].z), (0, -1, 0)),) if r[0] and c['c'].z < 4]      # nothing in the usual place: aim at a piece
        s = hit_ball(K, max(rays, key=lambda r: r.y), .8) if rays else set(); f2, _ = solve(K, al-s); mt = max(c['tris'] for c in ch)
        prob = [] if K['p'].get('effect') else [x for x in ((f'floating {K["floating"]}' if K['floating'] else ''), 'falls when intact' if f0 else '', 'tank does nothing' if not t and all(c['kind'] != 'Deck' for c in ch) else '', 'shell does nothing' if not s else '', 'mesh too big' if max(K['itris'], mt) >= 20000 else '') if x]; bad += bool(prob)
        print(f"{n:15s} {len(ch):4d} {sum(c['tris'] for c in ch):6d}/{K['itris']:5d}  | {len(t):3d}+{len(f):3d}/{len(al-t-f):3d} | {len(s):3d}+{len(f2):3d}/{len(al-s-f2):3d}  {'  '.join(prob)}")
        if K['floating']: [print('   ', c['name'], [round(v, 2) for v in c['lo']], [round(v, 2) for v in c['hi']]) for c in ch if c['name'] in K['floating']]
    print('problems', bad)


def bake(names):
    os.makedirs(TEX, exist_ok=True)
    for name in names:
        t0 = time.time(); reset(); p = ASSETS[name]; s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = False; b, o, core = assemble(name); me = o.data; N = p['tex']; res = {}
        if core:    # brick strip for crack faces
            bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active
            for x0, x1, k in ((0, 6, IC),) if not p.get('theme') else ((0, 3, IC), (3, 6, MATS.index('boardIn'))):
                f = bm.faces.new([bm.verts.new((60+x, y, 0)) for x, y in ((x0, 0), (x1, 0), (x1, .8), (x0, .8))]); f.material_index = k
                for l, c in zip(f.loops, ((x0/6, 0), (x1/6, 0), (x1/6, .14), (x0/6, .14))): l[uv].uv = c
                f.normal_update()
            bm.to_mesh(me)
        used = {f.material_index for f in me.polygons}; s.render.bake.margin = 5; bpy.context.view_layer.objects.active = o; o.select_set(True)
        for mode, spp in (('color', 6), ('rmm', 2), ('normal', 5)):
            s.cycles.samples = spp; img = bpy.data.images.new(mode, N, N, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Non-Color'
            for i, k in enumerate(MATS): me.materials[i] = EM.bake_mat(k, p, mode, img) if i in used else me.materials[0]
            bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT') if mode == 'normal' else bpy.ops.object.bake(type='EMIT'); a = np.empty(N*N*4, np.float32); img.pixels.foreach_get(a); res[mode] = a.reshape(N, N, 4).clip(0, 1)
        c = res['color'][..., :3]; c = np.where(c <= .0031308, c*12.92, 1.055*np.power(np.maximum(c, 1e-6), 1/2.4)-.055)
        for sfx, d in (('Color', c), ('Roughness', res['rmm'][..., :1]), ('Metalness', res['rmm'][..., 1:2]), ('Normal', res['normal'][..., :3])):
            q = np.ones((N, N, 4), np.float32); q[..., :3] = d; im = bpy.data.images.new(sfx, N, N, alpha=False); im.pixels.foreach_set(q.ravel()); im.filepath_raw = f'{TEX}/{name}_{sfx}.png'; im.file_format = 'PNG'; im.save()
        print(f'BAKED {name} {time.time()-t0:.1f}s', flush=True)


# ------------------------------------------------------------------ scenes
def put(name, M=Matrix(), intact=True, coll=None, skip=()):
    coll = coll or bpy.context.scene.collection; r = []
    for i, c in ([(-1, dict(mesh=KIT[name]['intact'], c=Vector()))] if intact else enumerate(KIT[name]['chunks'])):
        if i in skip: continue
        o = bpy.data.objects.new(c['mesh'].name, c['mesh']); o.matrix_world = M @ Matrix.Translation(c['c']); coll.objects.link(o); r.append(o)
    return r


def stage(cam, target, lens=40, res=(1500, 900), spp=16, ground=True, sun=(52, 0, 40)):
    s = bpy.context.scene; s.render.engine = 'CYCLES'
    if os.environ.get('DRAFT'): spp = 5; res = [r*.6 for r in res]
    res = [int(r) for r in res]; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.max_bounces = 4; s.render.resolution_x, s.render.resolution_y = res; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.50, .68, .92, 1); bg.inputs[1].default_value = .8
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 5; l.color = (1, .88, .70); l.angle = .02; o = bpy.data.objects.new('Sun', l); o.rotation_euler = [math.radians(a) for a in sun]; s.collection.objects.link(o)
    if ground: me = bpy.data.meshes.new('G'); me.from_pydata([(-300, -300, 0), (300, -300, 0), (300, 300, 0), (-300, 300, 0)], [], [(0, 1, 2, 3)]); me.materials.append(L.turf(globals()) if hasattr(L, 'turf') else sand()); s.collection.objects.link(bpy.data.objects.new('G', me))
    c = bpy.data.cameras.new('C'); c.lens = lens; c.clip_end = 2000; co = bpy.data.objects.new('C', c); co.location = cam; co.rotation_euler = (Vector(target)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(co); s.camera = co
def sand():
    g = EM.G('sand'); co = g.n('TexCoord').outputs['Object']; a = g.noise(co, .25, 5); r = g.noise(g.n('Mapping', None, Vector=co, Scale=(1, 5, 1)).outputs[0], .9, 3, .5, 1.2); b = g.n('BsdfPrincipled', None, Base_Color=g.mix(g.step(a, .3, .7), EM.lin('C39A62'), EM.lin('DDBB84')), Roughness=.95, Normal=g.n('Bump', None, Strength=.35, Distance=.12, Height=r).outputs[0]); g.t.links.new(b.outputs[0], g.n('OutputMaterial').inputs[0]); return g.m
def shoot(p): os.makedirs(os.path.dirname(p), exist_ok=True); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True)


SHEET = L.SHEET
def sheets(out, which=(0, 1, 2)):
    for r in which:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        x = 0; row = SHEET[r]; W = []; S = L.SHEETS[r]
        for n in row: w = KIT[n]['intact']; xs = [v.co.x for v in w.vertices]; W.append((min(xs), max(xs)))
        cols = S.get('cols', 99); y = 0; mx = 0
        for i, n in enumerate(row):
            if i and i % cols == 0: mx = max(mx, x); x = 0; y += S.get('row', 5.5)
            put(n, Matrix.Translation((-(x+(W[i][1]-W[i][0])/2), y, -ASSETS[n].get('base', 0))) @ Rz(-14)); x += W[i][1]-W[i][0]+S['gap']
        mx = max(mx, x); d = mx*1.02+S['d']; stage((-mx/2, d, d*S['up']), (-mx/2, S['y'], S['z']), 36, (1700, S['res'])); shoot(f"{out}/{S['name']}.png")


if __name__ == '__main__':
    if A[0] == 'check': reset(); N = A[1:] or list(ASSETS); [load(n, False) for n in N]; check(N)
    if A[0] == 'sheet': reset(); [load(n, False) for r in (A[2:] or '012') for n in SHEET[int(r)]]; sheets(A[1], [int(r) for r in (A[2:] or '012')])
    if A[0] == 'look':      # textured close-up of any assets: look <png name> <assets>
        reset(); [load(n) for n in A[2:]]; SHEET[:] = [A[2:]]; hi = max(v.co.z for n in A[2:] for v in KIT[n]['intact'].vertices); L.SHEETS[:] = [dict(name=os.path.basename(A[1]), gap=1.6, d=3+hi*.35, up=.24, z=hi*.42, y=0, res=950)]; sheets(os.path.dirname(A[1]), [0])
    if A[0] == 'bake': bake(A[1:] or list(ASSETS))
    if A[0] in ('export', 'map', 'blend', 'render'):
        import env_export; env_export.L = L; env_export.main(A, globals())
