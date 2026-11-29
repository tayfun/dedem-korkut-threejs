# Three ways we have animated the Dede Korkut stories

This repository holds three different attempts at turning the stories into moving pictures. All three are drawn by code; none uses a video model or an image model. This document records how each one works, what it is good and bad at, and a prompt for starting a new video in the same style.

| | 1. Real-time 3D site | 2. Cel shorts (SVG) | 3. Painted shorts (pixels) |
|---|---|---|---|
| Branch | `main` | `cel-shorts` | `painted-shorts` |
| Code | `src/` | `shorts/kit.py`, `shorts/deli_dumrul/`, `shorts/tepegoz/`, `shorts/bogac/` | `shorts/painted/` |
| Output | A web page that plays in the browser | MP4, 1080×1920, 30 fps | MP4, 1080×1920, 24 fps |
| Drawn with | Three.js meshes, GSAP timelines | Python → SVG → resvg → ffmpeg | numpy/OpenCV brush engine + pycairo cels → ffmpeg |
| Look | "Living miniature": low-poly land, toon figures, ink outline | Flat old-cartoon cels, bold outlines | Gouache backgrounds, inked cels, film finish |
| Stories done | Deli Dumrul, Basat ile Tepegöz, Boğaç Han, Bamsı Beyrek | Deli Dumrul (final); Tepegöz and Boğaç Han (voiced drafts) | Deli Dumrul (2-minute cut) |
| Sound | None | Narration (ElevenLabs, voice "Alp") | Narration (same voice) |

The site's own README (setup, structure, in Turkish) is now [README_THREEJS.md](README_THREEJS.md).

A note on naming: method 1 is sometimes remembered as "the video-model version". It is not. It is a real-time 3D scene; the only generated assets in it are five 3D character models made in Meshy.

---

## 1. Real-time 3D site (`main`)

### How it works

- Each story is a list of scenes. A scene is a short text (`story.ts`) and a `build(stage)` function (`scenes.ts`) that places objects and returns a GSAP timeline.
- Land, sky, tents, fire, animals and people are built procedurally from Three.js geometry (`src/procedural/`). Figures use a toon material with stepped shading; faces are drawn on a canvas and wrapped onto the head.
- Every frame is drawn twice: once in colour and once for an ink-outline pass, then paper texture and vignette are added (`src/engine/ink.ts`).
- Some characters use a ready-made body: a Meshy model (`models/*.glb`) is fitted to our skeleton with a Blender script (`tools/fit-model.py`), which also turns its texture into a region map so the same model can be recoloured per character.
- The reader steps through scenes at their own pace. `npm run dev` runs it; `node tools/shots.mjs <slug>` takes stills.

### Pros

- Interactive and resolution-independent: it runs live on a phone, and the reader controls the pace.
- Cheap to change: edit a scene and reload; nothing to render.
- One shared library of people, animals and sets serves every story.
- Four stories exist already (about 80 scenes).

### Cons

- It is not a video. To post one you would have to screen-record it, and it has no narration or shot cutting.
- The camera and staging are simple: one view per scene, no cuts inside a scene.
- Characters were the weak point. Procedural figures looked stiff; the Meshy models looked better but have their faces baked into the texture, so they cannot change expression or blink.
- Each Meshy model needs manual clean-up settings (colour references, sleeve and temple fixes), and they are the one exception to "everything is drawn by code".
- Phone performance limits how heavy a scene can be.

### Prompt

```text
Add the story "<STORY NAME>" to the Dede Korkut site as a new interactive, scene-by-scene
animation, following AGENTS.md and PLAN.md.

- Text first: write 8–20 scenes of at most 450 characters each in src/stories/<slug>/story.ts,
  in plain modern Turkish, faithful to the Dresden manuscript. Do not invent events, people or
  speech, and do not soften harsh passages. Keep the original turns of phrase; explain archaic
  words in each scene's note. Show me the text and wait for approval before animating.
- Then build each scene in scenes.ts as build(stage) returning a GSAP timeline, using the helpers
  in src/engine/direct.ts and the shared cast, animals and sets in src/procedural/. Put only
  story-specific things in the story's own folder.
- Look: "living miniature" — angular low-poly land, toon-shaded long thin figures with drawn 2D
  faces, limited shared palette (P), ink outline, paper texture and vignette. Give every person a
  mood in every scene. Allah is never shown; a divine command is shown only as light.
- No ready-made images, video or 3D models beyond the Meshy bodies already in models/.
- Keep the action above the text panel, and check at desktop width and at 390 px.
- Verify in the browser, take stills with tools/shots.mjs, leave no console errors, run
  npm run build, then commit and push.
```

---

## 2. Cel shorts drawn as SVG (`cel-shorts`)

### How it works

- Python writes each frame as SVG using a small drawing kit (`shorts/kit.py`: wobbly ink lines, flat fills, blobs), rasterises it with resvg, runs a light finish pass in OpenCV, and ffmpeg assembles the frames.
- A character is one parametric drawing: a body with rotating arms and head, and a shared set of facial expressions. A story's cast, sets and palette live in its own folder; the palette is locked to four or five colours per film (`shorts/palette.py`).
- A shot is a dictionary: caption chunks, a 2D camera move (x, y, zoom), and actors with a start pose and an end pose. The engine (`shorts/deli_dumrul/engine.py`) interpolates with spring or ease curves and adds squash, follow-through, blinking and breathing.
- Sets are flat layers (sky, back, mid, fore) that slide at different speeds.
- The narration is generated per scene with ElevenLabs and its character timings set the shot lengths and caption changes (`voice.py`).
- Work goes in approved steps: script and title → design sheet → shot list and contact sheets → voiced draft (half size, 15 fps) → full render.
- Run with `.venv/bin/python -m shorts.<story>.run contact | voice | draft | final`.

### Pros

- Fast to produce: a new four-minute story went from script to voiced draft in one sitting, and a draft of a changed scene renders in under a minute.
- Cheap to render: about 25–30 minutes for a four-minute film.
- Reusable: Dede Korkut, the warriors and many props carry over between stories and are simply recoloured by the story's palette.
- Bold, readable look that survives heavy compression and small screens.
- Three stories exist, so the engine and process are well exercised.

### Cons

- It looks like vector art: uniform outlines, flat fills, perfect curves.
- Motion is puppet-like: rigid parts rotate at joints and everything eases smoothly.
- Figures only face the camera. Riding, lying down, kneeling and anything seen from behind are faked.
- No real depth or light: positions are hand-placed in pixels and shading is two flat tones.
- No music or sound effects.

### Prompt

```text
Make an animated short of the Dede Korkut story "<STORY NAME>" in the hand-inked "old cartoon
cel" style used on the cel-shorts branch. Draw everything in code (Python → SVG → raster →
ffmpeg); no image models, no video models, no external images. 1080×1920, 30 fps, about
<LENGTH> minutes.

Reuse the existing pipeline: shorts/kit.py for drawing, shorts/deli_dumrul/engine.py for shots,
shorts/deli_dumrul/voice.py for narration timing, and shorts/tepegoz/ as the template for a new
story folder. Reuse existing cast members where the story shares them.

Style: thick wobbly ink outlines, flat fills, one palette of four or five colours locked for the
whole film (add it to shorts/palette.py), one colour per main character so each reads at a
glance. Big clear poses, squash and stretch, anticipation and follow-through. No film grain.
Yellow burned-in captions low in the frame, two to four words at a time.

Rules: stay faithful to the source text, invent nothing, keep the original phrases. Allah is
never shown; a divine command is only light. Turkish text throughout. Narration with ElevenLabs,
voice "Alp", model eleven_v4. End with the shared end card.

Work in steps and stop for my approval after each:
1. A shortened script (numbered scenes) with three title options, and a list of what was cut.
2. A design sheet: palette, every character with expressions, props, sets.
3. A shot list with one contact sheet per scene; the build must fail if captions drift from the
   approved script.
4. Narration and a half-size draft video.
5. The full-quality render, plus a list of the weak spots you can see.
Commit and push after each step. Tell me plainly what you checked and what you did not.
```

---

## 3. Painted shorts drawn as pixels (`painted-shorts`)

The approach is adapted from the brief published in [ChetasLua/the-last-page](https://github.com/ChetasLua/the-last-page). The engine here was written from that brief; none of that repository's code is copied.

### How it works

- **Painted backgrounds** (`shorts/painted/paint.py`): each surface is first laid out as a guide picture, then repainted with thousands of brush strokes that leave bristle marks and are clipped to labelled regions, so every stone or mud flake keeps a crisp edge and its own colour.
- **Metric 3D layout** (`cam.py`): the set is built in metres and seen through one pinhole camera. Flat surfaces are painted in their own UV space and warped to the screen by a homography, so every shot is a different camera position in the same world.
- **One sun** (`dumrul/sets.py`): shadows and light patches are traced from a single light direction.
- **Inked cels** (`ink.py`, `dumrul/cast.py`): characters are drawn with pycairo at 2× and downsampled. Each pose is redrawn from joint positions (arms use two-bone IK), filled flat, given one hard-edged shadow, and outlined with a pressure-varied line that wobbles slightly from drawing to drawing.
- **Timing** (`dumrul/shots.py`): drawings change every second frame and hold on key poses; transitions snap with anticipation and overshoot. Only the camera moves on every frame.
- **Finish** (`comp.py`): highlight glow, slight colour fringing, vignette and a highlight shoulder. Grain is available but off.
- A shot is a dictionary: caption, camera path in world coordinates, actors with keyed poses, optional effects. Narration timings set shot lengths, as in method 2.
- Run with `.venv/bin/python -m shorts.painted.dumrul.run voice | over | sheet <scene> | strip <scene> <shot> | film <out.mp4>`.

### Pros

- By far the richest image: brushwork, depth, consistent light, cast shadows, atmospheric haze.
- Real camera work: low angles, close-ups, looking down from above, all from one set.
- Motion reads as drawn, not as software easing.
- Painted surfaces are cached, so after the first run only the moving parts are recomputed.
- Deterministic: every random seed is fixed, so a render can be reproduced exactly.

### Cons

- Slow: about 2 seconds of CPU per frame; the 2-minute film took 32 minutes on 12 cores, roughly four times the cost per second of method 2.
- Expensive to extend: every new set is new painting code, and nothing drawn for method 2 carries over.
- Only one world exists (the bridge, both banks and the camp), all in the same daylight. There are no night or interior sets yet.
- Characters are still simple and symmetric, and still only face the camera; the horse is toy-like and lying or thrown figures look stiff.
- Large files: 100 MB at full quality for two minutes (a 24 MB two-pass copy looks fine).
- No music or sound effects.

### Prompt

```text
Make an animated short of the Dede Korkut story "<STORY NAME>" in the painted style used on the
painted-shorts branch: gouache backgrounds with visible brushwork, hand-inked cel characters, and
a 35mm-style finish. Everything is painted by code in Python (numpy, OpenCV, pycairo, ffmpeg);
no image models, no video models, no external images. 1080×1920, 24 fps, about <LENGTH> minutes.
Fix every random seed so renders are reproducible.

Reuse the engine in shorts/painted/ (paint.py, ink.py, cam.py, comp.py) and use
shorts/painted/dumrul/ as the template for cast, sets, shot list and run script.

Backgrounds: build each set in metres, with one off-centre pinhole camera and one sun direction
for the whole scene. Paint flat surfaces in UV space and warp them by homography from the plane's
3D basis; mask anything behind the lens; add distance haze. Paint big simple value shapes first,
then individually considered things — every stone, tent and cloud lobe its own mark and colour.
Strokes follow the form. Shadows are coloured (violet, rose), never grey. Soft, slightly
low-contrast poster colour.

Characters: flat colour, one hard-edged shadow, a warm dark ink line with varying pressure and
tapered ends. Redraw each pose from joint positions; do not rotate rigid parts. Add a small
redraw wobble per drawing.

Motion: drawings on twos, strong key poses with holds, anticipation and overshoot, no smooth
software easing, no sliding layers, no constant bobbing. The camera may move on every frame,
slowly. An animal or rider must always face the direction it travels.

Finish: highlight glow, vignette, highlight shoulder; no film grain. Yellow burned-in captions low
in the frame.

Rules: stay faithful to the source text, invent nothing, keep the original phrases. Allah is
never shown; a divine command is only light rays. Turkish text throughout. Narration with
ElevenLabs, voice "Alp", model eleven_v4; shot lengths come from the narration timings. End with
the shared end card.

Work in steps and stop for my approval after each:
1. A script cut to the target length, with a list of what was cut.
2. A look test: one painted set and the lead character on a model sheet, then a few seconds of
   video. Inspect full frames and 1:1 pixel crops, and strips of consecutive frames for motion.
3. The full shot list as one overview sheet of every shot.
4. The full render, and a compressed copy under 25 MB.
Commit and push after each step. List the weak spots honestly, and say what you checked as stills
and what you actually watched or listened to.
```

---

## Learnings

### Where the render time goes (painted method)

Measured on 15 frames across five shots, on an i5-12450HX (12 threads) with an RTX 4060 (8 GB), one core:

| Step | Per frame | Share |
|---|---|---|
| Laying the painted planes into the frame (background) | 1.33 s | 67% |
| Film finish (glow, vignette) | 0.20 s | 10% |
| Ground shadows | 0.14 s | 7% |
| Drawing the characters (cairo) | 0.09 s | 4% |
| Everything else | 0.22 s | 12% |
| **Total** | **1.98 s** | |

- The 2-minute film (3,027 frames) takes about 32 minutes with ten worker processes. That is 0.63 s of wall time per frame, so ten workers give only about a 3× speed-up over one. The cause has not been measured; the likely suspects are memory traffic from the very large textures and the four slower efficiency cores.
- The time is not lost to Python in general. The heavy work already runs in C (OpenCV, cairo, ffmpeg), and the SVG method's rasteriser (resvg) is Rust. The slow part is the numpy code that builds per-pixel coordinate maps for about ten planes per frame, some from textures of 11 million pixels.

### How to make it faster

None of these has been built yet; the gains are estimates.

1. **Stop redoing the background.** It is two thirds of the cost and only changes when the camera moves. Static shots are already cached; slow push-ins could be rendered at a few camera positions and re-projected in between. Estimated 2–3× on the whole render.
2. **Cheaper warps.** Use OpenCV's built-in perspective warp and smaller copies of each texture for distant views.
3. **Draft mode and per-shot caching.** Half resolution is about 4× faster and is enough to judge staging. Caching is per scene today (`shorts/out/boyali-parts/`); per shot would mean a change re-renders 3 seconds of film, not 10.
4. **Fix the parallel scaling.** Measure with 4, 6 and 8 workers and share the textures between processes.
5. **GPU, for the background and finish only.** Drawing textured planes in perspective with haze is what a graphics card does; moving those two steps to OpenGL shaders (for example `moderngl`, headless) should cut them from about 1.5 s to a few hundredths of a second per frame, roughly 5–8× overall. Untested on this machine, and it means rewriting the camera and compositing code. Worth it only if several more painted films are planned.

Not worth doing:

- **GPU video encoding.** Encoding is under 1% of the time, and NVENC looks worse than x264 at the same file size.
- **Rewriting the engine in a lower-level language.** Items 1 and 2 remove the slow Python; a rewrite would cost as much as the GPU path for less gain.
- **Skia in place of cairo.** Character drawing is only 4% of the frame.

Items 1–4 together should bring the full film from about 32 minutes to under 10.

### Iteration costs more than rendering

The full render ran three times; most of the time on the painted film went into writing shots and checking stills. Tools that shorten that loop (overview sheets, frame strips, the per-scene parts cache, sound-only rebuilds in about two minutes) paid off more than render speed did.

---

## Which to use

- **A reader-paced web experience** → method 1.
- **Several stories quickly, or a long story** → method 2. It is the only one that has been through three full stories, and a draft costs minutes.
- **One showpiece where the picture matters most** → method 3, kept short. Budget time for building the world before any shot exists.

Whichever you pick, the working habits that helped were the same: approve the script before drawing anything, review a sheet of stills before rendering, let the narration set the timing, and keep the caption text checked against the approved script by the build itself.
