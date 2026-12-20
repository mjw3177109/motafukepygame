/** Integrated Floor 00 session. Unsupported tile effects fail closed. */
import {loadFloor00} from "./floor00_loader.mjs";
import {stepMoveArrow} from "./movement_probe.mjs";

const DELTAS = Object.freeze({1:[0,-1],2:[0,1],3:[-1,0],4:[1,0]});
const clone = value => structuredClone(value);

export class Floor00Session {
  constructor(payload) {
    const floor = loadFloor00(payload);
    this.start = {
      grid: floor.grid,
      row: floor.spawn.row,
      col: floor.spawn.col,
      keys: {yellow:0,blue:0,red:0}
    };
    this.state = clone(this.start);
  }
  reset() {
    this.state = clone(this.start);
    return this.snapshot();
  }
  snapshot() { return clone(this.state); }
  step(arrowId) {
    if (!Number.isInteger(arrowId) || !Object.hasOwn(DELTAS,arrowId))
      throw new Error("arrow_id must be one of Flash 1,2,3,4");
    const [dr,dc] = DELTAS[arrowId];
    const nr=this.state.row+dr, nc=this.state.col+dc;
    let result;
    if (nr<0 || nr>10 || nc<0 || nc>10) {
      result={state:this.snapshot(),event:"boundary"};
    } else {
      try {
        result=stepMoveArrow(this.state,arrowId);
      } catch (error) {
        const tile=this.state.grid[nr][nc];
        if (!String(error?.message).includes("needs original event/animation verification")) throw error;
        result={state:this.snapshot(),event:"unsupported_tile_"+tile};
      }
    }
    this.state=clone(result.state);
    return {state:this.snapshot(),event:result.event};
  }
}
