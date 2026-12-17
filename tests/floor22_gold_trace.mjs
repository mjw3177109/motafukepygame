import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import {FloorReplay} from "../web/floor_replay.mjs";
const payload=JSON.parse(await readFile(new URL("../data/original_floors.json",import.meta.url),"utf8"));

// Independent Node/OpenSSL oracle: separate canonical JSON serialization from
// the browser-compatible SHA-256 implementation under test.
const canonicalFloors="{"+Object.keys(payload.floors).sort()
  .map(key=>JSON.stringify(key)+":"+JSON.stringify(payload.floors[key])).join(",")+"}";
const nativeDigest=createHash("sha256").update(canonicalFloors,"utf8").digest("hex");
assert.equal(canonicalFloors.length,8863,"canonical map JSON length changed");
assert.equal(nativeDigest,"338106b71f6b10859195dcc5847672f33aa386b9aee33fe5b493fccdc6e670bc",
  "Node/OpenSSL canonical-map digest differs from the pinned Python digest");

const game=new FloorReplay(payload,"22",5,5);
const trace=[3,1,2,4].map(id=>game.step(id));
assert.deepEqual(trace.map(x=>x.event),Array(4).fill("pickup_money_300"));
assert.deepEqual(trace.map(x=>x.money),[300,600,900,1200]);
assert.deepEqual(trace.map(x=>[x.row,x.col]),Array(4).fill([5,5]));
assert.deepEqual([[4,5],[5,4],[5,6],[6,5]].map(([r,c])=>game.grid[r][c]),[0,0,0,0]);
const guarded=new FloorReplay(payload,"22",5,1);
const before=structuredClone(guarded.grid);
assert.throws(()=>guarded.step(2),/unsupported tile 58/);
assert.deepEqual(guarded.grid,before);
for(const tile of [97,98,99]) {
  const stairGuard=new FloorReplay(payload,"22",5,5);
  stairGuard.grid[5][6]=tile;
  const beforeGrid=structuredClone(stairGuard.grid);
  assert.throws(()=>stairGuard.step(2),new RegExp("unsupported tile "+tile));
  assert.deepEqual(stairGuard.grid,beforeGrid);
  assert.deepEqual([stairGuard.row,stairGuard.col,stairGuard.money],[5,5,0]);
}
const tampered=structuredClone(payload);
tampered.source.swf_sha256="0".repeat(64);
assert.throws(()=>new FloorReplay(tampered,"22",5,5),/provenance mismatch/);
const alteredMap=structuredClone(payload);
alteredMap.floors["00"][0][0] += 1;
assert.throws(()=>new FloorReplay(alteredMap,"22",5,5),/floor content digest mismatch/);
const malformed=structuredClone(payload);
malformed.floors["00"][0].pop();
assert.throws(()=>new FloorReplay(malformed,"22",5,5),/11x11 grid/);
for(const tile of [-1, 2 ** 53, -(2 ** 53)]) {
  const unsafe=structuredClone(payload);
  unsafe.floors["00"][0][0]=tile;
  assert.throws(()=>new FloorReplay(unsafe,"22",5,5),/invalid tile integer/);
}
console.log("Node/OpenSSL canonical digest + 27-floor validation + Tile 39 trace: PASS");
