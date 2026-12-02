"""Map all visible tone transitions against the marked source regions (NumPy, OpenCV, Pillow)."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def load_mask(path, size):
    with Image.open(path) as im:
        if im.size != size:
            raise ValueError(f"subject mask {path} does not match the source crop")
        return np.asarray(im.convert("L")) > 127


def regions_mask(rows, bounds):
    x, y, right, bottom = bounds
    ink = np.zeros((bottom-y, right-x), np.uint8)
    for row in rows:
        points = np.asarray(row["polygon_xy"], np.int32)
        if len(points) < 3:
            raise ValueError("each region needs an area")
        cv2.fillPoly(ink, [points - [x, y]], 255)
    return ink > 0


def audit(rgb, owned, subject, threshold):
    y = np.asarray(rgb, dtype=np.float32) @ np.array([.2126,.7152,.0722], dtype=np.float32)
    score = np.zeros_like(y)
    for sigma in (1.5, 3.5):
        blurred = cv2.GaussianBlur(y, (0,0), sigma)
        dx = cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)/8
        dy = cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)/8
        score = np.maximum(score, sigma*np.hypot(dx,dy)/np.maximum(blurred,25))
    interior = cv2.erode(subject.astype(np.uint8), np.ones((5,5),np.uint8)) > 0
    tonal = (score >= threshold) & interior
    unassigned = tonal & ~owned
    n, labels, stats, _ = cv2.connectedComponentsWithStats(unassigned.astype(np.uint8),8)
    uncovered=[]
    for i in np.argsort(-stats[1:,cv2.CC_STAT_AREA])+1:
        x, y, w, h, a = map(int,stats[i])
        if a < 8:
            break
        yy, xx = np.nonzero(labels[y:y+h,x:x+w]==i)
        strongest = np.argmax(score[y+yy,x+xx])
        uncovered.append({"extent_xywh":[x,y,w,h], "area_px":a,
                          "peak_xy":[int(x+xx[strongest]),int(y+yy[strongest])]})
    overlay=(.62*rgb+.38*np.full_like(rgb,220)).astype(np.uint8)
    overlay[tonal&owned] = (25,125,116)
    overlay[unassigned] = (218,84,54)
    result={"subject_interior_px":int(interior.sum()),"detected_transition_px":int(tonal.sum()),
            "outside_marked_regions_px":int(unassigned.sum()),"unassigned_groups":uncovered}
    return result, overlay


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--atlas",type=Path,required=True)
    parser.add_argument("--views",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--threshold",type=float,default=.09)
    args=parser.parse_args()
    if args.threshold <= 0:
        parser.error("threshold must be positive")
    atlas=json.loads(args.atlas.read_text()); views=json.loads(args.views.read_text()); result={}
    args.output.mkdir(exist_ok=True,parents=True)
    for name, view in views.items():
        if not name or Path(name).name!=name:raise ValueError("invalid view name")
        rows=[r for r in atlas["regions"] if r["view"]==name]; bounds=view['crop_xyxy']
        with Image.open(args.views.parent/view['source']) as im:
            x,y,r,b=bounds
            if not (0<=x<r<=im.width and 0<=y<b<=im.height):raise ValueError("crop outside source")
            rgb=np.asarray(im.convert("RGB").crop(bounds))
        owned=regions_mask(rows,bounds); subject=load_mask(args.views.parent/view['subject_mask'],(r-x,b-y))
        result[name],overlay=audit(rgb,owned,subject,args.threshold)
        Image.fromarray(overlay).save(args.output/(name+'.png'))
    (args.output/'coverage.json').write_text(json.dumps({"threshold":args.threshold,
       "notes":"Coverage of visible contrast at the two scales, including pigment and highlights. Red pixels outside marked polygons need ownership review. Green pixels are inside a polygon; physical cause still requires examination. Positions are local crop pixels.",
       "views":result},indent=2))


if __name__=="__main__":
    main()
