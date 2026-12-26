import unittest

from scripts.swf_shape_records import decode_shape_records


def pack(fields):
    bits = "".join(format(value, f"0{width}b") for value, width in fields)
    bits += "0" * ((8 - len(bits) % 8) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


class ShapeRecordsTests(unittest.TestCase):
    def test_straight_general_edge_and_end(self):
        raw = pack([(1, 1), (1, 1), (2, 4), (1, 1), (3, 4), (14, 4), (0, 1), (0, 5)])
        result = decode_shape_records(raw, 0, 0)
        self.assertEqual(result["records"][0]["delta"], [3, -2])
        self.assertEqual(result["records"][-1]["type"], "end")

    def test_curved_edge(self):
        raw = pack([(1, 1), (0, 1), (2, 4), (2, 4), (13, 4), (3, 4), (14, 4), (0, 5)])
        curve = decode_shape_records(raw, 0, 0)["records"][0]
        self.assertEqual(curve["control_delta"], [2, -3])
        self.assertEqual(curve["anchor_delta"], [3, -2])

    def test_style_change_move_and_fill_indices(self):
        raw = pack([(0, 1), (0b00111, 5), (4, 5), (3, 4), (13, 4), (2, 2), (3, 2), (0, 5)])
        change = decode_shape_records(raw, 2, 0)["records"][0]
        self.assertEqual(change["move_to_twips"], [3, -3])
        self.assertEqual(change["fill_style_0"], 2)
        self.assertEqual(change["fill_style_1"], 3)

    def test_reject_new_styles_instead_of_desynchronizing(self):
        raw = pack([(0, 1), (0b10000, 5)])
        with self.assertRaisesRegex(ValueError, "NewStyles"):
            decode_shape_records(raw, 0, 0)

    def test_truncated_edge_rejected(self):
        with self.assertRaisesRegex(ValueError, "truncated"):
            decode_shape_records(b"\\xFF", 0, 0)


if __name__ == "__main__":
    unittest.main()
