# Stage 3 — approved snapshot (read-only)

The Stage 3 asset and scripts exactly as approved (commit `aacbf66`).

The live scripts in `characters/vela/` have since received two backward-compatible fixes:
- `vela_motion.build_nla(time_scale=...)`, which plays 24-fps actions correctly at 30 fps
- `vela_perform` now holds performance layers past their last key instead of releasing them mid-shot

`vela_v3.blend` itself is unchanged. Do not edit these files.
