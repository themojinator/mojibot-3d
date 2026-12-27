# Mojibot 3D

Mojibot, the mascot of [The Mojinator](https://themojinator.com), modelled, rigged and animated in Blender 4.4.

![Mojibot](renders/three_quarter.png)

## Watch the intro

[mojibot_intro_with_sound.mp4](mojibot_intro_with_sound.mp4): 6 seconds, 1920x1080, 30 fps.

![End card](renders/intro_end_card.png)

## Files

| File | What it is |
|---|---|
| `mojibot.blend` | The 3D model |
| `mojibot_rigged.blend` | The model with animation controls and a short test animation |
| `mojibot_intro.blend` | The intro scene |
| `mojibot_intro_with_sound.mp4` | The finished intro |
| `mojibot_intro.mp4`, `mojibot_intro_sfx.wav` | The intro without sound, and its sound effects |
| `renders/` | Still images |
| `*.py` | The scripts that build everything above |

## Controls in the rigged file

Click a control, press the key, then move the mouse.

| Control | Key | What it does |
|---|---|---|
| Red rings by the nubs | `R` | Waves them |
| Blue ring around the antenna ball | `R` | Bends the antenna |
| Blue ring at the base | `R` `G` `S` | Tilts, moves, squashes and stretches |
| Grey ring on the floor | `G` `R` | Moves or turns everything |
| Green frame on the face | `G` | Moves the eyes |
| Red circles on the slider board | `G` | Wink, blink, smile, talk, antenna wobble |

![Poses](renders/rig_poses.png)

## Rebuild it

Run these in this folder, in order. The sound script needs Python with NumPy.

```bash
blender -b --factory-startup -P build_mojibot.py -- .
blender -b --factory-startup mojibot.blend -P rig_mojibot.py -- .
blender -b --factory-startup mojibot_rigged.blend -P intro_mojibot.py -- .
python intro_sfx.py mojibot_intro_sfx.wav
```

## Rights

© The Mojinator. All rights reserved. Mojibot and The Mojinator wordmark are brand marks. You're welcome to look and learn, but please ask before reusing them.
