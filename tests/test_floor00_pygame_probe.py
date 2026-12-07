"""Regression for the Pygame diagnostic's pure replay/commit boundary."""
import unittest

from tools.floor00_pygame_probe import attempt, replay


class Floor00PygameProbeTests(unittest.TestCase):
    def test_zero_step_replay_uses_original_spawn(self):
        trace = replay([])
        self.assertEqual(trace["frames"], [])
        self.assertEqual(trace["initial_state"], trace["final_state"])

    def test_rejected_direction_does_not_commit_or_change_state(self):
        accepted, trace, error = attempt([], 0)
        self.assertEqual(accepted, [])
        self.assertIsNotNone(error)
        self.assertEqual(trace, replay([]))

    def test_rejection_after_committed_nonempty_trace_preserves_commit(self):
        initial = replay([])
        state = initial["final_state"]
        row, col = state["row"], state["col"]
        grid = state["grid"]
        direction = next(
            direction for direction, (dr, dc) in {
                1: (0, -1), 2: (0, 1), 3: (-1, 0), 4: (1, 0)
            }.items()
            if 0 <= row + dr < 11 and 0 <= col + dc < 11
            and grid[row + dr][col + dc] in (0, 97, 98, 99)
        )
        accepted, committed_trace, error = attempt([], direction)
        self.assertIsNone(error)
        self.assertEqual(accepted, [direction])
        self.assertEqual(len(committed_trace["frames"]), 1)

        rejected, trace_after_rejection, error = attempt(accepted, 0)
        self.assertIsNotNone(error)
        self.assertEqual(rejected, accepted)
        self.assertEqual(trace_after_rejection, committed_trace)
        self.assertEqual(replay(accepted), committed_trace)

    def test_repeated_rejection_does_not_mutate_prior_trace(self):
        original = replay([])
        for _ in range(2):
            accepted, trace, error = attempt([], 0)
            self.assertEqual(accepted, [])
            self.assertIsNotNone(error)
            self.assertEqual(trace, original)
        self.assertEqual(replay([]), original)


if __name__ == "__main__":
    unittest.main()
