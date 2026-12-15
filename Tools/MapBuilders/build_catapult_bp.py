"""Builds the components of BP_CombatCatapult (the player's siege catapult shown next to the combat grid).
Run inside the editor. Re-runnable: removes every component it previously added, then rebuilds them.

Local frame: the catapult faces +X (the actor is rotated in the level to face the enemy).
The throwing arm hangs off ArmPivot; the Blueprint swings ArmPivot between ArmReadyPitch (loaded, bucket
down at the back) and ArmFiredPitch (released, arm up) and hides Rock / ReadyRing once the catapult is used."""
import unreal

BP_PATH = '/Game/AAA_Project/00_Core/Combat/BP_CombatCatapult'
MAT = '/Game/AAA_Project/60_Environment/Materials/Overworld/MI_OW_'
KK = '/Game/AAA_Project/60_Environment/StaticMeshes/KayKit_Forest_Nature_Pack/fbx/'
CUBE = unreal.load_asset('/Engine/BasicShapes/Cube')
CYL = unreal.load_asset('/Engine/BasicShapes/Cylinder')
ROCK = unreal.load_asset(KK + 'Rock_1_A_Color1')
FOREST = unreal.load_asset(KK + 'forest')
READY_PITCH = 25.0

sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
lib = unreal.SubobjectDataBlueprintFunctionLibrary
bp = unreal.load_asset(BP_PATH)


def handles():
    return sds.k2_gather_subobject_data_for_blueprint(bp)


def name_of(h):
    return str(lib.get_variable_name(lib.get_data(h)))


def find(name):
    for h in handles():
        if name_of(h) == name:
            return h
    return None


# wipe previous build (everything but the default root)
root = handles()[0]
old, seen = [], set()
for h in handles()[1:]:
    n = name_of(h)
    if n not in seen and n not in ('DefaultSceneRoot', 'None'):
        seen.add(n)
        old.append(h)
if old:
    sds.delete_subobjects(root, old, bp)
root = handles()[0]


def add(name, cls, parent=None):
    p = unreal.AddNewSubobjectParams(parent_handle=parent or root, new_class=cls, blueprint_context=bp)
    h, fail = sds.add_new_subobject(p)
    if not lib.is_handle_valid(h):
        raise RuntimeError('could not add %s: %s' % (name, fail))
    sds.rename_subobject(h, unreal.Text(name))
    return h, lib.get_object(lib.get_data(h))


def mesh(name, m, loc, scale, mat, rot=(0, 0, 0), parent=None, shadow=True):
    h, c = add(name, unreal.StaticMeshComponent, parent)
    c.set_editor_property('static_mesh', m)
    c.set_editor_property('relative_location', unreal.Vector(*loc))
    c.set_editor_property('relative_rotation', unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]))
    c.set_editor_property('relative_scale3d', unreal.Vector(*scale))
    if isinstance(mat, str):
        mat = unreal.load_asset(MAT + mat)
    c.set_editor_property('override_materials', [mat] * max(1, m.get_num_sections(0)))
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('cast_shadow', shadow)
    return h, c


def cube(name, loc, size, mat, rot=(0, 0, 0), parent=None, shadow=True):
    return mesh(name, CUBE, loc, (size[0] / 100, size[1] / 100, size[2] / 100), mat, rot, parent, shadow)


def cyl_y(name, loc, d, length, mat, parent=None):
    """Cylinder lying along Y (wheels, axle)."""
    return mesh(name, CYL, loc, (d / 100, d / 100, length / 100), mat, (0, 0, 90), parent)


# chassis
cube('BeamL', (0, -50, 45), (260, 20, 20), 'Wood')
cube('BeamR', (0, 50, 45), (260, 20, 20), 'Wood')
cube('CrossFront', (110, 0, 45), (20, 120, 20), 'Wood')
cube('CrossBack', (-110, 0, 45), (20, 120, 20), 'Wood')
for (n, x, y) in [('WheelFL', 90, -68), ('WheelFR', 90, 68), ('WheelBL', -90, -68), ('WheelBR', -90, 68)]:
    cyl_y(n, (x, y, 35), 70, 14, 'Cliff')
# frame holding the axle
cube('PostL', (0, -45, 110), (16, 16, 130), 'Wood')
cube('PostR', (0, 45, 110), (16, 16, 130), 'Wood')
cube('BraceL', (45, -45, 95), (12, 12, 110), 'Wood', rot=(-35, 0, 0))
cube('BraceR', (45, 45, 95), (12, 12, 110), 'Wood', rot=(-35, 0, 0))
cyl_y('Axle', (0, 0, 165), 14, 110, 'Cliff')

# throwing arm
hp, pivot = add('ArmPivot', unreal.SceneComponent)
pivot.set_editor_property('relative_location', unreal.Vector(0, 0, 165))
pivot.set_editor_property('relative_rotation', unreal.Rotator(pitch=READY_PITCH, yaw=0, roll=0))
cube('Arm', (-70, 0, 0), (240, 14, 14), 'Wood', parent=hp)
cube('Bucket', (-185, 0, 10), (45, 45, 10), 'Cliff', parent=hp)
cube('Counterweight', (45, 0, -35), (55, 55, 55), 'Stone', parent=hp)
mesh('Rock', ROCK, (-185, 0, 18), (0.7, 0.7, 0.7), FOREST, parent=hp)

# "ready" marker on the ground, hidden once the catapult has been used
mesh('ReadyRing', CYL, (0, 0, 1), (2.6, 2.6, 0.02), 'Marker', shadow=False)

# what the mouse traces against (Visibility), so the whole catapult is clickable
hb, box = add('ClickBox', unreal.BoxComponent)
box.set_editor_property('relative_location', unreal.Vector(0, 0, 110))
box.set_editor_property('box_extent', unreal.Vector(150, 110, 110))
box.set_collision_profile_name('Custom')
box.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
box.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
box.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)

# hover label, turned towards the camera by the Blueprint
ht, label = add('Label', unreal.TextRenderComponent)
label.set_editor_property('relative_location', unreal.Vector(0, 0, 320))
label.set_editor_property('horizontal_alignment', unreal.HorizTextAligment.EHTA_CENTER)
label.set_editor_property('vertical_alignment', unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
label.set_editor_property('world_size', 42.0)
label.set_editor_property('text_render_color', unreal.Color(r=255, g=235, b=170, a=255))
label.set_editor_property('text', unreal.Text('Catapulte'))
label.set_editor_property('hidden_in_game', True)

unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(BP_PATH)
print('components:', [name_of(h) for h in handles()])
