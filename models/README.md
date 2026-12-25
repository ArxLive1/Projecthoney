# Custom ONNX Vision Models

Drop YOLOv8 / YOLOv11 `.onnx` detection weights into this directory to enable
hardware-accelerated neural detection via `ONNXDetector` (`revmacro/vision/detector.py`).

## Expected Format
- Input tensor: `[1, 3, 640, 640]` float32 RGB normalized to `[0.0, 1.0]`
- Output tensor: standard YOLO anchor-free `[1, 4 + num_classes, N]` or `[1, N, 6]`
  `(x1, y1, x2, y2, conf, class_id)` format
- Filename convention:
  - `tokens.onnx` — Ability tokens, blooms, loot, duped tokens
  - `vicious.onnx` — Vicious Bee and thorn spikes
  - `sprinkler.onnx` — Supreme / Diamond / Golden / Silver / Basic sprinkler hub

## Recommended Class Mapping (`tokens.onnx`)
Override by placing a sibling `<model_stem>.classes.json` list alongside the `.onnx` file.

Default classes correspond to canonical keys in `revmacro/core/bss_data.py`:
`token_link`, `inspire`, `haste`, `focus`, `melody`, `baby_love`, `treat`,
`royal_jelly`, `blue_boost`, `inflate_balloons`, `summon_frog`, `pop_star_bubble`,
`golden_bubble`, `tide_wave`, `red_boost`, `target_practice`, `precise_target`,
`flame_fuel`, `inferno`, `scorch_flame_ring`, `white_boost`, `triangulate`,
`pollen_mark`, `honey_mark`, `mark_surge`, `gummy_morph`, `coconut_drop`,
`duped_ability`, `fuzz_bomb`, `bomb_plus`, `vicious_spike`, `stinger`.

When no `.onnx` weights are present (or `onnxruntime` is not installed),
`HybridCVDetector` automatically falls back to its fast vectorized NumPy/Pillow
HSV + shape-signature detector.
