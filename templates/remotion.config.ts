/**
 * Render settings that worked for the experiment (Remotion 4, macOS 26, Apple M1, 8 GB RAM).
 * All options: https://remotion.dev/docs/config
 */
import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);

// macOS 26: Remotion's downloaded chrome-headless-shell crashed ("icudtl.dat not found" -> "Target closed").
// Using the installed Google Chrome fixed it. Change the path on Windows/Linux, or remove the line if the default works.
Config.setBrowserExecutable("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome");

// With 2 render tabs, the system Chrome produced single tiled/flickering frames. One tab is slower but clean.
// Check every render with tools/render_glitches.py.
Config.setConcurrency(1);

// With the default graphics backend, the system Chrome dropped HTML labels from single frames (a label vanishing for
// one frame, different frames on every render of the same code): dozens per minute of video. "angle-egl" gives the
// same picture with about 2 such frames per minute, at about 0.14 s per frame on an M1 instead of 0.05 s.
// For a frame-perfect final file, render once with --gl=swangle (no dropped frames in our tests, about 0.7 s per frame).
Config.setChromiumOpenGlRenderer("angle-egl");
