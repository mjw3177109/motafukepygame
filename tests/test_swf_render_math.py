import unittest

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


if __name__ == "__main__":
    unittest.main()
