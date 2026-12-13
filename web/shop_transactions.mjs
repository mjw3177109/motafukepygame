/** Source-derived transaction slices for audited Sprite 671 frames 2, 3 and 5.
 * This is not an AVM1 interpreter or a claim of Flash runtime parity.
 */
const clone = value => structuredClone(value);

function integer(value, name) {
  if (!Number.isSafeInteger(value)) throw new Error(`${name} must be a safe integer`);
}

function validateState(state) {
  if (!state || typeof state !== 'object' || Array.isArray(state) ||
      Object.keys(state).sort().join(',') !== 'attack,defense,hp,keys,money') {
    throw new Error('state must contain money, hp, attack, defense, keys');
  }
  const result = clone(state);
  for (const name of ['money', 'hp', 'attack', 'defense']) integer(result[name], name);
  if (!result.keys || typeof result.keys !== 'object' || Array.isArray(result.keys) ||
      Object.keys(result.keys).sort().join(',') !== 'blue,red,yellow') {
    throw new Error('keys must contain yellow, blue, red');
  }
  for (const name of ['yellow', 'blue', 'red']) integer(result.keys[name], `keys.${name}`);
  return result;
}

export function applyShopTransaction(state, frame, caseId) {
  const current = validateState(state);
  if (![2, 3, 5].includes(frame)) throw new Error('only audited shop frames 2, 3 and 5 are supported');
  if (![1, 2, 3, 4].includes(caseId)) throw new Error('case_id must be 1, 2, 3, or 4');

  const result = (kind, sound, transition = 'none') => ({
    state: clone(current),
    event: {kind, sound_id: sound, case_id: caseId},
    transition,
  });

  if (caseId === 4) {
    return result('shop_closed', 'music_07',
      frame === 5 ? 'gotoAndStop:end' : 'gotoAndPlay:end');
  }

  if (frame === 2 || frame === 3) {
    const price = frame === 2 ? 25 : 100;
    if (current.money < price) return result('insufficient_funds', 'music_09');
    current.money -= price;
    const bonus = frame === 2 ? 4 : 20;
    if (caseId === 1) current.hp += frame === 2 ? 800 : 4000;
    else if (caseId === 2) current.attack += bonus;
    else current.defense += bonus;
    validateState(current);
    return result('purchased', 'music_11');
  }

  const [keyName, reward] = [
    ['yellow', 7], ['blue', 35], ['red', 70],
  ][caseId - 1];
  if (current.keys[keyName] < 1) return result('insufficient_key', 'music_09');
  current.keys[keyName] -= 1;
  current.money += reward;
  validateState(current);
  return result('exchanged', 'music_11');
}
