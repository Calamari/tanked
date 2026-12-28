"""Bake shaders for the desert kit."""
import bpy, math
from materials import G, lin, final, flat

K = {  # colour, roughness, metal, variation, grain (stretch vector)
 'roof': ('B89A70', .95, 0, .2, None), 'core': ('8E6A45', .97, 0, .3, None), 'wood': ('7A5A3A', .85, 0, .35, (3, 3, .35)), 'paintwood': (None, .7, 0, .22, (6, 6, .6)),
 'clothA': (None, .95, 0, .12, None), 'clothB': (None, .95, 0, .10, None), 'trunk': ('7B6248', .95, 0, .4, (1, 1, 4)), 'leaf': ('62733A', .75, 0, .35, None), 'dates': ('7A3B1E', .5, 0, .4, None),
 'clay': ('A8623C', .8, 0, .2, None), 'metal': ('4A4640', .5, .85, .25, None), 'brass': ('B98F42', .38, .9, .2, None), 'dark': ('15110D', .9, 0, 0, None), 'spiceR': ('A93A1C', .95, 0, .2, None),
 'spiceY': ('D79A2B', .95, 0, .2, None), 'spiceG': ('7C8A3C', .95, 0, .2, None), 'fruit': ('C9561F', .5, 0, .2, None), 'sack': ('A98F66', .97, 0, .2, None), 'white': ('E9E0CB', .6, 0, .1, None), 'rock': ('A9835A', .95, 0, .3, None), 'straw': ('BFA060', .95, 0, .35, (2, 2, 9))}


def bake_mat(kind, p, mode, img):
    g = G(f'e_{kind}_{mode}'); co = g.n('TexCoord').outputs['Object']; out = g.n('OutputMaterial'); s = g.n('SeparateXYZ', None, Vector=co); X, Y, Z = s.outputs
    M = lambda op, a, b=0.0, c=0.0: g.math(op, a, b, c, clamp=False)
    fine = g.noise(co, 14, 5, .65); big = g.noise(co, .9, 3); mid = g.noise(co, 4, 4, .6); u = M('ADD', X, Y); uv = g.n('CombineXYZ', None, _0=u, _1=Z, _2=0.0).outputs[0]
    bev = g.n('Bevel', dict(samples=5), Radius=.02).outputs[0]; ao = g.n('AmbientOcclusion', dict(samples=8), Distance=.45).outputs['AO']; geo = g.n('NewGeometry')
    dot = g.n('VectorMath', dict(operation='DOT_PRODUCT'), _0=bev, _1=geo.outputs['Normal']).outputs['Value']; edge = g.math('MULTIPLY', g.step(M('SUBTRACT', 1, dot), .02, .2), g.step(fine, .38, .55))
    def brick(v, c1, c2, mort, w, h, ms):
        x = g.n('TexBrick', dict(offset=.5), Vector=v, Color1=c1, Color2=c2, Mortar=mort, Scale=1.0, Mortar_Size=ms, Mortar_Smooth=.3, Brick_Width=w, Row_Height=h); return x.outputs[0], x.outputs[1]
    height = g.math('MULTIPLY', fine, .5); rough, metal = .93, 0.0; dust = .5
    if kind in ('plaster', 'plasterIn', 'trim'):
        P, Tr = lin(p.get('plaster', 'C9A673')), lin(p.get('trim', '3E7C86')); base = P
        if kind == 'trim': base = Tr
        elif kind == 'plaster' and p.get('band'): base = g.mix(g.step(M('ADD', Z, M('MULTIPLY', fine, .05)), p['band']+.045, p['band']+.02), P, Tr)
        elif kind == 'plasterIn': base = tuple(c*.8 for c in P[:3])+(1,)
        col = g.mix(g.step(big, .3, .7), g.mix(1.0, base, (.80, .77, .72, 1), 'MULTIPLY'), g.mix(1.0, base, (1.08, 1.07, 1.04, 1), 'MULTIPLY'))
        col = g.mix(g.math('MULTIPLY', g.step(mid, .5, .75), .25), col, lin('8A6A45'))
        streak = g.step(g.noise(g.n('Mapping', None, Vector=co, Scale=(5, 5, .35)).outputs[0], 1.4, 4), .52, .78); col = g.mix(g.math('MULTIPLY', streak, .38), col, lin('6E5436'))
        if kind == 'plaster':     # plaster has fallen off here and there, mud brick shows
            bc, bf = brick(uv, lin('9A7048'), lin('83593A'), lin('B79A70'), .42, .16, .014); hole = g.step(g.noise(co, .8, 5, .62), .635, .642)
            rim = g.math('SUBTRACT', g.step(g.noise(co, .8, 5, .62), .618, .635), hole); col = g.mix(g.math('MULTIPLY', rim, .45), col, lin('6B5135')); col = g.mix(hole, col, bc)
            height = g.math('ADD', height, g.math('SUBTRACT', g.math('MULTIPLY', g.math('SUBTRACT', 1, hole), 1.0), g.math('MULTIPLY', g.math('MULTIPLY', hole, bf), .6)))
            crack = g.n('TexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=g.n('Mapping', None, Vector=co, Scale=(.8, .8, .8)).outputs[0], Scale=1.0).outputs[0]; ck = g.math('MULTIPLY', g.step(crack, .012, .003), g.step(big, .5, .6)); col = g.mix(g.math('MULTIPLY', ck, .6), col, lin('4B3823'))
    elif kind in ('stone', 'stonetrim'):
        c1, c2 = lin(p.get('stone', 'C9AE82')), lin(p.get('stone2', 'B08F60')); w, h = (.95, .5) if kind == 'stone' else (1.6, 2.0)
        if p['name'] == 'ClockTower': col, bf = brick(uv, c1, tuple(c*.88 for c in c1[:3])+(1,), lin('8F7450'), w, h, .014); alt = g.step(M('PINGPONG', Z, .5), .249, .251); alt = g.step(M('FRACT', M('MULTIPLY', Z, 1.0)), .499, .501); col = g.mix(g.math('MULTIPLY', alt, .85), col, g.mix(bf, c2, lin('8F7450'))) if kind == 'stone' else g.mix(.0, c1, c1)
        else: col, bf = brick(uv, c1, c2, lin('8F7450'), w, h, .012)
        if kind == 'stonetrim': bf = g.math('MULTIPLY', bf, 0.0); col = g.mix(g.step(mid, .3, .7), tuple(c*.92 for c in c1[:3])+(1,), tuple(min(1, c*1.12) for c in c1[:3])+(1,))
        col = g.mix(g.math('MULTIPLY', g.step(big, .4, .7), .3), col, lin('8F6B43')); height = g.math('SUBTRACT', g.math('ADD', height, .5), g.math('MULTIPLY', bf, .8))
        if p['name'] in ('Market_Gate', 'Obelisk') and kind == 'stone':   # carved glyph columns
            q = g.n('CombineXYZ', None, _0=M('MULTIPLY', u, 1.0), _1=Z, _2=M('MULTIPLY', M('GREATER_THAN', g.n('SeparateXYZ', None, Vector=geo.outputs['Normal']).outputs[0], .5), 3.0)).outputs[0]
            v = g.n('TexVoronoi', dict(feature='F1', distance='CHEBYCHEV'), Vector=q, Scale=4.2, Randomness=.55); d = v.outputs[0]; r1 = g.math('MULTIPLY', g.step(d, .20, .22), g.step(d, .34, .32)); dotm = g.step(d, .10, .08); pick = g.step(g.n('SeparateColor', None, Color=v.outputs['Color']).outputs[0], .45, .46); gl = g.math('MAXIMUM', g.math('MULTIPLY', r1, pick), g.math('MAXIMUM', dotm, g.math('MULTIPLY', g.math('SUBTRACT', 1, pick), g.math('MULTIPLY', g.step(d, .30, .28), g.step(M('PINGPONG', M('MULTIPLY', Z, 9), .5), .3, .34)))))
            lane = g.step(M('PINGPONG', M('ADD', u, .0), .55), .09, .10); line = g.step(M('ABSOLUTE', M('SUBTRACT', M('PINGPONG', u, .55), .05)), .02, .012); zone = g.math('MULTIPLY', g.step(Z, 1.35, 1.4), g.step(Z, 6.7 if p['name'] == 'Market_Gate' else 8.4, 6.65 if p['name'] == 'Market_Gate' else 8.35)); gl = g.math('MULTIPLY', g.math('MAXIMUM', g.math('MULTIPLY', gl, lane), line), zone)
            col = g.mix(g.math('MULTIPLY', gl, .55), col, lin('7A4F30')); height = g.math('SUBTRACT', height, g.math('MULTIPLY', gl, .9))
    elif kind == 'tile':
        an = M('MULTIPLY', M('ARCTAN2', Y, X), 2.2) if p['name'] == 'ClockTower' else u; col, bf = brick(g.n('CombineXYZ', None, _0=an, _1=Z, _2=0.0).outputs[0], lin('2C8C91'), lin('1F6F86'), lin('D8C9A4'), .32, .22, .012); rough = .35; dust = .35; height = g.math('SUBTRACT', 1, g.math('MULTIPLY', bf, .8))
    elif kind == 'rug':
        r = g.n('ValToRGB', None, Fac=M('FRACT', M('MULTIPLY', M('ADD', M('ADD', u, Z), M('MULTIPLY', M('PINGPONG', M('SUBTRACT', u, Z), .06), .5)), 2.4))); r.color_ramp.interpolation = 'CONSTANT'; e = r.color_ramp.elements
        for i, (pos, c) in enumerate(((0, '8C2A22'), (.3, 'D9B25A'), (.38, '22394F'), (.6, 'E4D6B4'), (.68, '8C2A22'), (.85, '3E6B5A'))):
            x = e[i] if i < 2 else e.new(pos); x.position = pos; x.color = lin(c)
        col = r.outputs[0]
    else:
        h, rough, metal, var, st = K[kind]; h = h or p.get('trim' if kind == 'paintwood' else kind, '9A4A34' if kind == 'clothA' else 'E8DCC0'); c = lin(h)
        if kind == 'paintwood' and p['name'] in ('House_Large', 'Shop', 'ClockTower'): c = lin('5B4630' if p['name'] != 'Shop' else '2F6F73')
        src = mid if not st else g.noise(g.n('Mapping', None, Vector=co, Scale=st).outputs[0], 5, 4)
        if kind == 'core': bc, bf = brick(g.n('CombineXYZ', None, _0=X, _1=Y, _2=0.0).outputs[0], lin('A2764C'), lin('83593A'), lin('BFA27A'), .38, .15, .016); col = g.mix(g.math('MULTIPLY', g.step(mid, .45, .65), .5), bc, lin('6F5033')); height = g.math('ADD', g.math('MULTIPLY', mid, .8), g.math('MULTIPLY', bf, -.4))
        else: col = g.mix(g.step(src, .3, .7), tuple(x*(1-var) for x in c[:3])+(1,), tuple(min(1, x*(1+var)) for x in c[:3])+(1,)); height = src if st else height
        if kind == 'leaf': col = g.mix(g.math('MULTIPLY', g.step(big, .5, .8), .5), col, lin('A08A46'))
        if kind.startswith('cloth'): height = M('MULTIPLY', M('ADD', M('SINE', M('MULTIPLY', X, 400)), M('SINE', M('MULTIPLY', M('ADD', Y, Z), 400))), .15)
        dust = 0 if kind in ('dark', 'core') else .4
    if mode == 'normal':
        bump = g.n('Bump', None, Strength=.45 if kind not in ('dark', 'white') else .05, Distance=.022, Height=height, Normal=bev).outputs[0]; b = g.n('BsdfPrincipled', None, Normal=bump); g.t.links.new(b.outputs[0], out.inputs[0])
    else:
        if kind not in ('core', 'dark'):
            col = g.mix(g.math('MULTIPLY', edge, .4), col, lin('E6D2A8') if metal == 0 else lin('E3C88A'))
            sand = g.math('MULTIPLY', g.step(g.n('SeparateXYZ', None, Vector=geo.outputs['Normal']).outputs[2], .55, .95), g.step(mid, .3, .6)); low = g.step(M('ADD', Z, M('MULTIPLY', mid, .7)), .75, .3)
            col = g.mix(g.math('MULTIPLY', g.math('MAXIMUM', sand, low), dust), col, lin('CDA66C'))
            a = g.math('MULTIPLY_ADD', ao, .62, .38); col = g.mix(1.0, col, g.n('CombineColor', None, _0=a, _1=g.math('POWER', a, 1.08), _2=g.math('POWER', a, 1.2)).outputs[0], 'MULTIPLY')
        if mode == 'rmm': col = g.n('CombineColor', None, _0=g.math('MULTIPLY_ADD', fine, .2, rough-.12), _1=g.math('ADD', metal, 0.0), _2=0.0).outputs[0]
        e = g.n('Emission', None, Color=col); g.t.links.new(e.outputs[0], out.inputs[0])
    t = g.n('TexImage', dict(image=img)); g.t.nodes.active = t; t.select = True; return g.m
