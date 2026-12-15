   if(Number(eval(temp_lines)[temp_x][temp_y]) >= 40 && Number(eval(temp_lines)[temp_x][temp_y]) <= 70 || Number(eval(temp_lines)[temp_x][temp_y]) == 188 || Number(eval(temp_lines)[temp_x][temp_y]) == 198)
   {
      if(Number(eval(temp_lines)[temp_x][temp_y]) == 188)
      {
         tmp_boss = 31;
      }
      else if(Number(eval(temp_lines)[temp_x][temp_y]) == 198)
      {
         tmp_boss = 32;
      }
      else
      {
         tmp_boss = Number(eval(temp_lines)[temp_x][temp_y]) - 40;
      }
      if(tmp_boss == 19 && _root.Now_line < 22)
      {
         _root.boss_kills = 1;
      }
      if(_root.boss_man[tmp_boss][2] == _root.Now_gong && _root.boss_man[tmp_boss][1] == _root.Now_fang)
      {
         kill_flag = 0;
      }
      else
      {
         tmp_kills = int(_root.boss_man[tmp_boss][0] / (_root.Now_gong - _root.boss_man[tmp_boss][2])) * (_root.boss_man[tmp_boss][1] - _root.Now_fang);
         switch(tmp_boss)
         {
            case 20:
               tmp_kills += 100;
               break;
            case 12:
               tmp_kills += 300;
               break;
            case 10:
               tmp_kills += int(_root.Now_hp / 4);
               break;
            case 17:
               tmp_kills += int(_root.Now_hp / 3);
         }
      }
      if(_root.boss_man[tmp_boss][2] >= _root.Now_gong)
      {
         kill_flag = 0;
      }
      else if(tmp_kills > _root.Now_hp)
      {
         kill_flag = 0;
      }
      else
      {
         kill_flag = 1;
      }
      if(kill_flag == 0)
      {
         _root.PlaySound("music_10");
      }
      else
      {
         _root.Now_boss_id = tmp_boss;
         _root.Now_key_flag = 0;
         _root.Display_kill = 1;
         switch(Number(eval(temp_lines)[temp_x][temp_y]))
         {
            case 60:
               _root.Now_hp -= 100;
               _root.mt_Mylife.My_hp = _root.Now_hp;
               _root.PlaySound("music_20");
               break;
            case 52:
               _root.Now_hp -= 300;
               _root.mt_Mylife.My_hp = _root.Now_hp;
               _root.PlaySound("music_24");
               break;
            case 50:
               _root.Now_hp -= int(_root.Now_hp / 4);
               _root.mt_Mylife.My_hp = _root.Now_hp;
               _root.PlaySound("music_22");
               break;
            case 57:
               _root.Now_hp -= int(_root.Now_hp / 3);
               _root.mt_Mylife.My_hp = _root.Now_hp;
               _root.PlaySound("music_23");
         }
         _root.Now_boss_x = temp_x;
         _root.Now_boss_y = temp_y;
      }
   }
