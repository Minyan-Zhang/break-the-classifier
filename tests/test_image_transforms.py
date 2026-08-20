from __future__ import annotations

import unittest

from PIL import Image

from image_transforms import TRANSFORMS, apply_transform


class TransformTests(unittest.TestCase):
    def setUp(self):
        self.image = Image.new("RGB", (160, 120), (90, 120, 150))

    def test_all_transform_types_preserve_dimensions_and_rgb(self):
        for transform_type in TRANSFORMS:
            with self.subTest(transform_type=transform_type):
                result = apply_transform(self.image, transform_type, 0.6)
                self.assertEqual(result.image.size, self.image.size)
                self.assertEqual(result.image.mode, "RGB")

    def test_occlusion_area_increases_with_severity(self):
        small = apply_transform(self.image, "occlusion", 0.2)
        large = apply_transform(self.image, "occlusion", 0.8)
        self.assertLess(small.affected_area_percent, large.affected_area_percent)

    def test_noise_is_reproducible(self):
        first = apply_transform(self.image, "noise", 0.7, seed=42)
        second = apply_transform(self.image, "noise", 0.7, seed=42)
        self.assertEqual(first.image.tobytes(), second.image.tobytes())

if __name__ == "__main__":
    unittest.main()
