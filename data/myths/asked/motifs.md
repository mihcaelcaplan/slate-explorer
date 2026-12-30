You are helping to build a comparative index of old stories. Below are families of stories that scholars have found in many traditions.
For each family you get the opening of the encyclopaedia pages about it, and numbered sentences from those pages in which one or more of the
stories we hold is named. The ids of the stories named stand in brackets after each sentence.

For each family write:
- "description": two plain sentences, at most 45 words together: what happens in such stories, and what they turn on. No names of gods, no
  jargon, no claim that all these stories have one origin. In your own words.
- "members": the ids of the stories that a numbered sentence itself says belong to this family or have this motif, each with the number of that
  sentence. Leave out stories that are only mentioned in passing, compared for some other reason, or named with doubt or denial. If an id is
  one of several stories from one page, choose only the ones the sentence is about; you see their titles in the list at the end.
Work only from the text. Do not add members you know of from elsewhere.

Write a JSON list to the file you were told to write, one object per family, in order:
[ { "family": "great-flood", "description": "", "members": [ { "id": "", "sentence": 12 } ] } ]

(pages and numbered sentences followed here; not kept in the repository)

Stories we hold that share a page: ...


---

Each numbered line is a sentence from an encyclopaedia page about one old story or motif (named in brackets at the start, with the ids of our
stories from that page), and after the sentence the ids of other stories we hold that it names.

Find the lines where the sentence itself says that two of our stories from DIFFERENT traditions are parallels: versions of one story, sharing a plot or a
motif, derived one from the other, or the same figure. For each, write:
- "a", "b": the two ids. If a page holds several of our stories, choose the one the sentence is about; leave the line out if you cannot tell.
- "sentence": the line number.
- "says": in at most 14 plain words of your own, what they share ("a man warned to build a boat before a flood").
- "how": "same story" (called versions, variants or derived), "shared motif" (one element or scene), or "same figure" (only the persons are compared).
Leave out lines that name two stories without comparing them, that deny the likeness, or that compare names, dates, paintings, books or places.
Work only from the sentences. Write a JSON list to the file you were told to write:
[ { "a": "", "b": "", "sentence": 3, "says": "", "how": "shared motif" } ]

(numbered sentences followed here)

Stories that share a page: ...
