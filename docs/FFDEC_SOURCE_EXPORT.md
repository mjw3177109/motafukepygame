# 魔塔 1.12 原始 SWF 可复现导出

## 目的

当前干净主线集成分支包含原始 `game.swf` 和 FFDec。此工作流将 SWF 中的图片、形状、Sprite、按钮、声音、字体及 AS1/AS2 脚本导出为可供后续 Pygame / HTML5 资产映射使用的证据包。

`.github/workflows/ffdec-source-export.yml` 提供可重复执行的导出入口。main 尚未包含 Actions 工作流目录，因此此工作流在专用功能分支上触发；完成 PR 集成后再迁移为主线工作流。

## 执行

- 修改本分支的工作流、`scripts/ffdec/**` 或对应回归测试会触发一次导出。
- 工作流也声明了 `workflow_dispatch`。
- 不同时使用 push 和 pull_request 触发完整导出，避免并行消耗 runner。

工作流使用仓库内固定版本的 `FFDec/ffdec.jar`，执行：

- `java -jar FFDec/ffdec.jar -cli -export all <outdir> game.swf`
- `java -jar FFDec/ffdec.jar -cli -dumpSWF game.swf`

**ActionScript 来源：** `-export all` 已将 DoAction / DoInitAction / ClipAction 脚本导出为独立的 `.as` 文件。工作流对这些文件建立排序索引并验证非空。不要再对整个 SWF 运行第二遍 `-dumpAS2`：Run `50617847373` 证明该重复全量反汇编在资源导出和 tag dump 后仍运行超过 69 分钟，随后被取消。需要分析的目标脚本应直接从逐脚本文件中定点读取。

完整资源导出约需 20–26 分钟；job timeout 为 90 分钟。

## Artifact 路径保真

Run `50630100249` 成功完成 FFDec 导出并上传 276,250,674 字节 Artifact。下载后检查 ZIP，发现 8 组、共 16 个原始脚本路径仅大小写不同，例如 `keyPress J` 与 `keyPress j`。GitHub artifact uploader 对路径采用大小写不敏感处理并发出 overwrite 警告；若直接上传，大小写不同的 ActionScript 文件可能被覆盖。

因此工作流在上传前运行 `scripts/ffdec/normalize_artifact_paths.py`：
- 仅对大小写折叠后冲突的路径，在文件名加入确定性的 `.__case_<sha256-12>` 后缀。
- 复制文件内容，不改动 FFDec 原始导出目录。
- 写出 `artifact-path-map.json`，记录每个原始相对路径到 Artifact 内存储路径的映射。
- 对规范化后的路径再次检查大小写不敏感唯一性。
- Python 回归测试验证冲突文件内容均保留、映射可逆且非冲突路径保持原名。

## 产物

Actions 上传 `mota112-original-swf-ffdec-export` artifact，包含：

- `source-sha256.txt`：输入 SWF 和 FFDec JAR 的 SHA-256。
- `swf-tags.txt`：SWF tag 清单。
- `as1-as2-script-index.txt`：导出 ActionScript 文件的排序路径清单。
- `artifact-path-map.json`：原始路径与大小写安全存储路径映射。
- `resources/`：FFDec `all` 导出的图片、形状、Sprite、脚本等资源。

Artifact 保留 14 天；不把自动生成的二进制资源提交进 Git。需要长期版本化的资产，应在人工核对 Character ID、SymbolClass、帧号和原始引用关系后，另行提交经过筛选的 manifest / 资源文件。

## 已观察到的运行

- Run `50611544409`：资源导出 14:44；后续阶段被取消。
- Run `50611548996`：资源导出 25:23；后续阶段被取消。
- Run `50617847373`：资源导出成功，报告 13,967 个资源文件；SWF tag dump 成功；重复 `-dumpAS2` 阶段超过 69 分钟后被取消。
- Run `50630100249`：资源导出、SWF tag dump、汇总及 Artifact 上传全部成功；产物 ID `17368203357`，ZIP SHA-256 `fb5f43041d02ca6234e0c0cf61c2f8cb6719b73dccae985f2bfed026f173dfee`。上传后发现上述大小写冲突，故当前 PR 增加了路径保真修复及回归测试。

## 验收边界

FFDec 导出成功只证明工具能读取 SWF 并产生资源；不证明素材映射、地图 Tile 映射、ActionScript 事件语义或 Flash 运行时行为已复刻。Pygame 与 Canvas renderer 必须依据导出结果建立明确的 Character ID / frame / tile provenance，再增加逐项 golden tests。


## Sprite frame inventory (Run 50635446401)

Run `50635446401` completed successfully on 2026-12-20. Its artifact is `mota112-original-swf-ffdec-export` (ID `17370811174`, ZIP digest `fdaac79c40171c57007cbb07004ae63b9fb9a72cc1ef9769140dff9e34ad6632`). A local inspection found 13,971 ZIP entries and no case-folded path collisions.

`scripts/ffdec/build_sprite_inventory.py` creates a deterministic JSON inventory from that artifact ZIP. It records Character ID, `mt_*` alias, ordered frame number, exported PNG path, SHA-256, and PNG dimensions. It deliberately leaves `runtime_binding_approved` and `visual_parity_verified` false.

Measured from this artifact:
- 116 Sprite directories with an `mt_*` alias.
- 100 numeric aliases (`mt_00` ... including non-contiguous IDs).
- 16 non-numeric `mt_*` utility aliases.
- 2,645 exported Sprite frame PNGs.
- 0 Tile-to-Sprite runtime bindings are approved by this inventory.

This resolves the earlier 84-versus-100 count confusion: 84 was the earlier scoped required-floor alias set; 100 is the numeric `mt_*` alias count in the full current export. The 16 non-numeric aliases are UI/dialogue/utility symbols and must not be silently counted as floor tile IDs. Neither 84 nor 100 is a verified Tile mapping count.

Reproduce locally after downloading the artifact:
```bash
python scripts/ffdec/build_sprite_inventory.py artifact.zip sprite-inventory.json \
  --run-id 50635446401 \
  --artifact-id 17370811174 \
  --artifact-sha256 fdaac79c40171c57007cbb07004ae63b9fb9a72cc1ef9769140dff9e34ad6632
python -m unittest tests.test_ffdec_sprite_inventory -v
```

The inventory is structural provenance only. It does not infer Tile IDs from alias names and does not approve any visual/runtime binding.


## Raw Floor 00 map extraction (Run 50649091368)

The downloaded artifact from Run `50649091368` was inspected directly. Its FFDec file `resources/scripts/frame_4346/DoAction.as` contains one `mt_line_00 = new Array(11)` declaration and 11 indexed row assignments. The exported script SHA-256 is `2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c`, matching the source pin already recorded by the Floor 00 map data.

The extracted 11x11 grid preserves ActionScript `[row][column]` order. Its spawn marker is Tile 99 at [9,5]; adjacent cells are left Tile 19, right Tile 19, up Tile 24, down Tile 0. This independently reproduces the Floor 00 map values used by the session slice. It does not assign art assets to those Tile IDs or approve rendering semantics.

`scripts/ffdec/extract_floor_maps.py` parses a selected `mt_line_NN` array without evaluating ActionScript. It rejects missing/duplicate declarations, missing or duplicate rows, malformed values, and non-11x11 data. The raw excerpt fixture and regression tests are included. The FFDec workflow now runs this test module before artifact upload.
