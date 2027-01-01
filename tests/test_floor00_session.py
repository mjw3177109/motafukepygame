import hashlib
import json
import unittest
from pathlib import Path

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

    def test_python_session_accepts_the_same_pinned_payload_as_browser(self):
        payload_path = Path(__file__).resolve().parents[1] / "data/original_floors.json"
        payload = json.loads(payload_path.read_text(encoding="utf-8"))
        session = Floor00Session(payload)
        state = session.snapshot()
        self.assertEqual((state["row"], state["col"]), (9, 5))
        self.assertEqual(state["grid"], self.session.snapshot()["grid"])

        payload["source"]["swf_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "provenance mismatch"):
            Floor00Session(payload)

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

    def test_shared_cross_runtime_session_vectors(self):
        fixture_path = Path(__file__).resolve().parent / "fixtures/floor00_session_vectors.json"
        vectors = json.loads(fixture_path.read_text(encoding="utf-8"))
        self.assertEqual(vectors["schema_version"], 1)
        self.assertEqual(vectors["source"]["floor"], "00")
        self.assertTrue(vectors["cases"], "shared fixture must contain cases")

        repository_root = Path(__file__).resolve().parents[1]
        payload_path = repository_root / vectors["source"]["map_path"]
        raw_map = payload_path.read_bytes()
        git_blob = b"blob " + str(len(raw_map)).encode("ascii") + b"\\0" + raw_map
        self.assertEqual(
            hashlib.sha1(git_blob).hexdigest(),
            vectors["source"]["map_blob_sha"],
            "shared vectors must use the exact reviewed source map blob",
        )
        payload = json.loads(raw_map.decode("utf-8"))
        floor_id = vectors["source"]["floor"]
        spawn_row, spawn_col = vectors["source"]["spawn"]
        self.assertIn(floor_id, payload["floors"])
        self.assertEqual(payload["floors"][floor_id][spawn_row][spawn_col], 99)

        for case in vectors["cases"]:
            with self.subTest(case=case["name"]):
                self.assertTrue(case["arrows"], "each case must contain actions")
                self.assertEqual(len(case["arrows"]), len(case["expected"]))
                session = Floor00Session(payload)
                initial = session.snapshot()
                self.assertEqual([initial["row"], initial["col"]], vectors["source"]["spawn"])
                actual = []
                for arrow in case["arrows"]:
                    result = session.step(arrow)
                    state = result["state"]
                    actual.append({
                        "event": result["event"],
                        "row": state["row"],
                        "col": state["col"],
                        "spawn_marker": state["grid"][spawn_row][spawn_col],
                        "keys": state["keys"],
                    })
                self.assertEqual(actual, case["expected"])


if __name__ == "__main__":
    unittest.main()
