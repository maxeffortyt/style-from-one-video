"""Turn ONE video into a style target: numbers to hit and frames to look at.

Usage:
  python3 tools/style_from_video.py VIDEO OUT_DIR [--segment 30] [--trim-start 0.04] [--trim-end 0.08]
                                              [--fps 10] [--sheet-frames 45] [--stills 6]
Needs: opencv-python, numpy (same as style_metrics.py).

Writes into OUT_DIR:
  segments/seg_XX.json   one style_metrics report per segment of the video
  profile.json           mean/std per metric + palette pool (the input for `similarity.py score`)
  self_check.json        every segment scored against the others: how the ORIGINAL scores against itself
  sheets/sheet_XX.jpg    contact sheets of evenly spaced, time-stamped frames (look at these)
  stills/still_XX.jpg    a few larger frames for line quality, texture and type
  STYLE_numbers.md       the measured table and palettes, ready to paste into STYLE.md

Why segments: one clip gives a mean but no spread, and the score needs a spread. In our own data a
profile built from a single one-minute clip scored other clips of the SAME channel at about 40/100;
with six or more segments it settles near 86. So the video is cut into at least 8 pieces.
The intro and the outro are trimmed off (logos, end cards and sponsor reads are not the style).
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from similarity import METRICS, build_profile, score_report  # noqa: E402
from style_metrics import measure  # noqa: E402

MIN_SEGMENTS = 8
MIN_SEGMENT_S = 10.0


def score(prof, rep):
    return score_report(prof, rep)[0]


def video_seconds(path):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if n <= 0:
        sys.exit("cannot read the video length")
    return n / fps


def grab(cap, t):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
    ok, f = cap.read()
    return f if ok else None


def stamp(img, t):
    label = "%d:%02d" % (int(t) // 60, int(t) % 60)
    cv2.rectangle(img, (0, 0), (74, 26), (0, 0, 0), -1)
    cv2.putText(img, label, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return img


def contact_sheets(path, t0, t1, out_dir, n_frames, cols=3, rows=3, tile_w=512):
    os.makedirs(out_dir, exist_ok=True)
    cap = cv2.VideoCapture(path)
    times = [t0 + (t1 - t0) * (i + 0.5) / n_frames for i in range(n_frames)]
    tiles = []
    for t in times:
        f = grab(cap, t)
        if f is None:
            continue
        h, w = f.shape[:2]
        tiles.append(stamp(cv2.resize(f, (tile_w, int(tile_w * h / w)), interpolation=cv2.INTER_AREA), t))
    cap.release()
    per = cols * rows
    paths = []
    for s in range(0, len(tiles), per):
        chunk = tiles[s : s + per]
        th = chunk[0].shape[0]
        sheet = np.zeros((rows * th, cols * tile_w, 3), np.uint8)
        for i, tile in enumerate(chunk):
            r, c = divmod(i, cols)
            sheet[r * th : (r + 1) * th, c * tile_w : (c + 1) * tile_w] = tile[:th]
        p = os.path.join(out_dir, "sheet_%02d.jpg" % (s // per + 1))
        cv2.imwrite(p, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        paths.append(p)
    return paths


def stills(path, t0, t1, out_dir, n, width=1280):
    os.makedirs(out_dir, exist_ok=True)
    cap = cv2.VideoCapture(path)
    out = []
    for i in range(n):
        t = t0 + (t1 - t0) * (i + 0.5) / n
        f = grab(cap, t)
        if f is None:
            continue
        h, w = f.shape[:2]
        if w > width:
            f = cv2.resize(f, (width, int(width * h / w)), interpolation=cv2.INTER_AREA)
        p = os.path.join(out_dir, "still_%02d.jpg" % (i + 1))
        cv2.imwrite(p, f, [cv2.IMWRITE_JPEG_QUALITY, 92])
        out.append(p)
    cap.release()
    return out


def hexcol(rgb):
    return "#%02x%02x%02x" % tuple(rgb)


MEANING = {
    "near_black": "share of pixels with luma < 20/255",
    "luma_mean": "average brightness (0-1)",
    "luma_std": "contrast",
    "sat_mean": "average HSV saturation (0-1)",
    "flatness": "share of pixels inside flat colour areas (1.0 = pure flat vector)",
    "edge_density": "share of edge pixels (line and detail amount)",
    "cam_moving": "share of frame pairs where the whole picture shifts (camera moves)",
    "cam_speed": "typical camera speed when moving, px/frame at 320 px wide",
    "activity": "share of frame pairs where something visibly changes",
    "change_area": "average share of the picture that changes per frame pair",
    "events_per_min": "new elements / big motions per minute",
    "cuts_per_min": "hard cuts per minute (slow transitions not counted)",
}


def write_numbers(path, video, reps, prof, loo, seg_len, fps):
    L = []
    L.append("# Measured style of ONE video\n")
    L.append("Source: `%s`. %d segments of %.0f s, analysed at %g fps, frames downscaled to 320 px wide." % (
        os.path.basename(video), len(reps), seg_len, fps))
    L.append("Every number below was measured with `tools/style_metrics.py`, not estimated.\n")
    L.append("## Metrics (mean ± standard deviation, [min-max] over the segments)")
    L.append("| metric | value | meaning |")
    L.append("|---|---|---|")
    for m in METRICS:
        s = prof["metrics"][m]
        L.append("| %s | %.3g ± %.2g [%.3g-%.3g] | %s |" % (m, s["mean"], s["std"], s["min"], s["max"], MEANING.get(m, "")))
    shots = [r.get("shot_median_s") for r in reps if r.get("shot_median_s") is not None]
    if shots:
        L.append("| shot_median_s | %.3g ± %.2g [%.3g-%.3g] | median shot length in seconds |" % (
            float(np.mean(shots)), float(np.std(shots)), min(shots), max(shots)))
    L.append("\n## Palettes (dominant colours per segment, share of pixels)")
    for i, r in enumerate(reps, 1):
        cols = ", ".join("%s %d%%" % (hexcol(p["rgb"]), round(p["share"] * 100)) for p in r["palette"])
        L.append("- %d:%02d: %s" % (int(r["start"]) // 60, int(r["start"]) % 60, cols))
    L.append("\n## How the original scores against itself")
    L.append("Each segment scored against a profile of all the other segments: median %.1f, range %.1f-%.1f." % (
        float(np.median(loo)), min(loo), max(loo)))
    L.append("That is the ceiling for a copy: a new video scoring near the median is as close to the style as the")
    L.append("original's own minutes are to each other. The score measures statistics, not craft; look at the frames too.\n")
    open(path, "w", encoding="utf-8").write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("out_dir")
    ap.add_argument("--segment", type=float, default=30.0, help="segment length in seconds")
    ap.add_argument("--trim-start", type=float, default=0.04, help="share of the video skipped at the start")
    ap.add_argument("--trim-end", type=float, default=0.08, help="share of the video skipped at the end")
    ap.add_argument("--fps", type=float, default=10)
    ap.add_argument("--sheet-frames", type=int, default=45)
    ap.add_argument("--stills", type=int, default=6)
    a = ap.parse_args()

    dur = video_seconds(a.video)
    t0, t1 = dur * a.trim_start, dur * (1 - a.trim_end)
    usable = t1 - t0
    seg = a.segment
    if usable / seg < MIN_SEGMENTS:
        seg = max(MIN_SEGMENT_S, usable / MIN_SEGMENTS)
    n = int(usable // seg)
    if n < 2:
        sys.exit("video too short: need at least %.0f s after trimming" % (2 * MIN_SEGMENT_S))

    os.makedirs(os.path.join(a.out_dir, "segments"), exist_ok=True)
    reps = []
    for i in range(n):
        start = t0 + i * seg
        try:
            rep = measure(a.video, a.fps, start, seg)
        except ValueError:
            continue
        reps.append(rep)
        json.dump(rep, open(os.path.join(a.out_dir, "segments", "seg_%02d.json" % (i + 1)), "w"), indent=1)
        print("segment %d/%d at %d:%02d measured" % (i + 1, n, int(start) // 60, int(start) % 60), flush=True)
    if len(reps) < 2:
        sys.exit("could not measure at least two segments")

    prof = build_profile(reps)
    prof["source"] = os.path.basename(a.video)
    prof["segment_seconds"] = seg
    json.dump(prof, open(os.path.join(a.out_dir, "profile.json"), "w"), indent=1)

    loo = [score(build_profile(reps[:i] + reps[i + 1 :]), reps[i]) for i in range(len(reps))]
    check = {
        "segments": len(reps),
        "segment_seconds": round(seg, 1),
        "scores": [round(x, 1) for x in loo],
        "median": round(float(np.median(loo)), 1),
        "min": round(min(loo), 1),
        "max": round(max(loo), 1),
        "warning": None if len(reps) >= 6 else "fewer than 6 segments: the target is unstable, use a longer video",
    }
    json.dump(check, open(os.path.join(a.out_dir, "self_check.json"), "w"), indent=1)

    sheets = contact_sheets(a.video, t0, t1, os.path.join(a.out_dir, "sheets"), a.sheet_frames)
    big = stills(a.video, t0, t1, os.path.join(a.out_dir, "stills"), a.stills)
    write_numbers(os.path.join(a.out_dir, "STYLE_numbers.md"), a.video, reps, prof, loo, seg, a.fps)
    print(json.dumps({"video_seconds": round(dur, 1), "segments": len(reps), "segment_seconds": round(seg, 1),
                      "self_check_median": check["median"], "self_check_range": [check["min"], check["max"]],
                      "sheets": len(sheets), "stills": len(big), "out": a.out_dir}))


if __name__ == "__main__":
    main()
