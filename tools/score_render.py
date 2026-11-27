"""Score a finished render against the style profile of the reference video.

Usage:
  python3 tools/score_render.py RENDER.mp4 STYLE_DIR [--fps 10] [--out score.json]
STYLE_DIR is the folder written by style_from_video.py (profile.json, self_check.json).

The render is cut into segments of the SAME length as the reference segments and every segment is
scored, so the number is comparable with the reference's own self-check ("how the original scores
against itself"). Also prints the per-metric parts (averaged over the segments) with the measured
value and the target, so you can see what to fix.
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from similarity import METRICS, score_report  # noqa: E402
from style_metrics import measure  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("render")
    ap.add_argument("style_dir")
    ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    prof = json.load(open(os.path.join(a.style_dir, "profile.json")))
    seg = float(prof.get("segment_seconds", 30))
    cap = cv2.VideoCapture(a.render)
    dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / (cap.get(cv2.CAP_PROP_FPS) or 30)
    cap.release()
    n = max(1, int(dur // seg))
    reps = []
    for i in range(n):
        try:
            reps.append(measure(a.render, a.fps, i * seg, seg if n > 1 else dur))
        except ValueError:
            pass
    if not reps:
        sys.exit("could not measure the render")

    scored = [score_report(prof, r) for r in reps]
    scores = [s for s, _ in scored]
    parts = {k: round(float(np.mean([p[k] for _, p in scored])), 1) for k in scored[0][1]}
    measured = {m: round(float(np.mean([r[m] for r in reps])), 4) for m in METRICS}
    target = {m: round(prof["metrics"][m]["mean"], 4) for m in METRICS}
    res = {
        "render": a.render,
        "render_seconds": round(dur, 1),
        "segment_seconds": round(seg, 1),
        "segment_scores": scores,
        "score_median": round(float(np.median(scores)), 1),
        "score_min": min(scores),
        "score_max": max(scores),
        "parts": dict(sorted(parts.items(), key=lambda kv: kv[1])),
        "measured_vs_target": {m: [measured[m], target[m]] for m in METRICS},
    }
    sc = os.path.join(a.style_dir, "self_check.json")
    if os.path.exists(sc):
        c = json.load(open(sc))
        res["original_against_itself"] = {"median": c["median"], "min": c["min"], "max": c["max"]}
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
