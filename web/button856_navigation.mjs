/** Cross-runtime counterpart of core/button856_navigation.py.
 * Derived from the pinned FFDec exports in tests/fixtures/original_button856_{up,down}.as.
 * This is a selector transition model only, not Flash runtime parity.
 */
function directionOf(value) {
  if (value !== "up" && value !== "down") throw new TypeError("direction must be 'up' or 'down'");
  return value;
}
function finiteNumber(value, label) {
  if (typeof value !== "number" || !Number.isFinite(value)) throw new TypeError(label + " must be finite numeric");
}
export function stepShopSelection(index, y, direction) {
  direction = directionOf(direction);
  if (!Number.isInteger(index) || index < 1 || index > 4) throw new RangeError("shop index must be an integer from 1 through 4");
  finiteNumber(y, "shop y");
  const moved = direction === "up" ? index > 1 : index < 4;
  const delta = moved ? (direction === "up" ? -1 : 1) : 0;
  const dy = moved ? (direction === "up" ? -30 : 30) : 0;
  return {index: index + delta, y: y + dy, sound: moved ? "music_10" : null, moved};
}
export function stepJumpSelection(index, x, y, moveX, direction) {
  direction = directionOf(direction);
  if (!Number.isInteger(index) || index < 1 || index > 20) throw new RangeError("jump index must be an integer from 1 through 20");
  finiteNumber(x, "jump x"); finiteNumber(y, "jump y"); finiteNumber(moveX, "moveX");
  let nextIndex, dx, dy;
  if (direction === "up") {
    nextIndex = index - 1;
    if (nextIndex === 0) { nextIndex = 20; dx = 2 * moveX; dy = 150; }
    else if (nextIndex === 7 || nextIndex === 14) { dx = -moveX; dy = 180; }
    else { dx = 0; dy = -30; }
  } else {
    nextIndex = index + 1;
    if (nextIndex === 21) { nextIndex = 1; dx = -2 * moveX; dy = -150; }
    else if (nextIndex === 8 || nextIndex === 15) { dx = moveX; dy = -180; }
    else { dx = 0; dy = 30; }
  }
  return {index: nextIndex, x: x + dx, y: y + dy, sound: "music_11", moved: true};
}
