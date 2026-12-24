import unittest
from pathlib import Path

from scripts.swf_render_math import (
    IDENTITY, compose_affine, matrix_to_affine_px,
)


class SwfRenderMathTests(unittest.TestCase):
    def test_identity_matrix_maps_to_identity_pixels(self):
        decoded = {
            "scale_x_fixed": 65536, "scale_y_fixed": 65536,
            "rotate_skew_0_fixed": 0, "rotate_skew_1_fixed": 0,
            "translate_x_twips": 0, "translate_y_twips": 0,
        }
        self.assertEqual(matrix_to_affine_px(decoded), IDENTITY)

    def test_signed_twips_and_fixed_coefficients_use_swf_axis_order(self):
        decoded = {
            "scale_x_fixed": 131072, "scale_y_fixed": 32768,
            "rotate_skew_0_fixed": -32768, "rotate_skew_1_fixed": 16384,
            "translate_x_twips": 40, "translate_y_twips": -20,
        }
        affine = matrix_to_affine_px(decoded)
        self.assertEqual(affine, (2.0, -0.5, 0.25, 0.5, 2.0, -1.0))
        # SWF equations: x'=x*ScaleX+y*RotateSkew1+tx;
        # y'=x*RotateSkew0+y*ScaleY+ty.
        x, y = 3.0, 4.0
        x_out = affine[0] * x + affine[2] * y + affine[4]
        y_out = affine[1] * x + affine[3] * y + affine[5]
        self.assertEqual((x_out, y_out), (9.0, -0.5))

    def test_parent_translation_composes_with_child_translation(self):
        parent = (1.0, 0.0, 0.0, 1.0, 10.0, 20.0)
        child = (1.0, 0.0, 0.0, 1.0, 3.0, -4.0)
        self.assertEqual(compose_affine(parent, child), (1.0, 0.0, 0.0, 1.0, 13.0, 16.0))

    def test_parent_scale_composes_child_translation(self):
        parent = (2.0, 0.0, 0.0, 3.0, 5.0, 7.0)
        child = (1.0, 0.0, 0.0, 1.0, 4.0, 6.0)
        self.assertEqual(compose_affine(parent, child), (2.0, 0.0, 0.0, 3.0, 13.0, 25.0))

    def test_rejects_missing_or_non_integer_matrix_fields(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            matrix_to_affine_px({})
        decoded = {
            "scale_x_fixed": True, "scale_y_fixed": 65536,
            "rotate_skew_0_fixed": 0, "rotate_skew_1_fixed": 0,
            "translate_x_twips": 0, "translate_y_twips": 0,
        }
        with self.assertRaisesRegex(ValueError, "integers"):
            matrix_to_affine_px(decoded)

    def test_rejects_wrong_affine_arity(self):
        with self.assertRaisesRegex(ValueError, "six"):
            compose_affine((1, 0, 0, 1, 0), IDENTITY)

    def test_real_swf_non_identity_matrix_round_trips_through_affine_mapping(self):
        from scripts.swf_definesprite import parse_swf, decode_place_object2_matrix

        source = Path(__file__).resolve().parents[1] / "game.swf"
        parsed = parse_swf(source.read_bytes())
        tag_groups = [parsed["top_level_tags"]]
        tag_groups.extend(sprite["tags"] for sprite in parsed["sprites"])
        candidate = None
        for tags in tag_groups:
            for tag in tags:
                if tag.get("code") != 26:
                    continue
                payload = bytes.fromhex(tag.get("payload_hex", ""))
                decoded = decode_place_object2_matrix(payload)
                matrix = decoded.get("matrix")
                if matrix is None:
                    continue
                is_non_identity = (
                    matrix["scale_x_fixed"] != 65536
                    or matrix["scale_y_fixed"] != 65536
                    or matrix["rotate_skew_0_fixed"] != 0
                    or matrix["rotate_skew_1_fixed"] != 0
                    or matrix["translate_x_twips"] != 0
                    or matrix["translate_y_twips"] != 0
                )
                if is_non_identity:
                    candidate = matrix
                    break
            if candidate is not None:
                break

        self.assertIsNotNone(
            candidate,
            "original game.swf must contain a non-identity PlaceObject2 MATRIX",
        )
        affine = matrix_to_affine_px(candidate)
        expected_affine = (
            candidate["scale_x_fixed"] / 65536,
            candidate["rotate_skew_0_fixed"] / 65536,
            candidate["rotate_skew_1_fixed"] / 65536,
            candidate["scale_y_fixed"] / 65536,
            candidate["translate_x_twips"] / 20,
            candidate["translate_y_twips"] / 20,
        )
        self.assertEqual(affine, expected_affine)

        x, y = 7.0, -3.0
        expected_x = (
            x * candidate["scale_x_fixed"] / 65536
            + y * candidate["rotate_skew_1_fixed"] / 65536
            + candidate["translate_x_twips"] / 20
        )
        expected_y = (
            x * candidate["rotate_skew_0_fixed"] / 65536
            + y * candidate["scale_y_fixed"] / 65536
            + candidate["translate_y_twips"] / 20
        )
        actual_x = affine[0] * x + affine[2] * y + affine[4]
        actual_y = affine[1] * x + affine[3] * y + affine[5]
        self.assertEqual((actual_x, actual_y), (expected_x, expected_y))


    def test_original_hero_491_first_frame_matrix_flows_into_pixel_affine(self):
        from scripts.swf_definesprite import parse_swf
        from scripts.swf_display_list import DisplayList

        source = Path(__file__).resolve().parents[1] / "game.swf"
        parsed = parse_swf(source.read_bytes())
        hero = next(
            sprite for sprite in parsed["sprites"]
            if sprite["character_id"] == 491
        )
        snapshots = DisplayList().apply_tags(hero["tags"])
        self.assertEqual(len(snapshots), 74)
        self.assertIn(1, snapshots[0])
        first_placement = snapshots[0][1]
        self.assertEqual(first_placement["character_id"], 468)
        self.assertIn("matrix", first_placement)
        self.assertEqual(
            matrix_to_affine_px(first_placement["matrix"]),
            IDENTITY,
            "Hero 491 frame 0 depth 1 must retain its audited identity MATRIX",
        )


if __name__ == "__main__":
    unittest.main()
