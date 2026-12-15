# 魔塔 1.12 原版战斗帧源码固定证据

## 来源身份

- 原始文件：`game.swf`
- SHA256：`04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9`
- FFDec：仓库 `FFDec/ffdec.jar`
- GitHub Actions Original Audit：Run #812，ID `49436953598`
- Artifact：`original-flash-audit`，ID `16831387128`
- 内层 FFDec 归档：`.swf_audit/ffdec_export.tar.gz`
- 归档 SHA256：`178fe4d4f969897f94e8e25d39530032431185d662d79817ec2c729225a2358b`

## 固定的原始帧脚本

| Frame | 字节数 | SHA256 | 已确认的静态行为 |
|---|---:|---|---|
| 24 | 728 | `98e293ed7fbfd1c0a6340c53a973fabf0a4c26f235467be6b1f3398469d24196` | 偶数轮英雄攻击/暴击，奇数轮怪物反击，英雄攻击将怪物 HP 置零时跳 Frame 35 |
| 34 | 44 | `68fba28365be1e2a113611697ec24e3d96da3e9c3b08b3f6d96644744440972e` | 仅当 `left_hp > 0` 时回到 Frame 24 |
| 35 | 30 | `6e9dbc778499938292edc758151c4a5095cd0d1ac5361b0d2ebbe057d17b121c` | 播放 `music_07` |
| 54 | 60 | `112c9ad7454ad425124e1ccb6481ed71ddba58ad36ebc5dba6639a07f367893c` | `stop()`、写 `Display_kill = 2`、将 `right_hp` 写回 `Now_hp` |

所有 fixture 保留 FFDec 原始 CRLF 字节。测试同时固定原始 SWF SHA256、fixture 字节数、换行格式及 SHA256。

## CI 范围与限制

新增的独立 GitHub Actions 工作流只验证提交中的四份 FFDec 文本 fixture 与已固定的原始 SWF 身份相符。它**不**重新运行 FFDec，也不证明 ActionScript 在 Flash 播放器中的动态行为；FFDec 新鲜导出一致性仍由 Original Audit 工作流负责。

这些静态脚本可以支持有限的 frame24 → frame34 → frame35 控制流推导，以及 frame54 的状态写入顺序。它们不能证明 frame25–33 的实际帧耗时、播放帧率、分支是否受其他脚本影响、完整死亡/游戏结束流程、奖励画面、存档或最终结局。不得将该测试报告为战斗 1:1 验收。

Gymnasium/Kaggle 仍被完整地图、楼层转换、动态战斗、结局以及 Pygame/HTML5 对照验收门禁锁定。
