You are writing records for a pool of myths and traditional stories. For each PAGE below you get text taken from a Wikipedia
article. Work only from that text: do not add anything you know from elsewhere, and leave out any part of a story the text does
not tell. Write everything in your own plain words; never copy a sentence, and never quote more than three words in a row.

Care. Many of these stories belong to living peoples and religions. Describe; do not judge, joke, modernise or call a belief false.
Where the text says a story is sacred, secret, restricted to certain people, or told only at certain times, say so in "care" in
one plain sentence, and leave the restricted detail out. If the text says the page's account is disputed or was made up by
outsiders, say that in "care" too. The NOTE on a page, where there is one, is the lane's own caution: follow it.

For each page decide first whether it tells a STORY: someone wants or does something and something comes of it. A page that only
describes a god, a creature, a book or a belief, with no events, is dropped: give "keep": false and a short "why". A page about a
real historical person is kept only for a legend the text tells about them. Pages marked "up to N stories" hold several: give one
record for each distinct story the text tells well enough (at most N), each with its own "story" name and a letter added to the id
(id-a, id-b). All other pages give exactly one record, with the id unchanged.

For a kept story write:
- "story": what the story is usually called, as the text has it.
- "people": the people, nation or religion whose story the text says it is (for example a named nation), or null.
- "period": when it was first written down or told, only if the text says so, in a few words; else null.
- "summary": 60 to 110 words. What happens, start to end, with the names.
- "pilot": the story turned into the opening situation of a television series, as five short plain sentences. Stay inside what
  the text tells; this is the same story seen as a set-up, not a new one, and it stays in its own world and time.
    "who": the main person or people and what they are to each other.
    "where": the place and kind of world.
    "wants": what they want.
    "obstacle": what stands in the way.
    "repeats": what could happen again and again, episode after episode, in this situation.
- "opening": 30 to 40 words, one or two sentences, the way an encyclopaedia would begin describing that series after the words
  "The series follows": start straight with the person ("Someone, a ..., who ..."). No title, no praise, no themes explained.
- "masked": the same "who", "where", "wants", "obstacle", "repeats" and "opening" again, word for word, except that every name of
  a person, god or creature becomes "someone", every named place "somewhere", every named people, nation, family or order
  "a group", and every other name or culture-specific word (a named object, a title, a word left in its own language, the name of a
  rite or a kind of spirit) becomes "something" or, better, two or three plain English words for what it is ("a river spirit",
  "a ruler"). A reader of the masked text must not be able to tell which story or which culture it is from any single word.
  Ordinary words stay: king, god, underworld, fox, spear, monastery are fine; samurai, orisha, pharaoh, Olympus are not.
- "labels": your own judgement, as labels only:
    "booker": one of: overcoming the monster; rags to riches; the quest; voyage and return; comedy; tragedy; rebirth; none of these.
    "thompson": one or two letters for the chapters of Thompson's motif index that the story's main motifs fall under: A mythological (creation, gods, how things came to be); B animals; C tabu; D magic; E the dead; F marvels; G ogres; H tests; J the wise and the foolish; K deceptions; L reversal of fortune; M ordaining the future; N chance and fate; P society; Q rewards and punishments; R captives and fugitives; S unnatural cruelty; T sex, love and marriage; U the nature of life; V religion; W traits of character; X humour.
    "journey": "yes", "partly" or "no": does it follow a departure, an ordeal in another world and a return?

Write a JSON list to the file you were told to write, one object per record, in page order, and nothing else in the file:
[ { "id": "", "keep": true, "story": "", "people": null, "period": null, "care": null, "summary": "",
    "pilot": { "who": "", "where": "", "wants": "", "obstacle": "", "repeats": "" }, "opening": "",
    "masked": { "who": "", "where": "", "wants": "", "obstacle": "", "repeats": "", "opening": "" },
    "labels": { "booker": "", "thompson": ["A"], "journey": "no" } },
  { "id": "", "keep": false, "why": "" } ]
Read the pages yourself; do not use a script to write the records.

(The pages followed here: the lead and story sections of each Wikipedia article, cut to about 700 words. They are not kept in the repository.)
