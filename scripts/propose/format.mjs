// The register of a Wikipedia premise, with the lengths of the real ones. Same wording as scripts/generate, so that
// proposals and the earlier round 0 can be compared.
const LENGTHS = [24, 28, 32, 35, 39, 43, 47, 51, 56, 62, 69, 78, 88, 100, 120, 145];
// Fewer pitches than lengths: spread over the whole range.
const some = n => LENGTHS.filter((_, i) => Math.floor(i * n / LENGTHS.length) !== Math.floor((i - 1) * n / LENGTHS.length) || !i).slice(0, n);
export const FORMAT = n => `Write each text the way a Wikipedia article writes the "Premise" section of a television series:
- one plain paragraph in the third person and present tense, about the story only;
- of about these lengths in words, one pitch for each, in any order: ${some(n).join(', ')}. Count them;
- flat and factual. Who the people are, where and when, what happens to them, what stands in the way. No praise, no
  selling, no themes explained, no question at the end;
- invented names for people, places and companies. Never use the name of a real person. No title, no studio, no channel,
  no actors, and nothing about seasons, episodes or production.

Every pitch must be a new show, not an existing one.`;
export const OUTPUT_LAYERS = (n, lineage, about) => `Answer with a JSON list of exactly ${n} objects, and nothing else:
[ { "text": "the premise paragraph",${lineage}
    "layers": { "hook": "", "genre": "", "engine": "", "character_question": "", "theme": "" } } ]
The layers are for people to read, a short phrase each: hook (what gets you in), genre, engine (what makes new trouble,
week after week), character_question (what is unsettled about the main person), theme.${about}`;
