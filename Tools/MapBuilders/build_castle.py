"""Builds L_Castle: the royal castle at full scale (player size), explored on foot.

Story: the portcullis is down. The forge-master repairs the winch (flag Castle_Forgeron) and the steward writes
the player in the register (flag Castle_Intendant); then the captain's BP_FlagGate lifts the portcullis. In the
courtyard the king signs the order (flag Castle_Unlocked) that, with Talk_Bertrand, opens the frontier bridge in
L_Level01 (see build_overworld.build_flags).

Run inside the editor (any level open). Creates L_Castle if missing, opens it, wipes the Castle folder and
rebuilds it. Reuses Builder and the MI_OW_* materials from build_overworld.py."""
import unreal, math, random, os

HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else \
    'C:/Users/julen/Documents/Unreal Projects/TRPG/Tools/MapBuilders'
_src = open(os.path.join(HERE, 'build_overworld.py'), encoding='utf-8').read().rsplit('\nrun()', 1)[0]
exec(_src, globals())

random.seed(11)
MAP = '/Game/AAA_Project/70_Maps/L_Castle'
OVERWORLD_MAP = 'L_Level01'   # BP_LevelPortal.LevelName, opened by name (no World object held in Python)
GM = '/Game/AAA_Project/00_Core/GameModes/GM_Exploration'
ADV = '/Game/AAA_Project/10_Characters/KayKit_Adventurers/fbx/'
IDLE = '/Game/AAA_Project/10_Characters/KayKit_Character_Animations/fbx/Rig_Medium/Rig_Medium_GeneralIdle_A'
ROOT = 'Castle'

# layout (cm). The player capsule is 176 tall.
WALL_X = 2200            # walls at x = +-WALL_X
WALL_S, WALL_N = -1200, 3000
WALL_T, WALL_H = 300, 900
GATE_W = 600
MOAT_IN, MOAT_W = 600, 300   # moat starts 600 outside the wall faces, 300 wide
EDGE = 6500


def open_castle_map():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not unreal.EditorAssetLibrary.does_asset_exist(MAP):
        les.new_level(MAP)
    else:
        les.load_level(MAP)
    ws = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_world_settings()
    ws.set_editor_property('default_game_mode', unreal.EditorAssetLibrary.load_blueprint_class(GM))


def wipe():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if str(a.get_folder_path()).startswith(ROOT):
            ees.destroy_actor(a)


def solid_cylinder(b, x, y, z, d, h, mat, folder):
    """Engine Cylinder has no simple collision: add a hidden box so the player cannot walk through."""
    b.cylinder(x, y, z, d, h, mat, folder, coll=False)
    b.place(b.cube, (x, y, z + h / 2.0), 0, (d * 0.85 / 100.0, d * 0.85 / 100.0, h / 100.0), None,
            folder + '/Blockers', None, True, hidden=True)


def tower_(b, x, y, d, h, roof='RoofBlue', folder=ROOT + '/Walls'):
    solid_cylinder(b, x, y, 0, d, h, 'Stone', folder)
    b.cylinder(x, y, h - 10, d + 60, 30, 'Stone', folder, coll=False)
    b.cone_(x, y, h + 20, d * 1.2, d * 1.0, roof, folder, coll=False)


def big_banner(b, x, y, yaw, mat, folder, h=520):
    b.cylinder(x, y, 0, 18, h, 'Wood', folder, coll=False)
    r = math.radians(yaw)
    b.box(x + math.cos(r) * 4, y + math.sin(r) * 4, h - 330, 120, 6, 300, mat, yaw + 90, folder, coll=False)
    b.ball(x, y, h, 30, 'Gold', folder)


# ---------------------------------------------------------------- terrain
def build_ground(b):
    F = ROOT + '/Ground'
    b.box(0, 0, -40, EDGE * 2 + 2000, EDGE * 2 + 2000, 40, 'Grass', 0, F, shadow=False)
    # approach road and courtyard paving
    b.box(0, -3900, 0, 520, 5400, 3, 'Path', 0, F, coll=False, shadow=False)
    b.box(0, 400, 0, 560, 2600, 3, 'Stone', 0, F, coll=False, shadow=False)
    b.box(0, 1100, 0, 1800, 400, 3, 'Stone', 0, F, coll=False, shadow=False)
    # invisible map edge
    for s in (-1, 1):
        b.blocker(s * EDGE, 0, 100, EDGE * 2, folder=F + '/Blockers', h=1500)
        b.blocker(0, s * EDGE, EDGE * 2, 100, folder=F + '/Blockers', h=1500)


def build_moat(b):
    F = ROOT + '/Moat'
    x_out = WALL_X + WALL_T / 2 + MOAT_IN
    ys = WALL_S - WALL_T / 2 - MOAT_IN - MOAT_W / 2      # south moat centre line
    yn = WALL_N + WALL_T / 2 + MOAT_IN + MOAT_W / 2
    xs = x_out + MOAT_W / 2
    L = xs * 2 + MOAT_W
    # water strips (decor) + hidden blockers, leaving a bridge gap on the road
    for (cx, cy, sx, sy) in [(0, ys, L, MOAT_W), (0, yn, L, MOAT_W),
                             (-xs, (ys + yn) / 2, MOAT_W, yn - ys), (xs, (ys + yn) / 2, MOAT_W, yn - ys)]:
        b.box(cx, cy, -38, sx, sy, 40, 'Water', 0, F, coll=False, shadow=False)
        b.box(cx, cy, 0, sx + 40, sy + 40, 2, 'Cliff', 0, F, coll=False, shadow=False)
        b.box(cx, cy, 0, sx, sy, 3, 'Water', 0, F, coll=False, shadow=False)
    half_gap = 330
    seg = (L - 2 * half_gap) / 2
    for s in (-1, 1):
        b.blocker(s * (half_gap + seg / 2), ys, seg, MOAT_W, folder=F + '/Blockers')
    b.blocker(0, yn, L, MOAT_W, folder=F + '/Blockers')
    for s in (-1, 1):
        b.blocker(s * xs, (ys + yn) / 2, MOAT_W, yn - ys, folder=F + '/Blockers')
    # wooden bridge over the south moat
    b.box(0, ys, 0, 600, MOAT_W + 200, 12, 'Wood', 0, F)
    for s in (-1, 1):
        b.box(s * 290, ys, 12, 20, MOAT_W + 200, 70, 'Wood', 0, F)
        for k in (-1, 1):
            b.cylinder(s * 290, ys + k * (MOAT_W / 2 + 90), 0, 30, 110, 'Wood', F, coll=False)
    return ys


# ---------------------------------------------------------------- castle
def build_walls(b):
    F = ROOT + '/Walls'
    W = WALL_X * 2
    D = WALL_N - WALL_S
    cy = (WALL_S + WALL_N) / 2
    b.box(0, WALL_N, 0, W + WALL_T, WALL_T, WALL_H, 'Stone', 0, F)
    for s in (-1, 1):
        b.box(s * WALL_X, cy, 0, WALL_T, D, WALL_H, 'Stone', 0, F)
    seg = (W + WALL_T - GATE_W) / 2
    for s in (-1, 1):
        b.box(s * (GATE_W / 2 + seg / 2), WALL_S, 0, seg, WALL_T, WALL_H, 'Stone', 0, F)
    # lintel over the gate
    b.box(0, WALL_S, 720, GATE_W + 40, WALL_T + 20, WALL_H - 720 + 60, 'Stone', 0, F)
    # crenellations
    def merlons(x0, y0, x1, y1):
        n = int(math.hypot(x1 - x0, y1 - y0) / 260)
        for i in range(n + 1):
            t = i / float(max(n, 1))
            b.box(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, WALL_H, 110, 110, 120, 'Stone', 0, F, coll=False)
    merlons(-WALL_X, WALL_N, WALL_X, WALL_N)
    for s in (-1, 1):
        merlons(s * WALL_X, WALL_S, s * WALL_X, WALL_N)
        merlons(s * WALL_X, WALL_S, s * (GATE_W / 2 + 150), WALL_S)
    # towers: corners and gatehouse
    for sx in (-1, 1):
        for y in (WALL_S, WALL_N):
            tower_(b, sx * WALL_X, y, 800, 1250)
        tower_(b, sx * (GATE_W / 2 + 330), WALL_S, 640, 1350)
        big_banner(b, sx * (GATE_W / 2 + 330), WALL_S - 420, -90, 'RoofBlue', F)
        # wall-mounted banners facing the road
        for k in (1, 2):
            x = sx * (GATE_W / 2 + 330 + k * 450)
            b.box(x, WALL_S - WALL_T / 2 - 4, 380, 160, 6, 360, 'RoofBlue', 0, F, coll=False)
            b.box(x, WALL_S - WALL_T / 2 - 8, 560, 60, 6, 60, 'Gold', 45, F, coll=False, pitch=0)


def build_portcullis(b):
    """Returns the actors BP_FlagGate destroys when it opens: bars + a hidden blocker in the gate."""
    F = ROOT + '/Gate/Portcullis'
    parts = []
    y = WALL_S - WALL_T / 2 + 40
    for i in range(9):
        x = -GATE_W / 2 + 40 + i * (GATE_W - 80) / 8.0
        parts.append(b.cylinder(x, y, 0, 22, 720, 'RockDark', F, coll=False))
        parts.append(b.cone_(x, y, -1, 30, 40, 'RockDark', F, coll=False, pitch=180))
    for z in (120, 300, 480, 660):
        parts.append(b.box(0, y, z, GATE_W, 20, 22, 'RockDark', 0, F, coll=False))
    parts.append(b.blocker(0, WALL_S, GATE_W, WALL_T + 40, folder=F, h=1400))
    return parts


def build_keep(b):
    F = ROOT + '/Keep'
    kx, ky, kw, kd, kh = 0, 2050, 1800, 1200, 1500
    b.box(kx, ky, 0, kw, kd, kh, 'Wall', 0, F)
    b.box(kx, ky, kh, kw + 60, kd + 60, 40, 'Stone', 0, F, coll=False)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tower_(b, kx + sx * kw / 2, ky + sy * kd / 2, 520, 2000, folder=F)
    tower_(b, kx, ky + 100, 900, kh + 800, folder=F)
    b.cylinder(kx, ky + 100, kh + 800 + 900, 14, 380, 'Wood', F, coll=False)
    b.box(kx, ky + 160, kh + 800 + 900 + 220, 6, 220, 140, 'RoofBlue', 0, F, coll=False)
    # door + steps on the courtyard face
    fy = ky - kd / 2
    b.box(kx, fy - 6, 0, 360, 20, 480, 'Wood', 0, F, coll=False)
    b.box(kx, fy - 10, 480, 420, 24, 50, 'Stone', 0, F, coll=False)
    for i in range(3):
        b.box(kx, fy - 60 - i * 60, 0, 700 - i * 60, 60, 12 * (3 - i), 'Stone', 0, F)
    # windows
    for sx in (-1, 1):
        for k in range(2):
            b.box(kx + sx * (300 + k * 400), fy - 4, 700, 110, 10, 200, 'AshDark', 0, F, coll=False)
            b.box(kx + sx * (300 + k * 400), fy - 4, 1100, 110, 10, 200, 'AshDark', 0, F, coll=False)
    return fy


def build_court(b, keep_front):
    F = ROOT + '/Court'
    # red carpet and the throne the king stands in front of
    b.box(0, (keep_front - 300 + 0) / 2, 3, 300, keep_front - 300 + 200, 2, 'RoofRed', 0, F, coll=False, shadow=False)
    ty = keep_front - 330
    b.box(0, ty, 0, 260, 200, 60, 'Stone', 0, F)
    b.box(0, ty + 60, 60, 180, 40, 260, 'Gold', 0, F)
    b.box(0, ty - 10, 60, 160, 140, 50, 'RoofRed', 0, F, coll=False)
    for s in (-1, 1):
        b.box(s * 90, ty, 60, 20, 140, 90, 'Gold', 0, F, coll=False)
        big_banner(b, s * 450, ty + 60, -90, 'RoofBlue', F, h=600)
    # gardens: trees, flower beds and a fountain
    for sx in (-1, 1):
        for k in range(3):
            tree(b, sx * 1300, -500 + k * 800, F)
        b.box(sx * 1300, 2450, 0, 900, 700, 20, 'Crop', 0, F)
        for i in range(10):
            b.ball(sx * 1300 + random.uniform(-380, 380), 2450 + random.uniform(-280, 280), 18, 40,
                   random.choice(['FlowerRed', 'FlowerYellow', 'FlowerWhite']), F)
    fx, fy = -900, 200
    solid_cylinder(b, fx, fy, 0, 500, 70, 'Stone', F)
    b.cylinder(fx, fy, 60, 440, 14, 'Water', F, coll=False)
    b.cylinder(fx, fy, 0, 80, 220, 'Stone', F, coll=False)
    b.cylinder(fx, fy, 220, 200, 20, 'Stone', F, coll=False)
    # stables / barrels on the east side
    for i in range(5):
        solid_cylinder(b, 1700 + (i % 2) * 110, -700 + i * 120, 0, 100, 120, 'Wood', F)
    b.box(1800, 600, 0, 500, 900, 300, 'Wood', 0, F)
    b.box(1800, 600, 300, 600, 1000, 40, 'RoofRed', 0, F, coll=False, roll=-10)


def tree(b, x, y, folder, s=None):
    s = s or random.uniform(1.4, 1.8)
    b.kk(random.choice(['Tree_1_A', 'Tree_2_A', 'Tree_3_A']), x, y, 0, s, folder=folder)
    b.place(b.cube, (x, y, 200), 0, (0.6, 0.6, 4.0), None, folder + '/Blockers', None, True, hidden=True)


def build_outside(b, moat_y):
    F = ROOT + '/Outside'
    # forge, west of the road
    fx, fy = -1400, -3000
    b.box(fx - 150, fy, 0, 360, 260, 140, 'Stone', 0, F)
    b.box(fx - 150, fy, 140, 300, 200, 12, 'Lava', 0, F, coll=False)
    light(fx - 150, fy, 260, (1.0, 0.45, 0.12), 2500, 700, F)
    b.box(fx + 180, fy + 150, 0, 70, 50, 70, 'RockDark', 0, F)
    b.box(fx + 180, fy + 150, 70, 120, 60, 25, 'RockDark', 0, F)
    for (dx, dy) in [(-400, -220), (-400, 220), (120, -220), (120, 220)]:
        solid_cylinder(b, fx + dx, fy + dy, 0, 30, 320, 'Wood', F)
    b.box(fx - 140, fy, 320, 680, 560, 30, 'Wood', 0, F, coll=False, roll=-8)
    # steward's tent and desk, east of the road
    ix, iy = 1400, -3000
    b.cone_(ix + 450, iy, 0, 520, 420, 'RoofBlue', F)
    b.place(b.cube, (ix + 450, iy, 150), 0, (3.6, 3.6, 3.0), None, F + '/Blockers', None, True, hidden=True)
    b.box(ix - 90, iy, 0, 120, 220, 80, 'Wood', 0, F)
    b.box(ix - 90, iy - 40, 80, 50, 40, 6, 'White', 15, F, coll=False)
    big_banner(b, ix + 450, iy - 400, 180, 'Gold', F)
    # trees and rocks outside the walls (kept off the road and the moat)
    for _ in range(70):
        x, y = random.uniform(-EDGE + 400, EDGE - 400), random.uniform(-EDGE + 400, EDGE - 400)
        if abs(x) < 900 and y < moat_y + 400:
            continue
        if abs(x) < WALL_X + 1400 and WALL_S - 1300 < y < WALL_N + 1400:
            continue
        if abs(x - fx) < 900 and abs(y - fy) < 700 or abs(x - ix) < 900 and abs(y - iy) < 700:
            continue
        tree(b, x, y, F + '/Trees')
    for _ in range(40):
        x, y = random.uniform(-EDGE + 300, EDGE - 300), random.uniform(-EDGE + 300, EDGE - 300)
        if abs(x) < 500 and y < moat_y:
            continue
        if abs(x) < WALL_X + 1200 and WALL_S - 1200 < y < WALL_N + 1200:
            continue
        b.kk(random.choice(['Rock_1_A', 'Rock_1_B', 'Bush_1_A', 'Bush_2_A', 'Bush_4_A']), x, y, 0,
             random.uniform(2.5, 5.0), folder=F + '/Rocks')
    # exit back to the overworld, behind the spawn
    b.box(0, -EDGE + 350, 0, 900, 220, 6, 'Path', 0, F, coll=False, shadow=False)
    for s in (-1, 1):
        big_banner(b, s * 420, -EDGE + 400, 90, 'RoofBlue', F, h=380)


# ---------------------------------------------------------------- people
_compat_done = set()


def make_compatible(mesh):
    """KayKit characters each have their own skeleton but the same rig: let them play the Barbarian idle."""
    sk = mesh.skeleton
    base = unreal.load_asset(IDLE).get_editor_property('skeleton')
    if sk == base or sk.get_path_name() in _compat_done:
        return
    try:
        comp = list(sk.get_editor_property('compatible_skeletons'))
        if base not in comp:
            comp.append(base)
            sk.set_editor_property('compatible_skeletons', comp)
            unreal.EditorAssetLibrary.save_loaded_asset(sk, False)
    except Exception as e:
        print('compatible skeleton failed', sk.get_name(), e)
    _compat_done.add(sk.get_path_name())


def person(b, x, y, yaw, mesh_name, folder, label=None):
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mesh = unreal.load_asset(ADV + mesh_name)
    make_compatible(mesh)
    a = ees.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x, y, 0), unreal.Rotator(0, 0, yaw - 90))
    c = a.skeletal_mesh_component
    c.set_skinned_asset_and_update(mesh)
    c.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    c.override_animation_data(unreal.load_asset(IDLE), True, True, random.uniform(0, 1), 1.0)
    c.set_collision_profile_name('NoCollision')
    a.set_folder_path(folder)
    if label:
        a.set_actor_label(label)
    b.place(b.cube, (x, y, 90), 0, (0.6, 0.6, 1.8), None, folder + '/Blockers', None, True, hidden=True)
    return a


def talker(b, cls, key_rows, x, y, yaw, mesh_name, folder, label, flag=None, bubble=True):
    """A KayKit character with a BP_DialoguePOI (or BP_FlagGate) on it, and a speech bubble overhead."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    person(b, x, y, yaw, mesh_name, folder)
    if bubble:
        b.ball(x, y, 250, 46, 'White', folder)
        b.cone_(x + 8, y, 226, 18, 24, 'White', folder, coll=False, pitch=180)
    a = ees.spawn_actor_from_class(cls, unreal.Vector(x, y, 100), unreal.Rotator(0, 0, yaw))
    a.set_editor_property('DialogueRows', key_rows)
    if flag:
        a.set_editor_property('FlagOnTalk', flag)
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def build_people(b, moat_y, portcullis, keep_front):
    F = ROOT + '/People'
    poi = unreal.EditorAssetLibrary.load_blueprint_class(POI_CLASS)
    gate = unreal.EditorAssetLibrary.load_blueprint_class(GATE_CLASS)
    rows = lambda key, n: ['NPC_%s_%d' % (key, i + 1) for i in range(n)]
    talker(b, poi, rows('Forgeron', 3), -1400 + 180, -3000 - 80, 0, 'Barbarian1', F, 'POI_Talk_Forgeron',
           'Castle_Forgeron')
    talker(b, poi, rows('Intendant', 3), 1400 + 60, -3000, 180, 'Mage1', F, 'POI_Talk_Intendant',
           'Castle_Intendant')
    cap = talker(b, gate, ['Gate_Herse_1', 'Gate_Herse_2', 'Gate_Herse_3'], -480, WALL_S - WALL_T / 2 - 230, -90,
                 'Knight1', F, 'Gate_Portcullis')
    cap.set_editor_property('OpenedDialogueRows', ['Gate_HerseOuverte_1', 'Gate_HerseOuverte_2'])
    cap.set_editor_property('RequiredFlags', ['Castle_Forgeron', 'Castle_Intendant'])
    cap.set_editor_property('BarrierActors', portcullis)
    talker(b, poi, rows('Roi', 4), 0, keep_front - 520, -90, 'Knight1', F, 'POI_Talk_Roi', 'Castle_Unlocked')
    # gold crown on the king
    b.cylinder(0, keep_front - 520, 205, 34, 18, 'Gold', F, coll=False)
    talker(b, poi, rows('GardeChateau', 2), 700, WALL_S + 500, -90, 'Knight1', F, 'POI_Talk_GardeChateau',
           bubble=False)
    # silent guards
    for s in (-1, 1):
        person(b, s * 420, keep_front - 420, -90, 'Knight1', F)
        person(b, s * 420, WALL_S + 300, -90, 'Ranger1', F)
    person(b, -700, -3300, 60, 'Rogue_Hooded', F)


# ---------------------------------------------------------------- level plumbing
def build_lighting():
    F = ROOT + '/Lighting'
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    names = [a.get_class().get_name() for a in ees.get_all_level_actors()]
    if 'DirectionalLight' not in names:
        d = ees.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 2000))
        d.set_actor_rotation(unreal.Rotator(roll=0, pitch=-48, yaw=35), False)
        lc = d.get_component_by_class(unreal.DirectionalLightComponent)
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        lc.set_editor_property('atmosphere_sun_light', True)
    if 'SkyAtmosphere' not in names:
        ees.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    if 'SkyLight' not in names:
        s = ees.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1000))
        sc = s.get_component_by_class(unreal.SkyLightComponent)
        sc.set_mobility(unreal.ComponentMobility.MOVABLE)
        sc.set_editor_property('real_time_capture', True)
    if 'ExponentialHeightFog' not in names:
        f = ees.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
        f.get_component_by_class(unreal.ExponentialHeightFogComponent).set_editor_property('fog_density', 0.01)
    if 'PostProcessVolume' not in names:
        v = ees.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 500))
        v.set_editor_property('unbound', True)
        st = v.get_editor_property('settings')
        st.set_editor_property('override_auto_exposure_bias', True)
        st.set_editor_property('auto_exposure_bias', -1.2)
        st.set_editor_property('override_color_saturation', True)
        st.set_editor_property('color_saturation', unreal.Vector4(1.1, 1.1, 1.1, 1))
        v.set_editor_property('settings', st)
        v.set_actor_label('PPV_Castle')
    for a in ees.get_all_level_actors():
        if a.get_class().get_name() in ('DirectionalLight', 'SkyAtmosphere', 'SkyLight', 'ExponentialHeightFog',
                                        'PostProcessVolume'):
            a.set_folder_path(F)


def place_castle_starts():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if a.get_class().get_name() == 'PlayerStart':
            ees.destroy_actor(a)
    s = ees.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(0, -5300, 120),
                                   unreal.Rotator(roll=0, pitch=0, yaw=90))
    s.set_editor_property('player_start_tag', 'FromOverworld')
    s.set_editor_property('tags', ['DefaultStart'])
    s.set_actor_label('PlayerStart_FromOverworld')
    s.set_folder_path(ROOT + '/Starts')
    p = ees.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class(PORTAL_CLASS),
                                   unreal.Vector(0, -EDGE + 250, 150), unreal.Rotator(0, 0, 0))
    p.set_editor_property('LevelName', OVERWORLD_MAP)
    p.set_editor_property('PortalTag', 'Castle')
    p.set_editor_property('NeedsInteract', False)   # walking out of the map is enough
    p.get_component_by_class(unreal.BoxComponent).set_box_extent(unreal.Vector(450, 80, 200))
    p.set_actor_label('Portal_Overworld')
    p.set_folder_path(ROOT + '/Starts')


def turn_to_screen_up():
    """The layout above runs along +Y (road south, keep north). The exploration camera looks along +X when the
    PlayerStart yaw is 0 (as on L_Level01), so turn the whole castle -90 degrees: the keep ends up at the top of
    the screen and the start keeps yaw 0."""
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if not str(a.get_folder_path()).startswith(ROOT) or 'Lighting' in str(a.get_folder_path()):
            continue
        p = a.get_actor_location()
        r = a.get_actor_rotation()
        a.set_actor_location(unreal.Vector(p.y, -p.x, p.z), False, False)
        a.set_actor_rotation(unreal.Rotator(roll=r.roll, pitch=r.pitch, yaw=r.yaw - 90.0), False)


def run_castle():
    open_castle_map()
    wipe()
    b = Builder(make_mats())
    build_lighting()
    build_ground(b)
    moat_y = build_moat(b)
    build_walls(b)
    portcullis = build_portcullis(b)
    keep_front = build_keep(b)
    build_court(b, keep_front)
    build_outside(b, moat_y)
    build_people(b, moat_y, portcullis, keep_front)
    place_castle_starts()
    turn_to_screen_up()
    print('castle spawned', b.count)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


run_castle()
