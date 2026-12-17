import unittest
from core.input_gate import allows_normal_move
BASE={"Now_key_flag":1,"Display_list":0,"Display_jump":0,"Display_text":0}
class InputGateTests(unittest.TestCase):
 def test_exact_gate_allows(self): self.assertTrue(allows_normal_move(BASE))
 def test_each_blocker(self):
  for k,v in (("Now_key_flag",0),("Display_list",1),("Display_jump",1),("Display_text",1)):
   with self.subTest(flag=k): self.assertFalse(allows_normal_move({**BASE,k:v}))
 def test_invalid_fails_closed(self):
  for x in ({},{**BASE,"Display_text":True},{**BASE,"Now_key_flag":1.0},None):
   with self.subTest(value=x): self.assertFalse(allows_normal_move(x))
if __name__=="__main__": unittest.main()
