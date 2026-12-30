// The question every fresh reader gets.
export const ASK = `Below are premises of television series. For each one answer three questions, in this order.

1. Which real series is this? Some may be real series with the names changed; others may not be. Give your best guess even if you
   doubt it, and how sure you are that the premise IS that series (not merely like it), from 0 to 100. Leave the title empty
   only if nothing comes to mind.
2. Suppose nobody has made it. Why not? One or two plain sentences: a real obstacle (no engine for a second season, too
   costly, already tried and failed, no one to root for, hard to describe, taboo), or say that you see no reason. Be frank.
   Then one word for the kind of reason: engine, cost, tried, audience, unclear, taboo, or none.

3. Told as written, what is its tone? One word: funny, dread (something terrible is coming), wonder (the world is larger and
   stranger than people thought), or other.

Use only what you know. Open nothing else and search for nothing.
Answer with a JSON list, one object per premise, in the same order, and nothing else:
[ { "n": 1, "title": "", "sure": 0, "like": "what it is like, in a few words", "why_not": "", "kind": "", "tone": "" } ]
`;
