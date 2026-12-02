"""Check evaluated skin triangles against a verified spherical globe envelope.

Blender: -b scene.blend --python-exit-code 1 --python probe-sphere-clearance.py
         -- manifest.json output.json
Manifest: {"meters_per_unit": 1, "checks": [{"id": "left eye",
"globe": "Globe.L", "surfaces": ["Head"], "minimum_clearance_mm": 0.1}]}
The center is the evaluated globe's world-space bounding-box midpoint. All
of its evaluated vertices must have the same radius within sphere_tolerance_mm
(default 0.001 mm); non-spherical/deformed globes are rejected. The analytic
sphere is a conservative envelope of the tessellated globe, not a triangle
intersection test. A PASS says nothing about aperture visibility or likeness.
"""
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from mathutils.geometry import closest_point_on_tri


def measure(job):
    scale = float(job.get('meters_per_unit', 1)) * 1000
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError('meters_per_unit must be finite and positive')
    if not job.get('checks'):
        raise ValueError('No sphere checks supplied')
    graph = bpy.context.evaluated_depsgraph_get()

    def surface(name):
        obj = bpy.context.scene.objects[name]
        if obj.type != 'MESH':
            raise ValueError(f'{name}: expected mesh')
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            mesh.calc_loop_triangles()
            vertices = [evaluated.matrix_world @ v.co for v in mesh.vertices]
            triangles = [(tuple(t.vertices), t.polygon_index) for t in mesh.loop_triangles]
        finally:
            evaluated.to_mesh_clear()
        if not vertices or not triangles:
            raise ValueError(f'{name}: empty surface')
        if not all(math.isfinite(x) for v in vertices for x in v):
            raise ValueError(f'{name}: non-finite geometry')
        return vertices, triangles

    result = []
    for item in job['checks']:
        threshold = float(item['minimum_clearance_mm'])
        tolerance = float(item.get('sphere_tolerance_mm', .001))
        if not math.isfinite(threshold) or threshold < 0 or not math.isfinite(tolerance) or tolerance <= 0:
            raise ValueError('Clearance must be finite and nonnegative; sphere tolerance positive')
        if not item['surfaces'] or item['globe'] in item['surfaces']:
            raise ValueError('Supply skin surfaces separately from the globe')
        globe, _ = surface(item['globe'])
        center = Vector(tuple((min(v[i] for v in globe) + max(v[i] for v in globe)) / 2 for i in range(3)))
        radii = [(v - center).length for v in globe]
        radius = max(radii)
        if radius * scale <= tolerance or (radius - min(radii)) * scale > tolerance:
            raise ValueError(f'{item["globe"]}: evaluated globe is not spherical within tolerance; radius={radius * scale:.9g} mm, radial spread={(radius - min(radii)) * scale:.9g} mm')
        count, failed, worst = 0, 0, None
        for name in dict.fromkeys(item['surfaces']):
            vertices, triangles = surface(name)
            for index, (indices, polygon) in enumerate(triangles):
                a, b, c = (vertices[i] for i in indices)
                if (b - a).cross(c - a).length == 0:
                    raise ValueError(f'{name}: degenerate triangle {index}')
                point = closest_point_on_tri(center, a, b, c)
                clearance = ((point - center).length - radius) * scale
                count += 1
                failed += clearance < threshold
                if worst is None or clearance < worst['clearance_mm']:
                    worst = {'object': name, 'triangle_index': index, 'polygon_index': polygon,
                             'vertex_indices': list(indices), 'closest_world': list(point),
                             'clearance_mm': clearance,
                             'vertex_clearances_mm': [((v - center).length - radius) * scale for v in (a, b, c)]}
        result.append({'id': item['id'], 'globe': item['globe'], 'center_world': list(center),
                       'radius_world': radius, 'radius_spread_mm': (radius - min(radii)) * scale,
                       'minimum_clearance_mm': threshold, 'triangles_checked': count,
                       'below_threshold': failed, 'worst': worst, 'pass': failed == 0})
    return result


if __name__ == '__main__':
    manifest, output = (Path(p) for p in sys.argv[sys.argv.index('--') + 1:])
    scene = Path(bpy.data.filepath)
    result = measure(json.loads(manifest.read_text()))
    output.write_text(json.dumps({'scene': str(scene), 'scene_sha256': hashlib.sha256(scene.read_bytes()).hexdigest(),
                                 'method': 'nearest point on every evaluated skin triangle to verified spherical envelope',
                                 'checks': result}, indent=2) + '\n')
