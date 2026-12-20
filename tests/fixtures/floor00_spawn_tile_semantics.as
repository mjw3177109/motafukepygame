// Source excerpts from FFDec export: export/scripts/frame_4346/DoAction_2.as
// Original game.swf SHA-256: 04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9
// Full source SHA-256: 0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034
// Function: Move_arrow(arrow_id), full function lines 279-1119 (841 lines).
// Source artifact: Actions run 49436953598, artifact 16831387128.
// This fixture contains only the exact excerpts used by the focused audit.

function Move_arrow(arrow_id)
{
   // [source lines 324-352]
   if(Number(eval(temp_lines)[temp_x][temp_y]) == 0 || Number(eval(temp_lines)[temp_x][temp_y]) == 97 || Number(eval(temp_lines)[temp_x][temp_y]) == 98 || Number(eval(temp_lines)[temp_x][temp_y]) == 99)
   {
      _root.mt_man._x = 207 + temp_y * 32;
      _root.mt_man._y = 47 + temp_x * 32;
      switch(arrow_id)
      {
         case 1:
            _root.mt_man.gotoAndPlay("three");
            break;
         case 2:
            _root.mt_man.gotoAndPlay("five");
            break;
         case 3:
            _root.mt_man.gotoAndPlay("sever");
            break;
         case 4:
            _root.mt_man.gotoAndPlay("one");
      }
      if(Number(eval(temp_lines)[_root.Now_xid][_root.Now_yid]) == 0 || Number(eval(temp_lines)[_root.Now_xid][_root.Now_yid]) == 99)
      {
         eval(temp_lines)[_root.Now_xid][_root.Now_yid] = 0;
      }
      _root.Now_xid = temp_x;
      _root.Now_yid = temp_y;
      if(sound_id == 1)
      {
         _root.PlaySound("music_00");
      }
   }

   // [source lines 710-715]
   if(Number(eval(temp_lines)[temp_x][temp_y]) == 24 && _root.Display_say[0] == 0)
   {
      _root.Now_key_flag = 0;
      _root.Display_say[0] = 1;
      _root.CopyMovie("mt_say_01","mtsay_001",1350,380,207);
   }

   // [source lines 734-775]
   if(Number(eval(temp_lines)[temp_x][temp_y]) == 24 && _root.mt_changes == 1 && _root.my_love == 0)
   {
      _root.Now_key_flag = 0;
      _root.Display_say[0] = 1;
      _root.CopyMovie("mt_say_01","mtsay_001",1350,380,207);
      _root.mtsay_001.gotoAndPlay("say_three");
      _root.mt_GetMoney[0] = 1;
      _root.mt_changes = 0;
      _root.mt_LastGame_ID = 1;
   }
   if(Number(eval(temp_lines)[temp_x][temp_y]) == 24 && _root.my_love == 1)
   {
      _root.Now_key_flag = 0;
      _root.Display_say[0] = 1;
      _root.CopyMovie("mt_say_01","mtsay_001",1350,380,207);
      if(Number(_root.mt_GetMoney[0]) == 1)
      {
         _root.mtsay_001.gotoAndPlay("say_four");
         _root.mt_line_20[7][5] = 13;
      }
      else
      {
         _root.mtsay_001.gotoAndPlay("say_two");
         _root.mt_line_20[7][5] = 13;
      }
      _root.my_love = 0;
      _root.mt_changes = 0;
   }
   if(Number(eval(temp_lines)[temp_x][temp_y]) == 24 && _root.Now_line == 22)
   {
      _root.Now_key_flag = 0;
      _root.Display_say[0] = 1;
      _root.CopyMovie("mt_say_01","mtsay_001",1350,380,207);
      if(Number(_root.mt_GetMoney[0]) == 1 && Number(_root.mt_GetMoney[1]) == 1 && Number(_root.mt_GetMoney[2]) == 1)
      {
         _root.mtsay_001.gotoAndPlay("say_six");
      }
      else
      {
         _root.mtsay_001.gotoAndPlay("say_five");
      }
   }
}
