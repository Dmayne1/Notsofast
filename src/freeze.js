// Locks the calendar. Run this FIRST, before any change to the question bank:
//
//   node src/freeze.js
//
// It asks the engine that is live (the last commit, not the file being edited) what it serves on
// every day from No. 1 to a few days from now, and writes any day not yet locked into SERVED in
// engine.js. It also keeps src/served.json, the exact wording and answer of every locked day, so
// the tests can prove that no later change has altered a question somebody has already played.
// Nothing here ever rewrites a day that is already locked: both files only grow.
//
//   node src/freeze.js --check    changes nothing; exits 1 if the lock does not reach far enough
const fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process');
const AHEAD = 3;   // days past today to lock: covers every time zone, and leaves room for a slow week
const here = path.join(__dirname, 'engine.js'), snapFile = path.join(__dirname, 'served.json');
const checkOnly = process.argv.indexOf('--check') >= 0;

// The live engine: what players are being served right now.
let live;
try {
  const src = cp.execSync('git show HEAD:src/engine.js', { cwd: path.join(__dirname, '..'), encoding: 'utf8', maxBuffer: 1 << 26, stdio: ['ignore', 'pipe', 'ignore'] });
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'nsf-')), 'engine.js');
  fs.writeFileSync(tmp, src);
  live = require(tmp);
} catch (e) {
  console.log('warning: could not read the last commit, so the file on disk is treated as live');
  live = require(here);
}

const today = live.dayNumber(new Date()), until = today + AHEAD;
const snap = fs.existsSync(snapFile) ? JSON.parse(fs.readFileSync(snapFile, 'utf8')) : {};
const add = [], bad = [];
for (let d = 1; d <= until; d++) {
  const plan = live.planDay(d), said = live.buildDaily(d).map(function (q) { return [q.q, q.a]; });
  if (snap[d]) { if (JSON.stringify(snap[d]) !== JSON.stringify(said)) bad.push(d); }
  else snap[d] = said;
  if (!live.served[d]) add.push('    ' + d + ': ' + JSON.stringify(plan).replace(/"/g, "'").replace(/,/g, ', '));
}
if (bad.length) { console.log('STOP: the live engine no longer matches the locked wording of day ' + bad.join(', ') + '. Nothing was written.'); process.exit(1); }
if (checkOnly) {
  if (add.length) { console.log('the lock stops at day ' + (until - add.length) + '; it should reach day ' + until + '. Run node src/freeze.js'); process.exit(1); }
  console.log('locked through day ' + until + ' (today is day ' + today + ')'); process.exit(0);
}

let text = fs.readFileSync(here, 'utf8');
if (add.length) {
  const start = text.indexOf('  const SERVED = {'), end = text.indexOf('\n  };', start);
  if (start < 0 || end < 0) { console.log('STOP: could not find SERVED in engine.js'); process.exit(1); }
  text = text.slice(0, end) + ',\n' + add.join(',\n') + text.slice(end);
  fs.writeFileSync(here, text);
}
const keys = Object.keys(snap).map(Number).sort(function (a, b) { return a - b; });
fs.writeFileSync(snapFile, '{\n' + keys.map(function (d) { return '  "' + d + '": ' + JSON.stringify(snap[d]); }).join(',\n') + '\n}\n');
console.log('today is day ' + today + '. Locked through day ' + until + (add.length ? ' (' + add.length + ' new)' : ' (nothing new)') + '.');
