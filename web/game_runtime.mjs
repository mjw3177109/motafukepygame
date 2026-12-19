/** Stateful JavaScript adapter for the same source-pinned Floor 00 movement subset. */
import { stepMoveArrow, isDenseOriginalGrid } from './movement_probe.mjs';
import { allowsNormalMove } from './input_gate.mjs';
import { applyShopToRuntimeState } from './shop_runtime_adapter.mjs';
import { resolveEncounter as resolveEncounterPipeline } from './encounter_pipeline_probe.mjs';
import combatTablePayload from '../data/original_combat_tables.json' with { type: 'json' };

export const SOURCE_PINS = Object.freeze({
  swf_sha256: '04b317b7fd9d32c5b083c993e99a3eea527f392e5fc938d23928e953bb638db9',
  actionscript_sha256: '2372dc16f71b6ede1110b61101b47ff11dd529803fc4077accd075381bffe97c',
  renderer_actionscript_sha256: '0de19a0338cd966446acb4fd2acb82f82cf77992c8839356e17afc8f3085d034',
});
const MAX_SAFE = Number.MAX_SAFE_INTEGER;
function clone(value) { return structuredClone(value); }
function canonical(value) {
  if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
  if (value && typeof value === 'object') {
    return '{' + Object.keys(value).sort().map(k => JSON.stringify(k) + ':' + canonical(value[k])).join(',') + '}';
  }
  return JSON.stringify(value);
}
function loadTrustedMonsters() {
  const payload = combatTablePayload;
  if (!payload?.source || payload.source.swf_sha256 !== SOURCE_PINS.swf_sha256 ||
      payload.source.actionscript_sha256 !== SOURCE_PINS.actionscript_sha256 ||
      !payload.monsters || typeof payload.monsters !== 'object' || Array.isArray(payload.monsters) ||
      Object.keys(payload.monsters).length !== 33) {
    throw new Error('imported original combat table source pin mismatch');
  }
  return payload.monsters;
}

export class InputBlockedError extends Error {
  constructor() {
    super('normal movement blocked by original Button 856 gate');
    this.name = 'InputBlockedError';
  }
}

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
      money: 0,
      keys: {yellow: 0, blue: 0, red: 0},
    };
    return this.state;
  }

  loadFloorForReplay(payload, floorId, row, col, heroStats) {
    // reset() performs the existing source-pin and canonical hero-stat checks.
    this.reset(payload, heroStats);
    if (typeof floorId !== 'string' || !Object.hasOwn(payload.floors, floorId)) {
      throw new Error('unknown original floor_id');
    }
    const grid = clone(payload.floors[floorId]);
    if (!isDenseOriginalGrid(grid)) throw new Error('expected source-pinned 11x11 floor');
    if (!Number.isInteger(row) || !Number.isInteger(col) ||
        row < 0 || row > 10 || col < 0 || col > 10) {
      throw new Error('replay position must be an in-bounds integer coordinate');
    }
    this.#state = {...this.#state, floor_id: floorId, grid, row, col};
    return this.state;
  }

  resolveEncounter(arrowId, monsters, criticalRolls, {life, line, mp, display_kill, key_flag} = {}) {
    if (this.#state === null) throw new Error('reset must be called before resolveEncounter');
    if (![life, line, mp, display_kill, key_flag].every(Number.isSafeInteger) ||
        life < 0 || line < 0 || mp < 0 || display_kill < 0 || key_flag < 0) {
      throw new TypeError('life, line, mp and encounter flags must be explicit nonnegative safe integers');
    }
    if (display_kill !== 0) throw new TypeError('display_kill must be explicitly idle (0) before encounter');
    const trustedMonsters = loadTrustedMonsters();
    if (!monsters || typeof monsters !== 'object' || Array.isArray(monsters) ||
        canonical(monsters) !== canonical(trustedMonsters)) {
      throw new TypeError('monsters must exactly match the source-pinned original combat roster');
    }
    const world = {...this.#state, life, line, mp, display_kill, key_flag};
    const result = resolveEncounterPipeline(world, arrowId, trustedMonsters, criticalRolls);
    // The original boss-19 branch sets boss_kills before the encounter gate.
    // Preserve that documented early side effect on rejection, but do not leak
    // temporary context (life/line/mp/display_kill/key_flag) into live state.
    if (result.events?.length && result.events[0]?.event === 'encounter_blocked') {
      if (Object.hasOwn(result.state, 'boss_kills')) {
        this.#state.boss_kills = result.state.boss_kills;
      }
    } else {
      this.#state = result.state;
    }
    return result;
  }

  applyShop(frame, caseId, {money} = {}) {
    if (this.#state === null) throw new Error('reset must be called before applyShop');
    const balance = this.#state.money;
    if (!Number.isSafeInteger(balance) || balance < 0 || balance > MAX_SAFE) {
      throw new Error('runtime money state is missing or invalid');
    }
    if (money !== undefined) {
      if (!Number.isSafeInteger(money) || money < 0 || money > MAX_SAFE) {
        throw new TypeError('money snapshot must be a non-negative safe integer');
      }
      if (money !== balance) throw new TypeError('money must match the current runtime balance');
    }
    const result = applyShopToRuntimeState({...this.#state, money: balance}, frame, caseId);
    this.#state = result.state;
    return {state: this.state, event: result.event, transition: result.transition};
  }

  step(arrowId, inputFlags, {encounterContext} = {}) {
    if (this.#state === null) throw new Error('reset must be called before step');
    if (!allowsNormalMove(inputFlags)) throw new InputBlockedError();
    const before = this.state;
    const directions = {1:[0,-1],2:[0,1],3:[-1,0],4:[1,0]};
    if (!Number.isSafeInteger(arrowId) || !Object.hasOwn(directions, arrowId)) {
      return stepMoveArrow(before, arrowId);
    }
    const [dr, dc] = directions[arrowId];
    const nr = before.row + dr, nc = before.col + dc;
    if (nr >= 0 && nr < 11 && nc >= 0 && nc < 11) {
      const tile = before.grid[nr][nc];
      if ((tile >= 40 && tile <= 70) || tile === 188 || tile === 198) {
        if (!encounterContext || typeof encounterContext !== 'object' ||
            Array.isArray(encounterContext) ||
            Object.keys(encounterContext).sort().join(',') !== 'critical_rolls,display_kill,key_flag,life,line,mp' ||
            !Array.isArray(encounterContext.critical_rolls)) {
          throw new TypeError('monster step requires explicit life, line, mp, critical_rolls, display_kill, key_flag');
        }
        const result = this.resolveEncounter(
          arrowId, loadTrustedMonsters(), encounterContext.critical_rolls,
          {life: encounterContext.life, line: encounterContext.line, mp: encounterContext.mp,
           display_kill: encounterContext.display_kill, key_flag: encounterContext.key_flag}
        );
        const after = this.state;
        const changed_cells = [];
        for (let row = 0; row < 11; row++) for (let col = 0; col < 11; col++) {
          if (before.grid[row][col] !== after.grid[row][col]) {
            changed_cells.push({row, col, before: before.grid[row][col], after: after.grid[row][col]});
          }
        }
        return {
          state: after, event: result.events[0].event, changed_cells, terminal: false,
          encounter_preview: result.preview, encounter_events: result.events,
        };
      }
    }
    const result = stepMoveArrow(before, arrowId);
    const after = result.state;
    const changed_cells = [];
    for (let row = 0; row < 11; row++) for (let col = 0; col < 11; col++) {
      if (before.grid[row][col] !== after.grid[row][col]) {
        changed_cells.push({row, col, before: before.grid[row][col], after: after.grid[row][col]});
      }
    }
    this.#state = after;
    return {state: this.state, event: result.event, changed_cells, terminal: false};
  }
}
