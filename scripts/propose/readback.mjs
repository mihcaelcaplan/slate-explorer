// Runs the twist lane's command on the pitches and returns { id: { kind, twist, nearest } }. Until that command exists, null.
export async function readback(pitches, src) {
  if (src.standin) return null;
  throw new Error('write the call to the twist command in scripts/propose/readback.mjs');
}
