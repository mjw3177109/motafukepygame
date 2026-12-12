import test from 'node:test';
import assert from 'node:assert/strict';
import { GameRuntime, SOURCE_PINS } from '../web/game_runtime.mjs';

function payload(target = 0) {
  const grid = Array.from({length: 11}, () => Array(11).fill(1));
  grid[9][5] = 99;
  grid[9][6] = target;
  return {schema_version: 1, source: {...SOURCE_PINS}, floors: {'00': grid}};
}
const stats = {hp: 1000, attack: 10, defense: 10};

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
  const result = game.step(2);
  assert.equal(result.event, 'move');
  assert.deepEqual([result.state.row, result.state.col], [9, 6]);
  assert.deepEqual(result.changed_cells, [{row: 9, col: 5, before: 99, after: 0}]);
  assert.equal(result.terminal, false);
});

test('JS runtime rejects unsupported tiles without state mutation', () => {
  const game = new GameRuntime();
  game.reset(payload(13), stats);
  const before = game.state;
  assert.throws(() => game.step(2), /needs original event\/animation verification/);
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

test('JS runtime rejects hero stats that differ from original initialization', () => {
  const game = new GameRuntime();
  for (const altered of [
    {hp: 1200, attack: 10, defense: 10},
    {hp: 1000, attack: 11, defense: 10},
    {hp: 1000, attack: 10, defense: 11},
  ]) {
    assert.throws(
      () => game.reset(payload(), altered),
      /original Now_hp\/Now_gong\/Now_fang/
    );
  }
});

test('JS runtime requires reset and detaches returned state', () => {
  const game = new GameRuntime();
  assert.throws(() => game.step(2), /reset must be called/);
  const state = game.reset(payload(), stats);
  state.grid[9][5] = 777;
  assert.equal(game.state.grid[9][5], 99);
});

test('JS shop action uses source-initialized money and rejects caller seeding', () => {
  const game = new GameRuntime();
  const reset = game.reset(payload(), stats);
  assert.equal(reset.money, 0);
  const insufficient = game.applyShop(3, 1);
  assert.equal(insufficient.state.money, 0);
  assert.equal(insufficient.event.kind, 'insufficient_funds');
  assert.deepEqual(game.state, insufficient.state);
  const before = game.state;
  assert.throws(() => game.applyShop(3, 1, {money: 200}), /current runtime balance/);
  assert.deepEqual(game.state, before);
  const closed = game.applyShop(3, 4);
  assert.equal(closed.transition, 'gotoAndPlay:end');
  assert.equal(closed.state.money, 0);
});
