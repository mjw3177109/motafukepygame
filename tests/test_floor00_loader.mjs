import {test} from "node:test";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
import {validateFloorPayload,loadFloor00} from "../web/floor00_loader.mjs";
const payload=JSON.parse(await readFile(new URL("../data/original_floors.json",import.meta.url),"utf8"));

test("loads source-pinned Floor 00 matrix and unique spawn marker",()=>{
  const result=loadFloor00(payload);
  assert.equal(result.floor_id,"00");
  assert.deepEqual(result.spawn,{row:9,col:5,tile:99});
  assert.equal(result.grid.length,11);
  assert.ok(result.grid.every(row=>row.length===11));
  assert.equal(result.grid[9][5],99);
  assert.equal(result.grid.flat().filter(tile=>tile===99).length,1);
});
test("returns a detached grid without mutating source payload",()=>{
  const result=loadFloor00(payload); result.grid[0][0]=999;
  assert.notEqual(payload.floors["00"][0][0],999);
});
test("rejects source provenance drift",()=>{
  const altered=structuredClone(payload); altered.source.swf_sha256="0".repeat(64);
  assert.throws(()=>validateFloorPayload(altered),/provenance/);
});
test("rejects malformed floor dimensions",()=>{
  const altered=structuredClone(payload); altered.floors["00"][0].pop();
  assert.throws(()=>validateFloorPayload(altered),/11x11/);
});
test("rejects booleans masquerading as integer tile IDs",()=>{
  const altered=structuredClone(payload); altered.floors["00"][0][0]=false;
  assert.throws(()=>validateFloorPayload(altered),/safe-integer/);
});
test("rejects duplicate or missing Floor 00 spawn marker",()=>{
  const altered=structuredClone(payload); altered.floors["00"][0][0]=99;
  assert.throws(()=>validateFloorPayload(altered),/spawn marker/);
});
test("rejects sparse rows and cells that Array iteration methods would skip",()=>{
  for (const mutate of [
    p=>{delete p.floors["00"][0];},
    p=>{delete p.floors["00"][0][0];},
    p=>{delete p.floors["00"][0][0]; const proto=Object.create(Array.prototype); proto[0]=0; Object.setPrototypeOf(p.floors["00"][0],proto);}
  ]) {
    const altered=structuredClone(payload); mutate(altered);
    assert.throws(()=>validateFloorPayload(altered),/dense safe-integer/);
  }
});
