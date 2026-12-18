/** Source-pinned normal keyboard gate from original Button 856 handlers. */
export const NORMAL_MOVE_FLAGS = Object.freeze([
  'Now_key_flag', 'Display_list', 'Display_jump', 'Display_text',
]);

export function allowsNormalMove(flags) {
  if (flags === null || typeof flags !== 'object' || Array.isArray(flags)) return false;
  for (const name of NORMAL_MOVE_FLAGS) {
    if (!Object.hasOwn(flags, name) || !Number.isSafeInteger(flags[name])) return false;
  }
  return flags.Now_key_flag === 1 &&
    flags.Display_list === 0 &&
    flags.Display_jump === 0 &&
    flags.Display_text === 0;
}
