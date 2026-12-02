"""Validate the recorded primary-face decision and the controls shared by a detail retest."""
import argparse
import hashlib
import json
from pathlib import Path

REGIONS = {"cheekbone", "cheek", "jaw"}
VIEWS = {v + "-" + k for v in "FQP" for k in ("ordinary", "left", "right")}
REQUIRED_VIEWS = {v for v in VIEWS if not v.startswith("Q-")}


def validate(file, *, parent=False, notes=None):
    doc = json.loads(file.read_text())
    errors = []
    if notes is None:
        notes = []

    def require(condition, message):
        if not condition:
            errors.append(message)

    def bound(item):
        path = file.parent / item["path"]
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        require(actual == item["sha256"], "file changed: " + str(path))
        return path

    phase = doc["phase"]
    require(phase in {"primary", "detail"}, "unknown phase")
    require(not parent or phase == "primary", "detail must descend from a primary gate")
    bound(doc["scene"])
    bound(doc["rig"])
    views = doc["views"]
    require(REQUIRED_VIEWS <= set(views) <= VIEWS, "expected front and profile under all three lights")
    rendered = {bound(views[v]).resolve() for v in REQUIRED_VIEWS & set(views)}
    require(len(rendered) == len(REQUIRED_VIEWS), "each governing lighting/view needs its own image")
    for v in sorted((VIEWS - REQUIRED_VIEWS) & set(views)):
        ref = views[v]
        if isinstance(ref, dict) and isinstance(ref.get("path"), str):
            path = file.parent / ref["path"]
            if path.is_file() and path.resolve() not in rendered and hashlib.sha256(path.read_bytes()).hexdigest() == ref.get("sha256"):
                rendered.add(path.resolve())
                continue
        notes.append(v + ": optional image unavailable or changed")
    roles, reviewers = set(), set()
    governing_reviews = set()
    for item in doc["reviews"]:
        rp = bound(item)
        r = json.loads(rp.read_text())
        reviewers.add(r["reviewer"])
        roles.add(r["role"])
        require(r["reviewer"] not in doc["builders"] + [doc["coordinator"]], "authors cannot review")
        require(r["scene_sha256"] == doc["scene"]["sha256"], "review for another scene")
        require(set(r["regions"]) == REGIONS, "incomplete regional decisions")
        for region, result in r["regions"].items():
            advisory = result["status"] == "advisory" and result["view"] in VIEWS - REQUIRED_VIEWS
            require((result["status"] == "pass" or advisory) and result["observation"].strip(), r["reviewer"] + "/" + region)
            require(result["view"] in VIEWS, "unknown evidence view")
            if result["status"] == "pass" and result["view"] in REQUIRED_VIEWS:
                governing_reviews.add(result["view"][0])
        require(r["verdict"] == "pass", "open review: " + r["reviewer"])
    require(len(doc["reviews"]) == len(reviewers) == len(roles) == 5, "five distinct independent reviews required")
    require(governing_reviews == {"F", "P"}, "independent findings must cover front and profile")
    require(doc["coordinator_accepted"] is True and bool(doc.get("decision")), "coordinator decision open")
    if phase == "detail" and not parent:
        pp = bound(doc["accepted_parent"])
        base, problems = validate(pp, parent=True, notes=notes)
        errors.extend(problems)
        require(base["rig"]["sha256"] == doc["rig"]["sha256"], "retake has a different rig")
        require(base["scene"]["sha256"] != doc["scene"]["sha256"], "detail scene unchanged")
    return doc, errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gate", type=Path)
    args = parser.parse_args()
    notes = []
    try:
        _, errors = validate(args.gate, notes=notes)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        errors = [str(error)]
    print(json.dumps({"decision_record": "hold" if errors else "pass", "findings": errors, "advisory_notes": notes}, ensure_ascii=False))
    raise SystemExit(bool(errors))
