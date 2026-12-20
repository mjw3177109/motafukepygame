# 魔塔 1.12 原始 SWF 可复现导出

## 目的

当前干净主线集成分支包含原始 `game.swf` 和 FFDec，但尚未把 SWF 中的图片、形状、Sprite、按钮、声音、字体及 AS1/AS2 脚本导出为可供 Pygame / HTML5 渲染器消费的资产。不能用占位色块或猜测的 Tile 映射代替原始素材。

`.github/workflows/ffdec-source-export.yml` 提供一个可重复执行的导出入口。当前 main 尚未包含 Actions 工作流目录，因此此工作流在专用功能分支上通过工作流文件变更触发；完成 PR 集成后再迁移为主线工作流。

## 执行

- 修改本分支的 `.github/workflows/ffdec-source-export.yml` 会触发一次导出。
- 工作流也声明了 `workflow_dispatch`，供 GitHub UI 支持该分支手动运行时使用。
- 不要同时对 push 和 pull_request 触发完整导出，避免两份约 25 分钟的资源导出并行消耗 runner。

工作流使用仓库内固定版本的 `FFDec/ffdec.jar`，执行：

- `java -jar FFDec/ffdec.jar -cli -export all <outdir> game.swf`
- `java -jar FFDec/ffdec.jar -cli -dumpSWF game.swf`
- `java -jar FFDec/ffdec.jar -cli -dumpAS2 game.swf`

完整资源导出在当前 hosted runner 上约需 15–26 分钟；因此 job timeout 设置为 90 分钟。三个阶段分开执行并分别验证，避免资源导出耗时挤占 tag / ActionScript dump 的执行时间。

CLI 参数顺序及 `all` 导出类型遵循 FFDec 官方命令行文档：
https://github.com/jindrapetrik/jpexs-decompiler/wiki/Commandline-arguments

## 产物

Actions 上传 `mota112-original-swf-ffdec-export` artifact，包含：

- `source-sha256.txt`：输入 SWF 和 FFDec JAR 的 SHA-256。
- `swf-tags.txt`：SWF tag 清单。
- `as1-as2-dump.txt`：AS1/AS2 脚本清单/反汇编输出。
- `resources/`：FFDec `all` 导出的资源。

Artifact 保留 14 天；不把自动生成的二进制资源提交进 Git，以免污染源码 PR。需要长期版本化的资产，应在人工核对 Character ID、SymbolClass、帧号和原始引用关系后，另行提交经过筛选的 manifest / 资源文件。

## 已观察到的导出运行

2026-12-20 的两次旧版运行均在 30 分钟 job timeout 内被取消，但日志证实资源导出阶段已完成：
- Run `50611544409`：FFDec 报告资源导出耗时 14:44.237。
- Run `50611548996`：FFDec 报告资源导出耗时 25:23.990；日志显示导出 176 张图片及 164 个 ActionScript 脚本。

取消发生在后续 dump 命令阶段，验证与 Artifact 上传步骤被跳过。因此这两次运行没有可下载的完整 Artifact，不能记为通过。后续版本将 job timeout 提高到 90 分钟并拆分导出步骤；必须等新运行完成并检查 Artifact 才能关闭门禁。

## 验收边界

工作流成功只证明当前 FFDec 能读取该 SWF 并产生非空导出；它不证明素材映射、地图 Tile 映射、ActionScript 事件语义或 Flash 运行时行为已经复刻。Pygame 与 Canvas renderer 必须在资源导出后，依据导出结果建立明确的 Character ID / frame / tile provenance，再增加逐项 golden tests。
