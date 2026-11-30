# VELA — The Archivist

A low-poly, 2.5D documentary host who walks *inside* the environments she explains.
These are **visual guides for building and rigging her in Blender**. They aren't a finished rigged asset.

| Sheet | Contents |
|---|---|
| `vela_ref01_turnaround.png` | Front · ¾ · side · ¾ back · back (orthographic, A-pose, head-unit grid), detail close-ups, hand set, palette, build + rig notes |
| `vela_ref02_performance.png` | 8 expressions · 4-key walk (+ contact) · walk-and-talk · 6 presenter gestures |
| `vela_blockout.blend` | The low-poly blockout the sheets were rendered from (≈2.2k tris, joints as Empties) to model over or replace |

## Design in one line
Chunky blunt bob with a cyan streak over her left brow, octagonal brass glasses, teal field jacket with a mustard belt and cuffs, a cross-body satchel, and **the Index**: a floating cyan shard that follows her and rises over her palm on reveals.

## Regenerate
Everything is procedural (Blender 5.2 `bpy`, Cycles + Freestyle):

```bash
pip install bpy==5.2.5 pillow          # or run the script inside Blender
python build_archivist.py all renders/  # turnaround, expressions, walk, gestures, details, .blend
python make_sheets.py renders/ .        # composes the two reference sheets
```

The pose and expression tables in `build_archivist.py` (`A_POSE`, `WALK`, `GESTURES`, `EXPR`) give the joint angles for every pose on the sheets. The header of `build_archivist.py` explains the axis conventions.
