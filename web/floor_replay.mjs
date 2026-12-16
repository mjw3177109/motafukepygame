/** Clean-main Floor 22 replay slice; explicitly not a complete game runtime. */
export const SOURCE = Object.freeze({
  swf_sha256: "04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9",
  actionscript_sha256: "2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c",
  renderer_actionscript_sha256: "0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034"
});
const DELTAS = {1:[0,-1],2:[0,1],3:[-1,0],4:[1,0]};
const EXPECTED_FLOORS = Array.from({length:27},(_,n)=>String(n).padStart(2,"0"));
export function validatePayload(payload) {
  if(payload?.schema_version!==1 || !payload.floors || typeof payload.floors!=="object" || Array.isArray(payload.floors))
    throw new Error("unsupported original floor payload schema");
  const keys=Object.keys(payload.floors);
  if(keys.length!==EXPECTED_FLOORS.length || EXPECTED_FLOORS.some(id=>!Object.hasOwn(payload.floors,id)))
    throw new Error("expected original floors 00 through 26 exactly");
  for(const [id,grid] of Object.entries(payload.floors)) {
    if(!Array.isArray(grid)||grid.length!==11) throw new Error("floor "+id+" must contain 11 rows");
    if(grid.some(line=>!Array.isArray(line)||line.length!==11)) throw new Error("floor "+id+" must be an 11x11 grid");
    if(grid.some(line=>line.some(tile=>(!Number.isSafeInteger(tile) || tile < 0))) )
      throw new Error("floor "+id+" contains an invalid tile integer");
  }
  const source=payload.source;
  if(!source || Object.entries(SOURCE).some(([k,v])=>source[k]!==v))
    throw new Error("original SWF/ActionScript provenance mismatch");
  return payload;
}
export class FloorReplay {
  constructor(payload,floorId,row,col) {
    validatePayload(payload);
    if(typeof floorId!=="string" || !Object.hasOwn(payload.floors,floorId)) throw new Error("unknown original floor");
    const grid=structuredClone(payload.floors[floorId]);
    if(!Number.isInteger(row)||!Number.isInteger(col)||row<0||row>10||col<0||col>10) throw new Error("invalid replay coordinate");
    this.floorId=floorId; this.grid=grid; this.row=row; this.col=col; this.money=0;
  }
  step(arrowId) {
    if(!Number.isInteger(arrowId)||!Object.hasOwn(DELTAS,arrowId)) throw new Error("Flash arrow ID must be 1..4");
    const [dr,dc]=DELTAS[arrowId],nr=this.row+dr,nc=this.col+dc;
    if(nr<0||nr>10||nc<0||nc>10) return {event:"boundary",row:this.row,col:this.col,money:this.money};
    const tile=this.grid[nr][nc]; let event;
    if(tile===39) {
      if(this.money>Number.MAX_SAFE_INTEGER-300) throw new Error("money overflow");
      this.money+=300; this.grid[nr][nc]=0; event="pickup_money_300";
    } else if(tile===0) {
      if([0,99].includes(this.grid[this.row][this.col])) this.grid[this.row][this.col]=0;
      this.row=nr; this.col=nc; event="move";
    } else if(tile===1) event="wall";
    else throw new Error("unsupported tile "+tile+"; refusing to infer its Flash side effects");
    return {event,row:this.row,col:this.col,money:this.money};
  }
}
