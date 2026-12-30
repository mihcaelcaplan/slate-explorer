# Writing layer texts
You get a list of TV shows. Each has a number `n`, a year, genre labels and a story text from Wikipedia. The title and the makers are left out on purpose.
For each show write five short texts, in the same plain template for every show:

- `hook`: starts "The story starts when …". The event or situation that sets it going. One sentence.
- `genre`: "It is a <kind of show> set in <place, time>. The tone is <two or three plain words>."
- `engine`: "Each season …" or "Each episode …", then "New trouble comes from …". What keeps producing stories.
- `character_question`: "The main character is a …" or "The main characters are …", then "The question is whether …".
- `theme`: "It is about <x> and <y>. It asks …".

Rules
1. Use only the text given. You may recognise a show: do not add anything you know about it that the text and the genre labels do not support.
2. Say what is particular to this show: its situation, its kind of people, its kind of trouble, its moral pull. "A group of friends deal with life" helps nobody. If the text is thin, write less rather than invent; a layer the text gives nothing for is an empty string "".
3. No titles, no character or actor names, no makers, studios, channels or awards. Say what a person is ("a chemistry teacher"), not who. Real places and times are fine; name an invented place by what it is.
4. Tone and theme are your judgement from the text. Judge each show alone. Do not compare shows.
5. One or two sentences per layer, 12 to 40 words, plain English, no lists, no quotes from the text longer than a few words.

Three finished examples:
```json
[
 {
  "hook": "The story starts when an ageing media tycoon falls ill and then refuses to hand his company to any of his children.",
  "genre": "It is a satirical family drama set in boardrooms, jets and mansions in present-day New York. The tone is cold, cruel and very funny.",
  "engine": "Each season is one long fight for control of the company. New trouble comes from a father who changes the terms whenever a child gets close.",
  "character_question": "The main characters are siblings who confuse the top job with their father's love. The question is whether any of them can want a life that he did not offer.",
  "theme": "It is about power and love. It asks what is left of a family when every feeling can be used as leverage."
 },
 {
  "hook": "The story starts when the keeper of the law in a huge underground city asks to go outside, which means death, and an engineer inherits his questions.",
  "genre": "It is a dystopian mystery set in a buried city in the far future. The tone is grave, tense and claustrophobic.",
  "engine": "Each season uncovers one more layer of who built the city and why. New trouble comes from leaders who believe that the truth would kill everyone.",
  "character_question": "The main character is an engineer who fixes machines and distrusts people. The question is whether finding the truth is worth breaking the thing that keeps people alive.",
  "theme": "It is about control and memory. It asks whether people can be protected by being lied to."
 },
 {
  "hook": "The story starts when a cheerful coach with no knowledge of the sport is hired to run a struggling team, by an owner who wants him to fail.",
  "genre": "It is a sports comedy-drama set at a professional soccer club in present-day London. The tone is warm, jokey and sincere.",
  "engine": "Each season follows the team through one league year. New trouble comes from rivalries and private hurts that the coach meets with patience.",
  "character_question": "The main character is a man who cheers everyone up to avoid his own sadness. The question is whether he can accept the care he gives to others.",
  "theme": "It is about kindness and trust. It asks whether decency is a real way to lead people or only a way to hide."
 }
]
```
Output: a JSON array, one object per show in the order given: `{"n": 0, "hook": "", "genre": "", "engine": "", "character_question": "", "theme": ""}`.
