# 魔塔 1.12 原始 SWF 可复现导出

## 目的

当前干净主线集成分支包含原始 `game.swf` 和 FFDec，但尚未把 SWF 中的图片、形状、Sprite、按钮、声音、字体及 AS1/AS2 脚本导出为可供 Pygame / HTML5 渲染器消费的资产。不能用占位色块或猜测的 Tile 映射代替原始素材。

`.github/workflows/ffdec-source-export.yml` 提供可重复执行的导出入口。当前 main 尚未包含 Actions 工作流目录，因此此工作流在专用功能分支上触发；完成 PR 集成后再迁移为主线工作流。

## 执行

- 修改本分支的 `.github/workflows/ffdec-source-export.yml` 会触发一次导出。
- 工作流也声明了 `workflow_dispatch`，供 GitHub UI 支持该分支手动运行时使用。
- 不要同时对 push 和 pull_request 触发完整导出，避免两份约 20–26 分钟的资源导出并行消耗 runner。

工作流使用仓库内固定版本的 `FFDec/ffdec.jar`，执行：

- `java -jar FFDec/ffdec.jar -cli -export all <outdir> game.swf`
- `java -jar FFDec/ffdec.jar -cli -dumpSWF game.swf`

**ActionScript 来源：** `-export all` 已经将每个 DoAction / DoInitAction / ClipAction 脚本导出为独立的 `.as` 文件。工作流对这些文件建立排序索引并验证非空。不要再对整个 SWF 运行第二遍 `-dumpAS2`：2026-12-20 的 Run `50617847373` 已证明该重复全量反汇编步骤在资源导出和 tag dump 后仍运行超过 69 分钟，随后被取消，导致汇总与 Artifact 上传永远无法执行。对 164 个脚本的来源核对应直接使用导出的逐脚本文件，后续需要反汇编的目标脚本再做定点分析。

完整资源导出在当前 hosted runner 上约需 20–26 分钟；job timeout 设置为 90 分钟，为资源和 tag 两个阶段留出余量。

CLI 参数顺序及 `all` 导出类型遵循 FFDec 命令行文档：
https://github.com/jindrapetrik/jpexs-decompiler/wiki/Commandline-arguments

## 产物

Actions 上传 `mota112-original-swf-ffdec-export` artifact，包含：

- `source-sha256.txt`：输入 SWF 和 FFDec JAR 的 SHA-256。
- `swf-tags.txt`：SWF tag 清单。
- `as1-as2-script-index.txt`：导出 ActionScript 文件的排序路径清单。
- `resources/`：FFDec `all` 导出的图片、形状、Sprite、脚本等资源。

Artifact 保留 14 天；不把自动生成的二进制资源提交进 Git。需要长期版本化的资产，应在人工核对 Character ID、SymbolClass、帧号和原始引用关系后，另行提交经过筛选的 manifest / 资源文件。

## 已观察到的运行

- Run `50611544409`：资源导出 14:44.237；后续阶段被取消。
- Run `50611548996`：资源导出 25:23.990；日志报告导出 176 张图片及 164 个 ActionScript 脚本；后续阶段被取消。
- Run `50617847373`：资源导出成功，报告 13,967 个资源文件；SWF tag dump 成功；重复 `-dumpAS2` 阶段持续超过 69 分钟后被取消，Artifact 上传被跳过。

这些运行证明 FFDec 的资源导出和 tag dump 可以完成，但没有一个对应 PR #83 当前版本的完整 Artifact。修改后的工作流必须重新运行并下载检查 Artifact，才能关闭门禁。

## 验收边界

工作流成功只证明当前 FFDec 能读取该 SWF 并产生非空导出；它不证明素材映射、地图 Tile 映射、ActionScript 事件语义或 Flash 运行时行为已经复刻。Pygame 与 Canvas renderer 必须依据导出结果建立明确的 Character ID / frame / tile provenance，再增加逐项 golden tests。
