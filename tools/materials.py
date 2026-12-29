"""Procedural paint / wear shaders used for baking, plus the final textured material."""
import bpy

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)

SCHEMES = {  # base paint, camo patch A, camo patch B, outline between patches
 'french': dict(paint='A08A5C', a='58623F', b='5E4330', line='1E1B16', scale=.95),
 'british': dict(paint='71643F', a=None, b=None, line=None, scale=1),
 'german': dict(paint='7F8468', a='8A5A35', b='B39A5F', line=None, scale=.7),
 'buntfarben': dict(paint='8B8455', a='4F5B3A', b='7C4A2E', line='17150F', scale=.85),
 'ochre': dict(paint='A98F58', a='6B7050', b='7A5335', line=None, scale=.6),
 'frenchearly': dict(paint='7F8784', a='A48A4E', b='5C4736', line='1E1B16', scale=.75),
 'italian': dict(paint='6F7560', a=None, b=None, line=None, scale=1),
 'american': dict(paint='5C5B39', a=None, b=None, line=None, scale=1),
 'char': dict(paint='646B4C', a='8A7649', b='4A3B2A', line=None, scale=.5),
 'tiger': dict(paint='B09A66', a='5F6B42', b='B09A66', line=None, scale=.55),
 'panther': dict(paint='AE9860', a='4F5F3C', b='7A4630', line=None, scale=.8),
 'soviet': dict(paint='4C5A38', a=None, b=None, line=None, scale=1),
 'olive': dict(paint='575A3A', a=None, b=None, line=None, scale=1),
 'scc15': dict(paint='4F5539', a='3A3B2C', b='4F5539', line=None, scale=.5),
 'pennant': dict(paint='A3261E', a=None, b=None, line=None, scale=1),
}
KIND = {  # colour, roughness, metalness, variation
 'steel': ('55534F', .48, .85, .25), 'track': ('4C443B', .6, .75, .45), 'wood': ('7D5F3C', .85, 0, .4), 'rubber': ('26241F', .9, 0, .2),
 'dark': ('0B0A09', .9, 0, 0), 'brass': ('B08A45', .35, .9, .2), 'canvas': ('8C7F5E', .95, 0, .2), 'white': ('D8D4C8', .8, 0, .06)}


class G:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
    def n(s, ty, props=None, **inp):
        x = s.t.nodes.new('ShaderNode'+ty)
        for k, v in (props or {}).items(): setattr(x, k, v)
        for k, v in inp.items():
            k = int(k[1:]) if k[0] == '_' and k[1:].isdigit() else k.replace('_', ' ')
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[k])
            else: x.inputs[k].default_value = v
        return x
    def math(s, op, a, b=0.0, c=0.0, clamp=True): return s.n('Math', dict(operation=op, use_clamp=clamp), _0=a, _1=b, _2=c).outputs[0]
    def step(s, v, lo, hi): return s.n('MapRange', dict(interpolation_type='SMOOTHSTEP'), Value=v, From_Min=lo, From_Max=hi).outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix', dict(data_type='RGBA', blend_type=mode)); 
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[i])
            else: x.inputs[i].default_value = v
        return x.outputs[2]
    def noise(s, co, scale, detail=3, rough=.55, dist=0): return s.n('TexNoise', None, Vector=co, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]


def bake_mat(kind, part, mode, img):
    g = G(f'bk_{kind}_{mode}'); co = g.n('TexCoord').outputs['Object']; out = g.n('OutputMaterial')
    geo = g.n('NewGeometry'); bev = g.n('Bevel', dict(samples=6), Radius=.014).outputs[0]
    if mode == 'normal':
        sc = g.noise(co, 22, 5, .65) if kind != 'wood' else g.noise(g.n('Mapping', None, Vector=co, Scale=(2, 30, 30)).outputs[0], 2.2, 4)
        bump = g.n('Bump', None, Strength=.5 if kind == 'wood' else .22, Distance=.012 if kind == 'wood' else .006, Height=sc, Normal=bev).outputs[0]
        b = g.n('BsdfPrincipled', None, Normal=bump); g.t.links.new(b.outputs[0], out.inputs[0])
    else:
        dot = g.n('VectorMath', dict(operation='DOT_PRODUCT'), _0=bev, _1=geo.outputs['Normal']).outputs['Value']
        fine = g.noise(co, 16, 5, .7); big = g.noise(co, 1.7, 3)
        edge = g.math('MULTIPLY', g.step(g.math('SUBTRACT', 1, dot), .02, .16), g.step(fine, .40, .56))
        chips = g.step(g.noise(co, 9, 6, .72), .69, .735)
        wear = g.math('MAXIMUM', edge, chips) if kind == 'paint' else edge
        ao = g.n('AmbientOcclusion', dict(samples=8), Distance=.30).outputs['AO']
        cav = g.math('MULTIPLY', g.step(g.math('SUBTRACT', 1, ao), .25, .85), g.step(fine, .25, .6))
        z = g.n('SeparateXYZ', None, Vector=co).outputs[2]
        streak = g.step(g.noise(g.n('Mapping', None, Vector=co, Scale=(9, 9, .8)).outputs[0], 1.3, 4), .50, .75)
        mudh = part.get('mud') or 0
        mud = g.math('MULTIPLY', g.step(g.math('ADD', z, g.math('MULTIPLY', fine, mudh*.9, clamp=False), clamp=False), mudh*1.45, mudh*.55), g.step(big, .1, .5)) if mudh else 0.0
        if kind == 'paint':
            S = SCHEMES[part['scheme']]; base = lin(S['paint'])
            if mode == 'white': base = lin('C9C7C0')
            elif S['a']:
                c2 = g.n('Mapping', None, Vector=co, Location=(7.3, 2.1, 4.4)).outputs[0]
                na, nb = g.noise(co, S['scale']*1.5, 1, .4, .6), g.noise(c2, S['scale']*1.7, 1, .4, .6)
                col = g.mix(g.step(na, .515, .522), base, lin(S['a'])); col = g.mix(g.step(nb, .565, .572), col, lin(S['b']))
                if S['line']:
                    for v, t in ((na, .518), (nb, .568)):
                        d = g.math('ABSOLUTE', g.math('SUBTRACT', v, t, clamp=False)); k = g.step(d, .011, .007)
                        if v is na: k = g.math('MULTIPLY', k, g.step(nb, .568, .56))
                        col = g.mix(k, col, lin(S['line']))
                base = col
            col = g.mix(1.0, base, g.n('ValToRGB', None, Fac=big).outputs[0], 'MULTIPLY'); r = [n for n in g.t.nodes if n.bl_idname == 'ShaderNodeValToRGB'][-1].color_ramp
            r.elements[0].position = .3; r.elements[0].color = (.74, .74, .74, 1); r.elements[1].position = .7; r.elements[1].color = (1.12, 1.1, 1.06, 1)
            rust = lin('5B3018'); bare = lin('8C8880'); rough, metal, var = .72, 0, 0
            col = g.mix(g.math('MULTIPLY', streak, .32), col, lin('3A2E20'))
            col = g.mix(g.math('MULTIPLY', g.step(g.noise(co, 9, 6, .72), .645, .70), .75), col, rust)
            col = g.mix(wear, col, g.mix(g.step(big, .42, .56), bare, rust))
        else:
            h, rough, metal, var = KIND[kind]; c = lin(h); src = fine
            if kind == 'wood': src = g.noise(g.n('Mapping', None, Vector=co, Scale=(1.5, 22, 22)).outputs[0], 2.2, 4)
            col = g.mix(g.step(src, .3, .7), tuple(x*(1-var) for x in c[:3])+(1,), tuple(min(1, x*(1+var)) for x in c[:3])+(1,))
            if kind in ('steel', 'track'): col = g.mix(g.math('MULTIPLY', g.step(g.noise(co, 6, 5, .7), .5, .66), .6), col, lin('5A351F')); col = g.mix(edge, col, lin('A9A59B'))
        if kind != 'dark':
            col = g.mix(g.math('MULTIPLY', cav, .75), col, lin('2E2519'))
            if mudh: col = g.mix(g.math('MULTIPLY', mud, .85), col, g.mix(fine, lin('4A3A26'), lin('83704F')))
            col = g.mix(1.0, col, g.n('CombineColor', None, _0=(a := g.math('MULTIPLY_ADD', ao, .6, .4)), _1=a, _2=a).outputs[0], 'MULTIPLY')
        if mode == 'rmm':
            dirt = g.math('MAXIMUM', g.math('MULTIPLY', cav, .75), mud)
            if kind == 'paint':
                m = g.math('MULTIPLY', wear, g.step(big, .56, .42)); mk = g.math('SUBTRACT', 1, g.math('MAXIMUM', wear, dirt))
                ro = g.math('SUBTRACT', g.math('MULTIPLY_ADD', fine, .25, .58), g.math('MULTIPLY', m, .3))
            else: m, mk, ro = g.math('ADD', metal, 0), 0.0, g.math('MULTIPLY_ADD', fine, .3, rough-.15)
            ro = g.math('MAXIMUM', ro, g.math('MULTIPLY', dirt, .95)); m = g.math('MULTIPLY', m, g.math('SUBTRACT', 1, dirt))
            col = g.n('CombineColor', None, _0=ro, _1=m, _2=mk).outputs[0]
        e = g.n('Emission', None, Color=col); g.t.links.new(e.outputs[0], out.inputs[0])
    t = g.n('TexImage', dict(image=img)); g.t.nodes.active = t; t.select = True
    return g.m


def final(part, texdir):
    g = G(part); out = g.n('OutputMaterial'); im = {}
    for k in ('Color', 'Roughness', 'Metalness', 'Normal'):
        i = bpy.data.images.load(f'{texdir}/{part}_{k}.png', check_existing=True)
        if k != 'Color': i.colorspace_settings.name = 'Non-Color'
        im[k] = g.n('TexImage', dict(image=i)).outputs[0]
    b = g.n('BsdfPrincipled', None, Base_Color=im['Color'], Roughness=im['Roughness'], Metallic=im['Metalness'], Normal=g.n('NormalMap', None, Color=im['Normal']).outputs[0])
    g.t.links.new(b.outputs[0], out.inputs[0]); return g.m


def flat(name, c, r=.7, m=0):
    x = bpy.data.materials.get(name)
    if x: return x
    g = G(name); o = g.n('OutputMaterial'); b = g.n('BsdfPrincipled', None, Base_Color=(*c[:3], 1), Roughness=r, Metallic=m); g.t.links.new(b.outputs[0], o.inputs[0]); return g.m


def clay():
    return [flat('paint', lin('8A8A6A'))]+[flat(k, lin(KIND[k][0]), KIND[k][1], KIND[k][2]*.5) for k in ('steel', 'track', 'wood', 'rubber', 'dark', 'brass', 'canvas', 'white')]
