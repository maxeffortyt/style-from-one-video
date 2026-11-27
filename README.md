# style-from-one-video

A free Claude Code skill: give Claude **one video**, and it makes a new, original animation in that video's style. Then it scores its own render against the original and fixes what's off.

![Four animations Claude made, each from one reference video](examples/four-styles.jpg)

*Four 60-second animations on the same topic ("Why is the ocean salty?"), each made from one reference video. Every shape is drawn in code. No frames from the reference videos are included in this repository.*

## How it works
1. **One video in.** You put a video whose look you like into a folder.
2. **Claude measures it.** `tools/style_from_video.py` cuts the video into at least 8 pieces of 30 seconds and measures each one: colors and palette, how dark it is, contrast, saturation, how flat the shapes are, how much detail, how often and how fast the camera moves, how much of the picture changes, how often something new appears, and hard cuts per minute. It also saves contact sheets and stills, and Claude looks at them before it writes a style guide (`STYLE.md`).
3. **Claude builds and checks.** It draws the whole animation in code (Remotion, SVG/React), renders it, and scores the render with the same measurements (`tools/score_render.py`). Too flat? Camera too slow? It fixes it and renders again.

**What's a good score?** The tool also scores every piece of the original against the rest of the original. Real videos land at about 87–92. A copy near that number has the same statistics as the original. That's not the same as being as good, so always compare the frames by eye too.

## Results (Claude Opus 5.5, medium effort, one run per style, 60 s, silent)
| Reference style | Time | Full renders | Score of the copy | Original against itself | Cost at API prices |
|---|---|---|---|---|---|
| Neon flat-vector science explainer | 21.6 min | 2 | 94.2 | 90.5 | ~$4.43 |
| Flat cartoon infographic channel | 14.6 min | 3 | 87.8 | 89.9 | ~$2.51 |
| Hand-lettered history cartoon | 20.5 min | 3 | 91.4 | 92.2 | ~$3.84 |
| Watercolor educational animation | 21.5 min | 3 | 93.0 | 87.4 | ~$5.04 |

Where it works: flat, bold, graphic styles. Where it breaks: dense hand-drawn illustration and characters that really act. The watercolor copy scored 93, but by eye the drawing is clearly simpler than the original. See `LESSONS.md`.

## Install
```bash
git clone https://github.com/maxeffortyt/style-from-one-video ~/.claude/skills/style-from-one-video
```
Or copy the folder into your project (for example as `skill/`) and tell Claude to follow `skill/SKILL.md`.

**Requirements:**
- Claude Code
- Node 20+ and a blank [Remotion](https://www.remotion.dev) 4 project
- Python 3 with `opencv-python` and `numpy` (`pip install opencv-python numpy`)
- On macOS: Google Chrome for rendering (see `templates/remotion.config.ts`)
- Optional, for a voice-over: an ElevenLabs API key in a `.env` in your project (never commit it)

## Use it
Put the reference video in your project as `reference/reference.mp4`, then tell Claude:

```
Make a 60-second animated explainer video: "YOUR TOPIC" in the animation style of the video in reference/reference.mp4. Use the style-from-one-video skill and follow it step by step. Copy the style only: no characters, logos, footage or artwork from the reference. At most 3 full renders.
```

Expect about 15–25 minutes per video.

## Measure anything yourself
```bash
python3 tools/style_from_video.py reference/reference.mp4 style/       # target: numbers, sheets, stills
python3 tools/score_render.py out/final.mp4 style/ --out out/score.json  # score a render
python3 tools/render_glitches.py out/final.mp4                          # find broken frames
```

## Rules
- Copy the style, never the content: no characters, mascots, logos, footage or artwork from the reference.
- Only analyse videos you're allowed to analyse, and don't publish the reference frames the tool saves in `style/`.
- The style belongs to the artists who made it. Credit them when you show a comparison.

## License
MIT, see `LICENSE`. It covers the code and text in this folder, not anyone's videos, styles or trademarks.
