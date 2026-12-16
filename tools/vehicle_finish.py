"""Vertex contact shading for the two Blender cars. Run before glTF export."""
import bpy
from math import cos, sin, sqrt
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def bake_vehicle():
    bpy.context.view_layer.update()
    objects = [o for o in bpy.context.scene.objects if o.type == 'MESH'
               and o.data.materials[0].name != 'Glass']
    points, faces = [], []
    for obj in objects:
        start = len(points)
        points.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        faces.extend(tuple(start + j for j in f.vertices) for f in obj.data.polygons)
    tree = BVHTree.FromPolygons(points, faces)
    directions = []
    for j in range(40):
        z = (j + .5) / 20 - 1
        r = sqrt(1-z*z)
        directions.append(Vector((r*cos(j*2.399963), r*sin(j*2.399963), z)))
    for obj in objects:
        mesh = obj.data
        colors = mesh.color_attributes.new(name='Contact', type='BYTE_COLOR', domain='POINT')
        normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
        values = []
        for vertex in mesh.vertices:
            p = obj.matrix_world @ vertex.co
            n = (normal_matrix @ vertex.normal).normalized()
            origin = p + n*.003
            blocked = 0.
            for ray in directions:
                weight = n.dot(ray)
                if weight <= 0:
                    continue
                distance = tree.ray_cast(origin, ray, .36)[3]
                if distance is not None:
                    blocked += weight * (1.-distance/.36)**2
            value = max(.26, 1.-.076*blocked)
            values.extend((value, value, value, 1.))
        colors.data.foreach_set('color', values)
        mesh.color_attributes.active_color = colors
        mesh.update()
