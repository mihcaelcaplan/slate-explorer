// What each layer is and what "near" means on it, in one line; and what each picture is.
export const LAYERS = {
  whole: ['All five texts together: how it starts, its kind and tone, what keeps it going, the lead’s question, what it is about.', 'the shows are alike as a whole; any one part may still differ.'],
  hook: ['The event that sets the story going.', 'the stories begin alike.'],
  genre: ['Kind of show, place, time and tone.', 'the same sort of show in the same sort of world.'],
  engine: ['What makes the next episode happen: the thing that keeps bringing new trouble.', 'the stories run the same way, whatever they are about.'],
  character_question: ['Who the lead is and what they have to settle.', 'the leads face the same inner problem.'],
  theme: ['What the show is about underneath, and what it asks.', 'the shows ask the same thing, even in different worlds.'],
  story: ['What keeps it going, the lead’s question and the theme, without setting or tone.', 'the same story could be told in another world.'],
};
export const PICTURES = share => [
  ['PCA', 'lays the shows out along their biggest contrasts. Its axes can be named, so left and right mean something.'],
  ['PCA of the 24', 'uses the contrasts among the 24 detailed shows only, and puts all others on them.'],
  ['UMAP', 'keeps neighbours together. How far apart two groups lie, and which way, means nothing.'],
  ['Any picture', `is a flattening${share ? `: this one holds ${share} of the differences` : ''}. The lists of nearest shows and the links use all of them, so believe those before the dots.`],
];
// The texts that place a show on a layer.
export const PARTS = { whole: ['hook', 'theme'], story: ['engine', 'character_question', 'theme'] };
