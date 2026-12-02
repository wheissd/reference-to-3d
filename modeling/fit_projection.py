"""Solve linear projections of shared editable controls in frozen orthographic cameras.

Rows address real mesh controls by index or by barycentric/edge weights. Targets
are original-sheet pixels. Exact rows constrain the affine space; soft rows
minimize weighted pixel error there. Unobserved degrees retain the supplied prior.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'maintenance'))
from view_authority import is_advisory_view, reference_orientation


def project(camera, points):
    a = np.asarray(camera['matrix'] if isinstance(camera, dict) else camera, dtype=float)
    return np.asarray(points, dtype=float) @ a[:, :3].T + a[:, 3]


def fit_controls(prior, observations, cameras):
    xyz = np.asarray(prior, dtype=float)
    if xyz.ndim != 2 or xyz.shape[1] != 3 or not np.isfinite(xyz).all():
        raise ValueError("Expected finite 3-D control positions")
    count = xyz.size
    equations = {True: [], False: []}
    for o in observations:
        camera = cameras.get(o['view'])
        if is_advisory_view(o['view'], camera if isinstance(camera, dict) else o):
            continue
        if camera is None:
            raise ValueError("Missing registered camera: "+o['view'])
        a = np.asarray(camera['matrix'] if isinstance(camera, dict) else camera, dtype=float)
        if a.shape != (2,4):
            raise ValueError("Expected a 2 by 4 pixel projection")
        weights = o['weights']
        if not np.isclose(sum(float(w) for w in weights.values()), 1):
            raise ValueError("An edge sample must have affine weights")
        block = np.zeros((2, count))
        for idx, weight in weights.items():
            k = int(idx)
            if not 0 <= k < len(xyz):
                raise IndexError(k)
            block[:, 3*k:3*k+3] += float(weight)*a[:, :3]
        target = np.asarray(o['pixel'], dtype=float) - a[:, 3]
        selector = np.asarray(o.get('axes', np.eye(2)), dtype=float).reshape(-1,2)
        sigma = float(o.get('sigma', 1))
        if sigma <= 0 or not np.isfinite(sigma):
            raise ValueError("Pixel uncertainty must be positive")
        equations[bool(o.get('exact',False))].append((selector@block/sigma, selector@target/sigma))
    def stack(rows):
        return (np.vstack([a for a,b in rows]), np.concatenate([b for a,b in rows]))
    prior_flat = xyz.flatten()
    if equations[True]:
        a,b = stack(equations[True])
        offset = np.linalg.lstsq(a,b-a@prior_flat,rcond=1e-10)[0]
        center = prior_flat+offset
        if np.max(abs(a@center-b)) > 1e-5:
            raise ValueError("Inconsistent exact source observations; check correspondence or registration")
        _,sv,vt=np.linalg.svd(a,full_matrices=True)
        basis=vt[np.count_nonzero(sv>sv[0]*1e-10):].T
    else:
        center,basis=prior_flat,np.eye(count)
    if equations[False] and basis.shape[1]:
        a,b=stack(equations[False])
        free=a@basis
        u,s,vt=np.linalg.svd(free,full_matrices=False)
        # A soft row can be wholly fixed by a hard observation. Roundoff
        # in that direction must not move an unobservable depth coordinate.
        keep=s>np.linalg.norm(a,ord=2)*1e-10
        if np.any(keep):
            delta=vt[keep].T@((u[:,keep].T@(b-a@center))/s[keep])
            center=center+basis@delta
    return center.reshape(xyz.shape)


def section_polygon(supports, corner_fraction=.22, *, view_ids=None):
    """Construct an XY section from visible component projection intervals.

    Each (yaw_degrees, low, high) uses signed orthographic horizontal distances
    in the same world units. Intersect the support half-planes; chamfer corners
    along their edges so the measured extents persist. Report inconsistent or
    redundant interior targets to the caller through measured residuals.
    For upright front (0) and profile (±90) drawings, unnamed obliques
    are comparisons. Pass view_ids to identify other camera arrangements.
    """
    if not 0 <= corner_fraction < .5 or not supports:
        raise ValueError("Invalid section inputs")
    if view_ids is not None and len(view_ids) != len(supports):
        raise ValueError("Expected one view ID per source interval")
    if view_ids is None:
        cardinal = {0: 'front', 90: 'profile', 180: 'back', 270: 'profile'}
        orientations = [cardinal.get(round(deg, 8) % 360, 'oblique') for deg, _, _ in supports]
    else:
        orientations = [reference_orientation(view) for view in view_ids]
    orthogonal_pair = 'front' in orientations and 'profile' in orientations
    constraints=[]
    governing=[]
    for (deg,lo,hi), orientation in zip(supports, orientations):
        diagnostic = orientation == 'oblique' and (view_ids is not None or orthogonal_pair)
        if None in (deg, lo, hi) or not np.isfinite([deg,lo,hi]).all() or lo>=hi:
            if diagnostic:
                constraints.extend([(np.full(2, np.nan), np.nan)] * 2)
                continue
            raise ValueError("Invalid source interval")
        a=np.radians(deg);n=np.array([np.cos(a),np.sin(a)])
        constraints.extend([(n,hi),(-n,-lo)])
        if not diagnostic:
            governing.extend(constraints[-2:])
    normals=np.array([n for n,d in governing]);limits=np.array([d for n,d in governing])
    corners=[]
    for i in range(len(limits)):
        for j in range(i):
            pair=normals[[i,j]]
            if abs(np.linalg.det(pair)) < 1e-9:continue
            x=np.linalg.solve(pair,limits[[i,j]])
            if np.all(normals@x<=limits+1e-8) and not any(np.linalg.norm(x-y)<1e-8 for y in corners):
                corners.append(x)
    if len(corners)<3:raise ValueError("Empty or unbounded source section")
    xy=np.array(corners);center=xy.mean(axis=0)
    xy=xy[np.argsort(np.arctan2(xy[:,1]-center[1],xy[:,0]-center[0]))]
    if corner_fraction:
        ring=[]
        for x,y in zip(xy,np.roll(xy,-1,axis=0)):
            ring.extend([x+corner_fraction*(y-x),y+corner_fraction*(x-y)])
        xy=np.array(ring)
    return xy, np.array([limit - (normal @ xy.T).max() for normal, limit in constraints])


def sample_chain(points, spacing=1.0):
    """Linear arc samples retaining every named corner and both ends."""
    p=np.asarray(points,dtype=float)
    if len(p)<2 or spacing<=0:raise ValueError("Invalid polyline")
    out=[p[0]]
    for a,b in zip(p,p[1:]):
        length=np.linalg.norm(b-a)
        if length:
            n=int(np.ceil(length/spacing));out.extend(a+(b-a)*(i/n) for i in range(1,n+1))
    return np.asarray(out)


def chain_error(observed, projected, spacing=1.0):
    """Symmetric full-run pixel distances; corners and visibility are checked separately."""
    a,b=(sample_chain(p,spacing) for p in (observed,projected))
    def distances(x,y):
        return np.concatenate([np.sqrt(((v[:,None,:]-y[None,:,:])**2).sum(axis=2).min(axis=1))
                               for v in np.array_split(x,max(1,int(np.ceil(len(x)/128))))])
    ab,ba=distances(a,b),distances(b,a)
    return {'source_to_mesh_max':float(ab.max()),'mesh_to_source_max':float(ba.max()),
            'p95':float(max(np.percentile(ab,95),np.percentile(ba,95))),
            'rms':float(np.sqrt((np.mean(ab**2)+np.mean(ba**2))/2))}
