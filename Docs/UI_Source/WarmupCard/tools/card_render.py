# card_render.py - studio render of the posed mannequin for the exercise card (Blender 5.0, Cycles CPU)
import bpy, math, sys, json
import os as _os
WORK = _os.environ.get('CARD_WORK', _os.path.join(_os.getcwd(), 'work')).replace('\\', '/')
_os.makedirs(WORK, exist_ok=True)
from mathutils import Vector
A = json.loads(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else {}
def tp(k, d): return A.get(k, d)
bpy.ops.wm.open_mainfile(filepath=WORK + '/posed.blend')
sc = bpy.context.scene
def srgb2lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def col(rgb): return tuple(srgb2lin(v) for v in rgb) + (1.0,)
# ---- materials
mesh = [o for o in bpy.data.objects if o.type == 'MESH'][0]
mm = bpy.data.materials.new('M_Mannequin_Card'); mm.use_nodes = True
b = mm.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = col(tp('body_rgb', [70, 70, 72]))
b.inputs['Roughness'].default_value = tp('body_rough', 0.55)
b.inputs['Specular IOR Level'].default_value = tp('body_spec', 0.5)
mesh.data.materials.clear(); mesh.data.materials.append(mm)
for p in mesh.data.polygons: p.material_index = 0
for p in mesh.data.polygons: p.use_smooth = True
# ---- floor and wall
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0)); floor = bpy.context.object; floor.name = 'Floor'
fm = bpy.data.materials.new('M_Floor'); fm.use_nodes = True; nt = fm.node_tree
fb = nt.nodes['Principled BSDF']
fb.inputs['Roughness'].default_value = tp('floor_rough', 0.3)
fb.inputs['Specular IOR Level'].default_value = tp('floor_spec', 0.5)
noise = nt.nodes.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = tp('floor_noise_scale', 3.0); noise.inputs['Detail'].default_value = 8
ramp = nt.nodes.new('ShaderNodeValToRGB')
c0 = [v * (1 - tp('floor_var', 0.05)) for v in tp('floor_rgb', [196, 200, 207])]; c1 = [min(255, v * (1 + tp('floor_var', 0.05))) for v in tp('floor_rgb', [196, 200, 207])]
ramp.color_ramp.elements[0].color = col(c0); ramp.color_ramp.elements[1].color = col(c1)
nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], fb.inputs['Base Color'])
floor.data.materials.append(fm)
wall_y = tp('wall_y', 1.5)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, wall_y, 20), rotation=(math.radians(90), 0, 0)); wall = bpy.context.object; wall.name = 'Wall'
wm = bpy.data.materials.new('M_Wall'); wm.use_nodes = True
wb = wm.node_tree.nodes['Principled BSDF']; wb.inputs['Base Color'].default_value = col(tp('wall_rgb', [214, 223, 231])); wb.inputs['Roughness'].default_value = 0.95
wall.data.materials.append(wm)
# ---- world
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = col(tp('world_rgb', [214, 220, 228])); bg.inputs['Strength'].default_value = tp('world_str', 1.0)
# ---- lights
def area(name, loc, aim, size, energy):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object; L.name = name
    L.data.size = size; L.data.energy = energy
    d = Vector(aim) - Vector(loc); L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return L
Lk = area('Key', tp('key_loc', [-2.5, -3.5, 3.5]), [0, 0, 1.0], tp('key_size', 3.0), tp('key_w', 600))
Lk.data.spread = math.radians(tp('key_spread', 180.0))
area('Fill', tp('fill_loc', [3.0, -3.0, 2.0]), [0, 0, 1.0], tp('fill_size', 3.0), tp('fill_w', 250))
area('Top', tp('top_loc', [0, -0.5, 4.0]), [0, 0, 0], tp('top_size', 2.0), tp('top_w', 300))
if tp('wall_w', 0) > 0:
    Lw = area('WallL', tp('wall_loc', [2.5, -1.0, 2.6]), tp('wall_aim', [-0.6, 1.5, 1.0]), tp('wall_size', 3.0), tp('wall_w', 0))
# ---- camera
cd = tp('cam_dist', 6.0); ch = tp('cam_h', 0.9)
if tp('side', False):
    bpy.ops.object.camera_add(location=(cd, 0, ch), rotation=(math.radians(90), 0, math.radians(90))); cam = bpy.context.object; sc.camera = cam
else:
    bpy.ops.object.camera_add(location=(tp('cam_x', 0.0), -cd, ch), rotation=(math.radians(90 + tp('cam_pitch', 0.0)), 0, 0)); cam = bpy.context.object; sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24.0
half = tp('frame_h', 2.57) / 2.0
cam.data.lens = 12.0 / (half / cd)
cam.data.shift_y = tp('shift_y', 0.0)
# ---- render settings
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = tp('samples', 16); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
except Exception as e: print('denoiser', e)
sc.cycles.max_bounces = 6
sc.render.resolution_x = tp('rx', 650); sc.render.resolution_y = tp('ry', 690); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'; sc.view_settings.exposure = tp('exposure', 0.0)
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
sc.render.film_transparent = False
out = tp('out', WORK + '/final')   # card_compose.py reads WORK/final_* by default
sc.render.filepath = out + '_beauty.png'
bpy.ops.render.render(write_still=True)
if tp('mask', False):
    sc.render.film_transparent = True
    floor.is_holdout = True; wall.is_holdout = True
    sc.cycles.samples = 8; sc.cycles.use_denoising = False
    sc.render.filepath = out + '_mask.png'
    bpy.ops.render.render(write_still=True)
# projection info for 2D overlays (pixel coords of 3D points)
from bpy_extras.object_utils import world_to_camera_view
lm = json.load(open(WORK + '/landmarks.json'))
proj = {}
for k, v in lm.items():
    if k.endswith('matrix_world'): continue
    p = world_to_camera_view(sc, cam, Vector(v))
    proj[k] = [p.x * sc.render.resolution_x, (1 - p.y) * sc.render.resolution_y, p.z]
for k, v in {'floor0': (0, 0, 0), 'top': (0, 0, 1.805), 'junction': (0, wall_y, 0)}.items():
    p = world_to_camera_view(sc, cam, Vector(v)); proj[k] = [p.x * sc.render.resolution_x, (1 - p.y) * sc.render.resolution_y, p.z]
proj['px_per_m'] = sc.render.resolution_y / (2 * half)
json.dump(proj, open(out + '_proj.json', 'w'), indent=1)
print('RENDER done', out)
