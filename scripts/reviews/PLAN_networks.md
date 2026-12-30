# Who casts little-known ensembles? Plan, fixed before any network but Apple and HBO was built

Written 30 December 2026. Known when this was written: Apple 1 of 98 and HBO/HBO Max 13 of 97 (English, live action, from 2019).
Nothing about the casts of any other network had been looked at.

**Shows.** Apple and HBO/HBO Max from the rosters; Netflix, Amazon, Disney+, Hulu, Peacock, Paramount+, FX, AMC, BBC, Showtime and
Starz from `data/pool`. English, live action, not for children, first shown by that network, and made in the US, UK, Ireland,
Canada, Australia or New Zealand (or no country given). Up to 100 a network from 2019 on, drawn at random (seed 1) where there
are more, and separately up to 100 a network first released October 2015 to 2023 for the outcome question.

**Cast.** The same rules as `cast.py`, unchanged, up to eight billed leads.

**Measures.** (A) share of shows, among those with a shape, that are a `little-known ensemble`. (B) share with at least one lead at
30,000 or more readers a month. Both for every network, with 95% intervals. HBO and HBO Max are also shown apart.

**Part 1, tests.** Shuffle tests over shows, two-sided, Holm-corrected over the six:
1. streamers (Netflix, Amazon, Disney+, Hulu, Peacock, Paramount+; Apple left out) against older houses (FX, AMC, BBC, Showtime, Starz; HBO left out);
2. Apple against the other streamers; 3. HBO/HBO Max against the other older houses. Each for A and for B.
"It is Apple" needs test 2; "streamers against older houses" needs test 1.

**Part 2, test.** Shows first released October 2015 to 2023, not limited series. Outcome: a second season was made or ordered. Little-known
ensembles against casts with a well-known lead (B), compared only within the same network and the same two-year span,
weighted (Mantel-Haenszel), p by shuffling inside those cells. One test. The smallest difference it could have found is reported.

**Part 3.** Apple released nothing before November 2019, so its difference cannot be checked on 2015 to 2018. Test 2 is the check.

**Known weak spots.** Readers of English Wikipedia understate British performers, so BBC may look less known than it is at home.
Shows without a cast on their page drop out. A show counts for the network its page lists first.
