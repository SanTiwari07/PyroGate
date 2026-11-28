# Team-Owned Safe Demonstration Prop Collection Workflow

[Documentation index](../docs/README.md) | [Current implementation checkpoint](../planning/PROTOTYPE_STATUS.md)


This workflow supports photographing team-owned inert demonstration objects and ordinary recyclables without handling damaged, swollen, leaking, or energized batteries.

## Safety rules

- **Allowed subjects:** Verified empty PET bottles, rinsed empty metal beverage/food cans, dry paper/cardboard, clean ordinary household packaging, inert/discharged battery-shaped dummy props (or unmounted empty shells), intact enclosed consumer props, and mixed harmless scenes.
- **Prohibited subjects:** Never open, puncture, crush, heat, short, discharge, or photograph swollen, damaged, or leaking lithium-ion or LiPo cells.
- **Provenance separation:** Mark every team-owned image with `image_kind: "inert_prop"` or `"ordinary_recyclable"` (distinct from genuine external battery datasets `"real_hazard"` and synthetic composites `"synthetic_train_only"`). Never claim that inert prop accuracy establishes real battery detection performance.
- **Privacy:** Keep tabletop/chute backgrounds free of faces, personal IDs, barcodes/labels with personal addresses, or sensitive metadata.

## Capture protocol

1. Place 1–4 objects on varied clean or cluttered chute surfaces (cardboard, matte tray, metallic bin rim, wood, dark slate) across distinct capture sessions (`session_id`, e.g., `team-sess-01`).
2. Vary object orientation (side, oblique, end-on), scale, lighting, and partial paper/cardboard occlusion.
3. Photograph intact objects with a stable `specimen_id` per physical item (all angles of the same physical bottle/can/prop share one `specimen_id` so they never split across train/val/test).
4. Record each photograph in `ml/team_prop_manifest_template.csv`, draw pixel-space bounding boxes (`[x, y, w, h]`), and inspect the generated contact sheet before setting `review_status=approved`.

See [team_prop_manifest_template.csv](team_prop_manifest_template.csv) for the required metadata columns.
