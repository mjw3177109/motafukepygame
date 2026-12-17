/** Stateful JavaScript adapter for the same source-pinned Floor 00 movement subset. */
import { stepMoveArrow, isDenseOriginalGrid } from './movement_probe.mjs';
import { applyShopToRuntimeState } from './shop_runtime_adapter.mjs';
import { resolveEncounter as resolveEncounterPipeline } from './encounter_pipeline_probe.mjs';

export const SOURCE_PINS = Object.freeze({
  swf_sha256: '04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9',
  actionscript_sha256: '2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c',
  renderer_actionscript_sha256: '0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034',
});
const MAX_SAFE = Number.MAX_SAFE_INTEGER;
function clone(value) { return structuredClone(value); }

export class GameRuntime {
  #state = null;
  get state() {
    if (this.#state === null) throw new Error('reset must be called before reading state');
    return clone(this.#state);
  }
  reset(payload, heroStats) {
    if (!payload || typeof payload !== 'object' || Array.isArray(payload) ||
        !Number.isSafeInteger(payload.schema_version) || payload.schema_version !== 1) {
      throw new Error('invalid original floor schema version');
    }
    const source = payload.source;
    if (!source || typeof source !== 'object' ||
        Object.entries(SOURCE_PINS).some(([key, value]) => source[key] !== value)) {
      throw new Error('original SWF/ActionScript source pin mismatch');
    }
    if (!payload.floors || typeof payload.floors !== 'object' ||
        !Object.hasOwn(payload.floors, '00')) throw new Error('missing zero-padded original floor 00');
    if (!heroStats || typeof heroStats !== 'object' || Array.isArray(heroStats) ||
        Object.keys(heroStats).sort().join(',') !== 'attack,defense,hp' ||
        Object.values(heroStats).some(v => !Number.isSafeInteger(v))) {
      throw new Error('hero_stats must explicitly provide safe-integer hp, attack, defense');
    }
    if (heroStats.hp !== 1000 || heroStats.attack !== 10 || heroStats.defense !== 10) {
      throw new Error('hero_stats must match original Now_hp/Now_gong/Now_fang initialization');
    }
    const grid = clone(payload.floors['00']);
    if (!isDenseOriginalGrid(grid)) throw new Error('original floor must be an 11x11 safe-integer matrix');
    const starts = [];
    for (let row = 0; row < 11; row++) for (let col = 0; col < 11; col++) {
      if (grid[row][col] === 99) starts.push({row, col});
    }
    if (starts.length !== 1) throw new Error('initial redraw requires exactly one original tile 99');
    const {row, col} = starts[0];
    this.#state = {
      floor_id: '00', grid, row, col,
      hp: heroStats.hp, attack: heroStats.attack, defense: heroStats.defense,
      money: 0, keys: {yellow: 0, blue: 0, red: 0},
    };
    return this.state;
  }
  loadFloorForReplay(payload, floorId, row, col, heroStats) {
    this.reset(payload, heroStats);
    if (typeof floorId !== 'string' || !Object.hasOwn(payload.floors, floorId)) {
      throw new Error('unknown original floor_id');
    }
    const grid = clone(payload.floors[floorId]);
    if (!isDenseOriginalGrid(grid)) throw new Error('expected source-pinned 11x11 floor');
    if (!Number.isInteger(row) || !Number.isInteger(col) || row < 0 || row > 10 || col < 0 || col > 10) {
      throw new Error('replay position must be an in-bounds integer coordinate');
    }
    this.#state = {...this.#state, floor_id: floorId, grid, row, col};
    return this.state;
  }
  resolveEncounter(arrowId, monsters, criticalRolls, {life, line, mp, inputFlags} = {}) {
    if (this.#state === null) throw new Error('reset must be called before resolveEncounter');
    if (![life, line, mp].every(Number.isSafeInteger) || life < 0 || line < 0 || mp < 0) {
      throw new TypeError('life, line and mp must be explicit nonnegative safe integers');
    }
    const required = ['Now_key_flag', 'Display_list', 'Display_jump', 'Display_text', 'Display_kill'];
    if (!inputFlags || typeof inputFlags !== 'object' || Array.isArray(inputFlags) ||
        Object.keys(inputFlags).sort().join(',') !== [...required].sort().join(',') ||
        Object.values(inputFlags).some(v => !Number.isSafeInteger(v))) {
      throw new TypeError('inputFlags must provide the five original integer gate states');
    }
    if (inputFlags.Now_key_flag !== 1 || inputFlags.Display_list !== 0 ||
        inputFlags.Display_jump !== 0 || inputFlags.Display_text !== 0 ||
        inputFlags.Display_kill !== 0) {
      throw new Error('encounter blocked by original input/modal gate');
    }
    const world = {...this.#state, life, line, mp, display_kill: inputFlags.Display_kill};
    const result = resolveEncounterPipeline(world, arrowId, monsters, criticalRolls);
    this.#state = result.state;
    return result;
  }
  applyShop(frame, caseId, {money} = {}) {
    if (this.#state === null) throw new Error('reset must be called before applyShop');
    const balance = this.#state.money;
    if (!Number.isSafeInteger(balance) || balance < 0 || balance > MAX_SAFE) throw new Error('runtime money state is missing or invalid');
    if (money !== undefined) {
      if (!Number.isSafeInteger(money) || money < 0 || money > MAX_SAFE) throw new TypeError('money snapshot must be a non-negative safe integer');
      if (money !== balance) throw new TypeError('money must match the current runtime balance');
    }
    const result = applyShopToRuntimeState({...this.#state, money: balance}, frame, caseId);
    this.#state = result.state;
    return {state: this.state, event: result.event, transition: result.transition};
  }
  step(arrowId) {
    if (this.#state === null) throw new Error('reset must be called before step');
    const before = this.state, result = stepMoveArrow(before, arrowId), after = result.state;
    const changed_cells = [];
    for (let row = 0; row < 11; row++) for (let col = 0; col < 11; col++) {
      if (before.grid[row][col] !== after.grid[row][col]) changed_cells.push({row, col, before: before.grid[row][col], after: after.grid[row][col]});
    }
    this.#state = after;
    return {state: this.state, event: result.event, changed_cells, terminal: false};
  }
}
