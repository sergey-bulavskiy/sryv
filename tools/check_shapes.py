"""Render exported cars at identical scale. Run with blender -b -P tools/check_shapes.py."""
import bpy
from mathutils import Vector
from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = root / 'builds/shapes'
output.mkdir(exist_ok=True, parents=True)
for model in ('Iskra', 'Titan', 'RS'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root / 'assets' / (model + '.glb')))
    scene=bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    sh=scene.display.shading
    sh.light='STUDIO'
    sh.color_type='MATERIAL'
    sh.show_cavity=True
    sh.cavity_type='WORLD'
    sh.show_shadows=True
    sh.background_type='WORLD'
    scene.world=bpy.data.worlds.new("Grey")
    scene.world.color=(.22,.22,.22)
    for mat in bpy.data.materials:
        v=.52 if mat.name=='Paint' else .085 if mat.name in ('Glass','Tread','Cavity','Carbon','Piano black') else .28
        mat.diffuse_color=(v,v,v,1.)
    scene.render.resolution_x=900
    scene.render.resolution_y=480
    scene.render.resolution_percentage=100
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    cam.data.type='ORTHO'
    cam.data.ortho_scale=5.44
    for i,pos in enumerate([(-7,0,.88),(-6,7,3),(-6,-7,2.1),(0,8,1.3)]):
        cam.location=pos
        cam.rotation_euler=(Vector((0,0,.88))-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(output/f'{model}-{i}.png')
        bpy.ops.render.render(write_still=True)
