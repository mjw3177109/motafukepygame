# 魔塔 1.12：普通键盘输入门禁（窄范围）

PR #55 固定的 FFDec Original Audit 导出中，原始 DefineButton2_856 的 Up 与 Down 键处理器均先检查：

`Now_key_flag == 1 && Display_list == 0 && Display_jump == 0 && Display_text == 0`

条件成立后分别调用 `Move_arrow(3)`（Up）和 `Move_arrow(4)`（Down）。条件不成立时，处理器还会将输入分派给购买列表或跳层列表；本补丁只实现普通移动许可谓词，不实现替代模态。

来源：PR #55；Original Audit run #812（ID 49436953598）；导出文件 `.swf_audit_repeat/export/scripts/frame_4346/DoAction_2.as`。PR #55 记录了按钮处理器文件名及 SHA-256。

边界：不处理 Left/Right、按键边沿、重复按键、动画锁、战斗或完整输入路由。此项只是原版 Up/Down 普通移动门禁的可验证切片。
