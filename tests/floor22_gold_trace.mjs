import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {FloorReplay} from "../web/floor_replay.mjs";
const payload=JSON.parse(await readFile(new URL("../data/original_floors.json",import.meta.url),"utf8"));
const game=new FloorReplay(payload,"22",5,5);
const trace=[3,1,2,4].map(id=>game.step(id));
assert.deepEqual(trace.map(x=>x.event),Array(4).fill("pickup_money_300"));
assert.deepEqual(trace.map(x=>x.money),[300,600,900,1200]);
assert.deepEqual(trace.map(x=>[x.row,x.col]),Array(4).fill([5,5]));
assert.deepEqual([[4,5],[5,4],[5,6],[6,5]].map(([r,c])=>game.grid[r][c]),[0,0,0,0]);

// Pin the specifically requested original-map edge: (5,7) --Right/2--> (5,8).
// Tile 58 must remain fail-closed until the original encounter side effects are integrated.
const exactTile58 = new FloorReplay(payload,"22",5,7);
const exactBeforeGrid = structuredClone(exactTile58.grid);
const exactBeforeState = [exactTile58.row,exactTile58.col,exactTile58.money];
assert.equal(exactTile58.grid[5][7],4);
assert.equal(exactTile58.grid[5][8],58);
assert.throws(()=>exactTile58.step(2),/unsupported tile 58/);
assert.deepEqual(exactTile58.grid,exactBeforeGrid);
assert.deepEqual([exactTile58.row,exactTile58.col,exactTile58.money],exactBeforeState);

const guarded=new FloorReplay(payload,"22",5,1);
const before=structuredClone(guarded.grid);
assert.throws(()=>guarded.step(2),/unsupported tile 58/);
assert.deepEqual(guarded.grid,before);
for(const tile of [97,98,99]) {
  const altered=structuredClone(payload);
  altered.floors["22"][5][6]=tile;
  const stairGuard=new FloorReplay(altered,"22",5,5);
  const beforeGrid=structuredClone(stairGuard.grid);
  assert.throws(()=>stairGuard.step(2),new RegExp("unsupported tile "+tile));
  assert.deepEqual(stairGuard.grid,beforeGrid);
  assert.deepEqual([stairGuard.row,stairGuard.col,stairGuard.money],[5,5,0]);
}
const tampered=structuredClone(payload);
tampered.source.swf_sha256="0".repeat(64);
assert.throws(()=>new FloorReplay(tampered,"22",5,5),/provenance mismatch/);
const malformed=structuredClone(payload);
malformed.floors["00"][0].pop();
assert.throws(()=>new FloorReplay(malformed,"22",5,5),/11x11 grid/);
console.log("27-floor structure + provenance validation: PASS; Tile 39 trace: 4/4; exact (5,7)->(5,8) Tile 58 fail-closed: PASS; other unsupported markers: PASS");
