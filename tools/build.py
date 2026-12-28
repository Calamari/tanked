"""blender -b -P tools/build.py -- <stage> [part ...]
stages: preview (untextured renders) | check (fit test of every combination) | bake [parts] | export | render"""
import bpy, bmesh, sys, os, json, math, itertools, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from meshlib import *
from parts import PARTS, TANKS, FAR
import materials as MT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, 'models')
TEX = os.path.join(OUT, 'textures'); PREV = os.path.join(OUT, 'previews')
STUD = 0.28              # metres per stud
OBJ = {}                 # part name -> [(suffix, mesh, local matrix)]
SOCK = {}                # part name -> sockets


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); OBJ.clear(); SOCK.clear()


def raw(name):
    b = Builder(); PARTS[name]['build'](b); return b


def unwrapped(b, name, unwrap=True):
    """Single mesh with all groups, unwrapped into one shared texture."""
    me = bpy.data.meshes.new(name); b.bm.normal_update(); b.bm.to_mesh(me)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if unwrap:
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.003, area_weight=0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT'); o.select_set(False)
    else: me.uv_layers.new(name='UVMap')
    return o


def smooth(me):
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))


def make_mesh(name, V_, F, UV, MI, mats):
    me = bpy.data.meshes.new(name); me.from_pydata(V_, [], F)
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [c for f in UV for p in f for c in p])
    me.polygons.foreach_set('material_index', MI)
    for m in mats: me.materials.append(m)
    me.validate(); smooth(me); me.update(); return me


def split(b, o, name, mats, single):
    """Combined mesh -> one mesh per moving group, rivets added, links and wheels instanced."""
    p = PARTS[name]; me = o.data; uvl = me.uv_layers[0].data; grp = me.attributes['grp'].data
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm); ul = bm.loops.layers.uv.active
    data = {g: ([], [], [], []) for g in b.groups}; vmap = {}
    for f in me.polygons:
        g = b.groups[grp[f.index].value]; vs, fs, us, mi = data[g]; idx = []
        for v in f.vertices:
            if (g, v) not in vmap: vmap[g, v] = len(vs); vs.append(me.vertices[v].co.copy())
            idx.append(vmap[g, v])
        fs.append(idx); us.append([tuple(uvl[l].uv) for l in f.loop_indices]); mi.append(0 if single else f.material_index)
    for pos, n, r, gi in b.rivets:
        vs, fs, us, mi = data[b.groups[gi]]; m = frame(pos, n); k = len(vs)
        co, _, fi, _ = bvh.find_nearest(pos); f = bm.faces[fi]; t = [l.vert.co for l in f.loops]; u = [l[ul].uv.to_3d() for l in f.loops]
        c = barycentric_transform(co, *t, *u)
        def uv(i, s): a = 2*math.pi*i/5; return (c.x+math.cos(a)*s*.0012, c.y+math.sin(a)*s*.0012)
        for s, h in ((1, -.12), (.62, .5)):
            for i in range(5): a = 2*math.pi*i/5; vs.append(m @ Vector((r*s*math.cos(a), r*s*math.sin(a), r*h)))
        for i in range(5):
            j = (i+1) % 5; fs.append([k+i, k+j, k+5+j, k+5+i]); us.append([uv(i, 1), uv(j, 1), uv(j, .6), uv(i, .6)]); mi.append(0 if single else f.material_index)
        fs.append([k+5+i for i in range(5)]); us.append([uv(i, .6) for i in range(5)]); mi.append(0 if single else f.material_index)
    bm.free(); out = []
    for gi, g in enumerate(b.groups):
        vs, fs, us, mi = data[g]
        if not fs: continue
        srcs = [x for x in b.groups if x in ('Link', 'Idler', 'Sprocket')]
        if g in srcs: vs = [v - Vector((FAR*(srcs.index(g)+1), 0, .6)) for v in vs]
        if g == 'Link':
            tr = p['track']
            for side, s in (('L', -1), ('R', 1)):
                A, B, C, D = [], [], [], []
                for m in link_matrices(tr['circles'], tr['pitch'], s*tr['x']):
                    k = len(A); A += [m @ v for v in vs]; B += [[i+k for i in f] for f in fs]; C += us; D += mi
                out.append((f'Track_{side}', make_mesh(f'{name}_Track_{side}', A, B, C, D, mats), Matrix()))
            out.append(('TrackLink', make_mesh(f'{name}_TrackLink', vs, fs, us, mi, mats), None))
        elif g in srcs:
            me2 = make_mesh(f'{name}_{g}', vs, fs, us, mi, mats)
            for nm, s, loc in p['copies']:
                if s == g: out.append((nm, me2, Matrix.Translation(loc)))
        else: out.append((g, make_mesh(f'{name}_{g}', vs, fs, us, mi, mats), Matrix()))
    return out


def register(name, parts):
    p = PARTS[name]; so = p.get('sockets', [])
    if not p.get('mirror'): OBJ[name], SOCK[name] = parts, so; return
    OBJ[name+'_R'], SOCK[name+'_R'] = parts, so
    left = []
    for sfx, me, m in parts:
        c = me.copy(); c.name = f'{name}_L_{sfx}'; c.transform(Matrix.Scale(-1, 4, (1, 0, 0))); c.flip_normals(); left.append((sfx, c, m))
    OBJ[name+'_L'] = left; SOCK[name+'_L'] = [(n, t, (-x, y, z), -a) for n, t, (x, y, z), a in so]


def load_kit(textured):
    for name in PARTS:
        tx = textured and os.path.exists(f'{TEX}/{name}_Normal.png')
        if textured and not tx: print('WARNING no textures for', name)
        b = raw(name); o = unwrapped(b, name, textured)
        mats = [MT.final(name, TEX)] if tx else MT.clay()
        register(name, split(b, o, name, mats, tx)); bpy.data.objects.remove(o)


# ------------------------------------------------------------------ assembly
def smat(s): return Matrix.Translation(s[2]) @ Matrix.Rotation(math.radians(s[3]), 4, 'Z')


def resolve(sp, M=Matrix(), yaw=0):
    """Same rule the game needs: hull drops into the well if it is narrow enough, else it rides on top."""
    out = [(sp['base'], M)]; base = {s[0]: s for s in SOCK[sp['base']]}; B, H = PARTS[sp['base']], PARTS[sp['hull']]
    low = H['bottomWidth'] <= B['wellWidth']; hm = M @ smat(base['Hull_Low' if low else 'Hull_High'])
    if not low and B.get('riser'): out.append((B['riser'], M @ smat(base['Hull_Low'])))
    out.append((sp['hull'], hm)); ex = sp.get('extras', {}); holders = [(sp['hull'], hm)]
    if sp.get('turret'):
        t = next(s for s in SOCK[sp['hull']] if s[1] == 'Turret'); tm = hm @ smat(t) @ Matrix.Rotation(math.radians(yaw), 4, 'Z')
        out.append((sp['turret'], tm)); holders.append((sp['turret'], tm))
    if sp.get('sponson'):
        for s in 'LR': sm = M @ smat(base['Sponson_'+s]); out.append((f"{sp['sponson']}_{s}", sm)); holders.append((f"{sp['sponson']}_{s}", sm))
    for h, m in holders:
        for s in SOCK[h]:
            if s[1] == 'Gun' and h.startswith('Turret') and sp.get('turretGun') is False: continue
            if s[1] == 'Gun' and sp.get('gun'): out.append(((sp.get('turretGunPart') or sp['gun']) if h.startswith('Turret') else sp['gun'], m @ smat(s)))
            if s[1] == 'MG' and sp.get('mg'): out.append((sp['mg'], m @ smat(s)))
            if s[0] in ex: out.append((ex[s[0]], m @ smat(s)))
    if 'Tail' in ex: out.append((ex['Tail'], M @ smat(base['Tail'])))
    return out


def place(asm, coll=None, name='Tank'):
    coll = coll or bpy.context.scene.collection; n = 0; obs = []
    root = bpy.data.objects.new(name, None); coll.objects.link(root)
    for part, m in asm:
        e = bpy.data.objects.new(f'{name}.{part}', None); e.empty_display_size = .2; e.matrix_world = m; e.parent = root; coll.objects.link(e)
        for sfx, me, lm in OBJ[part]:
            if lm is None: continue
            o = bpy.data.objects.new(f'{name}.{part}.{sfx}', me); o.parent = e; o.matrix_local = lm; coll.objects.link(o); obs.append(o)
    return root


def combo(b, h, t, i=0):
    g = ['Gun_Puteaux37', 'Gun_6pdr57', 'Gun_Nordenfelt57']; m = ['MG_Hotchkiss8', 'MG_Lewis', 'MG_MG08']
    s = [None, 'Sponson_MarkIVMale', 'Sponson_A7VU', 'Sponson_MarkIVFemale']
    return dict(base=b, hull=h, turret=t, gun=g[i % 3], mg=m[(i//3) % 3], sponson=s[i % 4])


KIND = lambda k: [p for p in PARTS if PARTS[p]['slot'] == k]


# ------------------------------------------------------------------ rendering
def stage(cam, target, lens=50, res=(1400, 900), spp=48, ground=60):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.device = 'CPU'
    s.render.resolution_x, s.render.resolution_y = res; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('W'); s.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (.62, .72, .85, 1); bg.inputs[1].default_value = .75
    for en, rot, col, ang in ((4.2, (50, 0, 35), (1, .93, .82), 3), (1.0, (60, 0, -140), (.7, .8, 1), 20)):
        l = bpy.data.lights.new('L', 'SUN'); l.energy = en; l.color = col; l.angle = math.radians(ang); lo = bpy.data.objects.new('L', l); lo.rotation_euler = [math.radians(a) for a in rot]; s.collection.objects.link(lo)
    me = bpy.data.meshes.new('Ground'); g = ground; me.from_pydata([(-g, -g, 0), (g, -g, 0), (g, g, 0), (-g, g, 0)], [], [(0, 1, 2, 3)]); me.materials.append(MT.flat('ground', (.20, .165, .12), .95)); s.collection.objects.link(bpy.data.objects.new('Ground', me))
    c = bpy.data.cameras.new('C'); c.lens = lens; co = bpy.data.objects.new('C', c); co.location = cam; co.rotation_euler = (Vector(target)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(co); s.camera = co


def shoot(path):
    os.makedirs(os.path.dirname(path), exist_ok=True); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)


def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)


def renders(outdir, spp=48, only=None):
    D = {'RenaultFT': 7.6, 'MarkIV': 12.6, 'A7V': 11.6}
    for t, sp in TANKS.items():
        if only and t not in only: continue
        for v, a in (('front', 48), ('rear', 215)):
            if only and v not in only and {'front', 'rear'} & set(only): continue
            clear(); place(resolve(sp)); d = D[t]; r = math.radians(a)
            stage((d*math.cos(r), d*math.sin(r), d*.36), (0, 0, 1.05), res=(1300, 850), spp=spp); shoot(f'{outdir}/{t}_{v}.png')
    if only and 'grid' not in only: return
    clear(); i = 0
    for r, (b, h) in enumerate(itertools.product(KIND('Base'), KIND('Hull'))):
        for c, t in enumerate(KIND('Turret')):
            place(resolve(combo(b, h, t, i)), name=f'C{i}').matrix_world = Matrix.Translation(((r//3)*17+c*5.6, -(r % 3)*10.5, 0)) @ Rz(-28); i += 1
    stage((22.5, 42, 33), (22.5, -9, 0), lens=33, res=(2400, 1150), spp=spp, ground=200); shoot(f'{outdir}/all_27_combinations.png')


# ------------------------------------------------------------------ fit test
def world_bvh(items):
    vs, fs = [], []
    for part, m in items:
        for sfx, me, lm in OBJ[part]:
            if lm is None: continue
            k = len(vs); mm = m @ lm; vs += [mm @ v.co for v in me.vertices]; fs += [[i+k for i in p.vertices] for p in me.polygons]
    return BVHTree.FromPolygons(vs, fs)


def check():
    bad = 0; n = 0
    for b, h in itertools.product(KIND('Base'), KIND('Hull')):
        sp = dict(base=b, hull=h); asm = resolve(sp); hull = world_bvh([a for a in asm if a[0] == h and True])
        tr = BVHTree.FromPolygons(*(lambda L: ([v.co for me in L for v in me.vertices], [[i+k for i in p.vertices] for me, k in zip(L, [0, len(L[0].vertices)]) for p in me.polygons]))([me for s, me, _ in OBJ[b] if s in ('Track_L', 'Track_R')]))
        hit = len(hull.overlap(tr)); print(f'{b:16s} {h:15s} hull/track overlaps: {hit}'); bad += bool(hit)
        for s in KIND('Sponson'):
            a2 = resolve(dict(sp, sponson=s, gun='Gun_Nordenfelt57', mg='MG_Lewis')); 
            i = [a[0].startswith('Sponson') for a in a2].index(True)
            mv = []   # sponsons and their guns, nudged 11 cm outward: door handles and straps on the hull side may vanish inside a sponson
            for p, m in a2:
                x = m.translation.x; own = p.startswith('Sponson') or (not p.startswith(('Base', 'Hull', 'Riser')) and any((sm.inverted() @ m).translation.length < 1.3 and abs(m.translation.z-sm.translation.z) < .1 for q_, sm in a2 if q_.startswith('Sponson')))
                if own: mv.append((p, Matrix.Translation((.11 if x > 0 else -.11, 0, 0)) @ m))
            rest = [a for a in a2 if not a[0].startswith('Base') and not any(a[0] == p and (a[1].translation-m.translation).length < .12 for p, m in mv)]
            wb = world_bvh(rest); q = len(world_bvh(mv).overlap(wb))
            if q:
                near = {rp: len(world_bvh(mv).overlap(world_bvh([(rp, rm)]))) for rp, rm in rest}
                print(f'   {s} touches: ', {k: v for k, v in near.items() if v}); bad += 1
        for t, g in itertools.product(KIND('Turret'), KIND('Gun')):
            st = world_bvh([a for a in resolve(dict(sp, extras={}, mg='MG_Lewis')) if a[0] != 'x']); hits = []
            for yaw in range(0, 360, 10):
                al = resolve(dict(sp, turret=t, gun=g, mg='MG_Lewis'), yaw=yaw); i = [a[0] for a in al].index(t); tm = al[i][1]
                mv = [al[i]] + [(p, m) for p, m in al[i+1:] if (tm.inverted() @ m).translation.length < 1.2]
                lift = Matrix.Translation((0, 0, .025)); n += 1
                mvb = world_bvh([(p, lift @ m) for p, m in mv])
                if mvb.overlap(st): hits.append(yaw)
            if hits: bad += 1; print(f'   BLOCKED {t} + {g}: yaw {hits}')
    print(f'checked {n} turret poses, problems: {bad}')


# ------------------------------------------------------------------ baking
def bake(names):
    os.makedirs(TEX, exist_ok=True)
    for name in names:
        t0 = time.time(); reset(); p = PARTS[name]; s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = False
        b = raw(name); o = unwrapped(b, name); smooth(o.data); N = p['tex']; res = {}
        s.render.bake.margin = 6; bpy.context.view_layer.objects.active = o; o.select_set(True)
        for mode, spp in (('color', 8), ('white', 8), ('rmm', 3), ('normal', 6)):
            s.cycles.samples = spp; img = bpy.data.images.new(mode, N, N, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Non-Color'
            while len(o.data.materials) < len(MATS): o.data.materials.append(None)
            for i, k in enumerate(MATS): o.data.materials[i] = MT.bake_mat(k, p, mode, img)   # clear() would reset face indices
            bpy.ops.object.bake(type='NORMAL' if mode == 'normal' else 'EMIT', normal_space='TANGENT') if mode == 'normal' else bpy.ops.object.bake(type='EMIT')
            a = np.empty(N*N*4, np.float32); img.pixels.foreach_get(a); res[mode] = a.reshape(N, N, 4).clip(0, 1)
        srgb = lambda a: np.where(a <= .0031308, a*12.92, 1.055*np.power(np.maximum(a, 1e-6), 1/2.4)-.055)
        def save(sfx, rgb, alpha=None):
            q = np.ones((N, N, 4), np.float32); q[..., :3] = rgb if rgb.ndim == 3 else rgb[..., None]
            if alpha is not None: q[..., 3] = alpha
            im = bpy.data.images.new(sfx, N, N, alpha=alpha is not None); im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(q.ravel()); im.filepath_raw = f'{TEX}/{name}_{sfx}.png'; im.file_format = 'PNG'; im.save()
        save('Color', srgb(res['color'][..., :3])); save('Tint', srgb(res['white'][..., :3]), res['rmm'][..., 2])
        save('Roughness', res['rmm'][..., 0]); save('Metalness', res['rmm'][..., 1]); save('Normal', res['normal'][..., :3])
        print(f'BAKED {name} {time.time()-t0:.1f}s', flush=True)


# ------------------------------------------------------------------ export
def rbx(v): return [round(v[0]/STUD, 3), round(v[2]/STUD, 3), round(-v[1]/STUD, 3)]


def export_sel(path):
    bpy.ops.export_scene.fbx(filepath=path+'.fbx', use_selection=True, apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=True, object_types={'MESH', 'EMPTY'},
                             use_mesh_modifiers=False, use_triangles=True, add_leaf_bones=False, bake_anim=False, path_mode='COPY', embed_textures=True, mesh_smooth_type='FACE')
    bpy.ops.export_scene.gltf(filepath=path+'.glb', use_selection=True, export_format='GLB', export_yup=True, export_apply=False, export_animations=False)


def studs(root):
    """Scale a hierarchy to 1 unit = 1 stud, with clean unit scales everywhere."""
    done = {}
    for o in [root]+list(root.children_recursive):
        m = o.matrix_basis.copy(); m.translation /= STUD; o.matrix_parent_inverse = Matrix(); o.matrix_basis = m
        if o.type == 'MESH':
            if o.data.name not in done: c = o.data.copy(); c.transform(Matrix.Scale(1/STUD, 4)); done[o.data.name] = c
            o.data = done[o.data.name]
        for x in [o]: x.select_set(True)
    return root


def full_part(part, coll):
    root = bpy.data.objects.new(part, None); coll.objects.link(root); root.empty_display_size = .3
    for sfx, me, lm in OBJ[part]:
        o = bpy.data.objects.new(f'{part}_{sfx}', me); o.parent = root; o.matrix_local = lm or Matrix.Translation((0, 0, -1)); coll.objects.link(o)
        if lm is None: o.hide_render = True
    for s in SOCK[part]:
        e = bpy.data.objects.new(f'{part}_{s[0]}_Att', None); e.empty_display_type = 'ARROWS'; e.empty_display_size = .25; e.parent = root; e.matrix_local = smat(s); coll.objects.link(e)
    return root


def export_tanks():
    os.makedirs(f'{OUT}/tanks', exist_ok=True)
    for t, sp in TANKS.items():
        clear(); r = place(resolve(sp), name=t); bpy.context.view_layer.update(); tris = sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in r.children_recursive if o.type == 'MESH'); print('TANK', t, 'tris', tris, 'meshes', sum(o.type == 'MESH' for o in r.children_recursive))
        # FBX axis conversion breaks on nested empties: hang every mesh directly under the root
        for o in [o for o in r.children_recursive if o.type == 'MESH']: m = o.matrix_world.copy(); o.parent = r; o.matrix_parent_inverse = Matrix(); o.matrix_basis = m
        for o in [o for o in r.children_recursive if o.type != 'MESH']: bpy.data.objects.remove(o)
        bpy.ops.object.select_all(action='DESELECT'); studs(r); export_sel(f'{OUT}/tanks/{t}')

def export():
    reset(); load_kit(True); cat = dict(unitsPerStudMetres=STUD, axes='Roblox: +X right, +Y up, -Z forward. Positions in studs, yaw in degrees about +Y.', parts={}, tanks=TANKS,
        rules=dict(hull='bottomWidth <= base.wellWidth -> mount at Hull_Low, else at Hull_High and add base.riser at Hull_Low',
                   sockets='a part fits a socket when part.slot equals socket.type; MGs also fit Gun sockets; Sponson_*_L/_R go on SponsonL/SponsonR'))
    big = 0
    for part in OBJ:
        key = part if part in PARTS else part[:-2]; p = PARTS[key]; clear(); r = full_part(part, bpy.context.scene.collection)
        for o in r.children:
            if o.name.endswith('TrackLink'): o.location = (0, 0, 0)
        tl = [o for o in r.children if o.name.endswith('TrackLink')]
        d = f"{OUT}/parts/{p['slot']}"; os.makedirs(d, exist_ok=True); bpy.context.view_layer.update()
        meshes = {}
        for sfx, me, lm in OBJ[part]:
            t = sum(len(f.vertices)-2 for f in me.polygons); big = max(big, t); assert t < 20000, (part, sfx, t)
            meshes[f'{part}_{sfx}'] = dict(tris=t, pivot=rbx(lm.translation) if lm else [0, 0, 0])
        cs = [me.vertices[i].co*1 if lm is None else lm @ me.vertices[i].co for s, me, lm in OBJ[part] if lm is not None for i in range(len(me.vertices))]
        a = np.array(cs); size = (a.max(0)-a.min(0))/STUD
        cat['parts'][part] = dict(slot={'L': 'SponsonL', 'R': 'SponsonR'}[part[-1]] if p.get('mirror') else p['slot'], file=f"parts/{p['slot']}/{part}", texture=key, size=[round(float(size[i]), 2) for i in (0, 2, 1)],
            tris=sum(m['tris'] for k, m in meshes.items() if not k.endswith('TrackLink')), meshes=meshes, sockets=[dict(name=s[0], type=s[1], pos=rbx(s[2]), yaw=s[3]) for s in SOCK[part]],
            **{k: round(p[k]/STUD, 3) for k in ('bottomWidth', 'wellWidth') if k in p}, **({'riser': p['riser']} if 'riser' in p else {}))
        if 'track' in p:
            tr = p['track']; cat['parts'][part]['trackPath'] = dict(x=round(tr['x']/STUD, 3), linkMesh=f'{part}_TrackLink', points=[rbx((0, q.x, q.y))[1:] for q in belt_nodes(tr['circles'], tr['pitch'])], pointAxes='[Y, Z]')
        bpy.ops.object.select_all(action='DESELECT'); studs(r)
        for o in tl: o.hide_render = False
        export_sel(f'{d}/{part}')
    json.dump(cat, open(f'{OUT}/catalog.json', 'w'), indent=1); print('largest mesh tris', big)
    export_tanks()
    # editable sources, in metres
    for t, sp in list(TANKS.items())+[('tank_kit', None)]:
        reset(); load_kit(True); clear()
        if sp: place(resolve(sp), name=t)
        else:
            x = {}
            for part in OBJ:
                sl = PARTS[part if part in PARTS else part[:-2]]['slot']; c = bpy.data.collections.get(sl)
                if not c: c = bpy.data.collections.new(sl); bpy.context.scene.collection.children.link(c)
                i = x.get(sl, 0); x[sl] = i+1; r = full_part(part, c); r.location = (i*5, -10*['Base', 'Riser', 'Hull', 'Turret', 'Sponson', 'Gun', 'MG'].index(sl) if sl in ('Base', 'Riser', 'Hull', 'Turret', 'Sponson', 'Gun', 'MG') else -70-3*len(x), 0)
        bpy.ops.outliner.orphans_purge(do_recursive=True); 
        path = f'{OUT}/tanks/{t}.blend' if sp else f'{OUT}/tank_kit.blend'
        bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
        bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)


a = sys.argv[sys.argv.index('--')+1:]
if a[0] == 'preview': reset(); load_kit(False); renders(a[1], 16)
if a[0] == 'check': reset(); load_kit(False); check()
if a[0] == 'bake': bake(a[1:] or list(PARTS))
if a[0] == 'export': export()
if a[0] == 'export-tanks': reset(); load_kit(True); export_tanks()
if a[0] == 'render': reset(); load_kit(True); renders(PREV, 16, a[1:])
