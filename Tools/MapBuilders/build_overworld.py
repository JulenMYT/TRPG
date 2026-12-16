"""Rebuilds L_Level01 as a miniature overworld: Kingdom (south, X<0) vs Damned (north, X>0).
Run inside the editor with L_Level01 loaded. Re-runnable: wipes everything under the Overworld folder first."""
import unreal, math, random

random.seed(7)
MAT_DIR = '/Game/AAA_Project/60_Environment/Materials/Overworld'
KK = '/Game/AAA_Project/60_Environment/StaticMeshes/KayKit_Forest_Nature_Pack/fbx/'

COLORS = {
    # Kingdom
    'Grass':       (0.13, 0.33, 0.06, 0.9),
    'GrassLight':  (0.24, 0.44, 0.08, 0.9),
    'ForestFloor': (0.07, 0.22, 0.04, 0.9),
    'Path':        (0.62, 0.46, 0.24, 0.9),
    'Cliff':       (0.36, 0.22, 0.12, 0.9),
    'Water':       (0.06, 0.32, 0.75, 0.2),
    'Stone':       (0.62, 0.62, 0.66, 0.8),
    'Wall':        (0.90, 0.84, 0.70, 0.8),
    'RoofBlue':    (0.08, 0.20, 0.70, 0.6),
    'RoofRed':     (0.62, 0.10, 0.06, 0.6),
    'Wood':        (0.28, 0.15, 0.07, 0.9),
    'Gold':        (0.95, 0.68, 0.08, 0.4),
    'Wheat':       (0.85, 0.66, 0.18, 0.9),
    'Crop':        (0.22, 0.50, 0.08, 0.9),
    'FlowerWhite': (0.95, 0.95, 0.90, 0.8),
    'FlowerRed':   (0.85, 0.10, 0.12, 0.8),
    'FlowerYellow':(0.95, 0.80, 0.10, 0.8),
    # Damned
    'Ash':         (0.15, 0.12, 0.15, 0.95),
    'AshDark':     (0.07, 0.06, 0.08, 0.95),
    'DirtDark':    (0.16, 0.10, 0.08, 0.95),
    'RockDark':    (0.10, 0.09, 0.11, 0.9),
    'DamnedStone': (0.09, 0.07, 0.12, 0.7),
    'Purple':      (0.30, 0.04, 0.42, 0.5),
    'Bone':        (0.80, 0.76, 0.62, 0.8),
    'Lava':        (1.00, 0.22, 0.02, 0.3),
    'Blood':       (0.45, 0.02, 0.03, 0.6),
    'Marker':      (1.00, 0.08, 0.05, 0.3),
    # NPCs
    'Skin':        (0.92, 0.66, 0.48, 0.8),
    'White':       (0.95, 0.95, 0.95, 0.5),
}


def make_mats():
    at = unreal.AssetToolsHelpers.get_asset_tools()
    mel = unreal.MaterialEditingLibrary
    parent = unreal.load_asset('/Game/AAA_Project/60_Environment/Materials/M_Color')
    mats = {}
    for name, (r, g, b, rough) in COLORS.items():
        path = '%s/MI_OW_%s' % (MAT_DIR, name)
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            mi = unreal.load_asset(path)
        else:
            mi = at.create_asset('MI_OW_%s' % name, MAT_DIR, unreal.MaterialInstanceConstant,
                                 unreal.MaterialInstanceConstantFactoryNew())
            mel.set_material_instance_parent(mi, parent)
        mel.set_material_instance_vector_parameter_value(mi, 'Color', unreal.LinearColor(r, g, b, 1))
        mel.set_material_instance_scalar_parameter_value(mi, 'Roughness', rough)
        mel.update_material_instance(mi)
        unreal.EditorAssetLibrary.save_loaded_asset(mi, False)
        mats[name] = mi
    return mats


class Builder:
    def __init__(self, mats):
        self.ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.m = mats
        self.cache = {}
        self.count = 0
        self.cube = unreal.load_asset('/Engine/BasicShapes/Cube')
        self.cyl = unreal.load_asset('/Engine/BasicShapes/Cylinder')
        self.cone = unreal.load_asset('/Engine/BasicShapes/Cone')
        self.sphere = unreal.load_asset('/Engine/BasicShapes/Sphere')
        self.forest_mat = unreal.load_asset(KK + 'forest')

    def mesh(self, name):
        if name not in self.cache:
            self.cache[name] = unreal.load_asset(KK + name + '_Color1')
        return self.cache[name]

    def place(self, mesh, loc, yaw=0.0, scale=(1, 1, 1), mat=None, folder='Overworld', label=None,
              coll=True, hidden=False, pitch=0.0, roll=0.0, shadow=True, kk_mat=False):
        a = self.ees.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc),
                                            unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw))
        c = a.static_mesh_component
        c.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(*scale))
        if mat is not None:
            c.set_material(0, self.m[mat])
        if kk_mat:
            for i in range(c.get_num_materials()):
                c.set_material(i, self.forest_mat)
        if not coll:
            c.set_collision_profile_name('NoCollision')
        if not shadow:
            c.set_editor_property('cast_shadow', False)
        if hidden:
            a.set_actor_hidden_in_game(True)
            c.set_editor_property('cast_shadow', False)
            c.set_collision_profile_name('BlockAll')
        a.set_folder_path(folder)
        if label:
            a.set_actor_label(label)
        self.count += 1
        return a

    # Basic shapes are 100uu, pivot at centre. These take a bottom z and real sizes.
    def box(self, x, y, z, sx, sy, sz, mat, yaw=0.0, folder='Overworld', coll=True, pitch=0.0, roll=0.0, label=None, shadow=True):
        return self.place(self.cube, (x, y, z + sz / 2.0), yaw, (sx / 100.0, sy / 100.0, sz / 100.0), mat, folder,
                          label, coll, pitch=pitch, roll=roll, shadow=shadow)

    def cylinder(self, x, y, z, d, h, mat, folder='Overworld', coll=True, sy=None, label=None):
        return self.place(self.cyl, (x, y, z + h / 2.0), 0, (d / 100.0, (sy or d) / 100.0, h / 100.0), mat, folder,
                          label, coll)

    def cone_(self, x, y, z, d, h, mat, folder='Overworld', coll=True, yaw=0.0, pitch=0.0, roll=0.0):
        return self.place(self.cone, (x, y, z + h / 2.0), yaw, (d / 100.0, d / 100.0, h / 100.0), mat, folder,
                          None, coll, pitch=pitch, roll=roll)

    def ball(self, x, y, z, d, mat, folder='Overworld'):
        return self.place(self.sphere, (x, y, z + d / 2.0), 0, (d / 100.0,) * 3, mat, folder, None, False, shadow=False)

    def blocker(self, x, y, sx, sy, yaw=0.0, folder='Overworld/Blockers', h=600):
        return self.place(self.cube, (x, y, h / 2.0 - 50), yaw, (sx / 100.0, sy / 100.0, h / 100.0), None, folder,
                          None, True, hidden=True)

    def kk(self, name, x, y, z=0.0, s=1.0, yaw=None, folder='Overworld', coll=False):
        return self.place(self.mesh(name), (x, y, z), random.uniform(0, 360) if yaw is None else yaw, (s, s, s),
                          None, folder, None, coll, kk_mat=True)


# ---------------------------------------------------------------- geometry helpers
def river_x(y):
    return 220.0 * math.sin(y / 1400.0) + 80.0 * math.sin(y / 530.0)


RIVER_HALF = 300.0
BRIDGE_Y = -1200.0
BROKEN_BRIDGE_Y = 3600.0

# exclusion zones for scatter: (kind, params)
EXCL = []


def excl_circle(x, y, r):
    EXCL.append(('c', x, y, r))


def excl_seg(x0, y0, x1, y1, w):
    EXCL.append(('s', x0, y0, x1, y1, w))


def excl_rect(x0, y0, x1, y1):
    EXCL.append(('r', min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))


def is_free(x, y, pad=0.0):
    if abs(x - river_x(y)) < RIVER_HALF + 120 + pad:
        return False
    for e in EXCL:
        if e[0] == 'c':
            if (x - e[1]) ** 2 + (y - e[2]) ** 2 < (e[3] + pad) ** 2:
                return False
        elif e[0] == 'r':
            if e[1] - pad < x < e[3] + pad and e[2] - pad < y < e[4] + pad:
                return False
        else:
            _, x0, y0, x1, y1, w = e
            dx, dy = x1 - x0, y1 - y0
            L2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / L2))
            px, py = x0 + t * dx, y0 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 < (w / 2.0 + pad) ** 2:
                return False
    return True


def jitter_grid(x0, x1, y0, y1, step, keep, fn):
    """Calls fn(x, y) on a jittered grid inside the rectangle where keep(x, y) is true."""
    n = 0
    x = x0
    while x < x1:
        y = y0
        while y < y1:
            px = x + random.uniform(-step * 0.4, step * 0.4)
            py = y + random.uniform(-step * 0.4, step * 0.4)
            if keep(px, py):
                fn(px, py)
                n += 1
            y += step
        x += step
    return n


def road(b, pts, w, mat, folder, z=2.0):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        b.box((x0 + x1) / 2, (y0 + y1) / 2, z - 4, L + w * 0.6, w, 4, mat, yaw, folder, coll=False, shadow=False)
        b.cylinder(x1, y1, z - 4.5, w * 1.05, 4.5, mat, folder, coll=False)
        excl_seg(x0, y0, x1, y1, w + 60)


def blob(b, x, y, r, mat, folder, z=1.0, n=6, thick=4.0):
    """Organic flat patch made of overlapping rotated boxes."""
    b.cylinder(x, y, z - thick, r * 1.6, thick, mat, folder, coll=False)
    for i in range(n):
        ang = random.uniform(0, 2 * math.pi)
        d = random.uniform(0, r * 0.5)
        b.box(x + math.cos(ang) * d, y + math.sin(ang) * d, z - thick, r * random.uniform(0.9, 1.4),
              r * random.uniform(0.7, 1.1), thick, mat, random.uniform(0, 180), folder, coll=False, shadow=False)


def plateau(b, x, y, sx, sy, h, side, top, folder):
    b.box(x, y, -60, sx, sy, h + 60, side, 0, folder)
    b.box(x, y, h, sx - 20, sy - 20, 4, top, 0, folder, coll=False)
    excl_rect(x - sx / 2 - 60, y - sy / 2 - 60, x + sx / 2 + 60, y + sy / 2 + 60)


def gable_house(b, x, y, yaw, roof, folder, w=110, d=90, h=60):
    r = math.radians(yaw)
    b.box(x, y, 0, w, d, h, 'Wall', yaw, folder)
    rs = d * 0.78
    b.box(x, y, h - rs * 0.707 + 4, w + 16, rs, rs, roof, yaw, folder, roll=45)
    # door on the face pointing along +local X
    fx, fy = math.cos(r), math.sin(r)
    b.box(x + fx * (w / 2 + 1), y + fy * (w / 2 + 1), 0, 4, 22, 34, 'Wood', yaw, folder, coll=False)
    # chimney
    b.box(x - fx * w * 0.25 + fy * d * 0.2, y - fy * w * 0.25 - fx * d * 0.2, h + 5, 14, 14, 40, 'Stone', yaw, folder,
          coll=False)


def tent(b, x, y, mat, folder, d=130, h=110, trim='Wood'):
    b.cone_(x, y, 0, d, h, mat, folder)
    b.cylinder(x, y, h - 6, 6, 30, trim, folder, coll=False)


def banner(b, x, y, mat, folder, h=170, pole='Wood'):
    b.cylinder(x, y, 0, 8, h, pole, folder, coll=False)
    b.box(x, y + 26, h - 60, 3, 46, 56, mat, 0, folder, coll=False)


def tower(b, x, y, z, d, h, wall, roof, folder, roof_h=None, roof_d=None):
    b.cylinder(x, y, z, d, h, wall, folder)
    b.cone_(x, y, z + h, roof_d or d * 1.2, roof_h or d * 0.8, roof, folder)


def campfire(b, x, y, folder):
    for k in range(3):
        b.box(x, y, 0, 60, 10, 10, 'Wood', k * 60, folder, coll=False)
    b.cone_(x, y, 4, 30, 40, 'Lava', folder, coll=False)
    light(x, y, 80, (1.0, 0.45, 0.1), 3000, 500, folder)


def light(x, y, z, color, intensity, radius, folder):
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    a = ees.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, z))
    lc = a.get_component_by_class(unreal.PointLightComponent)
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc.set_editor_property('intensity', intensity * 0.3)
    lc.set_editor_property('attenuation_radius', radius)
    lc.set_editor_property('light_color', unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255), b=int(color[2] * 255), a=255))
    lc.set_editor_property('cast_shadows', False)
    a.set_folder_path(folder)
    return a


# ---------------------------------------------------------------- the map
def clear_level():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    keep = {'DirectionalLight', 'SkyAtmosphere', 'ExponentialHeightFog', 'PlayerStart', 'BP_OpenFight_C',
            'SkyLight', 'WorldSettings', 'Brush', 'DefaultPhysicsVolume', 'GameplayDebuggerPlayerManager',
            'AbstractNavData', 'WorldDataLayers', 'LevelBounds'}
    n = 0
    for a in ees.get_all_level_actors():
        cn = a.get_class().get_name()
        folder = str(a.get_folder_path())
        if folder.startswith('Overworld') or cn not in keep:
            ees.destroy_actor(a)
            n += 1
    print('removed', n)


def build_ground(b):
    F = 'Overworld/Ground'
    b.box(-4500, 0, -100, 9000, 18000, 100, 'Grass', 0, F, label='Ground_Kingdom')
    b.box(4500, 0, -100, 9000, 18000, 100, 'Ash', 0, F, label='Ground_Damned')
    # river: flat ribbon + invisible walls along both banks
    y = -9000.0
    step = 200.0
    while y < 9000:
        x0, x1 = river_x(y), river_x(y + step)
        yaw = -math.degrees(math.atan2(x1 - x0, step))
        cx, cy = (x0 + x1) / 2, y + step / 2
        b.box(cx, cy, -3, RIVER_HALF * 2, step + 60, 6, 'Water', yaw, 'Overworld/River', coll=False, shadow=False)
        # bank pebbles
        for side in (-1, 1):
            if random.random() < 0.7 and abs(cy - BRIDGE_Y) > 350:
                b.kk(random.choice(['Rock_1_A', 'Rock_1_C', 'Rock_1_F', 'Rock_2_B', 'Rock_1_H']),
                     cx + side * (RIVER_HALF + random.uniform(-10, 40)), cy + random.uniform(-80, 80), 0,
                     random.uniform(0.5, 1.1), folder='Overworld/River')
        on_bridge = abs(cy - BRIDGE_Y) < 200
        if -6200 < cy < 6200 and not on_bridge:
            b.blocker(cx, cy, RIVER_HALF * 2 - 40, step + 20, yaw, 'Overworld/Blockers')
        y += step
    # gentle colour variation on both sides
    for _ in range(26):
        x, yy = random.uniform(-6500, -600), random.uniform(-7000, 7000)
        if is_free(x, yy):
            blob(b, x, yy, random.uniform(350, 700), 'GrassLight', F, z=1.0)
    for _ in range(26):
        x, yy = random.uniform(600, 6500), random.uniform(-7000, 7000)
        if is_free(x, yy):
            blob(b, x, yy, random.uniform(350, 700), random.choice(['AshDark', 'DirtDark']), F, z=1.0)
    # world bounds
    for (x, y, sx, sy) in [(-6100, 0, 100, 13000), (5600, 0, 100, 13000), (0, -6100, 13000, 100), (0, 6100, 13000, 100)]:
        b.blocker(x, y, sx, sy, 0, 'Overworld/Blockers', h=2000)


def build_bridges(b):
    F = 'Overworld/River/Bridges'
    xc = river_x(BRIDGE_Y)
    L = RIVER_HALF * 2 + 260
    b.box(xc, BRIDGE_Y, 0, L, 240, 10, 'Wood', 0, F, label='Bridge_Frontier')
    for side in (-1, 1):
        b.box(xc, BRIDGE_Y + side * 125, 10, L, 10, 22, 'Wood', 0, F, coll=True)
        for k in range(-3, 4):
            b.cylinder(xc + k * L / 7, BRIDGE_Y + side * 125, 0, 16, 40, 'Wood', F, coll=False)
    excl_rect(xc - L / 2 - 100, BRIDGE_Y - 220, xc + L / 2 + 100, BRIDGE_Y + 220)
    # broken bridge (decor, still blocked)
    xb = river_x(BROKEN_BRIDGE_Y)
    for side in (-1, 1):
        b.box(xb + side * (RIVER_HALF - 40), BROKEN_BRIDGE_Y, 0, 260, 200, 10, 'Wood', side * 6, F)
        b.box(xb + side * (RIVER_HALF + 70), BROKEN_BRIDGE_Y + 90, 10, 160, 10, 22, 'Wood', 0, F, coll=False)
    b.box(xb + 30, BROKEN_BRIDGE_Y - 40, -2, 140, 60, 8, 'Wood', 35, F, coll=False, roll=8)
    excl_circle(xb, BROKEN_BRIDGE_Y, 500)


def build_roads(b):
    K, D = 'Overworld/Kingdom/Roads', 'Overworld/Damned/Roads'
    bx = river_x(BRIDGE_Y)
    road(b, [(-4900, -1200), (-3600, -1200)], 170, 'Path', K)
    road(b, [(-3600, -1200), (-2800, -950), (-1900, -1350), (-1100, -1200), (bx - 470, BRIDGE_Y)], 170, 'Path', K)
    road(b, [(-3600, -1200), (-3150, -2150), (-2500, -2900)], 130, 'Path', K)
    road(b, [(-3600, -1200), (-3850, 0), (-4150, 900), (-4350, 1550)], 150, 'Path', K)
    road(b, [(-3600, -1200), (-3950, -2300), (-4500, -3100), (-4250, -3900), (-4300, -4450)], 100, 'Path', K)
    road(b, [(bx + 470, BRIDGE_Y), (950, -1200), (1500, -350), (1950, 700), (2450, 1800)], 160, 'DirtDark', D)
    road(b, [(950, -1200), (1450, -2200), (1850, -2900)], 120, 'DirtDark', D)
    road(b, [(-2300, 900), (-1700, 1900), (-2000, 2500)], 100, 'Path', K)


def build_village(b):
    F = 'Overworld/Kingdom/Village'
    cx, cy = -3600, -1200
    b.cylinder(cx, cy, -2, 760, 4, 'Path', F, coll=False)
    b.cylinder(cx, cy, 0, 70, 26, 'Stone', F)
    b.cylinder(cx, cy, 2, 52, 26, 'Water', F, coll=False)
    b.box(cx, cy, 60, 90, 90, 6, 'RoofRed', 45, F, coll=False)
    for k in (-1, 1):
        b.cylinder(cx + 30 * k, cy, 0, 6, 62, 'Wood', F, coll=False)
    excl_circle(cx, cy, 820)
    for i, ang in enumerate([45, 70, 135, 158, 212, 236, 328]):
        r = math.radians(ang)
        hx, hy = cx + math.cos(r) * 540, cy + math.sin(r) * 540
        gable_house(b, hx, hy, ang + 180, 'RoofRed' if i % 2 else 'RoofBlue', F,
                    w=random.choice([100, 120, 130]), d=random.choice([80, 90]))
    # outer farm house + fence near the fields
    gable_house(b, -2700, 250, 90, 'RoofRed', F, w=140, d=95, h=65)
    banner(b, cx + 300, cy - 60, 'RoofBlue', F)
    banner(b, cx + 300, cy + 60, 'Gold', F)


def build_fields(b):
    F = 'Overworld/Kingdom/Fields'
    x0, y0 = -2900, 500
    for i in range(8):
        b.box(x0 + i * 135, y0 + 450, -1, 120, 900, 5, 'Wheat' if i % 2 == 0 else 'Crop', 0, F, coll=False, shadow=False)
    for i in range(4):
        b.cylinder(x0 + 60 + i * 270, y0 + 150 + 180 * (i % 2), 4, 36, 30, 'Wheat', F, coll=False)
    for k in range(0, 13):
        b.box(x0 - 80 + k * 95, y0 - 30, 0, 6, 6, 26, 'Wood', 0, F, coll=False)
    b.box(x0 + 490, y0 - 30, 18, 1140, 4, 4, 'Wood', 0, F, coll=False)
    excl_rect(x0 - 120, y0 - 60, x0 + 1100, y0 + 960)
    # windmill
    W = 'Overworld/Kingdom/Windmill'
    wx, wy = -2450, -3050
    b.cylinder(wx, wy, 0, 120, 170, 'Wall', W)
    b.cone_(wx, wy, 170, 150, 110, 'RoofRed', W)
    for k in range(4):
        b.box(wx + 70, wy, 190, 4, 26, 230, 'Wood', 0, W, coll=False, roll=k * 45 + 22)
    b.box(wx + 62, wy, 0, 4, 34, 46, 'Wood', 0, W, coll=False)
    excl_circle(wx, wy, 260)


def build_castle(b):
    F = 'Overworld/Kingdom/Castle'
    cx, cy, h = -4350, 2750, 40
    plateau(b, cx, cy, 2000, 2000, h, 'Cliff', 'Grass', F)
    z = h + 4
    s, t, wh = 1200, 40, 64
    gate = 280
    # walls (gate on the -Y side)
    b.box(cx, cy + s / 2, z, s, t, wh, 'Stone', 0, F)
    b.box(cx - s / 2, cy, z, t, s, wh, 'Stone', 0, F)
    b.box(cx + s / 2, cy, z, t, s, wh, 'Stone', 0, F)
    seg = (s - gate) / 2
    b.box(cx - s / 2 + seg / 2, cy - s / 2, z, seg, t, wh, 'Stone', 0, F)
    b.box(cx + s / 2 - seg / 2, cy - s / 2, z, seg, t, wh, 'Stone', 0, F)
    # crenellations
    for k in range(-5, 6):
        for (dx, dy) in [(k * 110, s / 2), (-s / 2, k * 110), (s / 2, k * 110)]:
            b.box(cx + dx, cy + dy, z + wh, 24, 24, 16, 'Stone', 0, F, coll=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tower(b, cx + sx * s / 2, cy + sy * s / 2, z, 150, 130, 'Stone', 'RoofBlue', F, roof_h=110)
        tower(b, cx + sx * gate / 2 + sx * 30, cy - s / 2, z, 100, 100, 'Stone', 'RoofBlue', F, roof_h=80)
        banner(b, cx + sx * 260, cy - s / 2 - 40, 'RoofBlue', F, h=150)
    b.box(cx, cy - s / 2 - 1, z, gate - 40, t + 10, 6, 'Wood', 0, F, coll=False)
    # keep
    kx, ky = cx, cy + 120
    b.box(kx, ky, z, 380, 380, 170, 'Stone', 0, F, label='Castle_Keep')
    for sx in (-1, 1):
        for sy in (-1, 1):
            tower(b, kx + sx * 190, ky + sy * 190, z, 80, 210, 'Stone', 'RoofBlue', F, roof_h=70)
    tower(b, kx, ky, z + 170, 190, 160, 'Wall', 'RoofBlue', F, roof_h=170, roof_d=240)
    b.cylinder(kx, ky, z + 500, 6, 90, 'Wood', F, coll=False)
    b.box(kx, ky + 30, z + 540, 3, 60, 44, 'Gold', 0, F, coll=False)
    # courtyard paths & gardens
    b.box(cx, cy - 300, z - 2, 140, 600, 4, 'Path', 0, F, coll=False, shadow=False)
    for sx in (-1, 1):
        for k in range(3):
            b.kk(random.choice(['Tree_1_A', 'Tree_2_A', 'Tree_3_A']), cx + sx * 400, cy - 350 + k * 260, z,
                 random.uniform(0.26, 0.32), folder=F)
    # ramp down to the road
    b.box(cx, cy - 1000 - 120, 0, 240, 300, 22, 'Path', 0, F, pitch=0)
    b.box(cx, cy - 1000 - 40, 22, 240, 120, 22, 'Path', 0, F)


def build_lake(b):
    F = 'Overworld/Kingdom/Lake'
    lx, ly = -1900, 2900
    blob(b, lx, ly, 650, 'Water', F, z=3, n=7, thick=6)
    excl_circle(lx, ly, 820)
    for i in range(22):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(620, 760)
        b.kk(random.choice(['Grass_1_A', 'Grass_2_B', 'Grass_1_C', 'Rock_1_B', 'Bush_2_A']),
             lx + math.cos(a) * r, ly + math.sin(a) * r, 0, random.uniform(0.5, 0.9), folder=F)
    b.blocker(lx, ly, 900, 900, 0, 'Overworld/Blockers', h=600)
    # little pier
    b.box(lx - 640, ly - 120, 4, 240, 70, 8, 'Wood', 20, F, coll=False)


def build_forest(b):
    F = 'Overworld/Kingdom/Forest'
    # secret clearing at the end of the forest path
    gx, gy = -4300, -4600
    blob(b, gx, gy, 380, 'GrassLight', F, z=2)
    excl_circle(gx, gy, 480)
    for k in range(8):
        a = k * math.pi / 4
        b.box(gx + math.cos(a) * 260, gy + math.sin(a) * 260, 0, 34, 34, 70 + 20 * (k % 2), 'Stone',
              math.degrees(a), F)
    b.kk('Rock_3_E', gx, gy, 0, 0.8, folder=F, coll=True)
    b.box(gx + 90, gy + 40, 0, 50, 34, 30, 'Wood', 20, F, label='Secret_Chest')
    b.box(gx + 90, gy + 40, 30, 52, 36, 6, 'Gold', 20, F, coll=False)
    trees = ['Tree_1_A', 'Tree_1_B', 'Tree_1_C', 'Tree_2_A', 'Tree_2_C', 'Tree_2_E', 'Tree_3_A', 'Tree_3_B',
             'Tree_4_A', 'Tree_4_C']

    def forest_zone(x, y):
        # dense blob in the south-west, sparse elsewhere in the kingdom
        dense = ((x + 4300) / 2600.0) ** 2 + ((y + 4300) / 2400.0) ** 2 < 1.0
        return dense and is_free(x, y)

    def put_tree(x, y):
        b.kk(random.choice(trees), x, y, 0, random.uniform(0.24, 0.36), folder=F)
        if random.random() < 0.35:
            b.kk(random.choice(['Bush_1_A', 'Bush_2_B', 'Bush_4_A', 'Bush_3_A']), x + random.uniform(-60, 60),
                 y + random.uniform(-60, 60), 0, random.uniform(0.6, 1.0), folder=F)

    blob(b, -4300, -4300, 1900, 'ForestFloor', F, z=1.5, n=9)
    print('forest trees', jitter_grid(-7200, -1500, -7200, -1600, 210, forest_zone, put_tree))


def build_kingdom_scatter(b):
    F = 'Overworld/Kingdom/Nature'
    trees = ['Tree_1_A', 'Tree_2_B', 'Tree_3_C', 'Tree_4_B', 'Tree_2_D']

    def keep(x, y):
        return is_free(x, y, 40) and random.random() < 0.16

    def put(x, y):
        r = random.random()
        if r < 0.45:
            b.kk(random.choice(trees), x, y, 0, random.uniform(0.24, 0.34), folder=F)
        elif r < 0.65:
            b.kk(random.choice(['Bush_1_B', 'Bush_2_A', 'Bush_4_B', 'Bush_4_E']), x, y, 0, random.uniform(0.7, 1.2), folder=F)
        elif r < 0.8:
            b.kk(random.choice(['Rock_1_D', 'Rock_1_K', 'Rock_3_B']), x, y, 0, random.uniform(0.5, 0.8), folder=F)
        else:
            mat = random.choice(['FlowerWhite', 'FlowerRed', 'FlowerYellow'])
            for k in range(4):
                b.ball(x + random.uniform(-40, 40), y + random.uniform(-40, 40), 0, 14, mat, F)
    print('kingdom scatter', jitter_grid(-6000, -350, -6000, 6000, 260, keep, put))
    # tree walls just outside the playable area (south, west and east edges of the kingdom)
    def edge(x, y):
        return (x < -5900 or abs(y) > 5900) and x > -7300 and abs(y) < 7300 and x < -400 and is_free(x, y)
    print('kingdom edge', jitter_grid(-7400, -300, -7400, 7400, 300, edge,
                                      lambda x, y: b.kk(random.choice(trees), x, y, 0, random.uniform(0.3, 0.45),
                                                        folder='Overworld/Kingdom/Edge')))


def build_camps(b):
    K, D = 'Overworld/Kingdom/Camp', 'Overworld/Damned/Camp'
    bx = river_x(BRIDGE_Y)
    # kingdom camp, south of the bridge
    for i, (dx, dy) in enumerate([(-120, -330), (-380, -300), (-250, 330), (-520, 320)]):
        tent(b, -1000 + dx, BRIDGE_Y + dy, 'Wall' if i % 2 else 'RoofBlue', K)
    banner(b, bx - 560, BRIDGE_Y - 150, 'RoofBlue', K, h=190)
    banner(b, bx - 560, BRIDGE_Y + 150, 'Gold', K, h=190)
    campfire(b, -1350, BRIDGE_Y - 330, K)
    excl_circle(-1250, BRIDGE_Y, 620)
    # damned camp, north of the bridge
    for i, (dx, dy) in enumerate([(250, -340), (520, -300), (380, 340), (650, 330)]):
        tent(b, 900 + dx, BRIDGE_Y + dy, 'DamnedStone' if i % 2 else 'Purple', D, trim='Bone')
    banner(b, bx + 560, BRIDGE_Y - 150, 'Purple', D, h=190, pole='Bone')
    banner(b, bx + 560, BRIDGE_Y + 150, 'Blood', D, h=190, pole='Bone')
    campfire(b, 1500, BRIDGE_Y + 330, D)
    for k in range(10):
        a = random.uniform(-1.2, 1.2)
        b.cone_(1200 + random.uniform(-500, 500), BRIDGE_Y + random.choice([-1, 1]) * random.uniform(520, 680), 0, 16,
                random.uniform(60, 110), 'Bone', D, coll=False, pitch=random.uniform(-25, 25))
    excl_circle(1200, BRIDGE_Y, 700)


def build_fight_marker(b):
    """Moves BP_OpenFight to the north end of the frontier bridge and marks it."""
    F = 'Overworld/POI'
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    bx = river_x(BRIDGE_Y)
    fx, fy = bx + RIVER_HALF + 330, BRIDGE_Y
    for a in ees.get_all_level_actors():
        if a.get_class().get_name() == 'BP_OpenFight_C':
            a.set_actor_location(unreal.Vector(fx, fy, 0), False, False)
            a.set_actor_label('POI_Fight_FrontierBridge')
    # floating red marker + crossed swords on a stand
    b.cone_(fx, fy, 300, 90, 140, 'Marker', F, coll=False, pitch=180)
    b.ball(fx, fy, 450, 50, 'Marker', F)
    b.box(fx, fy, 0, 120, 120, 8, 'Blood', 45, F, coll=False)
    for s in (-1, 1):
        b.box(fx, fy, 30, 8, 8, 170, 'Stone', 0, F, coll=False, roll=s * 35)
    light(fx, fy, 320, (1.0, 0.15, 0.1), 4000, 600, F)


def build_graveyard(b):
    F = 'Overworld/Damned/Graveyard'
    gx, gy = 2050, -3450
    blob(b, gx, gy, 650, 'DirtDark', F, z=2)
    excl_circle(gx, gy, 760)
    hs = 560
    for k in range(-6, 7):
        for (dx, dy) in [(k * hs / 6, -hs), (k * hs / 6, hs), (hs, k * hs / 6)]:
            b.box(gx + dx, gy + dy, 0, 8, 8, 40 + 10 * (k % 2), 'RockDark', 0, F, coll=False)
        if abs(k) > 1:
            b.box(gx - hs, gy + k * hs / 6, 0, 8, 8, 40, 'RockDark', 0, F, coll=False)
    for i in range(5):
        for j in range(4):
            x = gx - 380 + i * 150 + random.uniform(-20, 20)
            y = gy - 260 + j * 170 + random.uniform(-20, 20)
            if random.random() < 0.5:
                b.box(x, y, 0, 12, 40, 50, 'Bone', 0, F, coll=False, roll=random.uniform(-12, 12))
            else:
                b.box(x, y, 0, 10, 10, 56, 'Stone', 0, F, coll=False, pitch=random.uniform(-10, 10))
                b.box(x, y, 34, 10, 34, 10, 'Stone', 0, F, coll=False)
    # mausoleum
    mx, my = gx + 380, gy
    b.box(mx, my, 0, 200, 260, 140, 'DamnedStone', 0, F, label='Graveyard_Mausoleum')
    b.box(mx, my, 140 - 60, 280, 190, 190, 'Purple', 90, F, coll=False, roll=45)
    for k in (-1, 1):
        b.cylinder(mx - 110, my + k * 70, 0, 26, 140, 'Bone', F)
    b.box(mx - 101, my, 0, 4, 70, 90, 'AshDark', 0, F, coll=False)
    light(gx, gy, 260, (0.55, 0.2, 1.0), 5000, 1100, F)


def build_fortress(b):
    F = 'Overworld/Damned/Fortress'
    cx, cy, h = 3650, 1800, 40
    plateau(b, cx, cy, 2300, 2300, h, 'RockDark', 'AshDark', F)
    z = h + 4
    s, t, wh = 1300, 56, 90
    gate = 320
    b.box(cx + s / 2, cy, z, t, s, wh, 'DamnedStone', 0, F)
    b.box(cx, cy - s / 2, z, s, t, wh, 'DamnedStone', 0, F)
    b.box(cx, cy + s / 2, z, s, t, wh, 'DamnedStone', 0, F)
    seg = (s - gate) / 2
    b.box(cx - s / 2, cy - s / 2 + seg / 2, z, t, seg, wh, 'DamnedStone', 0, F)
    b.box(cx - s / 2, cy + s / 2 - seg / 2, z, t, seg, wh, 'DamnedStone', 0, F)
    # spikes on the walls
    for k in range(-6, 7):
        for (dx, dy) in [(s / 2, k * 100), (k * 100, -s / 2), (k * 100, s / 2)]:
            b.cone_(cx + dx, cy + dy, z + wh, 26, 50, 'Bone', F, coll=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tower(b, cx + sx * s / 2, cy + sy * s / 2, z, 170, 190, 'DamnedStone', 'Purple', F, roof_h=230, roof_d=190)
        tower(b, cx - s / 2, cy + sx * (gate / 2 + 40), z, 120, 150, 'DamnedStone', 'Purple', F, roof_h=170, roof_d=130)
        banner(b, cx - s / 2 - 60, cy + sx * 300, 'Blood', F, h=170, pole='Bone')
    # gate jaws
    for k in range(-2, 3):
        b.cone_(cx - s / 2 - 10, cy + k * 55, z + 40, 30, 60, 'Bone', F, coll=False, pitch=180)
    # inner keep: stacked dark drum with a lava crown
    b.cylinder(cx + 120, cy, z, 420, 230, 'DamnedStone', F, label='Fortress_Keep')
    b.cylinder(cx + 120, cy, z + 230, 300, 150, 'DamnedStone', F)
    b.cylinder(cx + 120, cy, z + 380, 320, 14, 'Lava', F, coll=False)
    b.cone_(cx + 120, cy, z + 394, 240, 360, 'Purple', F)
    for k in range(6):
        a = k * math.pi / 3
        b.cone_(cx + 120 + math.cos(a) * 190, cy + math.sin(a) * 190, z + 230, 50, 160, 'Bone', F, coll=False,
                pitch=math.degrees(math.cos(a)) * 0.35, roll=-math.degrees(math.sin(a)) * 0.35)
    # lava pools in the courtyard
    for (dx, dy) in [(-300, -330), (-300, 330)]:
        b.box(cx + dx, cy + dy, z - 2, 220, 160, 6, 'Lava', 15, F, coll=False, shadow=False)
    light(cx + 120, cy, z + 520, (1.0, 0.2, 0.05), 20000, 1800, F)
    light(cx - 300, cy, z + 120, (1.0, 0.3, 0.05), 6000, 800, F)
    # ramp
    b.box(cx - 1150 - 130, cy, 0, 300, 260, 22, 'DirtDark', 0, F)
    b.box(cx - 1150 - 40, cy, 22, 120, 260, 22, 'DirtDark', 0, F)


def build_lava_and_mountains(b):
    F = 'Overworld/Damned/Mountains'
    L = 'Overworld/Damned/Lava'
    # lava lake
    lx, ly = 1900, 3900
    blob(b, lx, ly, 650, 'Lava', L, z=3, n=7, thick=6)
    excl_circle(lx, ly, 820)
    b.blocker(lx, ly, 900, 900, 0, 'Overworld/Blockers', h=600)
    for i in range(18):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(640, 780)
        b.kk(random.choice(['Rock_3_A', 'Rock_3_C', 'Rock_1_L', 'Rock_3_G']), lx + math.cos(a) * r,
             ly + math.sin(a) * r, 0, random.uniform(0.6, 1.2), folder=L)
    light(lx, ly, 250, (1.0, 0.25, 0.05), 12000, 1500, L)
    # lava cracks across the wasteland
    for (x, y, yaw, ln) in [(2600, -1400, 30, 900), (3300, -2300, -20, 700), (4300, -600, 70, 800), (1300, 2300, 10, 600),
                            (4600, -3800, 45, 900)]:
        if is_free(x, y):
            b.box(x, y, -2, ln, 26, 5, 'Lava', yaw, L, coll=False, shadow=False)
            b.box(x + 150, y + 60, -2, ln * 0.4, 18, 5, 'Lava', yaw + 35, L, coll=False, shadow=False)
    # volcano
    vx, vy = 6300, 3600
    b.cone_(vx, vy, -20, 2600, 1800, 'RockDark', F)
    b.cylinder(vx, vy, 1530, 420, 40, 'Lava', F, coll=False)
    b.box(vx - 700, vy - 200, 200, 1100, 60, 10, 'Lava', 10, F, coll=False, pitch=-49)
    light(vx, vy, 1750, (1.0, 0.25, 0.05), 50000, 3000, F)
    rocks = ['Rock_3_A', 'Rock_3_B', 'Rock_3_C', 'Rock_3_D', 'Rock_3_F', 'Rock_3_H', 'Rock_3_I', 'Rock_3_K',
             'Rock_3_L', 'Rock_3_M']

    def mountain(x, y, s):
        b.kk(random.choice(rocks), x, y, -10, s, folder=F)
        if random.random() < 0.5:
            b.cone_(x + random.uniform(-150, 150), y + random.uniform(-150, 150), -20, s * 230, s * 260,
                    'RockDark', F, coll=False, yaw=random.uniform(0, 360))

    def north(x, y):
        return (x > 5100 or y > 5500 or (x > 600 and y < -5700) or
                (((x - 3000) / 900.0) ** 2 + ((y - 5000) / 900.0) ** 2 < 1)) and x > 500 and is_free(x, y)

    print('mountains', jitter_grid(600, 7600, -7600, 7600, 650, north,
                                   lambda x, y: mountain(x, y, random.uniform(3.5, 7.0))))
    # one blocking mass for the small inner range near the lava lake
    b.blocker(3000, 5000, 1700, 1700, 0, 'Overworld/Blockers', h=1500)


def build_dead_forest(b):
    F = 'Overworld/Damned/DeadForest'
    dead = ['Tree_Bare_1_A', 'Tree_Bare_1_B', 'Tree_Bare_1_C', 'Tree_Bare_2_A', 'Tree_Bare_2_B', 'Tree_Bare_2_C']

    def zone(x, y):
        inside = ((x - 2900) / 2200.0) ** 2 + ((y + 3900) / 2000.0) ** 2 < 1.0
        return inside and is_free(x, y)

    def put(x, y):
        b.kk(random.choice(dead), x, y, 0, random.uniform(0.38, 0.6), folder=F)
        if random.random() < 0.25:
            b.kk(random.choice(['Rock_1_A', 'Rock_2_C', 'Rock_1_N']), x + 50, y - 40, 0, random.uniform(0.6, 1.0),
                 folder=F)
    blob(b, 2900, -3900, 1700, 'AshDark', F, z=1.5, n=9)
    print('dead forest', jitter_grid(500, 5600, -6500, -1500, 200, zone, put))

    def sparse(x, y):
        return x > 450 and is_free(x, y, 40) and random.random() < 0.10

    def put_sparse(x, y):
        r = random.random()
        if r < 0.5:
            b.kk(random.choice(dead), x, y, 0, random.uniform(0.35, 0.55), folder='Overworld/Damned/Nature')
        elif r < 0.8:
            b.kk(random.choice(['Rock_1_G', 'Rock_3_J', 'Rock_2_E']), x, y, 0, random.uniform(0.6, 1.1),
                 folder='Overworld/Damned/Nature')
        else:
            b.cone_(x, y, 0, 18, random.uniform(60, 120), 'Bone', 'Overworld/Damned/Nature', coll=False,
                    pitch=random.uniform(-30, 30), yaw=random.uniform(0, 360))
    print('damned scatter', jitter_grid(450, 5200, -5800, 5800, 260, sparse, put_sparse))


def build_atmosphere():
    F = 'Overworld/Atmosphere'
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    have_sky = any(a.get_class().get_name() == 'SkyLight' for a in ees.get_all_level_actors())
    if not have_sky:
        s = ees.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1000))
        sc = s.get_component_by_class(unreal.SkyLightComponent)
        sc.set_mobility(unreal.ComponentMobility.MOVABLE)
        sc.set_editor_property('real_time_capture', True)
        sc.set_editor_property('intensity', 1.0)
        s.set_folder_path(F)

    def ppv(cx, scale, sat, gain, contrast, exposure, label):
        v = ees.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(cx, 0, 1000))
        v.set_actor_scale3d(unreal.Vector(*scale))
        v.set_editor_property('blend_radius', 1200.0)
        v.set_editor_property('unbound', False)
        st = v.get_editor_property('settings')
        st.set_editor_property('override_color_saturation', True)
        st.set_editor_property('color_saturation', unreal.Vector4(*sat))
        st.set_editor_property('override_color_gain', True)
        st.set_editor_property('color_gain', unreal.Vector4(*gain))
        st.set_editor_property('override_color_contrast', True)
        st.set_editor_property('color_contrast', unreal.Vector4(*contrast))
        st.set_editor_property('override_auto_exposure_bias', True)
        st.set_editor_property('auto_exposure_bias', exposure)
        v.set_editor_property('settings', st)
        v.set_actor_label(label)
        v.set_folder_path(F)
    # default brush is 200uu: scale 45 -> 9000uu
    ppv(4800, (45, 90, 30), (0.55, 0.5, 0.65, 1), (0.92, 0.85, 1.0, 1), (1.12, 1.12, 1.12, 1), -0.35, 'PPV_Damned')
    ppv(-4800, (45, 90, 30), (1.0, 1.0, 1.0, 1), (1.03, 1.01, 0.96, 1), (1.0, 1.0, 1.0, 1), 0.0, 'PPV_Kingdom')
    # light "small planet" look: M_PP_Globe bulges the centre of the image and bends straight lines
    # near the edges. Done on the image because the flat ground pieces are too coarse to bend in 3D.
    # Its Strength parameter sets how much.
    g = ees.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 500))
    g.set_editor_property('unbound', True)
    st = g.get_editor_property('settings')
    blend = unreal.WeightedBlendable()
    blend.set_editor_property('weight', 1.0)
    blend.set_editor_property('object', unreal.load_asset('/Game/AAA_Project/60_Environment/Materials/PostProcess/M_PP_Globe'))
    wb = unreal.WeightedBlendables()
    wb.set_editor_property('array', [blend])
    st.set_editor_property('weighted_blendables', wb)
    g.set_editor_property('settings', st)
    g.set_actor_label('PP_Globe')
    g.set_folder_path(F)


# ---------------------------------------------------------------- NPCs with dialogue
POI_CLASS = '/Game/AAA_Project/60_Environment/Blueprints/BP_DialoguePOI'
# key, (x, y), body, hat, yaw (facing), number of lines. The lines are rows NPC_<key>_1..N of DT_DialogueInfo
# (/Game/AAA_Project/40_UI/Dialogue/Data): edit the texts and speaker names there. Talk with Enter; each press shows
# the next row.
NPCS = [
    ('Puits', (-3330, -1390), 'RoofBlue', 'Stone', 200, 4),
    ('Fermier', (-3000, 380), 'Wheat', 'Wood', 0, 4),
    ('Meunier', (-2250, -2880), 'Wall', 'RoofRed', 220, 3),
    ('Pecheur', (-2700, 2700), 'RoofBlue', 'Wheat', 20, 3),
    ('GardeRoyal', (-4130, 1480), 'RoofBlue', 'Gold', 90, 4),
    ('Bertrand', (-1700, -980), 'RoofBlue', 'Stone', 0, 4),
    ('Ermite', (-4430, -4470), 'Crop', 'Wood', -45, 4),
    ('Squelette', (1700, -2760), 'Bone', 'Purple', 200, 3),
    ('Damne', (1750, -1520), 'Purple', 'Bone', 180, 3),
]
# Flag an NPC gives once its last line is shown (BP_DialoguePOI.FlagOnTalk, stored in BP_GameInstance).
NPC_FLAGS = {
    'Bertrand': 'Talk_Bertrand',
}


def npc_figure(b, x, y, body, hat, yaw, folder):
    """Little villager: body, head, hat, eyes, and a floating speech bubble so the player spots who talks."""
    r = math.radians(yaw)
    b.cylinder(x, y, 0, 36, 60, body, folder)
    b.ball(x, y, 56, 32, 'Bone' if body == 'Bone' else 'Skin', folder)
    b.cone_(x, y, 82, 36, 26, hat, folder, coll=False)
    for s in (-1, 1):
        b.ball(x + math.cos(r) * 14 - math.sin(r) * 6 * s, y + math.sin(r) * 14 + math.cos(r) * 6 * s, 70, 5,
               'AshDark', folder)
    b.ball(x, y, 140, 34, 'White', folder)
    b.cone_(x + 6, y, 120, 12, 16, 'White', folder, coll=False, pitch=180)
    b.place(b.cube, (x, y, 60), yaw, (0.4, 0.4, 1.2), None, folder, None, True, hidden=True)


def reserve_npcs():
    for _, (x, y), *_ in NPCS:
        excl_circle(x, y, 200)


def build_npcs(b):
    F = 'Overworld/POI/NPCs'
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cls = unreal.EditorAssetLibrary.load_blueprint_class(POI_CLASS)
    for key, (x, y), body, hat, yaw, n in NPCS:
        npc_figure(b, x, y, body, hat, yaw, F)
        a = ees.spawn_actor_from_class(cls, unreal.Vector(x, y, 60), unreal.Rotator(0, 0, yaw))
        a.set_editor_property('DialogueRows', ['NPC_%s_%d' % (key, i + 1) for i in range(n)])
        if key in NPC_FLAGS:
            a.set_editor_property('FlagOnTalk', NPC_FLAGS[key])
        a.set_actor_label('POI_Talk_' + key)
        a.set_folder_path(F)


# ---------------------------------------------------------------- tree collision
TREE_BLOCK_FOLDER = 'Overworld/Blockers/Trees'


def add_tree_blockers(b):
    """KayKit trees have no simple collision: put an invisible box on each trunk so the player walks around
    trees instead of through them. Edge trees sit outside the world bounds and are skipped."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if str(a.get_folder_path()) == TREE_BLOCK_FOLDER:
            ees.destroy_actor(a)
    n = 0
    for a in ees.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        folder = str(a.get_folder_path())
        if not folder.startswith('Overworld') or folder.endswith('/Edge'):
            continue
        m = a.static_mesh_component.static_mesh
        if m is None or not m.get_name().startswith('Tree'):
            continue
        bb = m.get_bounding_box()
        width = min(bb.max.x - bb.min.x, bb.max.y - bb.min.y) * a.get_actor_scale3d().x
        d = max(34.0, width * (0.6 if 'Bare' in m.get_name() else 0.45))
        p = a.get_actor_location()
        # engine Cylinder has no simple collision, so the trunk blocker is a box
        b.place(b.cube, (p.x, p.y, p.z + 200), a.get_actor_rotation().yaw, (d / 100.0, d / 100.0, 4.0), None,
                TREE_BLOCK_FOLDER, None, True,
                hidden=True)
        n += 1
    print('tree blockers', n)


def run_extras():
    """Adds only the NPCs and tree collision to the current L_Level01, without rebuilding the rest.
    Run with the file's final run() call stripped."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if str(a.get_folder_path()).startswith('Overworld/POI/NPCs'):
            ees.destroy_actor(a)
    b = Builder(make_mats())
    build_npcs(b)
    add_tree_blockers(b)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


# ---------------------------------------------------------------- flags: bridge gate and castle door
GATE_CLASS = '/Game/AAA_Project/60_Environment/Blueprints/BP_FlagGate'
PORTAL_CLASS = '/Game/AAA_Project/60_Environment/Blueprints/BP_LevelPortal'
CASTLE_MAP = 'L_Castle'   # BP_LevelPortal.LevelName
FLAGS_FOLDER = 'Overworld/Flags'
# The bridge opens once Bertrand has vouched for the player and the king has signed the order (L_Castle).
BRIDGE_REQUIRED = ['Talk_Bertrand', 'Castle_Unlocked']


def build_flags(b):
    """Barricade on the frontier bridge held by a sergeant (BP_FlagGate), and a door into L_Castle at the
    miniature castle gate (BP_LevelPortal)."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    F = FLAGS_FOLDER
    xc = river_x(BRIDGE_Y)
    # barricade over the water, on the Kingdom half of the bridge: two crossed-beam frames + rope
    bx = xc - RIVER_HALF + 70
    barrier = []
    for k in (-1, 1):
        for s in (-1, 1):
            barrier.append(b.box(bx + k * 22, BRIDGE_Y + s * 55, 10, 12, 12, 130, 'Wood', 0, F, coll=False,
                                 roll=s * 30 * k))
    barrier.append(b.box(bx, BRIDGE_Y, 70, 12, 240, 12, 'Wood', 0, F, coll=False))
    barrier.append(b.box(bx, BRIDGE_Y, 40, 6, 240, 6, 'RoofRed', 0, F, coll=False))
    barrier.append(b.blocker(bx, BRIDGE_Y, 60, 320, folder=F))
    # sergeant on the bank, beside the bridge, facing it
    gx, gy = xc - 410, BRIDGE_Y - 190
    npc_figure(b, gx, gy, 'RoofBlue', 'RoofRed', 90, F)
    g = ees.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(GATE_CLASS),
                                   unreal.Vector(gx, gy, 60), unreal.Rotator(0, 0, 90))
    g.set_editor_property('DialogueRows', ['Gate_Pont_1', 'Gate_Pont_2', 'Gate_Pont_3'])
    g.set_editor_property('OpenedDialogueRows', ['Gate_PontOuvert_1', 'Gate_PontOuvert_2'])
    g.set_editor_property('RequiredFlags', BRIDGE_REQUIRED)
    g.set_editor_property('BarrierActors', barrier)
    g.set_actor_label('Gate_FrontierBridge')
    g.set_folder_path(F)
    # door into the full-scale castle, in the gate of the miniature one
    p = ees.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(PORTAL_CLASS),
                                   unreal.Vector(-4350, 2150, 150), unreal.Rotator(0, 0, 0))
    p.set_editor_property('LevelName', CASTLE_MAP)
    p.set_editor_property('PortalTag', 'FromOverworld')
    p.set_editor_property('NeedsInteract', True)    # stand at the miniature gate and press Enter
    p.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(120, 50, 120))
    p.set_actor_label('Portal_Castle')
    p.set_folder_path(F)


def run_flags():
    """Adds only the flag gate, castle door, NPC flags and return starts to the current L_Level01.
    Run with the file's final run() call stripped."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if str(a.get_folder_path()).startswith(FLAGS_FOLDER):
            ees.destroy_actor(a)
    for a in ees.get_all_level_actors():
        label = a.get_actor_label()
        if label.startswith('POI_Talk_') and label[9:] in NPC_FLAGS:
            a.set_editor_property('FlagOnTalk', NPC_FLAGS[label[9:]])
    b = Builder(make_mats())
    build_flags(b)
    place_starts()
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


# Where the player comes back after a fight: BP_CombatScenario.ReturnPortal opens L_Level01 with the URL
# portal "#<tag>", and the engine spawns the player on the PlayerStart whose PlayerStartTag matches.
RETURN_STARTS = [
    # tag, location, yaw: Kingdom side of the frontier bridge, facing it
    ('FrontierBridge', (river_x(BRIDGE_Y) - 750.0, BRIDGE_Y, 100.0), 0.0),
    # back from L_Castle: in front of the miniature castle gate, facing away from it
    ('Castle', (-4350.0, 1880.0, 150.0), 0.0),
]


def place_starts():
    """The new-game start is tagged DefaultStart (GM_Exploration.ChoosePlayerStart picks it when no portal is
    given); return starts live in the Overworld folder and are rebuilt with the map."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if a.get_class().get_name() != 'PlayerStart':
            continue
        if str(a.get_folder_path()).startswith('Overworld'):
            ees.destroy_actor(a)
            continue
        a.set_actor_location(unreal.Vector(-4800, -1200, 100), False, False)
        a.set_actor_rotation(unreal.Rotator(0, 0, 0), False)
        a.set_editor_property('tags', ['DefaultStart'])
    for tag, loc, yaw in RETURN_STARTS:
        s = ees.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        s.set_editor_property('player_start_tag', tag)
        s.set_actor_label('PlayerStart_Return_' + tag)
        s.set_folder_path('Overworld/Starts')


def finish_level():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    place_starts()
    for a in ees.get_all_level_actors():
        if a.get_class().get_name() == 'DirectionalLight':
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=-52, yaw=35), False)


def run():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    name = world.get_name()
    world = None
    if name != 'L_Level01':
        raise RuntimeError('L_Level01 must be open, got ' + name)
    del EXCL[:]
    mats = make_mats()
    clear_level()
    b = Builder(mats)
    # order matters: roads/POIs register exclusion zones before the scatter
    build_bridges(b)
    build_roads(b)
    build_village(b)
    build_fields(b)
    build_castle(b)
    build_lake(b)
    build_camps(b)
    build_fight_marker(b)
    build_graveyard(b)
    build_fortress(b)
    excl_circle(-4800, -1200, 250)
    reserve_npcs()
    build_ground(b)
    build_lava_and_mountains(b)
    build_forest(b)
    build_dead_forest(b)
    build_kingdom_scatter(b)
    build_npcs(b)
    add_tree_blockers(b)
    build_flags(b)
    build_atmosphere()
    finish_level()
    print('spawned', b.count)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


run()
