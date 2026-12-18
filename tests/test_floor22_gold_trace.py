import unittest
from copy import deepcopy
from mota_replay.floor_replay import FloorReplay, load_payload

class Floor22GoldTraceTests(unittest.TestCase):
    def test_four_original_tile39_pickups_match_expected_trace(self):
        payload=load_payload()
        game=FloorReplay(payload,"22",5,5)
        expected=[]
        for arrow in (3,1,2,4):
            expected.append(game.step(arrow))
        self.assertEqual([x["event"] for x in expected],["pickup_money_300"]*4)
        self.assertEqual([x["money"] for x in expected],[300,600,900,1200])
        self.assertEqual([(x["row"],x["col"]) for x in expected],[(5,5)]*4)
        self.assertEqual([game.grid[r][c] for r,c in ((4,5),(5,4),(5,6),(6,5))],[0,0,0,0])

    def test_unsupported_tile_fails_without_mutating_grid(self):
        payload=load_payload()
        game=FloorReplay(payload,"22",5,1)
        before=[line[:] for line in game.grid]
        with self.assertRaisesRegex(ValueError,"unsupported tile"):
            game.step(2)  # Tile 58 at [5][2] in original Floor 22
        self.assertEqual(game.grid,before)
        self.assertEqual(game.money,0)

    def test_requested_right_step_from_5_7_to_5_8_is_original_tile58_and_fails_closed(self):
        payload=load_payload()
        game=FloorReplay(payload,"22",5,7)
        before_grid=deepcopy(game.grid)
        before_state=(game.row,game.col,game.money)
        self.assertEqual(game.grid[5][7],4)
        self.assertEqual(game.grid[5][8],58)
        with self.assertRaisesRegex(ValueError,"unsupported tile 58"):
            game.step(2)
        self.assertEqual(game.grid,before_grid)
        self.assertEqual((game.row,game.col,game.money),before_state)

    def test_stair_and_spawn_markers_remain_unimplemented_and_fail_closed(self):
        for tile in (97,98,99):
            with self.subTest(tile=tile):
                payload=deepcopy(load_payload())
                payload["floors"]["22"][5][6]=tile
                game=FloorReplay(payload,"22",5,5)
                before=[line[:] for line in game.grid]
                with self.assertRaisesRegex(ValueError,"unsupported tile"):
                    game.step(2)
                self.assertEqual(game.grid,before)
                self.assertEqual((game.row,game.col,game.money),(5,5,0))

    def test_direct_constructor_rejects_tampered_source_provenance(self):
        payload=deepcopy(load_payload())
        payload["source"]["swf_sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"provenance mismatch"):
            FloorReplay(payload,"22",5,5)

    def test_entire_27_floor_payload_is_validated_before_replay(self):
        payload=deepcopy(load_payload())
        payload["floors"]["00"][0].pop()
        with self.assertRaisesRegex(ValueError,"11x11 grid"):
            FloorReplay(payload,"22",5,5)

if __name__=="__main__": unittest.main()
