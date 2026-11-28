"""Focused grouping and mapping tests. In-memory fixtures only."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from PIL import Image

from prepare_batteries import sha256, write_json
from prepare_seven_class import CLASSES, assign, components, source_items


def item(cls, index, groups=(), digest=None, marker=None):
    pixels = np.full((24, 24), index % 256 if marker is None else marker, dtype=np.int16)
    return {"name": str(index), "boxes": [(cls, [0, 0, 10, 10])], "groups": set(groups),
            "sha256": digest or str(index), "fingerprints": [(index if marker is None else 7, pixels)]}


class GroupingTest(unittest.TestCase):
    def test_session_and_specimen_form_one_component(self):
        grouped, links = components([item(0, 10, ["s:a"]), item(1, 20, ["s:a", "p:x"]), item(1, 30, ["p:x"])])
        self.assertEqual(grouped, [[0, 1, 2]])
        self.assertFalse(links)

    def test_exact_duplicate_is_collapsed_and_conflicting_labels_fail(self):
        grouped, links = components([item(0, 10, digest="same"), item(0, 20, digest="same")])
        self.assertEqual(grouped, [[0]])
        self.assertEqual(links, [[0, 1, "exact"]])
        with self.assertRaisesRegex(ValueError, "conflicting"):
            components([item(0, 10, digest="same"), item(1, 20, digest="same")])

    def test_similar_images_are_grouped(self):
        grouped, links = components([item(0, 10, marker=30), item(0, 20, marker=31)])
        self.assertEqual(grouped, [[0, 1]])
        self.assertEqual(links, [[0, 1, "near"]])

    def test_all_canonical_classes_reach_every_disjoint_split(self):
        items = [item(cls, cls*10+j) for cls in range(len(CLASSES)) for j in range(4)]
        assigned = assign(items, [[i] for i in range(len(items))])
        self.assertEqual(sorted(i for rows in assigned.values() for i in rows), list(range(len(items))))
        for rows in assigned.values():
            self.assertEqual({items[i]["boxes"][0][0] for i in rows}, set(range(len(CLASSES))))

    def test_audited_source_maps_coco_and_refuses_reserved_bytes(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            photo = root / "sample.png"
            Image.new("RGB", (20, 20), "gray").save(photo)
            annotation = root / "source-coco.json"
            write_json(annotation, {
                "images": [{"id": 8, "file_name": photo.name, "width": 20, "height": 20}],
                "categories": [{"id": 20, "name": "can"}],
                "annotations": [{"image_id": 8, "category_id": 20, "bbox": [1, 1, 9, 9]}],
            })
            manifest = root / "source.json"
            write_json(manifest, {"source_id": "test", "record_url": "https://example.invalid",
                                  "license": "test", "attribution": "test", "provenance": "test",
                                  "redistribution_terms": "test", "training_permission_verified": True,
                                  "purpose": "training_pool", "annotations": annotation.name,
                                  "annotation_sha256": sha256(annotation), "class_map": {"can": "metal_can"},
                                  "image_dir": ".", "images": {photo.name: {"sha256": sha256(photo),
                                  "specimens": ["test:can"], "session": "test:session", "rights_verified": True,
                                  "boxes_verified": True}}})
            rows = list(source_items(manifest, set(), set(), []))
            self.assertEqual(rows[0]["boxes"], [(5, [1, 1, 9, 9])])
            with self.assertRaisesRegex(ValueError, "reserved evaluation"):
                list(source_items(manifest, {sha256(photo)}, set(), []))

    def test_missing_class_blocks_output(self):
        with self.assertRaisesRegex(ValueError, "canonical class"):
            assign([item(0, 10)], [[0]])


if __name__ == "__main__":
    unittest.main()
