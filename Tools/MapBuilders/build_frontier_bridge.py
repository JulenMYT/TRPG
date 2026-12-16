"""Builds L_Combat_FrontierBridge: the battle on the frontier bridge between the Kingdom (south, -Y) and the
Damned (north, +Y). Run inside the editor with L_Combat_FrontierBridge loaded. Re-runnable: wipes the
FrontierBridge folder and every StaticMeshActor / BP_GridModifier of the persistent level first, then rebuilds.
The map was copied from L_Combat_FairDuel; it keeps the shared L_Lighting sublevel but not L_Square.

Grid: 20x20 tiles of 200uu, tile (X, Y) centre = (-2000 + 200X, -2000 + 200Y) (BP_Grid puts tile 0 on
Center - 10 tiles). The layout below is written around the origin with tile() = -1900 + 200i, then
shift_layout() moves everything by SHIFT so the river banks fall on tile borders.
Team 0 (player) starts south, Team 1 (AI) starts north. The river (tile rows Y=9,10) has no ground, so its
tiles do not exist; it can be crossed on the bridge (X=9,10) or through the ford (X=15,16, triple cost)."""
import unreal, math, random

random.seed(11)
KK = '/Game/AAA_Project/60_Environment/StaticMeshes/KayKit_Forest_Nature_Pack/fbx/'
MAT = '/Game/AAA_Project/60_Environment/Materials/Overworld/MI_OW_'
MOD_CLASS = '/Game/AAA_Project/00_Core/Grid/BP_GridModifier.BP_GridModifier_C'
ROOT = 'FrontierBridge'
TILE = 200.0
TT = None  # E_TileType, resolved in B.__init__
SHIFT = -100.0


def tile(ix, iy):
    """Layout coordinates of a tile centre (before shift_layout)."""
    return -1900.0 + TILE * ix, -1900.0 + TILE * iy


def shift_layout():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        if str(a.get_folder_path()).startswith(ROOT):
            a.add_actor_world_offset(unreal.Vector(SHIFT, SHIFT, 0), False, False)


class B:
    def __init__(self):
        self.ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.mats = {}
        self.meshes = {}
        self.cube = unreal.load_asset('/Engine/BasicShapes/Cube')
        self.cyl = unreal.load_asset('/Engine/BasicShapes/Cylinder')
        self.cone = unreal.load_asset('/Engine/BasicShapes/Cone')
        self.sphere = unreal.load_asset('/Engine/BasicShapes/Sphere')
        self.forest = unreal.load_asset(KK + 'forest')
        self.mod_class = unreal.load_class(None, MOD_CLASS)
        global TT
        # the Blueprint enum is only exposed to Python once a value of it has been read
        TT = type(unreal.get_default_object(self.mod_class).get_editor_property('Type'))
        self.n = 0

    def mat(self, name):
        if name not in self.mats:
            self.mats[name] = unreal.load_asset(MAT + name)
        return self.mats[name]

    def _spawn(self, mesh, loc, rot, scale, folder, ground=False, mat=None, kk=False, shadow=True):
        a = self.ees.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*loc),
                                            unreal.Rotator(roll=rot[2], pitch=rot[1], yaw=rot[0]))
        c = a.static_mesh_component
        c.set_static_mesh(mesh)
        a.set_actor_scale3d(unreal.Vector(*scale))
        if mat:
            c.set_material(0, self.mat(mat))
        if kk:
            for i in range(c.get_num_materials()):
                c.set_material(i, self.forest)
        if ground:
            # same setup as the FairDuel platforms: only the grid's ground trace sees it
            c.set_collision_profile_name('Custom')
            c.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
            c.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
            c.set_collision_response_to_channel(unreal.CollisionChannel.ECC_GROUND_AND_GRID_MODIFIERS,
                                                unreal.CollisionResponseType.ECR_BLOCK)
        else:
            c.set_collision_profile_name('NoCollision')
        if not shadow:
            c.set_editor_property('cast_shadow', False)
        a.set_folder_path(ROOT + '/' + folder)
        self.n += 1
        return a

    def box(self, x, y, z, sx, sy, sz, mat, folder, yaw=0, pitch=0, roll=0, ground=False, shadow=True):
        return self._spawn(self.cube, (x, y, z + sz / 2), (yaw, pitch, roll), (sx / 100, sy / 100, sz / 100), folder,
                           ground, mat, shadow=shadow)

    def cyl_(self, x, y, z, d, h, mat, folder, ground=False):
        return self._spawn(self.cyl, (x, y, z + h / 2), (0, 0, 0), (d / 100, d / 100, h / 100), folder, ground, mat)

    def cone_(self, x, y, z, d, h, mat, folder, yaw=0, pitch=0, roll=0):
        return self._spawn(self.cone, (x, y, z + h / 2), (yaw, pitch, roll), (d / 100, d / 100, h / 100), folder,
                           False, mat)

    def ball(self, x, y, z, d, mat, folder):
        return self._spawn(self.sphere, (x, y, z + d / 2), (0, 0, 0), (d / 100,) * 3, folder, False, mat, shadow=False)

    def kk(self, name, x, y, z, s, folder, yaw=None):
        return self._spawn(unreal.load_asset(KK + name + '_Color1'), (x, y, z),
                           (random.uniform(0, 360) if yaw is None else yaw, 0, 0), (s, s, s), folder, kk=True)

    def modifier(self, ix, iy, tile_type):
        x, y = tile(ix, iy)
        if tile_type == TT.OBSTACLE:
            loc, scale, height = (x, y, 500), (2, 2, 5), True     # copied from the FairDuel obstacle
        else:
            loc, scale, height = (x, y, 100), (2, 2, 2), False
        a = self.ees.spawn_actor_from_class(self.mod_class, unreal.Vector(*loc))
        a.set_actor_scale3d(unreal.Vector(*scale))
        a.set_editor_property('Type', tile_type)
        a.set_editor_property('UseForTileHeight', height)
        a.set_actor_label('Mod_%s_%d_%d' % (str(tile_type).split('.')[-1].split(':')[0], ix, iy))
        a.set_folder_path(ROOT + '/GridModifiers')
        self.n += 1
        return a


# ------------------------------------------------------------------ terrain
def build_terrain(b):
    F = 'Terrain'
    # banks: ground tops sit at z=-3 and floor decals stay below z=0 so the grid drawn at z=0 stays visible
    b.box(0, -3100, -303, 14000, 5800, 300, 'Grass', F, ground=True)          # Kingdom bank, y -6000..-200
    b.box(0, 3100, -303, 14000, 5800, 300, 'Ash', F, ground=True)             # Damned bank, y 200..6000
    # river
    b.box(0, 0, -320, 14000, 600, 240, 'Cliff', F)                            # riverbed
    b.box(0, 0, -70, 14000, 420, 10, 'Water', F, shadow=False)
    # bank lips and pebbles along the river
    for side in (-1, 1):
        for i in range(70):
            x = -7000 + i * 200 + random.uniform(-60, 60)
            if abs(x) < 260 or 980 < x < 1420:
                continue
            b.kk(random.choice(['Rock_1_A', 'Rock_1_C', 'Rock_1_F', 'Rock_1_H', 'Rock_2_B']), x,
                 side * (205 + random.uniform(-10, 25)), -20, random.uniform(0.9, 1.6), 'River')
    # patches of colour
    for (x, y, sx, sy, yaw, mat) in [(-900, -1300, 900, 600, 20, 'GrassLight'), (1100, -800, 700, 500, -15, 'GrassLight'),
                                     (-1500, -500, 500, 400, 40, 'GrassLight'), (300, -1700, 800, 300, 5, 'Path'),
                                     (600, 800, 600, 500, 25, 'DirtDark'), (1500, 1500, 800, 500, -20, 'AshDark'),
                                     (-300, 1700, 700, 400, 10, 'AshDark')]:
        b.box(x, y, -2.5, sx, sy, 1.5, mat, F, yaw=yaw, shadow=False)
    # roads leading to the bridge
    b.box(0, -1200, -2.8, 380, 1800, 1.2, 'Path', F, shadow=False)
    b.box(0, 1200, -2.8, 380, 1800, 1.2, 'DirtDark', F, shadow=False)


def build_bridge(b):
    F = 'Bridge'
    # deck (walkable, tiles X=9,10 over the river)
    b.box(0, 0, -33, 420, 560, 30, 'Wood', F, ground=True)
    for k in range(-6, 7):
        b.box(0, k * 42, -3, 410, 4, 1.5, 'Cliff', F, shadow=False)               # plank seams
    for side in (-1, 1):
        b.box(side * 215, 0, 0, 14, 560, 50, 'Wood', F)                         # rails
        for k in (-1, 0, 1):
            b.cyl_(side * 215, k * 250, 0, 26, 70, 'Wood', F)
        b.box(side * 200, 0, -300, 60, 120, 270, 'Stone', F)                     # stone piers
    b.box(0, 0, -110, 400, 220, 70, 'Stone', F)                                 # arch block
    # banners at both ends
    for (y, pole, flags) in [(-320, 'Wood', ('RoofBlue', 'Gold')), (320, 'Bone', ('Purple', 'Blood'))]:
        for side, flag in zip((-1, 1), flags):
            b.cyl_(side * 230, y, 0, 10, 260, pole, F)
            b.box(side * 230 + side * 30, y, 170, 56, 4, 80, flag, F)


def build_ford(b):
    F = 'Ford'
    x0, x1 = 1000, 1400                    # tiles X=15,16
    b.box((x0 + x1) / 2, 0, -60, x1 - x0, 420, 50, 'Path', F, ground=True)     # shallow bed, top z=-10
    b.box((x0 + x1) / 2, 0, -14, x1 - x0, 420, 8, 'Water', F, shadow=False)
    for i in range(10):
        b.kk(random.choice(['Rock_1_B', 'Rock_1_D', 'Rock_2_A']), random.uniform(x0 + 20, x1 - 20),
             random.uniform(-190, 190), -12, random.uniform(0.7, 1.2), F)
    for ix in (15, 16):
        for iy in (9, 10):
            b.modifier(ix, iy, TT.TRIPLE_COST)


def build_ledge(b):
    F = 'DamnedLedge'
    # raised rocky outcrop, tiles X=4..7, Y=14..16, height 100
    b.box(-800, 1100, -103, 800, 600, 200, 'RockDark', F, ground=True)
    b.box(-800, 1100, 97, 790, 590, 1.5, 'AshDark', F, shadow=False)
    for (x, y) in [(-1230, 900), (-1230, 1300), (-380, 860), (-370, 1350), (-800, 1420), (-1000, 790)]:
        b.kk(random.choice(['Rock_3_A', 'Rock_3_C', 'Rock_3_G']), x, y, 0, random.uniform(0.9, 1.3), F)


def plateau(b, x0, x1, y0, y1, level, side, top, folder):
    """Raised walkable block over tiles X=x0..x1, Y=y0..y1 (inclusive), `level` grid steps (100uu) high.
    Its top sits 3uu under the level like the ledge, so the grid's ground trace snaps the tiles to that level."""
    ax, ay = tile(x0, y0)
    bx, by = tile(x1, y1)
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    sx, sy = (x1 - x0 + 1) * TILE, (y1 - y0 + 1) * TILE
    h = level * 100.0
    b.box(cx, cy, -103, sx, sy, h + 100, side, folder, ground=True)
    b.box(cx, cy, h - 3, sx - 10, sy - 10, 1.5, top, folder, shadow=False)
    for _ in range(int((sx + sy) / 200)):
        on_x = random.random() < 0.5
        x = random.uniform(cx - sx / 2, cx + sx / 2) if on_x else cx + random.choice((-1, 1)) * sx / 2
        y = cy + random.choice((-1, 1)) * sy / 2 if on_x else random.uniform(cy - sy / 2, cy + sy / 2)
        b.kk(random.choice(['Rock_1_A', 'Rock_1_F', 'Rock_2_B', 'Rock_3_C']), x, y, h - 40,
             random.uniform(0.8, 1.2), folder)


def build_heights(b):
    """Relief that makes height matter (line of sight over walls, melee limited to 1 level of difference).
    Never under a start tile (deploy slots 8..12 x 3..4, enemies at (5,15) on the ledge and (15,17))."""
    # Kingdom: a two-step hill on the west flank and a rocky knoll east of the road
    plateau(b, 1, 4, 5, 6, 1, 'Cliff', 'Grass', 'Heights/KingdomHill')
    plateau(b, 2, 3, 6, 6, 2, 'Cliff', 'GrassLight', 'Heights/KingdomHill')
    plateau(b, 13, 14, 5, 6, 1, 'Stone', 'Grass', 'Heights/KingdomKnoll')
    # Damned: a lookout behind the ledge's ranger and a mound on the east flank
    plateau(b, 4, 5, 16, 16, 2, 'RockDark', 'AshDark', 'Heights/DamnedLookout')
    plateau(b, 16, 18, 13, 14, 1, 'RockDark', 'Ash', 'Heights/DamnedMound')


# ------------------------------------------------------------------ props (one tile each)
def tent(b, ix, iy, mat, trim, folder):
    x, y = tile(ix, iy)
    b.cone_(x, y, 0, 180, 160, mat, folder)
    b.cyl_(x, y, 150, 8, 40, trim, folder)
    b.modifier(ix, iy, TT.OBSTACLE)


def tree(b, ix, iy, dead, folder):
    x, y = tile(ix, iy)
    if dead:
        b.kk(random.choice(['Tree_Bare_1_A', 'Tree_Bare_1_B', 'Tree_Bare_2_A', 'Tree_Bare_2_C']), x, y, 0,
             random.uniform(1.0, 1.3), folder)
    else:
        b.kk(random.choice(['Tree_1_A', 'Tree_2_B', 'Tree_3_A', 'Tree_4_A']), x, y, 0, random.uniform(0.75, 0.95),
             folder)
    b.modifier(ix, iy, TT.OBSTACLE)


def barricade(b, ix, iy, damned, folder):
    x, y = tile(ix, iy)
    if damned:
        for k in range(6):
            b.cone_(x - 75 + k * 30, y + random.uniform(-30, 30), 0, 22, random.uniform(90, 140), 'Bone', folder,
                    pitch=random.uniform(-25, 25))
        b.box(x, y, 0, 170, 30, 25, 'DamnedStone', folder)
    else:
        for k in range(3):
            b.box(x, y, 10 + k * 28, 180, 22, 22, 'Wood', folder, roll=0)
        for s in (-1, 1):
            b.box(x + s * 70, y, 0, 18, 30, 110, 'Wood', folder, pitch=s * 12)
    b.modifier(ix, iy, TT.OBSTACLE)


def crates(b, ix, iy, folder):
    x, y = tile(ix, iy)
    b.box(x - 30, y - 20, 0, 80, 80, 70, 'Wood', folder, yaw=10)
    b.box(x + 45, y + 30, 0, 70, 70, 60, 'Wood', folder, yaw=-15)
    b.box(x - 20, y - 10, 70, 60, 60, 55, 'Wood', folder, yaw=30)
    b.modifier(ix, iy, TT.OBSTACLE)


def campfire(b, ix, iy, folder, color=(1.0, 0.45, 0.1)):
    x, y = tile(ix, iy)
    for k in range(3):
        b.box(x, y, 0, 90, 14, 14, 'Wood', folder, yaw=k * 60)
    for k in range(8):
        a = k * math.pi / 4
        b.kk('Rock_1_A', x + math.cos(a) * 60, y + math.sin(a) * 60, 0, 0.6, folder)
    b.cone_(x, y, 6, 45, 60, 'Lava', folder)
    l = b.ees.spawn_actor_from_class(unreal.PointLight, unreal.Vector(x, y, 120))
    lc = l.get_component_by_class(unreal.PointLightComponent)
    lc.set_mobility(unreal.ComponentMobility.MOVABLE)
    lc.set_editor_property('intensity', 2500.0)
    lc.set_editor_property('attenuation_radius', 700.0)
    lc.set_editor_property('light_color', unreal.Color(r=int(color[0] * 255), g=int(color[1] * 255),
                                                       b=int(color[2] * 255), a=255))
    lc.set_editor_property('cast_shadows', False)
    l.set_folder_path(ROOT + '/' + folder)
    b.modifier(ix, iy, TT.OBSTACLE)


CATAPULT_CLASS = '/Game/AAA_Project/00_Core/Combat/BP_CombatCatapult.BP_CombatCatapult_C'


def catapult(b, ix, iy, folder):
    """The player's catapult (one shot per combat, see BP_CombatCatapult): stands on an obstacle tile behind
    the Kingdom line, aimed at the enemy (+Y). Clicking it selects the Catapult spell."""
    x, y = tile(ix, iy)
    a = b.ees.spawn_actor_from_class(unreal.load_class(None, CATAPULT_CLASS), unreal.Vector(x, y, -3),
                                     unreal.Rotator(roll=0, pitch=0, yaw=90))
    a.set_actor_scale3d(unreal.Vector(0.8, 0.8, 0.8))
    a.set_actor_label('CombatCatapult')
    a.set_folder_path(ROOT + '/' + folder)
    b.modifier(ix, iy, TT.OBSTACLE)


def cost_patch(b, tiles, tile_type, folder, kind):
    for (ix, iy) in tiles:
        x, y = tile(ix, iy)
        b.modifier(ix, iy, tile_type)
        for k in range(5):
            px, py = x + random.uniform(-80, 80), y + random.uniform(-80, 80)
            if kind == 'grass':
                b.kk(random.choice(['Grass_1_A', 'Grass_2_A', 'Grass_1_C', 'Bush_1_A', 'Bush_2_B']), px, py, 0,
                     random.uniform(1.2, 1.8), folder)
            else:
                b.box(px, py, -2.5, random.uniform(50, 90), random.uniform(40, 80), 1.5, 'DirtDark', folder,
                      yaw=random.uniform(0, 180), shadow=False)
                if k % 2 == 0:
                    b.kk('Rock_2_C', px, py, 0, 1.0, folder)


def build_kingdom_side(b):
    F = 'Kingdom'
    tent(b, 3, 2, 'RoofBlue', 'Gold', F)
    tent(b, 5, 1, 'Wall', 'Wood', F)
    tent(b, 15, 1, 'RoofBlue', 'Gold', F)
    campfire(b, 4, 4, F)
    barricade(b, 7, 7, False, F)
    barricade(b, 12, 7, False, F)
    crates(b, 16, 7, F)
    for (ix, iy) in [(0, 0), (1, 4), (18, 2), (19, 6), (0, 7)]:
        tree(b, ix, iy, False, F)
    cost_patch(b, [(16, 4), (17, 4), (16, 5), (17, 5)], TT.DOUBLE_COST, F + '/TallGrass', 'grass')
    catapult(b, 7, 2, F)
    # flowers and grass (no gameplay effect)
    for _ in range(60):
        x, y = random.uniform(-1950, 1950), random.uniform(-1950, -260)
        if abs(x) < 240:
            continue
        if random.random() < 0.5:
            b.kk(random.choice(['Grass_1_B', 'Grass_2_C']), x, y, 0, random.uniform(0.8, 1.2), F + '/Grass')
        else:
            m = random.choice(['FlowerWhite', 'FlowerRed', 'FlowerYellow'])
            for k in range(3):
                b.ball(x + random.uniform(-25, 25), y + random.uniform(-25, 25), 0, 14, m, F + '/Grass')


def build_damned_side(b):
    F = 'Damned'
    tent(b, 13, 17, 'Purple', 'Bone', F)
    tent(b, 16, 15, 'DamnedStone', 'Bone', F)
    campfire(b, 14, 13, F, color=(0.7, 0.25, 1.0))
    barricade(b, 8, 12, True, F)
    barricade(b, 11, 12, True, F)
    for (ix, iy) in [(1, 12), (2, 17), (17, 12), (18, 17), (10, 18), (0, 15)]:
        tree(b, ix, iy, True, F)
    cost_patch(b, [(12, 13), (13, 13), (12, 14), (13, 14)], TT.DOUBLE_COST, F + '/Mud', 'mud')
    # bones and pebbles (no gameplay effect)
    for _ in range(45):
        x, y = random.uniform(-1950, 1950), random.uniform(260, 1950)
        if abs(x) < 240:
            continue
        if random.random() < 0.5:
            b.cone_(x, y, 0, 14, random.uniform(40, 80), 'Bone', F + '/Bones', pitch=random.uniform(-40, 40),
                    yaw=random.uniform(0, 360))
        else:
            b.kk(random.choice(['Rock_1_G', 'Rock_2_E', 'Rock_1_K']), x, y, 0, random.uniform(0.6, 1.0), F + '/Bones')


def build_surroundings(b):
    """Everything outside the 20x20 grid: no gameplay effect."""
    F = 'Surroundings'

    def outside(x, y):
        return abs(x) > 2150 or abs(y) > 2150

    # Kingdom forest to the south
    for i in range(170):
        x, y = random.uniform(-6500, 6500), random.uniform(-6500, -350)
        if outside(x, y) and (y < -2150 or abs(x) > 2150):
            b.kk(random.choice(['Tree_1_A', 'Tree_1_B', 'Tree_2_A', 'Tree_3_A', 'Tree_4_B']), x, y, 0,
                 random.uniform(0.8, 1.2), F + '/KingdomForest')
    # Damned dead trees and mountains to the north
    for i in range(110):
        x, y = random.uniform(-6500, 6500), random.uniform(350, 4200)
        if outside(x, y):
            b.kk(random.choice(['Tree_Bare_1_A', 'Tree_Bare_2_B', 'Tree_Bare_1_C']), x, y, 0,
                 random.uniform(1.0, 1.5), F + '/DeadTrees')
    for i in range(26):
        x, y = -6500 + i * 520 + random.uniform(-100, 100), random.uniform(4300, 6000)
        b.kk(random.choice(['Rock_3_K', 'Rock_3_L', 'Rock_3_M', 'Rock_3_H']), x, y, -50, random.uniform(5, 9),
             F + '/Mountains')
        b.cone_(x + random.uniform(-200, 200), y + 400, -50, random.uniform(1400, 2200), random.uniform(1600, 2600),
                'RockDark', F + '/Mountains', yaw=random.uniform(0, 360))
    # distant war camps
    for (x, y, mat) in [(-3000, -3000, 'RoofBlue'), (-2600, -3300, 'Wall'), (2800, -2900, 'RoofBlue'),
                        (-2900, 2900, 'Purple'), (3100, 2700, 'DamnedStone'), (2600, 3200, 'Purple')]:
        b.cone_(x, y, 0, 220, 200, mat, F + '/Camps')


def setup_level():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in ees.get_all_level_actors():
        cn = a.get_class().get_name()
        if cn == 'PlayerStart':
            a.set_actor_location(unreal.Vector(0, -1500, 50), False, False)
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=90), False)
        if cn == 'BP_CombatScenario_C':
            # back in L_Level01 the player reappears on the PlayerStart tagged FrontierBridge (see build_overworld)
            a.set_editor_property('ReturnPortal', 'FrontierBridge')
            # the player recruits up to 4 units before the fight (WBP_Recruit); they appear on these tiles
            a.set_editor_property('DeploySlots', [unreal.IntPoint(9, 4), unreal.IntPoint(11, 4),
                                                  unreal.IntPoint(8, 3), unreal.IntPoint(12, 3)])
            # Team 0 (warriors) south of the bridge, Team 1 (rangers) north, one of them on the ledge
            ud = a.get_editor_property('UnitsData')
            txt = ud.export_text()
            want = {'BP_Unit_C_1': '(X=9,Y=4)', 'BP_Unit_C_2': '(X=11,Y=4)',
                    'BP_Unit_C_7': '(X=5,Y=15)', 'BP_Unit_C_0': '(X=15,Y=17)'}
            for unit, idx in want.items():
                start = txt.find(unit + "'\", (X=")
                if start < 0:
                    raise RuntimeError('unit not found in UnitsData: ' + unit)
                s = txt.find('(X=', start)
                e = txt.find(')', s) + 1
                txt = txt[:s] + idx + txt[e:]
            ud.import_text(txt)
            a.set_editor_property('UnitsData', ud)
            # also park the unit actors on their tiles so the editor view matches the start of the fight
            heights = {'BP_Unit_C_7': 100.0}
            for u in ees.get_all_level_actors():
                n = u.get_name()
                if n in want:
                    ix, iy = [int(v.split('=')[1]) for v in want[n].strip('()').split(',')]
                    x, y = tile(ix, iy)
                    u.set_actor_location(unreal.Vector(x + SHIFT, y + SHIFT, heights.get(n, 0.0)), False, False)
                    u.set_actor_rotation(unreal.Rotator(roll=0, pitch=0, yaw=90 if iy < 10 else -90), False)
            print('UnitsData', a.get_editor_property('UnitsData').export_text()[-700:])


def clear():
    ees = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    n = 0
    for a in ees.get_all_level_actors():
        cn = a.get_class().get_name()
        if not a.get_outermost().get_name().endswith('/L_Combat_FrontierBridge'):
            continue  # never touch the shared streamed sublevels (L_Lighting)
        if cn in ('StaticMeshActor', 'BP_GridModifier_C', 'BP_CombatCatapult_C') or \
                str(a.get_folder_path()).startswith(ROOT):
            ees.destroy_actor(a)
            n += 1
    print('removed', n)


def run():
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    name = w.get_name()
    w = None
    if name != 'L_Combat_FrontierBridge':
        raise RuntimeError('open L_Combat_FrontierBridge first, got ' + name)
    clear()
    b = B()
    build_terrain(b)
    build_bridge(b)
    build_ford(b)
    build_ledge(b)
    build_heights(b)
    build_kingdom_side(b)
    build_damned_side(b)
    build_surroundings(b)
    shift_layout()
    setup_level()
    print('spawned', b.n)
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()


run()
