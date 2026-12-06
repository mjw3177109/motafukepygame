import test from "node:test";
import assert from "node:assert/strict";
import {stepShopSelection, stepJumpSelection} from "../web/button856_navigation.mjs";

test("shop selector matches original 1..4 bounds and 30px movement", () => {
  assert.deepEqual(stepShopSelection(2,100,"up"), {index:1,y:70,sound:"music_10",moved:true});
  assert.deepEqual(stepShopSelection(3,100,"down"), {index:4,y:130,sound:"music_10",moved:true});
  assert.deepEqual(stepShopSelection(1,100,"up"), {index:1,y:100,sound:null,moved:false});
  assert.deepEqual(stepShopSelection(4,100,"down"), {index:4,y:100,sound:null,moved:false});
});
test("jump selector matches wrap and special-row offsets", () => {
  assert.deepEqual(stepJumpSelection(1,50,60,12,"up"), {index:20,x:74,y:210,sound:"music_11",moved:true});
  assert.deepEqual(stepJumpSelection(20,50,60,12,"down"), {index:1,x:26,y:-90,sound:"music_11",moved:true});
  assert.deepEqual(stepJumpSelection(8,50,60,12,"up"), {index:7,x:38,y:240,sound:"music_11",moved:true});
  assert.deepEqual(stepJumpSelection(7,50,60,12,"down"), {index:8,x:62,y:-120,sound:"music_11",moved:true});
  assert.deepEqual(stepJumpSelection(15,50,60,12,"up").x,38);
  assert.deepEqual(stepJumpSelection(14,50,60,12,"down").x,62);
});
test("ordinary jump movement changes only the vertical coordinate", () => {
  assert.deepEqual(stepJumpSelection(10,50,60,12,"up"), {index:9,x:50,y:30,sound:"music_11",moved:true});
  assert.deepEqual(stepJumpSelection(10,50,60,12,"down"), {index:11,x:50,y:90,sound:"music_11",moved:true});
});
test("invalid inputs fail closed", () => {
  assert.throws(() => stepShopSelection(0,0,"up"));
  assert.throws(() => stepJumpSelection(21,0,0,1,"down"));
  assert.throws(() => stepJumpSelection(1,0,0,1,"left"));
  assert.throws(() => stepShopSelection(1,NaN,"up"));
});
