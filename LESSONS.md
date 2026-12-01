# LESSONS.md: what the test runs learned

Source: four clean runs (one per style, Claude Opus 5.5, medium effort, 60 s, silent, at most 3 full renders) plus four 30-second pilot runs. Each run worked alone in its own folder with one reference video and this skill. Scores and times were measured on the finished files.

## The score
- **Copies often beat the original's own score.** A copy can aim at the average of every measurement, while the real video's minutes scatter around it. Three of four copies scored above the original against itself. Read a high score as "statistically this style", not "as good as the original".
- **It can't see drawing quality.** The watercolor copy scored 93 (original against itself: 87.4), but its mountains were near-perfect triangles and its scenes were diagrams. The paper texture, washes and colours matched; the hand-drawn detail didn't.
- **It can see motion problems.** The infographic-style run started at 73 because the camera moved far too little. Wider, longer pans brought it to 86, then 88.
- **60 seconds gives only two 30-second pieces to score.** Treat the number as a rough guide and compare the frames.

## What Claude got right by looking at the frames
- Dark styles: "very dark, but never pure black" (deep navy and purple instead).
- Flat infographic style: faces half light, half shadow; bold white capitals on dark green title cards; the camera almost never still.
- History cartoon: a big round head on a short body, emotion in the eyebrows, numbers big and red on an easel.
- Watercolor: muted chalky pastels, visible paper texture, a torn paper border.

## What code-drawn animation struggles with
- Dense, hand-drawn illustration (fruit, plants, people with real detail).
- Characters that act. One run chose to draw no characters at all, to avoid copying the reference's characters.
- Fast, large motion: styles with whip-pans and lots of character animation change more of the picture per frame than calm code scenes.
- Silent videos need on-screen captions to tell the story, so the copies carry more text than the originals.

## Process notes
- Check single frames (`npx remotion still`) before each full render. Stills are cheap; full renders aren't.
- Build real holds where nothing moves if the reference's `activity` is well below 1.0. Constant particles and drift make every frame "active".
- Two separate runs with the same reference made almost the same story (a kid on a beach in a straw hat, tasting the sea, then a "35 g of salt" board). If you want variety, ask for a specific angle.
- Keep the computer awake and plugged in: one render took 53 minutes instead of about 2 while the laptop slept.
- On macOS with the installed Chrome and the default graphics backend, HTML labels vanished from single frames: dozens per minute of video, different frames on every render of the same code, even with one render tab. With `Config.setChromiumOpenGlRenderer("angle-egl")` (in the template) it dropped to about 2 per minute with the same picture (0.14 s per frame instead of 0.05 s on an M1). `--gl=swangle` had none in two full renders, but takes about 0.7 s per frame: use it once for the file you keep.
