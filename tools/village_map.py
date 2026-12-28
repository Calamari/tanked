"""Layout of the French village: stream through the middle, one half built, the other half is its mirror image (180 degrees)."""
import math, os, random
from mathutils import Vector, noise

TITLE = 'Village'; HALF, STEP = 150.0, 5.0
RUBBLE, SPLINTERS = 'Rubble_Brick', 'Splinters'
CRASH = dict(asset='House_Town', tank='MarkIV', x=-1.5, y=1.8, half=2.1, cam=(-12.5, 17.5, 5.6), look=(-.4, 1.0, 3.9))
SOFT = ('Poppies', 'Hedge', 'Fence', 'CafeTables', 'Signpost', 'Vines')      # a tank does not notice these
SHEET = [['Cottage', 'House_Timber', 'House_Town', 'Bakery'], ['Cafe', 'TownHall', 'Barn', 'House_Ruin'], ['Church_Tower', 'Church', 'Windmill', 'MarketHall', 'StoneBridge'],
         ['Tree_Poplar', 'Tree_Plane', 'Tree_Apple', 'Tree_Blasted', 'Vines', 'Hedge', 'Poppies', 'Haystack'],
         ['Fountain', 'Monument', 'Calvary', 'StreetLamp', 'Signpost', 'CafeTables', 'Barrels', 'HayWagon', 'FieldGun', 'BarbedWire', 'Sandbag_Wall', 'Wall_Stone', 'Wall_Stone_Broken', 'Fence', 'Rubble_Brick']]
SHEETS = [dict(name='houses', gap=2.6, d=6, up=.34, z=4, y=0, res=850), dict(name='buildings', gap=2.6, d=6, up=.34, z=4, y=0, res=800), dict(name='landmarks', gap=3, d=9, up=.34, z=7.5, y=0, res=1000),
          dict(name='nature', gap=1.4, d=6, up=.3, z=3.6, y=0, res=850), dict(name='props', gap=1.2, d=5, up=.42, z=.6, y=2.6, res=950, cols=8, row=5.8)]
VIEWS = dict(map=((-60, 98, 60), (1, 3, 0), 36, 205), street=((3.4, 57, 3.3), (-2.2, 14, 6.0), 30, 222), square=((-3.5, 12.6, 3.0), (15.5, 31, 4.2), 27, 25), river=((21, -3.5, 2.6), (-8, 9.5, 5.0), 30, 230))
STREET_TANKS = (('RenaultFT', (2.4, 27, 0), 170), ('A7V', (-2.0, 47, 0), 178), ('MarkIV', (.8, .6, .05), 0))

BRIDGES = [('StoneBridge', 0, 0, 0), ('StoneBridge', 38, 7, 0), ('StoneBridge', -38, -7, 0)]
SINGLE = BRIDGES + [('Church', -22.9, 22, -90), ('Church_Tower', -13.8, 22, -90), ('TownHall', 20.5, -22, 90), ('Monument', 10.4, -22, 90)]
HALF_TOWN = [('MarketHall', 24.5, 20.5, 90), ('Fountain', 12.4, 20.5, 0), ('Cafe', 11.6, 36.6, 180), ('Bakery', 20.6, 36.4, 180), ('House_Timber', 28.4, 36.6, 180), ('House_Town', -11.2, 36.8, 180), ('House_Timber', -20.2, 36.6, 180), ('Cottage', -29.6, 36.6, 180),
    ('House_Town', -48, 8, -90), ('Cottage', -48, 18.5, -90), ('Barn', -49.5, 33, -90), ('Cottage', 48.5, 24, 90), ('House_Ruin', 48, 35, 90), ('House_Timber', 48.5, 46, 90), ('Windmill', -56, 54, 215),
    ('Cottage', -13, 54, 180), ('House_Town', 12.4, 54, 180), ('Cottage', 24, 54.5, 180), ('House_Ruin', -25.5, 54, 180),
    ('CafeTables', 9.4, 29.9, 0), ('CafeTables', 14.0, 29.8, 160), ('Barrels', 31.4, 15.4, 0), ('HayWagon', 14.6, 13.8, 75), ('Haystack', -44, 43.5, 0), ('Haystack', -50.5, 44.5, 50), ('HayWagon', -44, 27.9, 8), ('Signpost', 6.3, 11.4, 0), ('Calvary', -8.2, 12.4, 0),
    ('StreetLamp', 6.2, 15.5, 0), ('StreetLamp', 6.2, 29.4, 0), ('StreetLamp', -6.2, 30.6, 0), ('StreetLamp', -6.2, 44, 0), ('StreetLamp', 6.2, 44, 0), ('StreetLamp', 18.2, 29.6, 0), ('StreetLamp', 32.6, 29.6, 0),
    ('Tree_Plane', 17.2, 27.4, 0), ('Tree_Plane', 17.2, 14.0, 90), ('Tree_Plane', -13, 13.4, 40), ('Tree_Plane', -20, 12.6, 130), ('Tree_Plane', -27, 11.6, 210), ('Tree_Plane', 32.4, 24.6, 60),
    ('Tree_Poplar', -8, 63, 0), ('Tree_Poplar', 8, 63, 50), ('Tree_Poplar', -8, 69, 100), ('Tree_Poplar', 8, 69, 150), ('Tree_Poplar', -8, 75, 200), ('Tree_Poplar', 8, 75, 250), ('Tree_Poplar', -24, 5.2, 20), ('Tree_Poplar', 28.6, -3.4, 90), ('Tree_Poplar', 60, 16.5, 10), ('Tree_Poplar', -58, 2, 10),
    ('Tree_Apple', 20, 63, 0), ('Tree_Apple', 26, 63.5, 70), ('Tree_Apple', 32, 62.5, 140), ('Tree_Apple', 22.5, 69, 200), ('Tree_Apple', 29, 69.5, 300), ('Tree_Apple', 35, 68.5, 30), ('Tree_Apple', -32, 47, 80), ('Tree_Apple', 33, 46.5, 0),
    ('Tree_Blasted', 58, 32, 0), ('Tree_Blasted', 61, 41, 120), ('Tree_Blasted', -32.6, 60, 200), ('Tree_Blasted', 57, 60.6, 60), ('Tree_Blasted', -43.6, 70, 300),
    ('Vines', -23, 64, 0), ('Vines', -23, 66.5, 0), ('Vines', -23, 69, 0), ('Vines', -23, 71.5, 0), ('Vines', -29.2, 66.5, 0), ('Vines', -29.2, 69, 0), ('Vines', -29.2, 71.5, 0),
    ('Wall_Stone', -9.8, 30.6, 0), ('Wall_Stone', -14.9, 30.6, 0), ('Wall_Stone', -20, 30.6, 0), ('Wall_Stone_Broken', -25.3, 30.6, 0), ('Wall_Stone', 14.5, 47, 0), ('Wall_Stone', 28, 47, 0), ('Wall_Stone', 56.5, 24, 90), ('Wall_Stone_Broken', 56.5, 29.2, 90), ('Wall_Stone_Broken', 51, 64.6, 0), ('Wall_Stone', -45, 60, 20),
    ('Fence', -43.4, 14, 90), ('Fence', -43.4, 23, 90), ('Fence', 43.6, 19.5, 90), ('Fence', 43.6, 29, 90), ('Fence', -9, 48.4, 0), ('Fence', -17.4, 48.4, 0), ('Fence', 20.5, 49, 0), ('Hedge', -55, 14, 90), ('Hedge', -55, 18.7, 90), ('Hedge', -55, 23.4, 90), ('Hedge', 40, 70, 90), ('Hedge', 40, 74.7, 90), ('Hedge', 17, 60, 0), ('Hedge', -16, 61, 0),
    ('Sandbag_Wall', 54, 15.4, 0), ('Sandbag_Wall', 47.5, 60.8, -10), ('Sandbag_Wall', -8.6, 9.0, 190), ('FieldGun', 47.8, 56.6, 170), ('FieldGun', -46.5, 64.6, 190), ('BarbedWire', 26, 75, 10), ('BarbedWire', 31, 75.6, -6), ('BarbedWire', 57, 65, 30), ('BarbedWire', -52, 66, -20), ('BarbedWire', 60, 25, 80),
    ('Poppies', -30, 77, 0), ('Poppies', -26.5, 79.5, 50), ('Poppies', -34, 80, 100), ('Poppies', 47, 66.4, 0), ('Poppies', 49, 69, 60), ('Poppies', 53, 72.5, 120), ('Poppies', -47, 72, 0), ('Poppies', -44, 74.5, 90), ('Poppies', 64, 34, 0), ('Poppies', 66, 30, 60), ('Poppies', -62, 14, 0), ('Poppies', -64, 18, 80), ('Poppies', 11.5, 66, 10), ('Poppies', -12, 71.5, 10)]
SPAWNS = [[(-14, 78), (0, 80), (14, 78)], [(14, -78), (0, -80), (-14, -78)]]

# ground paint, later entries on top: material, x0, y0, x1, y1, half width (None = a filled rectangle)
_half = [('Ground', 0, 52, 0, 100, 4.2), ('Ground', 38, 0, 38, 62, 4.0), ('Ground', -38, -4, -38, 60, 4.0), ('Ground', -38, 43.5, 38, 43.5, 3.4), ('Ground', -38, 60, -20, 100, 3.0), ('Ground', 38, 62, 20, 100, 3.0), ('LeafyGrass', -33, 62, -19, 73.5, None), ('Ground', -45, 26, -41, 46, None),
         ('Cobblestone', 5, 11.5, 34, 32.6, None), ('Cobblestone', -9.5, 15, 0, 30, None), ('Cobblestone', 0, 0, 0, 52, 5.0)]
PAINT = [q for m, x, y, u, v, w in _half for q in ((m, x, y, u, v, w), (m, -x, -y, -u, -v, w))]
CRATERS = [q for x, y, r, d in ((55, 40, 3.2, 1.0), (60, 37, 2.2, .7), (41.8, 65.3, 2.2, .8), (-66, 60, 2.4, .7), (-60, 72, 3.0, 1.0), (57, 55, 3.6, 1.1), (-38.5, 72, 2.6, .8), (16.5, 72, 2.4, .7), (-60, 30, 3.0, .9), (64, 48, 2.6, .8)) for q in ((x, y, r, d), (-x, -y, r, d))]

BED, BANK, DEPTH, WATER = 2.6, 3.0, 1.6, -1.05
def smooth(t): t = min(1, max(0, t)); return t*t*(3-2*t)
def course(x):
    """Centre line of the stream."""
    a = abs(x); y = 7*smooth((a-9)/22)+(5*math.sin((a-52)/26) if a > 52 else 0); return math.copysign(y, x) if a > 1e-6 else 0.0
STREAM = [(x, round(course(x), 2)) for x in range(-150, 151, 5)]
def seg(x, y, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]; t = min(1, max(0, ((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy))); return math.hypot(x-a[0]-t*dx, y-a[1]-t*dy)
def to_stream(x, y):
    i = int((x+150)//5); return min(seg(x, y, STREAM[j], STREAM[j+1]) for j in range(max(0, i-3), min(len(STREAM)-1, i+4)))
def height(x, y, cut=False):
    """Flat village, rolling fields around it. cut=True adds the stream bed and shell craters."""
    r = math.hypot(x, y); k = smooth((r-72)/55); h = 0.0
    if k > 0: h = k*smooth((to_stream(x, y)-7)/30)*(3.6+4.5*noise.noise(Vector((x*.015, y*.019, 5.3)))+1.2*noise.noise(Vector((x*.05, y*.05, 2))))
    if cut:
        d = to_stream(x, y)
        if d < BED+BANK: h -= DEPTH*(1-smooth((d-BED)/BANK))
        for cx, cy, cr, cd in CRATERS:
            q = math.hypot(x-cx, y-cy)/cr
            if q < 1: h -= cd*(1-q*q)
    return h
def items():
    out = list(SINGLE)
    for n, x, y, a in HALF_TOWN: out += [(n, x, y, a), (n, -x, -y, (a+180) % 360)]
    rnd = random.Random(12)
    while len(out) < len(SINGLE)+2*len(HALF_TOWN)+44:
        a = rnd.uniform(0, 6.283); r = rnd.uniform(88, 138); x, y = round(r*math.cos(a), 1), round(r*math.sin(a), 1)
        if to_stream(x, y) < 8 or abs(x) < 9 or any(math.hypot(x-o[1], y-o[2]) < 6 for o in out): continue
        out.append((rnd.choice(['Tree_Poplar', 'Tree_Plane', 'Tree_Apple', 'Tree_Poplar', 'Haystack', 'Poppies', 'Poppies', 'Hedge', 'Tree_Blasted']), x, y, rnd.randrange(360)))
    return [(n, x, y, round(height(x, y), 2)-(.12 if math.hypot(x, y) > 72 else 0), a) for n, x, y, a in out]


def site_check(E, items, low):
    """Nothing but bridges may stand in the stream, nothing in a crater."""
    bad = []
    for (n, x, y, z, a), f in zip(items, low):
        if n == 'StoneBridge': continue
        for q in f:
            for i in range(4):
                for t in (0, .5):
                    p = q[i].lerp(q[(i+1) % 4], t)
                    if to_stream(*p) < BED+BANK or any(math.hypot(p.x-c[0], p.y-c[1]) < c[2] for c in CRATERS): bad.append((n, x, y))
    return sorted(set(bad))


def lua_ground(lua):
    """Stream, craters and paint for MapBuilder: studs, x and z."""
    s = lambda v: round(v/.28, 2); P = [[m, s(x), s(-y), s(u), s(-v)]+([s(w)] if w else []) for m, x, y, u, v, w in PAINT]
    return ("-- ground: paint { material, x0, z0, x1, z1, half width } (no width = rectangle), craters { x, z, radius, depth }, stream centre line\nM.ground = {\n\tbase = \"Grass\",\n\tpaint = {\n"+''.join(f'\t\t{lua(p)},\n' for p in P)+"\t},\n\tcraters = "+lua([[s(x), s(-y), s(r), s(d)] for x, y, r, d in CRATERS])
            +f",\n\tstream = {{ bed = {s(BED)}, bank = {s(BANK)}, depth = {s(DEPTH)}, water = {s(WATER)}, points = {lua([[s(x), s(-y)] for x, y in STREAM])} }},\n}}\n")


# ------------------------------------------------------------------ Blender ground, for renders and the .blend only
def ground_material(E):
    import bpy, numpy as np
    N = 1200; c = (np.arange(N)+.5)/N*2*HALF-HALF; X, Y = np.meshgrid(c, c); M = np.zeros((N, N, 4), np.float32); M[..., 3] = 1; CH = dict(Cobblestone=(1, 0, 0), Ground=(0, 1, 0), LeafyGrass=(0, .55, 0), Mud=(0, 0, 1))
    def fill(d, m): k = np.clip(d/.5+.5, 0, 1)[..., None]; M[..., :3] = M[..., :3]*(1-k)+np.array(CH[m], np.float32)*k
    for m, x, y, u, v, w in PAINT:
        if w is None: fill(np.minimum(np.minimum(X-min(x, u), max(x, u)-X), np.minimum(Y-min(y, v), max(y, v)-Y)), m)
        else: t = np.clip(((X-x)*(u-x)+(Y-y)*(v-y))/((u-x)**2+(v-y)**2), 0, 1); fill(w-np.hypot(X-x-t*(u-x), Y-y-t*(v-y)), m)
    d = np.full((N, N), 99.)
    for a, b in zip(STREAM, STREAM[1:]): t = np.clip(((X-a[0])*(b[0]-a[0])+(Y-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2), 0, 1); d = np.minimum(d, np.hypot(X-a[0]-t*(b[0]-a[0]), Y-a[1]-t*(b[1]-a[1])))
    fill(BED+BANK*.62-d, 'Mud')
    for x, y, r, dp in CRATERS: fill(r*1.12-np.hypot(X-x, Y-y), 'Mud')
    im = bpy.data.images.new('GroundPaint', N, N, float_buffer=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(M.ravel()); im.pack()
    return turf(E, im)
def turf(E, im=None):
    EM = E['EM']; lin = EM.lin; g = EM.G('turf'); co = g.n('TexCoord').outputs['Object']; a = g.noise(co, .12, 4); f = g.noise(co, 2.6, 5, .7); fine = g.noise(co, 14, 4, .7)
    col = g.mix(g.step(a, .35, .65), lin('56663A'), lin('747E4A')); col = g.mix(g.math('MULTIPLY', g.step(f, .45, .7), .5), col, lin('4B6030')); col = g.mix(g.math('MULTIPLY', g.step(fine, .5, .75), .35), col, lin('8C9160')); h = fine
    if im:
        mp = g.n('Mapping', None, Vector=co, Location=(.5, .5, 0), Scale=(1/(2*HALF), 1/(2*HALF), 1)).outputs[0]; c = g.n('SeparateColor', None, Color=g.n('TexImage', dict(image=im, extension='EXTEND'), Vector=mp).outputs[0]).outputs; w = lambda v: g.step(g.math('ADD', v, g.math('MULTIPLY', g.math('SUBTRACT', f, .5, clamp=False), .7, clamp=False), clamp=False), .42, .6)
        dirt = g.mix(f, lin('7A6444'), lin('A48C64')); col = g.mix(w(c[1]), col, dirt); v = g.n('TexVoronoi', None, Vector=co, Scale=3.4, Randomness=.6); e = g.n('TexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=co, Scale=3.4, Randomness=.6).outputs[0]; j = g.step(e, .09, .03)
        cob = g.mix(g.n('SeparateColor', None, Color=v.outputs['Color']).outputs[0], lin('7E796E'), lin('A59E8E')); cob = g.mix(j, cob, lin('5F5847')); k = w(c[0]); col = g.mix(k, col, cob); col = g.mix(w(c[2]), col, g.mix(f, lin('4C3C28'), lin('6F5A3C'))); h = g.math('ADD', g.math('MULTIPLY', fine, .5), g.math('MULTIPLY', g.math('SUBTRACT', 1, j), k))
    b = g.n('BsdfPrincipled', None, Base_Color=col, Roughness=.95, Normal=g.n('Bump', None, Strength=.5, Distance=.06, Height=h).outputs[0]); g.t.links.new(b.outputs[0], g.n('OutputMaterial').inputs[0]); return g.m
def water(E):
    import bpy
    EM = E['EM']; g = EM.G('water'); co = g.n('TexCoord').outputs['Object']; b = g.n('BsdfPrincipled', None, Base_Color=EM.lin('3E5A52'), Roughness=.06, Normal=g.n('Bump', None, Strength=.25, Distance=.05, Height=g.noise(co, 1.8, 3, .6, 1.0)).outputs[0]); g.t.links.new(b.outputs[0], g.n('OutputMaterial').inputs[0])
    vs = []; n = len(STREAM)
    for i, p in enumerate(STREAM):
        a, c = Vector(STREAM[max(0, i-1)]), Vector(STREAM[min(n-1, i+1)]); d = (c-a).normalized(); w = BED+BANK*.62; vs += [(p[0]-d.y*w, p[1]+d.x*w, WATER), (p[0]+d.y*w, p[1]-d.x*w, WATER)]
    me = bpy.data.meshes.new('Water'); me.from_pydata(vs, [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(n-1)]); me.materials.append(g.m); bpy.context.scene.collection.objects.link(bpy.data.objects.new('Water', me))
