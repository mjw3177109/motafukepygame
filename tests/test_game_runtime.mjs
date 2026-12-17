import test from 'node:test';
import assert from 'node:assert/strict';
import { GameRuntime, InputBlockedError, SOURCE_PINS } from '../web/game_runtime.mjs';

function payload(target = 0) {
  const grid = Array.from({length: 11}, () => Array(11).fill(1));
  grid[9][5] = 99;
  grid[9][6] = target;
  return {schema_version: 1, source: {...SOURCE_PINS}, floors: {'00': grid}};
}
const stats = {hp: 1000, attack: 10, defense: 10};
const OPEN_GATE = {
  Now_key_flag: 1, Display_list: 0, Display_jump: 0, Display_text: 0,
};

test('JS runtime reset loads unique source-pinned spawn and explicit stats', () => {
  const game = new GameRuntime();
  const state = game.reset(payload(), stats);
  assert.deepEqual([state.row, state.col], [9, 5]);
  assert.equal(state.hp, 1000);
  assert.deepEqual(state.keys, {yellow: 0, blue: 0, red: 0});
});

test('JS runtime step returns event and exact changed-cell delta', () => {
  const game = new GameRuntime();
  game.reset(payload(), stats);
  const result = game.step(2, OPEN_GATE);
  assert.equal(result.event, 'move');
  assert.deepEqual([result.state.row, result.state.col], [9, 6]);
  assert.deepEqual(result.changed_cells, [{row: 9, col: 5, before: 99, after: 0}]);
  assert.equal(result.terminal, false);
});

test('JS runtime modal gate blocks each original blocker without state mutation', () => {
  const game = new GameRuntime();
  game.reset(payload(), stats);
  for (const [key, value] of [
    ['Now_key_flag', 0], ['Display_list', 1],
    ['Display_jump', 1], ['Display_text', 1],
  ]) {
    const flags = {...OPEN_GATE, [key]: value};
    const before = game.state;
    assert.throws(() => game.step(2, flags), InputBlockedError, key);
    assert.deepEqual(game.state, before, key);
  }
});

test('JS runtime rejects missing and malformed modal flags without mutation', () => {
  const game = new GameRuntime();
  game.reset(payload(), stats);
  for (const flags of [{}, null, {...OPEN_GATE, Display_text: true},
                       {...OPEN_GATE, Display_list: 0.5}]) {
    const before = game.state;
    assert.throws(() => game.step(2, flags), InputBlockedError);
    assert.deepEqual(game.state, before);
  }
});

test('JS runtime rejects unsupported tiles without state mutation', () => {
  const game = new GameRuntime();
  game.reset(payload(13), stats);
  const before = game.state;
  assert.throws(() => game.step(2, OPEN_GATE), /needs original event\/animation verification/);
  assert.deepEqual(game.state, before);
});

test('JS runtime rejects source drift, malformed stats and ambiguous spawn', () => {
  const game = new GameRuntime();
  const drift = payload(); drift.source.swf_sha256 = '0'.repeat(64);
  assert.throws(() => game.reset(drift, stats), /source pin mismatch/);
  assert.throws(() => game.reset(payload(), {hp: 1, attack: 2}), /hero_stats/);
  const duplicate = payload(); duplicate.floors['00'][0][0] = 99;
  assert.throws(() => game.reset(duplicate, stats), /exactly one/);
});

test('JS runtime requires reset and detaches returned state', () => {
  const game = new GameRuntime();
  assert.throws(() => game.step(2, OPEN_GATE), /reset must be called/);
  const state = game.reset(payload(), stats);
  state.grid[9][5] = 777;
  assert.equal(game.state.grid[9][5], 99);
});
