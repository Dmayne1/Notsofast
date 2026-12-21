# Autopilot: the weekly run

This game is meant to run for months with nobody touching it. Once a week a fresh session reads
this file and does the run below. Everything it needs is in this repository.

If a run cannot finish, the game is still fine: the calendar already plans three years of days
from the bank it has. A run that does nothing is always acceptable. A run that breaks a day
somebody has already played is never acceptable.

## Rules that are never broken

1. **A day that has been served never changes.** Not its questions, not its wording, not its
   answers. `SERVED` in `src/engine.js` and `src/served.json` only ever grow.
2. **Lock first.** `node src/freeze.js` is the first command of every run, before any edit.
3. **Never edit or delete an existing question family.** Its wording, numbers and order of random
   draws are what locked days are rebuilt from. To retire a question, add its kind to `RESTED`.
   To change its difficulty, change its number in `GRADE`. Adding a trap answer to `baits` is
   allowed only if the question text and answer stay identical for every seed (the tests check
   locked days; check a few hundred seeds yourself for the rest).
4. **Never change `SETV`, `EPOCH`, the seeds, or anything in `src/app.js` or `src/template.html`.**
   The weekly run changes questions only. Anything else waits for a person.
5. **Nothing is pushed unless `node src/test.js` ends with `ALL CHECKS PASSED`.** Never weaken,
   skip or delete a check to get there. If a check fails, the change is wrong: undo the change.
6. **No names.** No real person's name, and nothing about who made or owns the game, anywhere:
   not in questions, comments, commit messages or the log. Questions use roles (a farmer, a
   friend, a shop), never named people.
7. **At most three new questions a week**, and none is better than a weak one.
8. **Players never see small head counts** and the weekly run never changes how numbers are shown.

## The run, step by step

### 1. Lock (always)

```
node src/freeze.js
node src/test.js
```

`freeze.js` reads the engine from the last commit, which is what players are being served, and
locks every day up to three days from now. If it prints `STOP`, or the tests fail here, change
nothing, write what happened in the log, and end the run.

Commit this on its own (`Lock days through N`). If a later step goes wrong, go back to this
commit and ship it alone.

### 2. Read how the questions are doing (skip if there is no PostHog tool)

The project is on PostHog EU, project id 355691. Every answer is an event called
`question_answered` with `mode`, `kind`, `verdict` (`right`, `trap`, `wrong`, `time`) and `typed`
(the number given). Use daily answers only:

```sql
SELECT properties.kind AS kind, count() AS n,
       round(100 * countIf(properties.verdict = 'right') / count()) AS right_pct,
       round(100 * countIf(properties.verdict = 'trap')  / count()) AS trap_pct,
       round(100 * countIf(properties.verdict = 'wrong') / count()) AS wrong_pct,
       round(100 * countIf(properties.verdict = 'time')  / count()) AS time_pct
FROM events
WHERE event = 'question_answered' AND properties.mode = 'daily' AND timestamp > now() - INTERVAL 90 DAY
GROUP BY kind HAVING n >= 40 ORDER BY right_pct DESC
```

A kind with fewer than 40 answers is left alone. Until 4 December 2026 the game had one
three-minute clock for all three questions; since then each question has its own two minutes, so
`time` verdicts before that date say little.

The first question of a day (grade 2) should be got right by about 60% of players, the second
(grade 3) by about 45%, the third (grade 4) by about 30%. Act only on clear misses:

- Too easy, move down a grade: a grade 2 kind at 85% right or more goes to grade 1 (it leaves the
  daily three), grade 3 at 70% or more goes to 2, grade 4 at 55% or more goes to 3.
- Too hard, move up a grade: grade 2 at 30% right or less goes to 3, grade 3 at 18% or less goes
  to 4, grade 4 at 7% or less goes to 5 (it leaves the daily three).
- Confusing rather than tricky, rest it: `wrong` is half or more of all answers and `trap` is
  under 15%. People are not falling for the trap, they are lost. Add the kind to `RESTED` with
  the numbers as the reason.
- Too slow: `time` is 35% or more. Move it up a grade, or rest it if it is already grade 4.
- A missing trap: if one wrong number makes up 12% or more of a kind's answers, and it can be
  written as a formula of the question's own numbers, add it to that family's `baits` so those
  players are told "Not so fast" instead of "Wrong". Rule 3 applies.

No more than three grade changes and two rests in one run. Each daily grade must keep at least 16
ideas in play (the tests check).

### 3. Add up to three new questions

One each for grades 2, 3 and 4 if good ones can be found. Fewer is fine.

**The mix: puzzles, not sums.** Most of the bank is arithmetic in a story: counting, shapes, rates,
percentages. Since 21 December 2026 the weekly run adds the other kind. At least two of each week's
three new questions must be puzzles where the work is seeing or reasoning, not calculating, and all
three when good ones can be found. If only sums can be found that pass the bar, add at most one and
say so in the log. The kinds wanted:

- Logic: a few statements that pin the answer down (`honest`, `allbut`, `boxes`, `brothers`).
- Picture it: something that has to be seen in the head (`cogs`, `ladder`, `magnify`, `punch`).
- Read it carefully: the question says something other than what a quick ear hears (`midnight`,
  `till`, and the grade 1 openers in the `listen` and `picture` families).
- Sideways: an everyday scene where the obvious way of thinking about it is wrong (`horse`, `hat`).

They still give one typed number, and every line of the bar below still applies. A riddle whose
answer hangs on a pun, a double meaning or something the question hides is not wanted: it has two
defensible answers, and the cold check should drop it. Where the idea allows, vary the answer
across a kind's wordings (ask for the other side, change how many), so the kind cannot be learnt
by heart after one outing.

**The bar.** Every question must pass all of these:

- Short enough to say to a friend from memory. 190 characters at the very most; most are near 100.
- No real calculation. Once you see it, the sum is one easy step.
- One illusion: a single obvious answer that is wrong, and a click when you see why. A question
  that is merely hard, or merely a sum, is not a trick question.
- Fair: a minute of thinking can reach the answer. No trivia, no puns, no wordplay answers.
- One number as the answer, at most two decimals, and only one defensible answer. If a careful
  reader could argue for a second answer, drop it.
- A new idea, not an old idea in new clothes. Read `IDEA`, `GRADE` and the families in
  `src/engine.js` first. If it feels like something already there, it is.
- Calibration: the bat and ball (€1.10) is easy; "how many people for two to share a birth month"
  is tricky; "how many times does the digit 9 appear from 1 to 100" is hard.

**How to add one.** Put the family at the end of the families, under the "Added by the weekly
run" heading in `src/engine.js`, copying the shape of the ones there:

- `fam(id, level, function (r, turn) { ... })` returns `{ q, a, baits, why, v }`, with `pre` or
  `suf` for the unit. `id` is lower-case letters, and must not start with, or be the start of,
  any existing family id.
- Use `walk(r, turn, [...])` over at least three sets of numbers or stories, so each return of the
  question is worded differently.
- `baits` are the wrong answers people actually give. `why` is one or two plain sentences that
  make the click happen.
- `v` carries the raw numbers, with `v.t` naming a checker.
- Add its kind to `GRADE`. Add its idea to the right corner in `CORNER` if it belongs to one, and
  to `LOOKS` if it looks like an existing question on the surface.
- Add it to `FROM` with its first day: the first new kind on the day after the last locked day,
  the next two days later, the next two days after that. No day gets two brand-new questions.
- In `src/test.js`, add a checker under the same `v.t` to `verify`. It must reach the answer a
  different way from the generator: by counting, simulating or searching, never by the same formula.

**Then check each new question cold.** Give only the question text to a separate agent, or failing
that work it again yourself from the text alone, and solve it. If the answer differs, or the
wording can be read two ways, drop the question. Print every variant of each new kind and read
them all: grammar, plurals, units, and that `why` is true for every variant.

Ideas not yet in the bank, to start from (check each against the bar; do not take them on trust):
a list of three statements, "exactly one of these is false", "exactly two are false", "exactly three
are false", how many are true; three people where the first says the second is lying, the second
says the third is lying and the third says both the others are lying, how many tell the truth; an
odd number of cogs meshed in a ring, how many can turn; a clock seen in a mirror; the number
opposite 4 on a clock face; a stopped clock, how many times a day it is right. Two sums were weighed
and kept back for a week that needs one: you have 10 more sweets than a friend, how many must you
hand over to be level; how many seconds until the echo comes back from a cliff 340 m away. Weighed
and dropped, not to be brought back: the bookworm, two cars one hour before they meet, the circle
where 4 stands opposite 13, the coin that has landed heads five times. When these run out, find new
ones: classic logic, lateral-thinking and picture-it puzzles with a single number as the answer.

### 4. Test, build, ship

```
node src/test.js          # must end ALL CHECKS PASSED
node src/build.js         # rebuilds index.html
git add -A && git commit  # one line saying what changed; no names
git push origin main
git push origin main:gh-pages
```

If `python3 src/journeys.py` can run (it needs `python3 -m http.server 8765` running in the
repository folder, and a browser), run it too and ship only if nothing fails. If it cannot run,
that is fine for a questions-only change.

Then check the deploy went out:
`gh api "repos/Dmayne1/Notsofast/deployments?per_page=1"` and its `/statuses` should show success,
and https://playnotsofast.com should load.

### 5. Write the log

Add an entry at the top of `autopilot/LOG.md` (commit it with the rest): the date and day number,
what was locked, each new question with one example and its answer, each grade change or rest
with the numbers behind it, the test result, and anything that went wrong or was skipped.

## If something is wrong

- Tests fail and the cause is not obvious in a few minutes: `git checkout .`, keep only the lock
  commit from step 1, ship that, and log it.
- `freeze.js` says the live engine no longer matches a locked day: stop. Do not "fix" it by
  editing `served.json`. Log it and end the run.
- The site is down or the push is refused: log what was seen. Do not try to change DNS, hosting
  or account settings.
