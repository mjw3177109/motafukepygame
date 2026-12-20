/** Source-pinned Floor 00 map loader. It does not implement movement or tile effects. */
export const FLOOR_SOURCE = Object.freeze({
  swf_sha256: "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
  actionscript_sha256: "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c",
  renderer_actionscript_sha256: "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
});
const EXPECTED_FLOORS = Array.from({length:27},(_,n)=>String(n).padStart(2,"0"));

function isDenseSafeGrid(grid) {
  if (!Array.isArray(grid) || grid.length !== 11) return false;
  for (let row = 0; row < 11; row++) {
    if (!Object.hasOwn(grid,row) || !Array.isArray(grid[row]) || grid[row].length !== 11) return false;
    for (let col = 0; col < 11; col++) {
      if (!Object.hasOwn(grid[row],col) || !Number.isSafeInteger(grid[row][col])) return false;
    }
  }
  return true;
}

export function validateFloorPayload(payload) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload) || payload.schema_version !== 1)
    throw new Error("unsupported original floor payload schema");
  const floors = payload.floors;
  if (!floors || typeof floors !== "object" || Array.isArray(floors) ||
      Object.keys(floors).length !== 27 || EXPECTED_FLOORS.some(id => !Object.hasOwn(floors,id)))
    throw new Error("expected original floors 00 through 26 exactly");
  for (const id of EXPECTED_FLOORS) {
    if (!isDenseSafeGrid(floors[id]))
      throw new Error("floor "+id+" must be an 11x11 dense safe-integer matrix");
  }
  const src=payload.source;
  if (!src || typeof src!=="object" ||
      Object.entries(FLOOR_SOURCE).some(([key,value])=>src[key]!==value))
    throw new Error("original SWF/ActionScript provenance mismatch");
  if (payload.index_order!=="[row][column] (untransposed)")
    throw new Error("unexpected floor matrix index order");
  const spawn=[];
  for (let row=0;row<11;row++) for (let col=0;col<11;col++)
    if (floors["00"][row][col]===99) spawn.push([row,col]);
  if (spawn.length!==1 || spawn[0][0]!==9 || spawn[0][1]!==5)
    throw new Error("expected one Floor 00 spawn marker at [9,5]");
  return payload;
}
export function loadFloor00(payload) {
  validateFloorPayload(payload);
  return {
    floor_id:"00",
    grid:payload.floors["00"].map(row=>row.slice()),
    spawn:{row:9,col:5,tile:99},
    source:{...payload.source}
  };
}
