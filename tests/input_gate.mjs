import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {dirname, join} from "node:path";
import {allowsNormalMove} from "../web/input_gate.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const vectors = JSON.parse(readFileSync(join(here, "fixtures", "original_input_gate_vectors.json"), "utf8"));
assert.equal(vectors.schema_version, 1);
assert.equal(vectors.source.handler, "DefineButton2_856");
for (const vector of vectors.cases) {
  assert.equal(allowsNormalMove(vector.flags), vector.allow, vector.id);
}
console.log(`shared original input gate vectors: PASS (${vectors.cases.length} cases)`);
