# 魔塔 1.12 原始 SWF 可复现导出

## 目的

当前干净主线集成分支包含原始 `game.swf` 和 FFDec，但尚未把 SWF 中的图片、形状、Sprite、按钮、声音、字体及 AS1/AS2 脚本导出为可供 Pygame / HTML5 渲染器消费的资产。不能用占位色块或猜测的 Tile 映射代替原始素材。

`.github/workflows/ffdec-source-export.yml` 提供一个可重复执行的导出入口。

## 执行

在 GitHub Actions 中手动运行 **FFDec source export** 工作流，或向本分支修改 `game.swf` / `FFDec/ffdec.jar` 后触发。

工作流使用仓库内固定版本的 `FFDec/ffdec.jar`，执行：

- `java -jar FFDec/ffdec.jar -cli -export all <outdir> game.swf`
- `java -jar FFDec/ffdec.jar -cli -dumpSWF game.swf`
- `java -jar FFDec/ffdec.jar -cli -dumpAS2 game.swf`

CLI 参数顺序及 `all` 导出类型遵循 FFDec 官方命令行文档：
https://github.com/jindrapetrik/jpexs-decompiler/wiki/Commandline-arguments

## 产物

Actions 上传 `mota112-original-swf-ffdec-export` artifact，包含：

- `source-sha256.txt`：输入 SWF 和 FFDec JAR 的 SHA-256。
- `swf-tags.txt`：SWF tag 清单。
- `as1-as2-dump.txt`：AS1/AS2 脚本清单/反汇编输出。
- `resources/`：FFDec `all` 导出的资源。

Artifact 保留 14 天；不把自动生成的二进制资源提交进 Git，以免污染源码 PR。需要长期版本化的资产，应在人工核对 Character ID、SymbolClass、帧号和原始引用关系后，另行提交经过筛选的 manifest / 资源文件。

## 验收边界

工作流成功只证明当前 FFDec 能读取该 SWF 并产生非空导出；它不证明素材映射、地图 Tile 映射、ActionScript 事件语义或 Flash 运行时行为已经复刻。Pygame 与 Canvas renderer 必须在资源导出后，依据导出结果建立明确的 Character ID / frame / tile provenance，再增加逐项 golden tests。
