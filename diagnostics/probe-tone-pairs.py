"""Read pairs of native source patches and matching gray renders (Pillow, NumPy)."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def luminance(path):
    with Image.open(path) as image:
        pixels = np.asarray(image.convert("RGBA"), dtype=float)
    # Display luma, not linear irradiance. Exclude image background with alpha.
    values = pixels[:, :, :3] @ [0.2126, 0.7152, 0.0722]
    values[pixels[:, :, 3] < 254] = np.nan
    return values


def window(point, radius, shape):
    x, y = point
    if not all(isinstance(i, int) for i in (x, y, radius)) or radius < 0:
        raise ValueError("patch coordinates and radius must be whole native pixels")
    h, w = shape[:2]
    if x-radius < 0 or y-radius < 0 or x+radius >= w or y+radius >= h:
        raise ValueError(f"patch centred at {point} crosses the image boundary")
    return np.s_[y-radius:y+radius+1, x-radius:x+radius+1]


def read_pair(image, patches):
    values = [image[p] for p in patches]
    if any(not np.isfinite(v).all() for v in values):
        return {"valid": False, "reason": "transparent or missing samples in patch"}
    a, b = (float(np.median(v)) for v in values)
    contrast = (b-a)/(b+a) if b+a > 0 else None
    return {"valid": True, "Y_prime": [a, b], "signed_B_minus_A": contrast}


def read_physical(buffers, patches):
    if not all(buffers["skin"][p].all() for p in patches):
        return {"valid": False, "reason": "patch not fully inside the declared surface mask"}
    def sample(key, p):
        return np.median(buffers[key][p], axis=(0, 1))
    def unit(v):
        return v / np.linalg.norm(v)
    def angle(a, b):
        return float(np.degrees(np.arccos(np.clip(np.dot(unit(a), unit(b)), -1, 1))))
    result = {"valid": True}
    for key in ("normal_geom", "normal_shade"):
        if key not in buffers:
            continue
        normals = [sample(key, p) for p in patches]
        if not all(np.isfinite(n).all() and np.linalg.norm(n) > 1e-6 for n in normals):
            return {"valid": False, "reason": "unusable normal in patch"}
        result[key+"_angle_deg"] = angle(*normals)
    for key in ("diffuse_disk_unoccluded", "diffuse_disk_occluded"):
        if key in buffers:
            result[key] = [sample(key, p).tolist() for p in patches]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--gray", type=Path, nargs="+", required=True)
    parser.add_argument("--pairs", type=Path, required=True)
    parser.add_argument("--buffers", type=Path, help="Optional registered first-hit NPZ (see projection-fit.md)")
    parser.add_argument("--radius", type=int, default=2)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = luminance(args.source)
    if len({p.stem for p in args.gray}) != len(args.gray):
        parser.error("gray image filenames must have distinct stems")
    gray = {p.stem: luminance(p) for p in args.gray}
    if any(im.shape != source.shape for im in gray.values()):
        parser.error("all images must have the same registered dimensions")
    buffers = {}
    if args.buffers:
        with np.load(args.buffers, allow_pickle=False) as fields:
            for key in ("skin", "normal_geom", "normal_shade", "diffuse_disk_unoccluded", "diffuse_disk_occluded"):
                if key in fields:
                    buffers[key] = fields[key]
        if "skin" not in buffers or any(arr.shape[:2] != source.shape for arr in buffers.values()):
            parser.error("the projected surface mask and buffers must align with the source")
    measurements = []
    for pair in json.loads(args.pairs.read_text()):
        patches = [window(pair[k], args.radius, source.shape) for k in ("a", "b")]
        entry = {**pair, "source": read_pair(source, patches),
                 "gray": {k: read_pair(im, patches) for k, im in gray.items()}}
        if buffers:
            entry["physical"] = read_physical(buffers, patches)
        measurements.append(entry)
    args.output.write_text(json.dumps({"radius": args.radius, "pairs": measurements},
                                      ensure_ascii=False, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
