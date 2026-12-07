# Weekly run log

Newest first.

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
