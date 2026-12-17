import assert from "node:assert/strict";
import {allowsNormalMove} from "../web/input_gate.mjs";
const b={Now_key_flag:1,Display_list:0,Display_jump:0,Display_text:0};
assert.equal(allowsNormalMove(b),true);
for(const [k,v] of [["Now_key_flag",0],["Display_list",1],["Display_jump",1],["Display_text",1]]) assert.equal(allowsNormalMove({...b,[k]:v}),false,k);
for(const x of [{},{...b,Display_text:true},{...b,Now_key_flag:1.5},null]) assert.equal(allowsNormalMove(x),false);
console.log("original normal-input modal gate: PASS");
