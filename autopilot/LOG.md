# Weekly run log

Newest first.

## 21 December 2026 (day 36), later the same day: by request, puzzles in place of sums

- Asked for after the weekly run below: the questions all feel like the same type (sums in a story), so add puzzles that are not sums, and have the weekly run do the same from now on.
- Nothing locked changed. The lock still reaches day 39, and none of the morning's three new kinds had been used by a daily.
- Rested, on the day they were added: `flash` (lighthouses) and `parts` (paint mix). Both are sums. They stay in the bank and keep their grades; taking a kind out of `RESTED` brings it back.
- Kept: `honest`, grade 4, from day 44. It is a logic puzzle already.
- Added in their place:
  - `cogs`, grade 2, a picture-it puzzle, from day 40 (first used on day 40): "5 cogs sit in a row with their teeth meshed, so each one turns the next. You turn the first one clockwise. How many of the 5 turn clockwise?" Answer 3. The traps are 5 and 2. Other wordings ask how many turn anticlockwise, or use rollers.
  - `allbut`, grade 3, a logic puzzle, from day 42 (first used on day 42): "A family keeps only dogs, cats and fish. All but 2 of its pets are dogs, all but 2 are cats and all but 2 are fish. How many pets does it have?" Answer 3. The traps are 6 and 2. Other wordings give 6, 4 and 9.
  - Corners and looks: `cogs` sits in the shape corner, so a day does not carry two picture-it questions; `allbut` has no corner and no look.
- That still makes three new kinds in play this week: `cogs`, `allbut` and `honest`.
- Cold check: a separate solver, given only the text of all eight variants, reached every answer. A second reader flagged two `cogs` wordings ("joined" could mean a chain or a shared shaft, where every cog turns the same way) and called the rest clean. All four `cogs` wordings were tightened ("with their teeth meshed"; the rollers "side by side, each one's rim pressed tight against the next"), the numbers were spread so the answer is not 3 in three of four, and the pet shop became a family's pets. The changed wordings were checked cold again by fresh solvers: every answer the same, every wording called clean.
- `AUTOPILOT.md` changed, as asked: from now on at least two of each week's three new questions must be puzzles where the work is seeing or reasoning (logic, picture it, read it carefully, sideways), not calculating. The idea list was refilled with puzzles of that kind.
- Every existing family, this morning's three included, was compared with the live build, and all 39 locked days were rebuilt: no wording, answer, trap or grade changed.
- Tests: `node src/test.js` all passed (376,000 questions checked). `python3 src/journeys.py`: 215 checks, 0 failed.
- Deploy: pushed to `main` and `gh-pages`. GitHub reports the Pages deployment of this commit as a success, and `index.html` on gh-pages is the new build.
- Not done, and worth a person's yes or no: the grade 1 openers that are read-it-carefully puzzles (the sheep, the stamps, the cats in the corners, two fathers and two sons, months with 28 days) never reach the daily three. Moving some to grade 2 would put that kind in the first slot of the day at once. It was left alone because it changes grades without live numbers behind it.

## 21 December 2026 (day 36): weekly run

- Locked days 33 to 39 (`Lock days through 39`, committed on its own before anything else changed). Tests passed on the lock alone.
- Live numbers read from PostHog (daily answers, last 90 days): 169 answers in all, and the busiest kinds have 8. No kind has the 40 answers needed to act, so no grade changes, no rests and no new trap answers.
- New questions, one for each grade:
  - `flash`, grade 3, from day 40 (first used on day 40): "One lighthouse flashes every 6 seconds and another every 8 seconds. They flash together now. How many seconds until they next flash together?" Answer 24. The trap is 48.
  - `parts`, grade 2, from day 42 (first used on day 42): "A painter mixes 1 part blue paint with 4 parts yellow. What % of the mix is blue?" Answer 20%. The trap is 25%.
  - `honest`, grade 4, from day 44 (first used on day 44): "100 people are in a room. At least one is honest. Whichever two you pick, at least one of the pair is a liar. How many of the 100 are honest?" Answer 1. The traps are 50 and 99. Two of its four wordings ask for the other side (20 eggs, at least one bad, how many are good: 19), so the answer is not always 1.
  - Corners and looks: `flash` sits in the gaps corner beside `calendar`; `parts` sits in the percent corner and shares a look with `triple` and `share`, so two "what % of the mix" questions do not land in the same week; `honest` has no corner and no look.
- Cold check: a separate solver, given only the text of all twelve variants, reached every answer. A second reader looking for other readings called all twelve clean and offered one optional tightening, which was taken ("the dry mix" for the cement wording, to shut out the water in real mortar). The changed wording, with one wording of each of the other two kinds, was checked cold again by a fresh solver: every answer the same, every wording called clean.
- Every existing family was compared with the last commit over 106,800 questions, and all 39 locked days were rebuilt: no wording, answer, trap or grade changed.
- Tests: `node src/test.js` all passed (368,000 questions checked). `python3 src/journeys.py`: 215 checks, 0 failed.
- Weighed and left for another week: "you have 10 more sweets than a friend, how many must you give to be level" (answer 5; good, but its click, halving a difference, sits close to the bat and ball) and "how many seconds until you hear the echo from a cliff 340 m away" (answer 2; a clean there-and-back trap, perhaps too easy). Either could be the grade 2 question of a later run. Dropped for being old ideas in new clothes: first to two wins after winning the first game (the weekend rain again), tables pushed together in a row (the glued dice again), the perimeter of half a square (too near the notched garden).
- Deploy: pushed to `main` and `gh-pages`. GitHub reports the Pages deployment of this run's commit as a success, and `index.html` on gh-pages is the new build. https://playnotsofast.com answered a plain page fetch with the game's title and its scripts-off message, so the site is up; the fetch does not run scripts, so it could not show the new questions themselves.
- Housekeeping: as last week, the run had no tool for attaching the repository, but the session started in a fresh checkout of it with push access, level with `origin/main`, so the run went ahead from there.

## 14 December 2026 (day 29): weekly run

- Locked days 26 to 32 (`Lock days through 32`, committed on its own before anything else changed). Tests passed on the lock alone.
- Live numbers read from PostHog (daily answers, last 90 days): 148 answers in all, and the busiest kind has 8. No kind has the 40 answers needed to act, so no grade changes, no rests and no new trap answers.
- New questions, one for each grade:
  - `share`, grade 3, may appear from day 33 (the calendar first uses it on day 34, the day after `ferry` makes its own first appearance): "A drink is 10% juice. You pour in more juice until it contains 3 times as much juice as before. What % juice is it now?" Answer 25%. The trap is 30%.
  - `calendar`, grade 2, from day 35 (first used on day 35): "What is the most Mondays there can be in one year?" Answer 53. The trap is 52.
  - `drawtwo`, grade 4, from day 37 (first used on day 37): "A bag holds 2 red sweets and 2 green sweets. You take 2 without looking. The chance they are the same colour is 1 in what?" Answer 1 in 3. The trap is 1 in 2.
  - Corners and looks: `share` sits in the percent corner and shares a look with `triple`; `calendar` sits in the gaps corner and shares a look with `intervalsmonday`; `drawtwo` sits in the chance corner and shares a look with `coinsmatch`. The draw was written with sweets, marbles, cards and chocolates, not socks, to keep it clear of the sock drawer question.
- Cold check: a separate solver, given only the text of all twelve variants, reached every answer. A second reader looking for other readings called nine clean and flagged three `share` wordings ("4 times as many of them" could be read as four times as many as the others) and, softly, "match" for the cards. All four were tightened ("as before" in every `share` wording; "2 aces or 2 kings" for the cards) and the final twelve texts were checked cold again by a fresh solver: every answer the same, every wording called clean.
- Every existing family was compared with the last commit over 68,800 questions, and all 32 locked days were rebuilt: no wording, answer, trap or grade changed.
- Tests: `node src/test.js` all passed (356,000 questions checked). `python3 src/journeys.py`: 215 checks, 0 failed.
- Not from the idea list this week. The gambler's coin and the circle with 4 opposite 13 were weighed and left: for the coin, the obvious answer is the right one for most people, and the circle has no single wrong answer to fall for. The bookworm and the two cars stay out for the reasons given last week. The idea list is now used up; this week's three came from outside it.
- Deploy: pushed to `main` and `gh-pages`. GitHub reports the Pages deployment of this run's commit as a success, and `index.html` on gh-pages is the new build. The run could not open https://playnotsofast.com itself (no route to the site from where it runs), so that last look was skipped, as it was last week.
- Housekeeping: the run had no tool for attaching the repository, but the session already started in a fresh checkout of it with push access, level with `origin/main`, so the run went ahead from there.

## 7 December 2026 (day 22): weekly run

- Locked days 23 to 25 (`Lock days through 25`, committed on its own before anything else changed).
- Live numbers read from PostHog (daily answers, last 90 days): 131 answers in all, and the busiest kind has 8. No kind has the 40 answers needed to act, so no grade changes, no rests and no new trap answers.
- New questions, one for each grade:
  - `tenths`, grade 2, may appear from day 26 (the calendar first uses it on day 28): "What is 0.2 × 0.4?" Answer 0.08.
  - `overlap`, grade 4, from day 28 (first used on day 30): "In one town, 70% of homes have a dog and 60% of homes have a cat. What is the smallest % of homes that could have both?" Answer 30%.
  - `ferry`, grade 3, from day 30 (first used on day 33, kept a week clear of `toast`, which looks alike): "4 friends need to cross a river. Their rowing boat holds only 2 people. What is the fewest one-way crossings the boat has to make before all 4 are across?" Answer 5.
  - Corners and looks: `ferry` sits in the rate corner beside `toast` and shares a look with it; `overlap` sits in the gaps corner beside the either-or questions; `tenths` shares a look with `bidmas` and `divhalf` so two bare sums do not open days in the same week.
- Cold check: a separate solver, given only the text of all twelve variants, reached every answer. A second reader looking for other readings called `tenths` and `overlap` clean and raised one quibble on `ferry` (counting only the trips towards the far bank) and one on `overlap` (60% of what). Both wordings were tightened ("before all 4 are across", "60% of homes") and the final texts were checked cold again: all clean, all answers the same.
- Every existing family was compared with the last commit over 49,800 questions: no wording, answer, trap or grade changed.
- Tests: `node src/test.js` all passed (344,000 questions checked).
- `python3 src/journeys.py`: 215 checks, 1 failed, and it fails the same way on the build that was already live, so it is not from this run. Today's third question (day 22, locked) counts every number except the answer as its trap, and the check "each answer says which question, how hard, and how it went" types 987 and expects a plain wrong. The same will happen on any day whose third question is `untilaboy` or `triangle` (days 23, 46 and 49 are next). Run again with the browser's calendar moved on to day 28, the first day with a new question: 215 checks, 0 failed, including typing 0.08 on the keypad. Shipped on that evidence. `journeys.py` was left alone: fixing the check is a job for a person.
- Deploy: GitHub reports the Pages deployment of this run's commit as a success, and `index.html` on gh-pages is the new build. The run could not open https://playnotsofast.com itself (no route to the site from where it runs), so that last look was skipped.
- Afterwards, by hand: the browser check that failed above was corrected so it no longer depends on which question the day ends with (`src/journeys.py` only; nothing a player sees changed). 215 checks, 0 failed on day 22.
- Left for another week from the idea list: the bookworm (hangs on how books stand on a shelf), two cars one hour before they meet (no single wrong answer to fall for), the circle with 4 opposite 13, and the coin that has landed heads five times.

## 4 December 2026 (day 19): set up, and the first run by hand

- The clock changed from three minutes for all three questions to two minutes for each question.
- Locked days 19 to 22. The wording and answers of days 1 to 22 are now on file in `src/served.json`.
- New questions, one for each grade, each from day:
  - `horse`, grade 3, from day 23: "You buy a horse for €60, sell it for €70, buy it back for €80 and sell it again for €90. How much profit have you made?" Answer €20.
  - `toast`, grade 4, from day 25: "A pan holds 2 pancakes. Each side takes 1 minute to cook. What is the fewest minutes it takes to cook 3 pancakes on both sides?" Answer 3.
  - `midnight`, grade 2, from day 27: "It is raining in Dublin at midnight. What is the % chance of sunshine there exactly 72 hours later?" Answer 0.
- No grade changes or rests: this run did not read the live numbers.
- Tests: `node src/test.js` all passed (332,000 questions checked); `python3 src/journeys.py` 215 checks, 0 failed.
