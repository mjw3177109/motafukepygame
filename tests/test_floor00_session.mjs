import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFile} from "node:fs/promises";
import {Floor00Session} from "../web/floor00_session.mjs";

const payload=JSON.parse(await readFile(new URL("../data/original_floors.json",import.meta.url),"utf8"));

test("source spawn and four adjacent cells",()=>{
  const session=new Floor00Session(payload), state=session.snapshot();
  assert.deepEqual([state.row,state.col],[9,5]);
  assert.deepEqual([state.grid[9][4],state.grid[9][6],state.grid[8][5],state.grid[10][5]],[19,19,24,0]);
});

test("left, right and up fail closed without changing state",()=>{
  const session=new Floor00Session(payload);
  for (const [arrow,tile] of [[1,19],[2,19],[3,24]]) {
    const before=session.snapshot(), result=session.step(arrow);
    assert.equal(result.event,"unsupported_tile_"+tile);
    assert.deepEqual(result.state,before);
    assert.deepEqual(session.snapshot(),before);
  }
});

test("down uses original movement slice and erases old spawn marker",()=>{
  const result=new Floor00Session(payload).step(4);
  assert.equal(result.event,"move");
  assert.deepEqual([result.state.row,result.state.col],[10,5]);
  assert.equal(result.state.grid[9][5],0);
});

test("boundary step does not mutate state",()=>{
  const session=new Floor00Session(payload);
  session.step(4);
  const before=session.snapshot(), result=session.step(4);
  assert.equal(result.event,"boundary");
  assert.deepEqual(result.state,before);
  assert.deepEqual(session.snapshot(),before);
});

test("reset restores source spawn",()=>{
  const session=new Floor00Session(payload);
  session.step(4);
  const state=session.reset();
  assert.deepEqual([state.row,state.col],[9,5]);
  assert.equal(state.grid[9][5],99);
});

test("invalid arrow is rejected",()=>{
  assert.throws(()=>new Floor00Session(payload).step(true));
});

test("snapshot is detached from internal state",()=>{
  const session=new Floor00Session(payload), external=session.snapshot();
  external.row=0;
  external.grid[9][5]=0;
  const actual=session.snapshot();
  assert.deepEqual([actual.row,actual.col],[9,5]);
  assert.equal(actual.grid[9][5],99);
});

test("malformed state errors are not misclassified as unsupported tiles",()=>{
  const session=new Floor00Session(payload);
  session.state.keys=null;
  assert.throws(()=>session.step(4),/safe-integer key inventory/);
});

test("shared cross-runtime session vectors resolve their pinned map source",async()=>{
  const vectors=JSON.parse(await readFile(new URL("./fixtures/floor00_session_vectors.json",import.meta.url),"utf8"));
  assert.equal(vectors.schema_version,1);
  assert.equal(vectors.source.floor,"00");
  assert.ok(vectors.cases.length>0,"shared fixture must contain cases");

  const mapUrl=new URL("../"+vectors.source.map_path,import.meta.url);
  const rawMap=await readFile(mapUrl);
  const gitBlob=Buffer.concat([Buffer.from("blob "+rawMap.length+"\\0","utf8"),rawMap]);
  assert.equal(createHash("sha1").update(gitBlob).digest("hex"),vectors.source.map_blob_sha,
    "shared vectors must use the exact reviewed source map blob");
  const sourcePayload=JSON.parse(rawMap.toString("utf8"));
  const floorId=vectors.source.floor;
  const [spawnRow,spawnCol]=vectors.source.spawn;
  assert.ok(Object.hasOwn(sourcePayload.floors,floorId));
  assert.equal(sourcePayload.floors[floorId][spawnRow][spawnCol],99);

  for(const scenario of vectors.cases){
    assert.ok(scenario.arrows.length>0,"each case must contain actions");
    assert.equal(scenario.arrows.length,scenario.expected.length,scenario.name);
    const session=new Floor00Session(sourcePayload), actual=[];
    assert.deepEqual([session.snapshot().row,session.snapshot().col],vectors.source.spawn);
    for(const arrow of scenario.arrows){
      const result=session.step(arrow), state=result.state;
      actual.push({
        event:result.event,
        row:state.row,
        col:state.col,
        spawn_marker:state.grid[spawnRow][spawnCol],
        keys:state.keys,
      });
    }
    assert.deepEqual(actual,scenario.expected,scenario.name);
  }
});
