"""Layout of the desert map. Every kit has a <kit>_map module with the same names (see env_export.py)."""
import math, random
from mathutils import Vector, noise

TITLE, PAINT, CRASH = 'Desert', None, dict(asset='House_Large', tank='MarkIV', x=-.6, y=1.2)
RUBBLE, SPLINTERS = 'Rubble', 'Splinters'
VIEWS = dict(map=((-62, 100, 62), (2, 2, 0), 36, 205), street=((5.8, 50, 3.6), (-1.2, 14, 5.2), 30, 215))
STREET_TANKS = (('RenaultFT', (3, 22, 0), 165), ('A7V', (-3.4, 38, 0), 176))
SHEET = [['House_Small', 'House_Dome', 'House_Large', 'Shop'], ['ClockTower', 'Obelisk', 'Market_Gate', 'Market_Arcade', 'Palm_Tall', 'Palm_Short', 'Palm_Twin'],
         ['Stall_Spices', 'Stall_Fruit', 'Stall_Pottery', 'Well', 'Cart', 'Crates', 'Amphorae', 'Sandbags', 'Wall_Straight', 'Wall_Broken', 'Rock_Large', 'Bush_Dry', 'Rubble'],
         ['Scarecrow', 'Scarecrow_Target', 'CrateStack_Small', 'CrateStack_Pyramid', 'CrateStack_Tall', 'Splinters']]
SHEETS = [dict(name='buildings', gap=1.8, d=5, up=.36, z=3, y=0, res=800), dict(name='landmarks', gap=1.8, d=9, up=.30, z=7, y=0, res=1000), dict(name='props', gap=1.3, d=5, up=.36, z=.4, y=2, res=800, cols=7), dict(name='targets', gap=1.3, d=5, up=.36, z=1.6, y=0, res=800)]
HALF, STEP = 150.0, 5.0       # terrain half size and grid step, metres
def height(x, y, cut=False):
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
