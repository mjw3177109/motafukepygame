# Move_arrow monster dispatch: pinned original-source evidence (2026-12-15)

## Provenance
- Original SWF SHA256: 04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9
- FFDec source: export/scripts/frame_4346/DoAction_2.as
- Full source SHA256: 0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034
- Repeat-export Actions run: 49436953598; artifact: 16831387128 (original-flash-audit)
- Pinned excerpt: tests/fixtures/move_arrow_monster_branch.as
- Excerpt SHA256: 371071681bc4931a4684333f4274025d1301195b7692969532afae02f377499c

## Source facts
1. Monster dispatch accepts tile IDs 40–70 inclusive, plus 188 and 198.
2. Ordinary IDs map by tmp_boss = tile - 40. Therefore original Floor 22 Tile 58 maps to boss_man[18].
3. Tile 188 maps to boss 31; tile 198 maps to boss 32.
4. Boss 19 sets boss_kills=1 when Now_line<22 before the encounter eligibility test.
5. Only the successful-start branch sets Now_key_flag=0 and Display_kill=1, applies the special pre-battle HP effects for tile IDs 60, 52, 50 and 57, and records Now_boss_x/y.
6. The excerpt does not include the keyboard/button input gate or frame-driven battle completion.

## Engineering consequence
A correct step() integration cannot merely call the current encounter pipeline for every monster tile. It must preserve the pre-gate boss-19 side effect, eligibility calculation, special pre-battle HP effects, and rejected-versus-started distinction. Tile 58's source-derived monster index is 18.

## Limitations
This is a hash-pinned static FFDec excerpt and structural regression test, not AVM1 execution or Flash Player capture. It does not prove input gating, animation/frame timing, random-roll consumption, reward completion, or Python/HTML5 parity. Production Runtime remains unchanged; Tile 58 remains unsupported by normal step() pending those additional proofs.
