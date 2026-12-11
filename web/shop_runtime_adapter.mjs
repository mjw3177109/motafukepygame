/** Bridge audited shop transactions to the browser GameRuntime state shape. */
import { applyShopTransaction } from './shop_transactions.mjs';

export function applyShopToRuntimeState(runtimeState, frame, caseId) {
  const required = ['floor_id', 'grid', 'row', 'col', 'money', 'hp', 'attack', 'defense', 'keys'];
  if (!runtimeState || typeof runtimeState !== 'object' || Array.isArray(runtimeState) ||
      required.some(key => !Object.hasOwn(runtimeState, key))) {
    throw new TypeError('runtimeState is missing GameRuntime fields');
  }
  const result = applyShopTransaction({
    money: runtimeState.money,
    hp: runtimeState.hp,
    attack: runtimeState.attack,
    defense: runtimeState.defense,
    keys: structuredClone(runtimeState.keys),
  }, frame, caseId);
  return {
    state: {
      ...structuredClone(runtimeState),
      money: result.state.money,
      hp: result.state.hp,
      attack: result.state.attack,
      defense: result.state.defense,
      keys: structuredClone(result.state.keys),
    },
    event: result.event,
    transition: result.transition,
  };
}
