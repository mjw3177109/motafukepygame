on(keyPress "<Up>"){
   if(_root.Now_key_flag == 1 && _root.Display_list == 0 && _root.Display_jump == 0 && _root.Display_text == 0)
   {
      _root.Move_arrow(3);
   }
   else if(_root.Display_buy == 1)
   {
      if(_root.mt_buy_list.now_case_id > 1)
      {
         _root.mt_buy_list.moves._y -= 30;
         _root.mt_buy_list.now_case_id--;
         _root.PlaySound("music_10");
      }
   }
   else if(_root.Display_jump == 1)
   {
      _root.mt_line_jump.now_move_id -= 1;
      if(_root.mt_line_jump.now_move_id == 0)
      {
         _root.mt_line_jump.now_move_id = 20;
         _root.mt_line_jump.moves._y += 150;
         _root.mt_line_jump.moves._x += _root.mt_line_jump.move_x * 2;
      }
      else if(_root.mt_line_jump.now_move_id == 7)
      {
         _root.mt_line_jump.moves._x -= _root.mt_line_jump.move_x;
         _root.mt_line_jump.moves._y += 180;
      }
      else if(_root.mt_line_jump.now_move_id == 14)
      {
         _root.mt_line_jump.moves._x -= _root.mt_line_jump.move_x;
         _root.mt_line_jump.moves._y += 180;
      }
      else
      {
         _root.mt_line_jump.moves._y -= 30;
      }
      _root.PlaySound("music_11");
   }
}
