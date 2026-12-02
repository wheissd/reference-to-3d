"""Measure a traced eye opening and classify which surface blocks it.

Blender: -b scene.blend --python-exit-code 1 --python probe-aperture.py
         -- manifest.json output.json

Input is {"apertures": [{"id": "Q near", "camera": "Q",
"outline": [[250, 86], [259, 84], [269, 91]],
"globe": "name", "display": ["globe name", "iris name", "pupil name"],
"pupil": "pupil name"}]}. Coordinates are native pixel centers, top-left
origin. Give the closed outline as an ordered list without repeating
its first point. Pupil is optional. Top-level samples_per_axis is optional
and defaults to four subpixel samples per axis. Match evaluated scene
visibility and modifier settings to the render. Transparent surfaces require separate
visual review. Compare the report to the rendered close-up.
"""
from collections import Counter
import json
from math import ceil, floor
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_line_line_2d

manifest, output = (Path(p) for p in sys.argv[sys.argv.index('--') + 1:])
job = json.loads(manifest.read_text())
scene = bpy.context.scene
width = scene.render.resolution_x * scene.render.resolution_percentage // 100
height = scene.render.resolution_y * scene.render.resolution_percentage // 100
if scene.render.use_border:
    raise ValueError('Use an uncropped render canvas')
graph = bpy.context.evaluated_depsgraph_get()
subdivisions = job.get('samples_per_axis', 4)
if type(subdivisions) is not int or not 1 <= subdivisions <= 8:
    raise ValueError('samples_per_axis must be an integer from 1 to 8')
margin = 1

def triangles(obj):
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.data
    mesh.calc_loop_triangles()
    return [evaluated.matrix_world @ v.co for v in mesh.vertices], [
        tuple(t.vertices) for t in mesh.loop_triangles
    ]

def render_objects(layer):
    if layer.exclude or layer.collection.hide_render:
        return
    yield from layer.collection.objects
    for child in layer.children:
        yield from render_objects(child)

vertices, faces, owners = [], [], []
visible_meshes = {}
for obj in dict.fromkeys(render_objects(bpy.context.view_layer.layer_collection)):
    if obj.type != 'MESH' or obj.hide_render or not obj.visible_camera:
        continue
    points, polys = visible_meshes[obj.name] = triangles(obj)
    faces.extend(tuple(len(vertices) + i for i in face) for face in polys)
    owners.extend([obj.name] * len(polys))
    vertices.extend(points)
assembly = BVHTree.FromPolygons(vertices, faces, all_triangles=True)

def validate(points):
    if len(points) < 3 or len(set(points)) != len(points):
        raise ValueError('Use three or more distinct outline points')
    edges = list(zip(points, points[1:] + points[:1]))
    for i, (a, b) in enumerate(edges):
        for c, d in edges[i + 1:]:
            if {a, b}.isdisjoint((c, d)) and intersect_line_line_2d(a, b, c, d) is not None:
                raise ValueError('Outline edges cross')

def contains(x, y, points):
    return sum((ay > y) != (by > y) and x < ax + (bx - ax) * (y - ay) / (by - ay)
               for (ax, ay), (bx, by) in zip(points, points[1:] + points[:1])) % 2

def centroid(points):
    return [sum(values) / len(points) for values in zip(*points)] if points else None

def measure(item):
    camera = scene.objects[item['camera']]
    if camera.type != 'CAMERA' or camera.data.type != 'ORTHO':
        raise ValueError('Use a registered orthographic camera')
    frame = camera.data.view_frame(scene=scene)
    l, r = min(v.x for v in frame), max(v.x for v in frame)
    b, t = min(v.y for v in frame), max(v.y for v in frame)
    pose = camera.matrix_world.normalized()
    direction = pose.to_3x3() @ Vector((0, 0, -1))
    distance = camera.data.clip_end - camera.data.clip_start
    points = [tuple(p) for p in item['outline']]
    validate(points)
    if not all(0 <= x < width and 0 <= y < height for x, y in points):
        raise ValueError('Trace must be inside the render canvas')
    display = set(item['display'])
    if not display <= visible_meshes.keys() or item['globe'] not in display:
        raise ValueError('Eye object names must match visible mesh objects')
    if item.get('pupil') and item['pupil'] not in display:
        raise ValueError('Pupil must be a member of the visible eye')
    globe = BVHTree.FromPolygons(*visible_meshes[item['globe']], all_triangles=True)
    inverse = pose.inverted()
    projected = [inverse @ p for name in display for p in visible_meshes[name][0]]
    model = [((v.x - l) * width / (r - l) - .5, (t - v.y) * height / (t - b) - .5)
             for v in projected]
    xs, ys = zip(*(points + model))
    x0, x1 = max(0, floor(min(xs)) - margin), min(width, ceil(max(xs)) + margin + 1)
    y0, y1 = max(0, floor(min(ys)) - margin), min(height, ceil(max(ys)) + margin + 1)
    expected, visible, pupil, occluded = set(), set(), set(), Counter()
    missed_globe = 0
    for j in range(y0 * subdivisions, y1 * subdivisions):
        for i in range(x0 * subdivisions, x1 * subdivisions):
            x, y = (i + .5) / subdivisions - .5, (j + .5) / subdivisions - .5
            target = contains(x, y, points)
            origin = pose @ Vector((l + (r - l) * (x + .5) / width,
                                    t - (t - b) * (y + .5) / height, -camera.data.clip_start))
            _, _, k, _ = assembly.ray_cast(origin, direction, distance)
            owner = owners[k] if k is not None else None
            if owner in display:
                visible.add((x, y))
                if item.get('pupil') and owner == item['pupil']:
                    pupil.add((x, y))
            if target:
                expected.add((x, y))
                if owner not in display:
                    if globe.ray_cast(origin, direction, distance)[0] is None:
                        missed_globe += 1
                    else:
                        occluded[owner or 'background'] += 1
    if not expected:
        raise ValueError('Trace covers no samples')
    samples_per_pixel = subdivisions ** 2
    covered = len(expected & visible)
    assert len(expected) - covered == missed_globe + sum(occluded.values())
    return {
        'id': item['id'], 'camera': item['camera'],
        'window_px': [x0, y0, x1, y1],
        'reference_area_px2': len(expected) / samples_per_pixel,
        'visible_area_px2': len(visible) / samples_per_pixel,
        'outside_trace_px2': len(visible - expected) / samples_per_pixel,
        'missing_bare_globe_px2': missed_globe / samples_per_pixel,
        'missing_occluded_px2_by_object': {k: n / samples_per_pixel for k, n in occluded.most_common()},
        'iou': covered / len(expected | visible),
        'visible_center_px': centroid(visible), 'pupil_center_px': centroid(pupil),
        'visible_touches_window': any(floor(x + .5) in (x0, x1 - 1) or floor(y + .5) in (y0, y1 - 1)
                                      for x, y in visible),
    }

output.write_text(json.dumps({'canvas': [width, height], 'samples_per_pixel': subdivisions ** 2,
                              'apertures': [measure(i) for i in job['apertures']]},
                             indent=2, ensure_ascii=False) + '\n')
