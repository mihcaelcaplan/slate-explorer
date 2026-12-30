// What each layer is and what "near" means on it, in one line; and what each picture is.
export const NAMES = { whole: 'the whole story', hook: 'the opening idea', genre: 'kind, place and tone', engine: 'what drives each episode', character_question: 'the main character’s question', theme: 'what it is about', story: 'drive, question and theme' };
// As short as the bar needs them.
export const SHORT = { whole: 'whole story', hook: 'opening', genre: 'kind and place', engine: 'drive', character_question: 'question', theme: 'theme', story: 'drive to theme' };
export const LAYERS = {
  whole: ['how it starts, its kind and tone, what drives it, the lead’s question and what it is about, all together.', 'alike as a whole; one part may still differ.'],
  hook: ['the event that sets the story going.', 'the stories begin alike.'],
  genre: ['what sort of show it is, where and when it plays, and its tone.', 'the same sort of show in the same sort of world.'],
  engine: ['the thing that keeps bringing new trouble, so that there is a next episode.', 'the stories run the same way, whatever they are about.'],
  character_question: ['who the lead is and what they have to settle.', 'the leads face the same inner problem.'],
  theme: ['what lies underneath, and what the show asks.', 'they ask the same thing, even in different worlds.'],
  story: ['what drives it, the lead’s question and the theme, without place or tone.', 'the same story could be told in another world.'],
};
const rough = share => (share ? ` The map holds ${share} of the differences, so it is a rough sketch; the lists of nearest shows are exact.` : ' The map is a rough sketch; the lists of nearest shows are exact.');
export const PICTURES = {
  '': share => `The biggest contrasts among all shows (PCA). The axes have names, so left and right mean something.${rough(share)}`,
  pca24: share => `The biggest contrasts among the 24 detailed shows, with all others laid on them (PCA of the 24).${rough(share)}`,
  umap: () => 'Neighbours stay together (UMAP). How far apart two groups lie, and which way, means nothing.',
};
// The texts that place a show on a layer.
export const PARTS = { whole: ['hook', 'theme'], story: ['engine', 'character_question', 'theme'] };
