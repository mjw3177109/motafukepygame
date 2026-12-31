import unittest

from core.floor00_session import Floor00Session


class Floor00SessionTests(unittest.TestCase):
    def setUp(self):
        self.session = Floor00Session()

    def test_source_spawn_and_four_adjacent_cells(self):
        state = self.session.snapshot()
        self.assertEqual((state["row"], state["col"]), (9, 5))
        self.assertEqual(
            [state["grid"][9][4], state["grid"][9][6],
             state["grid"][8][5], state["grid"][10][5]],
            [19, 19, 24, 0],
        )

    def test_left_right_and_up_fail_closed_without_state_change(self):
        for arrow, tile in ((1, 19), (2, 19), (3, 24)):
            before = self.session.snapshot()
            result = self.session.step(arrow)
            self.assertEqual(result["event"], f"unsupported_tile_{tile}")
            self.assertEqual(result["state"], before)
            self.assertEqual(self.session.snapshot(), before)

    def test_down_uses_original_movement_slice(self):
        result = self.session.step(4)
        self.assertEqual(result["event"], "move")
        self.assertEqual((result["state"]["row"], result["state"]["col"]), (10, 5))
        self.assertEqual(result["state"]["grid"][9][5], 0)

    def test_boundary_step_does_not_mutate_state(self):
        self.session.step(4)
        before = self.session.snapshot()
        result = self.session.step(4)
        self.assertEqual(result["event"], "boundary")
        self.assertEqual(result["state"], before)
        self.assertEqual(self.session.snapshot(), before)

    def test_reset_restores_source_spawn(self):
        self.session.step(4)
        state = self.session.reset()
        self.assertEqual((state["row"], state["col"]), (9, 5))
        self.assertEqual(state["grid"][9][5], 99)

    def test_snapshot_is_detached_from_internal_state(self):
        external = self.session.snapshot()
        external["row"] = 0
        external["grid"][9][5] = 0
        external["keys"]["yellow"] = 99
        actual = self.session.snapshot()
        self.assertEqual((actual["row"], actual["col"]), (9, 5))
        self.assertEqual(actual["grid"][9][5], 99)
        self.assertEqual(actual["keys"]["yellow"], 0)

    def test_malformed_state_error_is_not_misclassified_as_unsupported_tile(self):
        self.session._state["keys"] = None
        with self.assertRaisesRegex(ValueError, "safe-integer key inventory"):
            self.session.step(4)

    def test_invalid_arrow_rejected(self):
        with self.assertRaises(ValueError):
            self.session.step(True)


if __name__ == "__main__":
    unittest.main()
