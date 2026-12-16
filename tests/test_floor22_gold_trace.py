import unittest
from pathlib import Path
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

if __name__=="__main__": unittest.main()
