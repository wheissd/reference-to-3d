"""Report the first visible mesh at agreed pixel locations in locked cameras.

Blender: -b scene.blend --python-exit-code 1 --python probe-visible.py
         -- probes.json report.json

Input: {"probes": [{"id": "...", "camera": "...", "pixel": [u, v],
                    "expected": ["object name"],
                    "expected_surface_groups": {"object name": ["region group"]},
                    "reproject_to": ["other camera name"]}]}
Coordinates are pixel indices or fractional indices, origin top-left.
The optional reprojections follow the same 3D surface point. A positive
first-hit gap means a surface is in front of that point in the other view.
Reprojection positions and gaps use meters with the scene's unit scale,
or the one-unit-per-meter convention for scenes without a unit system.
The original depth field remains in Blender units.
Optional expected_surface_groups restricts a named object hit to a complete
evaluated polygon within at least one listed vertex group (weight >= .999).
Unlisted expected objects retain the object-only check. This distinguishes
the intended tissue from a wrong surface of the same mesh. Group definitions
are part of the input contract and must be checked after topology changes.
A missing evaluated face index cannot pass a requested region check.
Rays use the evaluated view layer. Match its visibility to the intended
render before running, and confirm the result with a rendered close-up.
This is a diagnostic, not a silhouette, anatomy or seam-quality verdict.
"""
import json
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

manifest, output = (Path(p) for p in sys.argv[sys.argv.index("--") + 1:])
scene = bpy.context.scene
if scene.render.use_border:
    raise ValueError("Use a full canvas without render borders")
width = scene.render.resolution_x * scene.render.resolution_percentage // 100
height = scene.render.resolution_y * scene.render.resolution_percentage // 100
graph = bpy.context.evaluated_depsgraph_get()
units = scene.unit_settings
meters_per_unit = units.scale_length if units.system != "NONE" else 1.0


def orthographic(name):
    camera = scene.objects[name]
    if camera.type != "CAMERA" or camera.data.type != "ORTHO":
        raise ValueError(f"Expected orthographic camera: {camera.name}")
    return camera


def first_hit(camera, x, y):
    frame = camera.data.view_frame(scene=scene)
    left, right = min(p.x for p in frame), max(p.x for p in frame)
    bottom, top = min(p.y for p in frame), max(p.y for p in frame)
    pose = camera.matrix_world.normalized()
    direction = (pose.to_3x3() @ Vector((0, 0, -1))).normalized()
    origin = pose @ Vector((
        left + (right - left) * (x + .5) / width,
        top - (top - bottom) * (y + .5) / height,
        -camera.data.clip_start,
    ))
    hit, point, normal, face_index, obj, _ = scene.ray_cast(
        graph, origin, direction, distance=camera.data.clip_end - camera.data.clip_start
    )
    return ((obj.name, point, (point - origin).dot(direction), face_index, list(normal))
            if hit else (None, None, None, None, None))


def reproject(point, camera):
    uvz = world_to_camera_view(scene, camera, point)
    x, y = width * uvz.x - .5, height * (1 - uvz.y) - .5
    in_view = (0 <= uvz.x < 1 and 0 < uvz.y <= 1
               and camera.data.clip_start <= uvz.z <= camera.data.clip_end)
    name, _, depth, face_index, normal = first_hit(camera, x, y) if in_view else (None,) * 5
    gap = (uvz.z - camera.data.clip_start - depth) * meters_per_unit if depth is not None else None
    return {"camera": camera.name, "pixel": [x, y], "in_view": in_view,
            "first_hit": name, "first_hit_face_index": face_index,
            "first_hit_normal_world": normal, "distance_ahead_of_witness_m": gap}


def surface_groups(name, face_index, allowed):
    """Scene.ray_cast returns an evaluated index and an original object."""
    obj = scene.objects[name]
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.to_mesh(preserve_all_data_layers=True, depsgraph=graph)
    try:
        if mesh is None or face_index is None or not 0 <= face_index < len(mesh.polygons):
            return []
        polygon = mesh.polygons[face_index]
        memberships = [{w.group: w.weight for w in mesh.vertices[i].groups}
                       for i in polygon.vertices]
        return [group for group in allowed
                if all(weights.get(obj.vertex_groups[group].index, 0) >= .999
                       for weights in memberships)]
    finally:
        evaluated.to_mesh_clear()


report = []
for item in json.loads(manifest.read_text())["probes"]:
    camera = orthographic(item["camera"])
    x, y = item["pixel"]
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"Probe outside render canvas: {item['id']}")
    regions = item.get("expected_surface_groups", {})
    for object_name, groups in regions.items():
        obj = scene.objects[object_name]
        if obj.type != "MESH" or not groups or any(g not in obj.vertex_groups for g in groups):
            raise ValueError(f"Invalid surface groups for {object_name}: {groups}")
    name, point, depth, face_index, normal = first_hit(camera, x, y)
    row = {"id": item["id"], "camera": camera.name, "pixel": [x, y],
           "first_hit": name, "depth": depth, "expected": item["expected"],
           "matches": name in item["expected"],
           "first_hit_face_index": face_index, "first_hit_normal_world": normal}
    if regions:
        matched_groups = surface_groups(name, face_index, regions[name]) if name in regions else []
        region_match = bool(matched_groups) if name in regions else None
        row.update(expected_surface_groups=regions, matched_surface_groups=matched_groups,
                   object_matches=row["matches"], surface_matches=region_match)
        row["matches"] = row["matches"] and region_match is not False
    if "reproject_to" in item:
        cameras = [orthographic(camera_name) for camera_name in item["reproject_to"]]
        row["witness_world_m"] = [v * meters_per_unit for v in point] if point is not None else None
        row["reprojections"] = [reproject(point, other) for other in cameras] if point is not None else []
    report.append(row)
output.write_text(json.dumps({"canvas": [width, height], "probes": report},
                             ensure_ascii=False, indent=2) + "\n")
