# Button 856 Left/Right caller evidence

Date: 2026-12-18

## Provenance
- Repository: `mjw3177109/motafukepygame`
- Baseline: `main` at `96a03c994fa9275d9447804594cd1aa3d483388a`
- Original binary: `game.swf`
- FFDec: `FFDec/ffdec.jar`
- Source artifact: Original Audit run `49436953598`, artifact `16831387128`
- Source archive: nested `.swf_audit/ffdec_export.tar.gz` within the Actions ZIP
- Repeated export root: `export/scripts/DefineButton2_856/`

## Exact extracted files
| Handler | Bytes | SHA-256 | Move_arrow ID |
|---|---:|---|---:|
| Right | 181 | `2ac9f2e928da3e4e2cf31f4c7962917f098e8589cbd8f0944d322f98f3a4461d` | 2 |
| Left | 180 | `5f9c3b7e0efbd9487368e28714ebf7e25c7d4505fa8619af0ca8b9b5d67c3392` | 1 |

Both handlers require the same compound normal-input gate before dispatch:
`Now_key_flag == 1 && Display_list == 0 && Display_jump == 0 && Display_text == 0`.

The fixtures preserve original CRLF bytes. The accompanying tests pin exact byte count, SHA-256, line endings, gate expression and arrow mapping.

## Integration consequence
The original Floor 22 replay from (5,7) into (5,8) uses the Right handler and therefore `Move_arrow(2)`. Combined with the already pinned monster branch (Tile 58 → index 18), the caller-to-dispatch source chain is now evidenced at the static-source level.

## Limits
This is a static FFDec source fixture and structural regression, not AVM1 execution or Flash Player capture. It does not implement Left/Right in Python or JavaScript, prove the complete keyboard event lifecycle, or prove Tile 58 normal `GameRuntime.step()` dispatch. Runtime behavior remains unchanged and unsupported tiles must remain fail-closed until the separate integration patch is tested.
