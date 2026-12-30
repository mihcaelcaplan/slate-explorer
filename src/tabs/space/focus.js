// How strongly a dot shows, by its true rank among the pinned show's neighbours (nearest = 1), never by where it stands in the picture. Inside the radius: full.
// Then a step down and a curve, steep at first and flat further out, to a quiet floor that keeps the far cloud as a backdrop. By rank and not by distance,
// so that it looks the same around a show in a crowd and one on its own. focus: 0 (nearly even) to 1 (only the near ones).
export const START = .5;
export function falloff(rank, inside, focus = START) {
  const reach = 10 ** (3 - 1.7 * focus), floor = .28 - .22 * focus, out = new Float32Array(rank.length);
  for (let i = 0; i < rank.length; i++) { const far = rank[i] - inside; out[i] = far <= 0 ? 1 : floor + (.86 - floor) / (1 + far / reach) ** 1.1; } return out;
}
