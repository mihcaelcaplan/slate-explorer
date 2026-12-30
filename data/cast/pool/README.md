# Casts of a sample of pool shows, one file each (`<network>__<pool id>.json`)

Made by `scripts/reviews/networks.py` with the rules of `scripts/reviews/cast.py`. These files name real people: a proposer must not read them.
It reads `data/cast/networks.json`, which holds kinds and counts only.

Evidence for every lead, said once here to keep the files small:
- `named_before`, `calling`, `leads`: fact, from the performer's or the show's page in Wikipedia's dump of 1 December 2026.
- `before`: calculated, rows of the film and television lists dated before the premiere year.
- `views_before`: calculated, readers in one sampled hour of each month of the year that ends two months before the premiere, times 730.
- `kind`, `marks`, `fame`, `profile`: judged by the fixed rules in `cast.py`.
