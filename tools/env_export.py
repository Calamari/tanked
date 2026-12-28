"""Export, map layout and showcase renders for the desert kit (stages of env_build.py)."""
import bpy, json, math, os, random
from mathutils import Matrix, Vector, noise

HALF, STEP = 150.0, 5.0       # terrain half size and grid step, metres
def height(x, y):
    """Flat town, dunes around it."""
    r = math.hypot(x, y); k = min(1, max(0, (r-72)/50)); k = k*k*(3-2*k)
    return k*(5.5+7*noise.noise(Vector((x*.017, y*.026, 1.3)))+2.5*noise.noise(Vector((x*.05, y*.045, 7))))

# half the town; the other half is the same rotated by 180 degrees, so both teams get equal ground
HALF_TOWN = [('Market_Gate', 0, 27, 0), ('Market_Arcade', 17.5, 0, 90), ('Stall_Spices', -7.5, 14, 180), ('Stall_Fruit', 7.5, 14, 180), ('Stall_Pottery', -12.5, 8.5, -90), ('Stall_Spices', 12.5, 8.5, 90),
    ('Obelisk', -31, 3.5, 0), ('Well', 31, 4.5, 20), ('Cart', -19, 18.6, 90), ('Crates', 11.5, 13.5, 10), ('Amphorae', -11.6, 12.4, 0), ('Amphorae', 14.6, 5.6, 40),
    ('House_Large', -19, 25, 180), ('House_Small', -34, 12, -90), ('Shop', 20, 24.5, 180), ('House_Dome', 37, 12.5, 90),
    ('House_Small', -13, 44, 180), ('House_Dome', 14, 45, 180), ('House_Large', -30.5, 42, -90), ('House_Small', 32, 41, 90), ('Shop', -46, 24, -90), ('House_Small', 47, 25, 90), ('House_Dome', -47, 6, -90), ('House_Large', 49, 6, 90),
    ('Wall_Straight', -22, 52, 0), ('Wall_Straight', -27.2, 52, 0), ('Wall_Broken', 21.5, 52, 0), ('Wall_Straight', 26.8, 52, 0), ('Wall_Straight', 40, 33, 90), ('Wall_Broken', -40, 34, 90), ('Wall_Broken', -39, 40, 90),
    ('Sandbags', 9.5, 56.5, 0), ('Sandbags', -10, 57, 8), ('Sandbags', 36, 55, -25), ('Sandbags', -38, 55, 20), ('Crates', 13.5, 57, 30), ('Crates', -20.5, 36, 0), ('Crates', 26, 36, 45), ('Cart', 41.5, 19.5, 15), ('Cart', -39.5, 18.5, 190),
    ('Palm_Tall', -13.6, 19.6, 120), ('Palm_Short', 44, 35, 0), ('Palm_Twin', -40.5, 1.5, 90), ('Palm_Tall', 20.5, 31, 200), ('Palm_Twin', 8.6, 50.5, 100), ('Palm_Short', -6.6, 36, 60), ('Palm_Tall', -38.5, 27, 120), ('Palm_Short', 40.5, 41, 10), ('Palm_Twin', 55, 18, 0),
    ('Palm_Tall', -55, 16, 270), ('Palm_Tall', 48, 47, 20), ('Palm_Twin', -48, 49, 180), ('Palm_Short', 17, 62, 0), ('Palm_Tall', -18, 64, 90), ('Palm_Short', -57, 34, 40), ('Rock_Large', 62, 30, 30), ('Rock_Large', -64, 22, 100), ('Rock_Large', 30, 68, 0), ('Rock_Large', -34, 70, 200),
    ('Rock_Large', 55, 62, 60), ('Bush_Dry', 20, 57, 0), ('Bush_Dry', -12, 60, 40), ('Bush_Dry', 58, 40, 0), ('Bush_Dry', -58, 46, 80), ('Bush_Dry', 42, 58, 10), ('Bush_Dry', -44, 62, 0), ('Bush_Dry', 66, 12, 0), ('Bush_Dry', 9, 38, 0)]
# training course: drive along -Y from the start, targets left and right. Metres, relative to the start line.
TRAINING = [('Scarecrow_Target', 0, -22, 0), ('Scarecrow_Target', -7, -30, -10), ('Scarecrow_Target', 7, -30, 10), ('CrateStack_Small', -9, -40, 10), ('CrateStack_Small', 9, -42, -20), ('Scarecrow', -5, -48, 0), ('Scarecrow', -7.5, -49, -12), ('Scarecrow', -10, -48, 9),
    ('CrateStack_Pyramid', 8, -55, -12), ('Scarecrow_Target', 8, -58, 0), ('CrateStack_Tall', -9, -62, 20), ('Wall_Straight', 0, -70, 0), ('Scarecrow_Target', -1.2, -73, 0), ('Scarecrow_Target', 1.2, -73, 0), ('CrateStack_Tall', 6.5, -76, 0), ('CrateStack_Tall', 10.5, -76, 8),
    ('CrateStack_Pyramid', -7, -80, 15), ('Scarecrow', 14, -86, -20), ('Scarecrow', -14, -86, 20), ('Scarecrow_Target', 0, -95, 0), ('CrateStack_Pyramid', -5, -97, 0), ('CrateStack_Pyramid', 5, -97, 0)]
SPAWNS = [[(-14, 78), (0, 80), (14, 78)], [(14, -78), (0, -80), (-14, -78)]]
def items():
    out = [('ClockTower', 0, 0, 0)]
    for n, x, y, a in HALF_TOWN: out += [(n, x, y, a), (n, -x, -y, (a+180) % 360)]
    rnd = random.Random(8)
    for i in range(26): a = rnd.uniform(0, 6.283); r = rnd.uniform(92, 135); out.append((rnd.choice(['Palm_Tall', 'Palm_Short', 'Palm_Twin', 'Rock_Large', 'Bush_Dry', 'Bush_Dry']), round(r*math.cos(a), 1), round(r*math.sin(a), 1), rnd.randrange(360)))
    return [(n, x, y, round(height(x, y), 2)-(.15 if math.hypot(x, y) > 72 else 0), a) for n, x, y, a in out]


def footprint(E, n, x, y, a, zmax=2.5):
    """Corner boxes of everything low enough for a tank to touch."""
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z')
    return [[(M @ Vector((c[u].x, c[v].y, 0))).to_2d() for u, v in (('lo', 'lo'), ('hi', 'lo'), ('hi', 'hi'), ('lo', 'hi'))] for c in E['KIT'][n]['chunks'] if c['lo'].z < zmax]
def sat(p, q):
    for P in (p, q):
        for i in range(4):
            d = P[(i+1) % 4]-P[i]; n = Vector((d.y, -d.x)); a = [v.dot(n) for v in p]; b = [v.dot(n) for v in q]
            if max(a) <= min(b)+1e-6 or max(b) <= min(a)+1e-6: return False
    return True


def map_check(E):
    """No overlapping assets, and a Mark IV can reach the enemy spawn by several lanes without breaking anything."""
    it = items(); fp = [footprint(E, n, x, y, a, 99) for n, x, y, z, a in it]; low = [footprint(E, n, x, y, a) for n, x, y, z, a in it]; ov = []
    for i in range(len(it)):
        for j in range(i+1, len(it)):
            if math.hypot(it[i][1]-it[j][1], it[i][2]-it[j][2]) < 14 and any(sat(p, q) for p in low[i] for q in low[j]): ov.append((it[i][0], it[i][1:3], it[j][0], it[j][1:3]))
    print('items', len(it), 'overlaps', ov); g = 1.0; R = 3.2; N = 90; block = set()
    for f, t in zip(low, it):
        if t[0] == 'Bush_Dry': continue
        for q in f:
            cx = sum((v for v in q), Vector((0, 0)))/4; ax = [(q[1]-q[0]), (q[3]-q[0])]; h = [a.length/2 for a in ax]; u = [a.normalized() if a.length > 0 else Vector((1, 0)) for a in ax]
            for i in range(int(cx.x-h[0]-h[1]-R)-1, int(cx.x+h[0]+h[1]+R)+2):
                for j in range(int(cx.y-h[0]-h[1]-R)-1, int(cx.y+h[0]+h[1]+R)+2):
                    d = Vector((i, j))-cx
                    if math.hypot(max(abs(d.dot(u[0]))-h[0], 0), max(abs(d.dot(u[1]))-h[1], 0)) < R: block.add((i, j))
    def reach(extra=()):
        s = (0, 80); seen = {s: None}; q = [s]
        for c in q:
            if c == (0, -80):
                path = []; 
                while c: path.append(c); c = seen[c]
                return path
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                e = (c[0]+d[0], c[1]+d[1])
                if e not in seen and max(map(abs, e)) <= N and e not in block and e not in extra: seen[e] = c; q.append(e)
    lanes = []; extra = set()
    while (p := reach(extra)) and len(lanes) < 6:
        lanes.append(min(p, key=lambda c: abs(c[1]))[0]); extra |= {(c[0]+i, c[1]+j) for c in p if abs(c[1]) < 66 for i in range(-5, 6) for j in range(-5, 6)}
    if os.environ.get('ASCII'): print('\n'.join(''.join('#' if (x, y) in block else '.' for x in range(-70, 71, 2)) for y in range(70, -71, -2)))
    print('separate undamaged lanes for a Mark IV cross the middle at x =', lanes); return ov, lanes


def rb(v): return [round(v[0]/.28, 2), round(v[2]/.28, 2), round(-v[1]/.28, 2)]
def lua(v):
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, dict): return '{ '+', '.join(f'{k} = {lua(x)}' for k, x in v.items())+' }'
    if isinstance(v, (list, tuple)): return '{ '+', '.join(map(lua, v))+' }' if v else '{}'
    return f'{v:g}' if isinstance(v, float) else str(v)


def data(E):
    r = {}
    for n, K in E['KIT'].items():
        ch = [dict(n=c['name'], k=c['kind'], v=round(c['vol'], 3), g=c['ground'], m=c['m'], p=rb(c['c']), s=[round((c['hi'][i]-c['lo'][i])/.28, 2) for i in (0, 2, 1)], l=[x for j, w in c['links'].items() for x in (j+1, w)]) for c in K['chunks']]
        r[n] = dict(radius=round(max(max(c['lo'].length, c['hi'].length) for c in K['chunks'])/.28+2, 1), chunks=ch, loose=bool(K['p'].get('loose')), effect=bool(K['p'].get('effect')))
    return r


def write_lua(E):
    d = data(E); G = f"{E['ROOT']}/game"; os.makedirs(G, exist_ok=True)
    with open(f'{G}/DesertCatalog.luau', 'w') as f:
        f.write('-- GENERATED by tools/env_build.py export. Studs, relative to the ground centre, front = -Z.\n-- n name, k kind, v volume m3, g touches ground, m worst support cost it tolerates, p centre, s size, l { neighbour, hold, ... } (see Support.luau)\nlocal C: { [string]: any } = {}\n')
        for n, a in d.items(): f.write(f"C.{n} = {{ radius = {a['radius']}, {'loose = true, ' if a['loose'] else ''}{'effect = true, ' if a['effect'] else ''}chunks = {{\n"+''.join(f'\t{lua(c)},\n' for c in a['chunks'])+'} }\n')
        f.write('return C\n')
    n = int(2*HALF/STEP)+1; hs = [round(height(-HALF+i*STEP, HALF-j*STEP)/.28, 1) for j in range(n) for i in range(n)]
    with open(f'{G}/DesertMap.luau', 'w') as f:
        f.write('-- GENERATED by tools/env_build.py export. items: { asset, x, y, z, yaw degrees } in studs.\nlocal M = {}\nM.items = {\n'+''.join(f"\t{lua([i[0], *rb((i[1], i[2], i[3])), i[4]])},\n" for i in items())+'}\n')
        f.write('-- training course relative to its start line, driving towards +Z\nM.training = {\n'+''.join(f"\t{lua([n, *rb((x, y, 0)), a])},\n" for n, x, y, a in TRAINING)+'}\n')
        f.write(f'M.spawns = {lua([[rb((x, y, height(x, y)+1)) for x, y in t] for t in SPAWNS])}\nM.terrain = {{ half = {round(HALF/.28, 2)}, step = {round(STEP/.28, 4)}, n = {n}, heights = {{\n'+''.join('\t'+', '.join(f'{h:g}' for h in hs[k*n:k*n+n])+',\n' for k in range(n))+'} }\nreturn M\n')


def export(E, names):
    from build_export import export_sel
    for n in names:
        K = E['KIT'][n]
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        root = bpy.data.objects.new(n, None); bpy.context.scene.collection.objects.link(root); L = [('Intact', K['intact'], Vector())]+[(c['name'], c['mesh'], c['c']) for c in K['chunks']]
        for s, me, c in L:
            m = me.copy(); m.transform(Matrix.Scale(1/.28, 4)); o = bpy.data.objects.new(f'{n}_{s}', m); m.name = f'{n}_{s}_mesh'; o.location = c/.28; o.parent = root; bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update(); [o.select_set(True) for o in bpy.data.objects]; export_sel(f"{E['OUT']}/{n}")
        print('EXPORTED', n, len(L), flush=True)


def ground(E):
    n = int(2*HALF/STEP)*2+1; s = STEP/2; me = bpy.data.meshes.new('T'); me.from_pydata([(-HALF+i*s, -HALF+j*s, height(-HALF+i*s, -HALF+j*s)) for j in range(n) for i in range(n)], [], [(j*n+i, j*n+i+1, j*n+n+i+1, j*n+n+i) for j in range(n-1) for i in range(n-1)]); me.shade_smooth()
    me.materials.append(E['sand']()); bpy.context.scene.collection.objects.link(bpy.data.objects.new('Terrain', me))


def tank(name, M):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{os.path.dirname(os.path.dirname(os.path.abspath(__file__)))}/models/tanks/{name}.glb'); new = [o for o in bpy.data.objects if o not in before]; r = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(r)
    for o in new:
        if o.parent is None: o.parent = r
        if 'Link' in o.name: o.hide_render = True
    r.matrix_world = M @ Matrix.Scale(.28, 4); return new


def crash(E, out):
    """Runs the same solver the game uses, then lets the loose pieces fall with real rigid-body physics."""
    K = E['KIT']['House_Large']; al = set(range(len(K['chunks']))); ty = 1.2; hit = E['hit_box'](K, (-3.6, ty-4.2, 0), (2.4, 9, 2.8)); fall, _ = E['solve'](K, al-hit); print('CRASH hit', len(hit), 'fall', len(fall), 'stand', len(al)-len(hit)-len(fall))
    E['stage']((-13.5, 17, 6.2), (-.5, 1.5, 2.2), 36, (1600, 950), 16, sun=(50, 0, 215)); sc = bpy.context.scene; obs = E['put']('House_Large', intact=False); T_ = tank('MarkIV', Matrix.Translation((-.6, ty, 0)))
    def body(L, kind, shape, **kw):
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; bpy.ops.rigidbody.objects_add(type=kind)
        for o in L:
            o.rigid_body.collision_shape = shape; o.rigid_body.use_margin = True; o.rigid_body.collision_margin = .005
            for k, v in kw.items(): setattr(o.rigid_body, k, v)
    lo = [o for i, o in enumerate(obs) if i in hit | fall]; st = [o for i, o in enumerate(obs) if i not in hit | fall]
    body(lo, 'ACTIVE', 'CONVEX_HULL', friction=.8, linear_damping=.1); body(st+[bpy.data.objects['G']]+[o for o in T_ if o.type == 'MESH' and not o.hide_render and 'Link' not in o.name], 'PASSIVE', 'MESH')
    sc.rigidbody_world.point_cache.frame_end = 60
    for f in range(1, 27): sc.frame_set(f)
    E['shoot'](f'{out}/crash.png')


def blast(E, out):
    """A shell hits a crate pyramid and a target: solver decides what goes, rigid bodies fly."""
    E['stage']((-5.4, 10.5, 2.6), (.2, -1, 1.7), 34, (1600, 900), 16, sun=(50, 0, 200)); sc = bpy.context.scene; fly = []; still = [bpy.data.objects['G']]
    for n, x, p in (('CrateStack_Pyramid', 1.6, (1.3, .55, 1.3)), ('Scarecrow_Target', -2.6, (-2.55, .35, 1.1))):
        K = E['KIT'][n]; al = set(range(len(K['chunks']))); q = Vector(p)-Vector((x, 0, 0)); hit = E['hit_ball'](K, q, 1.4*1.3); fall, _ = E['solve'](K, al-hit); obs = E['put'](n, Matrix.Translation((x, 0, 0)), intact=False); print('BLAST', n, 'thrown', len(hit), 'dropped', len(fall), 'standing', len(al-hit-fall))
        for i, o in enumerate(obs):
            if i in hit: d = K['chunks'][i]['c']-q; f = 1-.7*max(0, d.length-.45)/1.82; v = (d.normalized()*9.8*f+Vector((0, 0, 3.4)))*1.3; fly.append((o, v))
            elif i in fall: fly.append((o, Vector()))
            else: still.append(o)
    def add(L, t, sh): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]; bpy.ops.rigidbody.objects_add(type=t); [setattr(o.rigid_body, 'collision_shape', sh) for o in L]
    add(still, 'PASSIVE', 'MESH'); add([o for o, _ in fly], 'ACTIVE', 'CONVEX_HULL')
    for o, v in fly:      # carried for two frames, then released with that speed
        r = o.rigid_body; r.kinematic = True; r.keyframe_insert('kinematic', frame=1); r.keyframe_insert('kinematic', frame=3); r.kinematic = False; r.keyframe_insert('kinematic', frame=4); p = o.location.copy()
        for f in (1, 3): o.location = p+v*(f-1)/24; o.rotation_euler = (v.y*.03*(f-1), -v.x*.03*(f-1), 0); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    for f in range(1, 9): sc.frame_set(f)
    E['shoot'](f'{out}/blast.png')


def main(A, E):
    a = A[1:]; ASSETS, load = E['ASSETS'], E['load']; prev = f"{E['OUT']}/previews"
    if A[0] == 'export':
        E['reset'](); N = a or list(ASSETS); [load(n) for n in N]
        if not a: write_lua(E)
        export(E, N)
    if A[0] == 'map': E['reset'](); [load(n, False) for n in ASSETS]; write_lua(E); map_check(E)
    if A[0] == 'blend':
        for f in ('desert_kit', 'desert_town'):
            E['reset'](); [load(n) for n in ASSETS]; x = y = 0
            for n, X, Y, Z, r in (items() if f == 'desert_town' else [(n, i % 6*13, -(i//6)*13, 0, 0) for i, n in enumerate(ASSETS)]):
                c = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c); E['put'](n, Matrix.Translation((X, Y, Z)) @ Matrix.Rotation(math.radians(r), 4, 'Z'), f == 'desert_town', c)
            if f == 'desert_town': ground(E); print('TOWN', len(items()), 'assets', sum(E['KIT'][i[0]]['itris'] for i in items()), 'tris intact', sum(len(E['KIT'][i[0]]['chunks']) for i in items()), 'chunks')
            bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.context.preferences.filepaths.save_version = 0; p = f"{E['OUT']}/{f}.blend"; bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
    if A[0] == 'render':
        E['reset']()
        if a[0] == 'sheet': [load(n) for r in a[1:] for n in E['SHEET'][int(r)]]; E['sheets'](prev, [int(r) for r in a[1:]])
        if a[0] == 'crash': load('House_Large'); crash(E, prev)
        if a[0] == 'blast': load('CrateStack_Pyramid'); load('Scarecrow_Target'); blast(E, prev)
        if a[0] == 'training':
            [load(n) for n in sorted({t[0] for t in TRAINING})]
            for n, x, y, r in TRAINING: E['put'](n, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(r), 4, 'Z'))
            tank('RenaultFT', Matrix.Translation((2.6, -10.5, 0)) @ Matrix.Rotation(math.radians(176), 4, 'Z')); E['stage']((-3.4, 0, 4.4), (.6, -40, .3), 34, (1600, 900), 16, sun=(50, 0, 160)); E['shoot'](f'{prev}/training.png')
        if a[0] in ('map', 'street'):
            [load(n) for n in ASSETS if n != 'Rubble']
            for n, x, y, z, r in items(): E['put'](n, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(r), 4, 'Z'))
            ground(E)
            if a[0] == 'map': E['stage']((-62, 100, 62), (2, 2, 0), 36, (1800, 1050), 12, ground=False, sun=(48, 0, 205))
            else: [tank(t, Matrix.Translation(p) @ Matrix.Rotation(math.radians(r), 4, 'Z')) for t, p, r in (('RenaultFT', (3, 22, 0), 165), ('A7V', (-3.4, 38, 0), 176))]; E['stage']((5.8, 50, 3.6), (-1.2, 14, 5.2), 30, (1600, 1000), 14, ground=False, sun=(50, 0, 215))
            E['shoot'](f'{prev}/{a[0]}.png')
