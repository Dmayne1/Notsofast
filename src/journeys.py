"""Journey tests: what a real visitor can do to the game, and what must still work.

Run from the repo root, after `node src/build.js`:
    python3 -m http.server 8765 &        (serves index.html)
    python3 src/journeys.py [name ...]   (no names runs everything)

Needs Python Playwright with Chromium. Nothing here touches the live counters: every request
to the counter service is answered by this script.
"""
import asyncio, json, sys, re
from playwright.async_api import async_playwright

BASE = 'http://localhost:8765/'
KEY = 'nsf.v4'
TIKTOK = ('Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) '
          'Mobile/15E148 musical_ly_35.1.0 JsSdk/2.0 NetType/WIFI Channel/App Store ByteLocale/en Region/IE BytedanceWebview/d8a21c6')
RESULTS = []

# A clock the test can move: Date runs `__shift` milliseconds ahead of the real one.
CLOCK = """(() => { const R = Date, shift = () => { try { return Number(localStorage.getItem('__shift') || 0); } catch (e) { return 0; } };
  class D extends R { constructor(...a) { if (a.length === 0) super(R.now() + shift()); else super(...a); } static now() { return R.now() + shift(); } }
  window.Date = D; })();"""
NO_STORAGE = """(() => { const boom = () => { throw new DOMException('denied', 'SecurityError'); };
  Object.defineProperty(window, 'localStorage', { get: boom }); Object.defineProperty(window, 'sessionStorage', { get: boom }); })();"""
NO_SHARE = """(() => { try { Object.defineProperty(navigator, 'share', { value: undefined }); } catch (e) {}
  try { Object.defineProperty(navigator, 'clipboard', { value: { writeText: () => Promise.reject(new Error('no')) } }); } catch (e) {} })();"""


def check(name, ok, detail=''):
    detail = re.sub(r'\s+', ' ', str(detail))
    RESULTS.append((name, bool(ok), detail))
    print(('  ok   ' if ok else '  FAIL ') + name + ((' :: ' + str(detail)[:230]) if (detail and not ok) else ''))


class Site:
    """One browser profile with its own storage and a fake counter service."""
    def __init__(self, browser, w=390, h=760, mobile=True, ua=None, counters='ok', init=(), calm=True):
        self.browser, self.w, self.h, self.mobile, self.ua, self.counters, self.init, self.calm = browser, w, h, mobile, ua, counters, init, calm
        self.hits, self.errors = [], []
        self.values = []     # (pattern, value) pairs tried first against 'hit/…/key' or 'get/…/key'; 404 means the counter does not exist yet

    async def __aenter__(self):
        kw = dict(viewport={'width': self.w, 'height': self.h}, device_scale_factor=2, has_touch=self.mobile, is_mobile=self.mobile,
                  reduced_motion='reduce' if self.calm else 'no-preference')
        if self.ua: kw['user_agent'] = self.ua
        self.ctx = await self.browser.new_context(**kw)
        for s in self.init: await self.ctx.add_init_script(s)
        await self.ctx.route('**/abacus.jasoncameron.dev/**', self.counter)
        await self.ctx.route(re.compile(r'posthog\.com/'), lambda r: r.abort())   # tests never reach the real analytics service
        self.page = await self.tab()
        return self

    async def __aexit__(self, *a):
        await self.ctx.close()

    async def tab(self):
        p = await self.ctx.new_page()
        p.on('pageerror', lambda e: self.errors.append('pageerror: ' + str(e)))
        p.on('console', lambda m: self.errors.append('console: ' + m.text) if m.type == 'error' and 'Failed to load resource' not in m.text and 'net::' not in m.text else None)
        return p

    async def counter(self, route):
        url = route.request.url
        self.hits.append(url.split('.dev/')[1])
        mode = self.counters
        key = url.rsplit('/', 1)[1]
        for rx, v in self.values:
            if re.search(rx, self.hits[-1]):
                if v == 404: await route.fulfill(status=404, content_type='application/json', headers={'access-control-allow-origin': '*'}, body='{"error":"Key not found"}')
                else: await route.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body=json.dumps({'value': v}))
                return
        val = 500 if key.endswith('n') else 200 if key.endswith('r') else 250 if key.endswith('t') else 40
        ok = lambda: route.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body=json.dumps({'value': val}))
        if mode == 'ok': await ok()
        elif mode == 'down': await route.abort()
        elif mode == '429': await route.fulfill(status=429, headers={'access-control-allow-origin': '*'}, body='Too many requests')
        elif mode == 'junk': await route.fulfill(status=200, content_type='text/html', headers={'access-control-allow-origin': '*'}, body='<html>oops</html>')
        elif mode == 'huge': await route.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body='{"value":"1e99"}')
        elif mode == 'mixed':   # the answered count arrives, everything else is rate limited
            if key.endswith('n'): await ok()
            else: await route.fulfill(status=429, headers={'access-control-allow-origin': '*'}, body='Too many requests')
        elif mode == 'slow':
            await asyncio.sleep(9)
            try: await ok()
            except Exception: pass

    async def open(self, hash='', page=None):
        p = page or self.page
        await p.goto(BASE + hash)
        await p.wait_for_timeout(250)

    async def seed(self, data):
        """Put a saved game in storage (so the cold open is skipped) and reload."""
        await self.page.goto(BASE)
        await self.page.evaluate("([k, d]) => localStorage.setItem(k, typeof d === 'string' ? d : JSON.stringify(d))", [KEY, data])
        await self.page.reload(); await self.page.wait_for_timeout(250)

    async def returning(self):
        await self.seed({'sound': False, 'demo': 1, 'stats': {'played': 0, 'perfect': 0, 'streak': 0, 'best': 0, 'lastDay': 0, 'dist': [0, 0, 0, 0]}, 'daily': None, 'names': [], 'rival': None})


async def store(p):
    return await p.evaluate("k => { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }", KEY)

async def screen(p):
    return await p.evaluate("""() => { const v = document.getElementById('view'), s = v.querySelector('section');
      const t = id => { const e = document.getElementById(id); return e ? e.textContent : null; };
      return { cls: s ? s.className : '', text: v.innerText, clock: t('clock'), typed: t('val'), entry: !!v.querySelector('[data-act=enter], .deskrow'),
               result: !!v.querySelector('.result'), q: (v.querySelector('.plate-q .q') || {}).textContent || '', sheet: !document.getElementById('veil').hidden,
               sheetText: document.getElementById('veil').innerText, btns: [...v.querySelectorAll('button')].map(b => b.textContent) }; }""")

async def today_set(p):
    return await p.evaluate("() => { const E = window.BaitEngine; return E.buildDaily(E.dayNumber(new Date())).map(q => ({ a: q.a, baits: q.baits, q: q.q, why: q.why, shown: E.show(q, q.a), over: typeof q.baitAbove === 'number' })); }")

async def wrong_for(p, q):
    """A number that is neither the answer nor a trap."""
    return await p.evaluate("""q => { const E = window.BaitEngine, d = E.buildDaily(E.dayNumber(new Date())).concat([]);
      for (let v = 987; v < 1100; v++) if (Math.abs(v - q.a) > 50 && !q.baits.some(b => Math.abs(b - v) < 1)) return v; return 9999; }""", q)

async def live_answer(p):
    """The answer to the question on screen in endless mode, a party or a private round, worked out from the saved seeds."""
    return await p.evaluate("""k => { const E = window.BaitEngine, s = JSON.parse(localStorage.getItem(k)), g = s && s.live && s.live.game; if (!g) return null;
      if (g.mode === 'run') return E.makeKind(g.kind, g.seed + '-' + (g.n - 1), g.n - 1).a;
      if (g.mode === 'party') return E.buildParty(g.seed, g.count)[g.k].a;
      return E.buildTable(g.code, g.round)[g.st.idx].a; }""", KEY)

def keys_of(v):
    s = ('%f' % v).rstrip('0').rstrip('.') if isinstance(v, float) else str(v)
    return s

async def answer(p, v, wait=420):
    for ch in keys_of(v):
        await p.click('[data-act="key"][data-k="%s"]' % ch)
    await p.click('[data-act="enter"]')
    await p.wait_for_timeout(wait)

GO = 1150   # after a right answer the next thing arrives by itself: long enough to see it

async def press(p, act, wait=420):
    await p.click('[data-act="%s"]' % act)
    await p.wait_for_timeout(wait)

async def onward(p):
    """After a red light: press Next question if there is one. After the last question there is not: the result is already up."""
    if await p.query_selector('[data-act=next]'): await press(p, 'next')
    else: await p.wait_for_timeout(250)


async def play_day(s, how=('right', 'bait', 'wrong'), p=None):
    """From home (or the cold open's result), play today's three."""
    p = p or s.page
    qs = await today_set(p)
    await press(p, 'daily')
    for i, q in enumerate(qs):
        h = how[i]
        v = q['a'] if h == 'right' else (q['baits'][0] if h == 'bait' and q['baits'] else await wrong_for(p, q))
        await answer(p, v)
        if h == 'right': await p.wait_for_timeout(GO)     # green means go: nothing to press
        elif i < len(qs) - 1: await press(p, 'next')      # red means stop: read why, then move on
        else: await p.wait_for_timeout(250)               # the last one goes straight to the result, which shows its answer
    return qs


# ------------------------------------------------------------------ journeys

async def first_visit(b):
    print('first visit')
    async with Site(b) as s:
        await s.open()
        a = await screen(s.page)
        check('a brand-new visitor sees the goal and one Play button', 'home' in a['cls'] and 'three green lights' in a['text'].lower() and 'Two minutes each' in a['text'] and a['btns'][0] == 'Play', (a['text'][:120], a['btns']))
        lights = await s.page.evaluate("() => [...document.querySelectorAll('#view .lights .lt')].map(e => e.className)")
        check('three unlit lights are on the front page', len(lights) == 3 and all('off' in c for c in lights), lights)
        await s.page.reload(); await s.page.wait_for_timeout(250)
        check('refreshing before playing stays on the front page', 'home' in (await screen(s.page))['cls'])
        await press(s.page, 'daily')
        q = await screen(s.page)
        lights = await s.page.evaluate("() => [...document.querySelectorAll('#view .lights .lt')].map(e => e.className)")
        check('Play goes straight to question one with a big clock', q['entry'] and q['clock'] in ('2:00', '1:59'), q['clock'])
        g = await s.page.evaluate("""() => { const r = e => e.getBoundingClientRect(), hud = document.getElementById('hud'), L = r(hud.querySelector('.lights')), F = r(hud.querySelector('.fuse')), C = r(document.getElementById('clock')), S = r(document.getElementById('spark'));
          return { order: L.right <= F.left + 6 && F.right <= C.left + 2, joined: F.left - L.right, toClock: C.left - F.right, level: Math.abs((L.top + L.bottom) / 2 - (F.top + F.bottom) / 2), fuse: F.width, spark: S.left + S.width / 2 - F.left, words: !!document.querySelector('#view .cap') }; }""")
        check('a fuse runs from the clock into the lights, on one line, with no caption', g['order'] and g['joined'] <= 8 and g['toClock'] <= 20 and g['level'] <= 3 and g['fuse'] >= 60 and not g['words'], g)
        check('the spark starts at the clock end of the fuse', g['spark'] >= g['fuse'] * 0.9, g)
        check('the first light is live and the others are off', len(lights) == 3 and 'now' in lights[0] and 'off' in lights[1] and 'off' in lights[2], lights)
        size = await s.page.evaluate("() => parseFloat(getComputedStyle(document.getElementById('clock')).fontSize)")
        check('the clock is large', size >= 38, size)
        yellow = await s.page.evaluate("() => [...document.querySelectorAll('#view button')].filter(b => getComputedStyle(b).backgroundImage.includes('255, 228, 92')).map(b => b.textContent)")
        check('there is exactly one yellow button on the question', len(yellow) == 1, yellow)
        check('no errors on a first visit', not s.errors, s.errors)


async def refresh_daily(b):
    print('refreshing during the daily three')
    async with Site(b) as s:
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await s.page.click('[data-act="key"][data-k="7"]')
        await s.page.wait_for_timeout(2300)
        await s.page.reload(); await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('refresh mid-question puts you back on the question', a['entry'] and a['q'] == qs[0]['q'], a['cls'] + ' | ' + a['text'][:100])
        check('refresh does not refill the clock', a['clock'] is not None and '1:50' <= a['clock'] <= '1:58', a['clock'])
        check('refresh clears the half-typed answer', a['typed'] is not None and '7' not in a['typed'], a['typed'])
        await s.page.wait_for_timeout(1000)
        await answer(s.page, qs[0]['a'])
        await s.page.wait_for_timeout(GO)
        q2 = await screen(s.page)
        lights = await s.page.evaluate("() => [...document.querySelectorAll('#view .lights .lt')].map(e => e.className)")
        check('a right answer turns the light green and goes straight to question two', q2['entry'] and q2['q'] == qs[1]['q'] and 'green' in lights[0] and 'now' in lights[1], (q2['cls'], lights))
        check('question two starts with a full clock of its own', q2['clock'] in ('2:00', '1:59'), q2['clock'])
        await answer(s.page, qs[1]['baits'][0] if qs[1]['baits'] else await wrong_for(s.page, qs[1]))
        r = await screen(s.page)
        check('a wrong answer stops on the verdict', r['result'] and ('not so fast' in r['text'].lower() or 'wrong' in r['text'].lower()), r['text'][:160])
        hud = await s.page.evaluate("() => ({ cls: document.getElementById('hud').className, spark: getComputedStyle(document.getElementById('spark')).display, wide: innerWidth })")
        check('the clock stays on screen and shows it is stopped', 'stopped' in hud['cls'] and hud['spark'] == 'none' and r['clock'] is not None and r['clock'] >= '1:50', (hud, r['clock']))
        check('nothing widens the page', hud['wide'] == 390, hud['wide'])
        yellow = await s.page.evaluate("() => [...document.querySelectorAll('#view button')].filter(b => getComputedStyle(b).backgroundImage.includes('255, 228, 92')).map(b => b.textContent)")
        check('the only yellow button is Next question', yellow == ['Next question'], yellow)
        hits = len([h for h in s.hits if h.startswith('hit/')])
        await s.page.reload(); await s.page.wait_for_timeout(300)
        r2 = await screen(s.page)
        check('refresh on the verdict shows the verdict again', r2['result'] and r2['text'][:60] == r['text'][:60], r2['cls'] + ' | ' + r2['text'][:100])
        check('refresh does not count the answer twice', len([h for h in s.hits if h.startswith('hit/')]) == hits, (hits, len([h for h in s.hits if h.startswith('hit/')])))
        await s.page.wait_for_timeout(6000)
        await press(s.page, 'next')
        q3 = await screen(s.page)
        check('question three starts with a full clock, however long the answer was on screen', q3['entry'] and q3['q'] == qs[2]['q'] and q3['clock'] in ('2:00', '1:59'), (q2['clock'], q3['clock']))
        await answer(s.page, await wrong_for(s.page, qs[2]))
        await s.page.wait_for_timeout(300)
        e = await screen(s.page)
        check('a wrong third answer goes straight to the score, with nothing to press', 'end' in e['cls'] and '1 of 3' in e['text'] and not await s.page.query_selector('[data-act=next]'), e['text'][:160])
        check('and the score screen shows that last answer and why', 'The answer' in e['text'] and qs[2]['shown'] in e['text'] and qs[2]['why'][:40] in e['text'], e['text'][:200])
        await s.page.wait_for_timeout(700); e = await screen(s.page)
        check('the score shows the streak and a reason to come back, with nothing to press', '1-day streak' in e['text'] and 'Come back tomorrow to keep your streak' in e['text'] and 'Next three in' in e['text'], e['text'][:400])
        check('and how you did against everyone else today', 'You did better than 25% of players today' in e['text'] and '1 green' in e['text'] and 'you' in e['text'], e['text'][:400])
        check('one button shares the result and challenges a friend', 'Share your result' in ' '.join(e['btns']) and 'challenge a friend' in ' '.join(e['btns']), e['btns'])
        await s.page.reload(); await s.page.wait_for_timeout(400); e2 = await screen(s.page)
        check('coming back later shows the score without the last answer on top', 'end' in e2['cls'] and 'The answer' not in e2['text'] and '1-day streak' in e2['text'] and 'You did better than 25%' in e2['text'], e2['text'][:300])
        fits = await s.page.evaluate("() => document.scrollingElement.scrollHeight <= innerHeight + 1")
        check('the score is one complete screen, nothing to scroll', fits)
        st = await store(s.page)
        await s.page.reload(); await s.page.wait_for_timeout(300)
        h = await screen(s.page)
        check('refresh after finishing shows the score again, it is the home screen now', 'end' in h['cls'] and '1 of 3' in h['text'] and 'Next three in' in h['text'], h['text'][:160])
        await s.page.click('.wordmark'); await s.page.wait_for_timeout(450)
        h2 = await screen(s.page)
        st2 = await store(s.page)
        check('the logo keeps you on the finished day', 'end' in h2['cls'])
        check('the finished day is only counted once', st2['stats']['played'] == 1 and st['stats']['played'] == 1, st2['stats'])
        await press(s.page, 'answers')
        a3 = await screen(s.page)
        check('See the answers opens all three with their reasons', a3['sheet'] and all(q['q'] in a3['sheetText'] for q in qs), a3['sheetText'][:120])
        check('no errors across the daily three', not s.errors, s.errors)
    async with Site(b, calm=False) as s:   # with the real animations: refresh in the moment after a right answer
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await answer(s.page, qs[0]['a'], wait=500)
        await s.page.reload(); await s.page.wait_for_timeout(600)
        a = await screen(s.page)
        st = await store(s.page)
        check('refresh just after a right answer carries on to question two', a['entry'] and a['q'] == qs[1]['q'] and st['daily']['res'][0]['f'] == 'right', a['cls'] + ' | ' + a['text'][:120])
        check('no errors refreshing after a right answer', not s.errors, s.errors)
    async with Site(b, w=375, h=560) as s:   # a short phone: the finished day and a wrong answer must both sit on one screen
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await answer(s.page, await wrong_for(s.page, qs[0]))
        vis = await s.page.evaluate("() => { const r = document.querySelector('[data-act=next]').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }")
        check('on a short phone Next question is on screen without scrolling', vis)
        await press(s.page, 'next'); await answer(s.page, 987654); await press(s.page, 'next'); await answer(s.page, 987654); await onward(s.page)
        fits = await s.page.evaluate("() => document.scrollingElement.scrollHeight <= innerHeight + 1")
        check('on a short phone the score still fits one screen', fits, await s.page.evaluate("() => [document.scrollingElement.scrollHeight, innerHeight]"))
    async with Site(b, w=320, h=480) as s:
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await answer(s.page, await wrong_for(s.page, qs[0]))
        vis = await s.page.evaluate("() => { const r = document.querySelector('[data-act=next]').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }")
        check('on a very small phone Next question is still on screen', vis)


async def out_of_fuel(b):
    print('running out of time while away')
    async with Site(b, init=(CLOCK,)) as s:
        await s.returning()
        await press(s.page, 'daily')
        await s.page.evaluate("localStorage.setItem('__shift', String(10 * 60 * 1000))")   # ten minutes pass
        await s.page.reload(); await s.page.wait_for_timeout(600)
        a = await screen(s.page)
        check('coming back late shows out of time on that question only', a['result'] and 'end' not in a['cls'] and 'out of time' in a['text'].lower() and 'The answer' in a['text'] and 'NaN' not in a['text'], a['text'][:200])
        lights = await s.page.evaluate("() => [...document.querySelectorAll('#view .lights .lt')].map(e => e.className)")
        check('only that light is red, the other two are still to play for', len(lights) == 3 and 'red' in lights[0] and 'off' in lights[1] and 'off' in lights[2], lights)
        await press(s.page, 'next')
        q2 = await screen(s.page)
        check('the next question arrives with a full two minutes', q2['entry'] and q2['clock'] in ('2:00', '1:59'), (q2['cls'], q2['clock']))
        await s.page.evaluate("localStorage.setItem('__shift', String(20 * 60 * 1000))")
        await s.page.reload(); await s.page.wait_for_timeout(600)
        await press(s.page, 'next')
        q3 = await screen(s.page)
        check('and so does the third', q3['entry'] and q3['clock'] in ('2:00', '1:59'), (q3['cls'], q3['clock']))
        await s.page.evaluate("localStorage.setItem('__shift', String(30 * 60 * 1000))")
        await s.page.reload(); await s.page.wait_for_timeout(600)
        e = await screen(s.page)
        check('running out on all three ends the day at 0 of 3', 'end' in e['cls'] and '0 of 3' in e['text'] and 'in 6:00' in e['text'], e['text'][:160])
        await press(s.page, 'answers')
        a3 = await screen(s.page)
        check('each one is marked out of time, none as not reached', a3['sheetText'].count('out of time') == 3 and 'not reached' not in a3['sheetText'], a3['sheetText'][:200])
        check('no errors', not s.errors, s.errors)


async def last_seconds(b):
    print('the last seconds of the clock')
    async with Site(b, calm=False) as s:
        await s.returning()
        await press(s.page, 'daily')
        await s.page.evaluate("k => { const d = JSON.parse(localStorage.getItem(k)); d.daily.qStart = Date.now() - 110000; localStorage.setItem(k, JSON.stringify(d)); }", KEY)
        await s.page.reload(); await s.page.wait_for_timeout(500)
        w = await s.page.evaluate("""() => { const hud = document.getElementById('hud'), F = hud.querySelector('.fuse').getBoundingClientRect(), S = document.getElementById('spark').getBoundingClientRect();
          return { cls: hud.className, anim: [...hud.querySelectorAll('.lt')].map(e => getComputedStyle(e).animationName), spark: (S.left + S.width / 2 - F.left) / F.width, clock: document.getElementById('clock').textContent }; }""")
        check('with seconds left the spark is nearly at the lights', 'low' in w['cls'] and w['spark'] < 0.1 and w['clock'] <= '0:10', w)
        check('and only the light being played for flashes red', w['anim'] == ['warnnow', 'none', 'none'], w['anim'])
        await s.page.wait_for_timeout(10500)
        a = await screen(s.page)
        lights = await s.page.evaluate("() => [...document.querySelectorAll('#view .lights .lt')].map(e => e.className)")
        check('when it gets there, that light turns red and the answer is shown', a['result'] and 'end' not in a['cls'] and 'red' in lights[0] and 'off' in lights[1] and 'off' in lights[2] and 'out of time' in a['text'].lower(), (lights, a['text'][:60]))
        await press(s.page, 'next')
        q2 = await screen(s.page)
        check('and the next question gets its own two minutes', q2['entry'] and q2['clock'] in ('2:00', '1:59'), (q2['cls'], q2['clock']))
        check('no errors in the last seconds', not s.errors, s.errors)


async def two_tabs(b):
    print('two tabs at once')
    async with Site(b) as s:
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')                      # tab A is on question one
        t2 = await s.tab()
        await s.open(page=t2)
        a = await screen(t2)
        if 'home' in a['cls']: await press(t2, 'daily')
        await answer(t2, await wrong_for(t2, qs[0]))      # tab B answers wrong
        await s.page.wait_for_timeout(300)
        r = await screen(s.page)
        st = await store(s.page)
        check('the first tab shows the answer given in the second', r['result'] and not r['entry'] and 'correct' not in r['text'].lower() and st['daily']['res'][0]['f'] == 'wrong', (r['cls'], r['text'][:80]))
        check('the answer is counted once', len([h for h in s.hits if h.startswith('hit/') and h.endswith('q1n')]) == 1)
    async with Site(b) as s:                              # the same, when this tab never hears about the other one
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await s.page.evaluate("""k => { const d = JSON.parse(localStorage.getItem(k)); d.daily.res = [{ t: '987', f: 'wrong', secs: 3, m: 0 }]; localStorage.setItem(k, JSON.stringify(d)); }""", KEY)
        await answer(s.page, qs[0]['a'])
        r = await screen(s.page)
        st = await store(s.page)
        check('a second tab cannot buy a second guess', st['daily']['res'][0]['f'] == 'wrong' and 'correct' not in r['text'].lower() and r['result'], (st['daily']['res'][0], r['text'][:80]))
        check('and the second try is not counted', not [h for h in s.hits if h.startswith('hit/')], s.hits)
        # an idle front page in another tab catches up
        t3 = await s.tab(); await s.open(page=t3)
        check('no errors with two tabs', not s.errors, s.errors)
    async with Site(b) as s:
        await s.returning()
        t2 = await s.tab(); await s.open(page=t2)         # both tabs idle on the front page
        await play_day(s, p=t2)
        await s.page.bring_to_front(); await s.page.wait_for_timeout(400)
        h = await screen(s.page)
        check('an idle tab notices the day was finished elsewhere', 'end' in h['cls'] and 'of 3' in h['text'], h['text'][:160])
        check('no errors', not s.errors, s.errors)


async def no_storage(b):
    print('storage switched off or corrupt')
    async with Site(b, init=(NO_STORAGE,)) as s:
        await s.open()
        a = await screen(s.page)
        check('the game opens with storage blocked', 'home' in a['cls'], a['text'][:100])
        qs = await play_day(s)
        e = await screen(s.page)
        check('a whole day can be played with storage blocked', 'end' in e['cls'], e['text'][:120])
        check('no errors with storage blocked', not s.errors, s.errors)
    day = None
    bad = {
        'not json': 'garbage{{',
        'empty object': {},
        'null': 'null',
        'array': '[1,2,3]',
        'stats wrong shape': {'stats': {'dist': 'x'}, 'demo': 1},
        'finished day with no answers': lambda d: {'demo': 1, 'stats': {'played': 1, 'perfect': 0, 'streak': 1, 'best': 1, 'lastDay': d, 'dist': [0, 1, 0, 0]}, 'daily': {'v': 'v10', 'day': d, 'idx': 2, 'res': [], 'done': True}},
        'answers are junk': lambda d: {'demo': 1, 'stats': {'played': 0, 'perfect': 0, 'streak': 0, 'best': 0, 'lastDay': 0, 'dist': [0, 0, 0, 0]}, 'daily': {'v': 'v10', 'day': d, 'idx': 9, 'res': 'x', 'qStart': 'y', 'done': False}},
        'answer with unknown verdict': lambda d: {'demo': 1, 'stats': {'played': 0, 'perfect': 0, 'streak': 0, 'best': 0, 'lastDay': 0, 'dist': [0, 0, 0, 0]}, 'daily': {'v': 'v10', 'day': d, 'idx': 0, 'res': [{'f': 'zzz', 't': '<b>', 'secs': 'a', 'm': 'q'}], 'qStart': 0, 'done': False}},
        'hostile friend and names': {'demo': 1, 'stats': {'played': 0, 'perfect': 0, 'streak': 0, 'best': 0, 'lastDay': 0, 'dist': [0, 0, 0, 0]}, 'rival': {'key': 'tAB-1', 'code': '<img src=x onerror=alert(1)>', 'round': 'x', 'n': 9, 's': '<i>'}, 'names': 'bob', 'seen': 7, 'live': 'x'},
        'stats are strings': {'demo': 1, 'stats': {'played': 'lots', 'perfect': None, 'streak': -4, 'best': {}, 'lastDay': 'x', 'dist': [0, 'a', None], 'far': 99999, 'metres': 'm'}},
        'broken live game': lambda d: {'demo': 1, 'stats': {'played': 0, 'perfect': 0, 'streak': 0, 'best': 0, 'lastDay': 0, 'dist': [0, 0, 0, 0]}, 'live': {'v': 'v10', 'at': 9e15, 'game': {'mode': 'party', 'players': 'x', 'set': [], 'k': 4}}},
    }
    for name, data in bad.items():
        async with Site(b) as s:
            await s.page.goto(BASE)
            d = await s.page.evaluate("() => window.BaitEngine.dayNumber(new Date())")
            await s.seed(data(d) if callable(data) else data)
            a = await screen(s.page)
            alive = ('home' in a['cls'] or a['entry'] or a['result'] or 'end' in a['cls']) and 'NaN' not in a['text'] and 'undefined' not in a['text']
            ok2 = True
            if alive:
                try:
                    if 'home' in a['cls']: await press(s.page, 'daily')
                    c = await screen(s.page)
                    ok2 = (c['entry'] or c['result'] or 'end' in c['cls']) and 'NaN' not in c['text'] and 'undefined' not in c['text']
                    await press(s.page, 'stats'); c2 = await screen(s.page)
                    ok2 = ok2 and 'NaN' not in c2['sheetText'] and 'undefined' not in c2['sheetText']
                except Exception as ex:
                    ok2 = False; s.errors.append(str(ex)[:200])
            check('survives saved data that is ' + name, alive and ok2 and not s.errors, (a['cls'], a['text'][:80], s.errors))


async def counters(b):
    print('the counter service misbehaving')
    for mode in ('down', '429', 'junk', 'huge', 'mixed', 'slow'):
        async with Site(b, counters=mode) as s:
            await s.returning()
            h = await screen(s.page)
            await play_day(s, how=('right', 'right', 'bait'))
            e = await screen(s.page)
            await s.page.wait_for_timeout(600)
            e = await screen(s.page)
            text = h['text'] + ' ' + e['text']
            lies = re.search(r'\b0% |NaN|Infinity|undefined|e\+\d', text)
            check('counters ' + mode + ': the day still plays', 'end' in e['cls'] and not s.errors, (e['cls'], s.errors))
            check('counters ' + mode + ': nothing false is shown', not lies, lies and text[max(0, lies.start() - 60):lies.end() + 40])
    async with Site(b, counters='429') as s:      # a whole class behind one address: stop asking once refused
        await s.returning()
        await play_day(s)
        n = len(s.hits)
        check('after a refusal the game stops hammering the service', n <= 12, n)
    async with Site(b, counters='ok') as s:
        await s.returning()
        for i in range(4):
            await press(s.page, 'help'); await press(s.page, 'close'); await s.page.reload(); await s.page.wait_for_timeout(200)
        n = len([h for h in s.hits if h.startswith('get/')])
        check('reloading the front page does not re-read the field every time', n <= 18, n)
        await play_day(s, how=('right', 'bait', 'wrong'))
        e = await screen(s.page)
        check('with counters up, the crowd lines appear', 'players' in e['text'], e['text'][:200])


async def placing(b):
    print('where a finished game places among the day')
    DAY = 24 * 3600 * 1000
    FIELD = [(r'g3$', 5), (r'g2$', 10), (r'g1$', 6), (r'g0$', 3)]                 # 24 players today, this one included
    async def finish(s, how, shift=2 * DAY, slow=0):
        await s.returning()
        await s.page.evaluate("d => localStorage.setItem('__shift', String(d))", shift)
        await s.page.reload(); await s.page.wait_for_timeout(250)
        if slow:                                                               # sit on the first question so the total lands in a later five seconds
            qs = await today_set(s.page)
            await press(s.page, 'daily'); await s.page.wait_for_timeout(slow)
            for i, q in enumerate(qs):
                await answer(s.page, q['a'] if how[i] == 'right' else await wrong_for(s.page, q))
                if how[i] == 'right': await s.page.wait_for_timeout(GO)
                elif i < 2: await press(s.page, 'next')
        else: await play_day(s, how=how)
        for _ in range(40):                                                    # the placing waits for room under the service's rate limit
            if shift < 0 or any(re.search(r'g\dc\d', h) for h in s.hits): break
            await s.page.wait_for_timeout(400)
        await s.page.wait_for_timeout(700)
        return await s.page.evaluate("() => ({ line: (document.getElementById('standing') || {}).innerText || '', rows: [...document.querySelectorAll('#dist .drow')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()), me: (document.querySelector('#dist .drow.me') || {}).innerText || '', over: document.scrollingElement.scrollHeight - innerHeight })")
    async with Site(b, init=(CLOCK,)) as s:               # three greens, and nobody with three was quicker
        s.values = FIELD + [(r'^get/.*c\d(f\d)?$', 404), (r'^hit/.*c\d(f\d)?$', 1)]
        e = await finish(s, ('right', 'right', 'right'))
        check('the fastest three greens of the day is told so', 'Fastest three greens so far today' in e['line'] and 'better than every other player' in e['line'] and '23' not in e['line'], e['line'])
        check('the day is drawn as four rows with the player’s own lit', len(e['rows']) == 4 and '3 greens' in e['me'] and 'you' in e['me'] and '21%' in e['me'], (e['rows'], e['me']))
        bands = [h for h in s.hits if re.search(r'g3c\d', h)]
        check('a finish adds itself to one wide and one narrow time band', sorted(h.split('/')[0] for h in bands).count('hit') == 2 and all('g3c' in h for h in bands), bands)
        await s.page.reload(); await s.page.wait_for_timeout(300)
        again = await s.page.evaluate("() => (document.getElementById('standing') || {}).innerText || ''")
        n = len(s.hits); await s.page.reload(); await s.page.wait_for_timeout(300)
        check('the placing survives a reload without asking again', 'Fastest three greens' in again and len([h for h in s.hits[n:] if 'g3c' in h]) == 0, again)
        check('no errors placing first', not s.errors, s.errors)
    async with Site(b, init=(CLOCK,)) as s:               # the only one with all three
        s.values = [(r'g3$', 1), (r'g2$', 10), (r'g1$', 6), (r'g0$', 3), (r'^get/.*c\d(f\d)?$', 404), (r'^hit/.*c\d(f\d)?$', 1)]
        e = await finish(s, ('right', 'right', 'right'))
        check('the only player with all three is told so', 'The only one with all three so far today' in e['line'] and 'every other player' in e['line'] and '19' not in e['line'], e['line'])
    async with Site(b, init=(CLOCK,)) as s:               # two greens, with five on three greens and three quicker on two, one level
        s.values = FIELD + [(r'^get/.*g2c0f0$', 3), (r'^hit/.*g2c0f1$', 2), (r'^hit/.*g2c0$', 9), (r'^get/.*c\d(f\d)?$', 404), (r'^hit/.*c\d(f\d)?$', 1)]
        e = await finish(s, ('right', 'right', 'wrong'), slow=5600)
        check('a middling result: fewer greens are beaten, and so are slower times on the same greens', e['line'].strip() == 'You did better than 60% of players today.', (e['line'], [h for h in s.hits if 'g2c' in h]))
        check('its own row is the two-greens one', '2 greens' in e['me'] and '42%' in e['me'], e['me'])
    async with Site(b, init=(CLOCK,)) as s:               # a quiet day: counts, not percentages, and a counter nobody has hit
        s.values = [(r'g3$', 1), (r'g2$', 2), (r'g1$', 1), (r'g0$', 404), (r'^get/.*c\d(f\d)?$', 404), (r'^hit/.*c\d(f\d)?$', 1)]
        e = await finish(s, ('right', 'right', 'wrong'))
        check('on a quiet day it still gives shares and never a head count', e['line'].strip() == 'You did better than 66% of players today.' and e['rows'] == ['3 greens 25%', '2 greens 50% you', '1 green 25%', '0 greens 0%'], (e['line'], e['rows']))
    async with Site(b) as s:                              # three players so far: every line is a share, none gives the count away
        s.values = [(r'q\dn$', 3), (r'q\dr$', 1), (r'q\dt$', 2), (r'g3$', 1), (r'g2$', 1), (r'g1$', 1), (r'g0$', 404)]
        await s.returning()
        h = await screen(s.page)
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await answer(s.page, qs[0]['baits'][0] if qs[0]['baits'] else await wrong_for(s.page, qs[0])); await s.page.wait_for_timeout(600)
        c = await s.page.evaluate("() => (document.getElementById('crowd') || {}).textContent || ''")
        check('with three players the answer line is a share, not a count', '33% of players got this right' in c and not re.search(r'\b\d+ players|first', c), c)
        check('and the front page gives a share without saying how few', '33% of players got all three today' in h['text'] and not re.search(r'\b\d+ players', h['text']), h['text'][:200])
    async with Site(b, init=(CLOCK,)) as s:               # days before finishing times were counted: no claim about speed
        s.values = FIELD
        e = await finish(s, ('right', 'right', 'right'), shift=-4 * DAY)
        check('days from before times were counted make no claim about speed', 'astest' not in e['line'] and 'better than 82% of players today' in e['line'] and not [h for h in s.hits if re.search(r'c\d', h.rsplit('/', 1)[1][3:])], (e['line'], s.hits[-6:]))
    for w, h in ((375, 553), (360, 600), (390, 636), (390, 664), (390, 690), (393, 736), (430, 780)):
        for how in (('right', 'right', 'right'), ('right', 'right', 'wrong')):
            async with Site(b, w=w, h=h, init=(CLOCK,)) as s:
                s.values = [(r'g3$', 1204), (r'g2$', 3310), (r'g1$', 2755), (r'g0$', 960), (r'^get/.*c\df\d$', 37), (r'^get/.*c\d$', 140), (r'^hit/.*c\d(f\d)?$', 12)]
                e = await finish(s, how)
                check('the result with its placing fits one screen at %d by %d, %s' % (w, h, 'all green' if how[2] == 'right' else 'last one missed'), e['over'] <= 1 and ('better than' in e['line'] or 'astest' in e['line']), (e['over'], e['line']))


async def links(b):
    print('links people send each other')
    async with Site(b) as s:
        await s.returning()
        d = await s.page.evaluate("() => window.BaitEngine.dayNumber(new Date())")
        await s.open('#d%d-2-400' % d); await s.page.reload(); await s.page.wait_for_timeout(250)
    async with Site(b) as s:                      # a brand-new visitor arriving on a friend's link
        await s.page.goto(BASE + '#d%d-2-400' % d); await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('a friend link shows their score', '2 of 3 in 6:40' in a['text'], a['text'][:200])
        check('the link is cleaned out of the address bar', '#' not in s.page.url, s.page.url)
        await play_day(s, how=('right', 'right', 'right'))
        e = await screen(s.page)
        check('finishing shows who won', 'You beat your friend' in e['text'] or 'Your friend wins' in e['text'], e['text'][:200])
        check('no errors', not s.errors, s.errors)
    for h, name in (('#d1-3-9999', 'an old day'), ('#d99999-3-100', 'a future day'), ('#%3Cscript%3Ealert(1)%3C/script%3E', 'script junk'), ('#t-1-1', 'a broken code'),
                    ('#d2-9-100', 'an impossible score'), ('#' + 'A' * 3000, 'a huge hash'), ('?utm_source=tiktok&_r=1#d1-2-3', 'tracking tags')):
        async with Site(b) as s:
            await s.page.goto(BASE + h); await s.page.wait_for_timeout(300)
            a = await screen(s.page)
            check('survives a link with ' + name, (a['entry'] or 'home' in a['cls']) and not s.errors and '9999' not in a['text'], (a['cls'], s.errors))
    async with Site(b) as s:
        await s.page.goto(BASE + '#tPARTY-2-2-300'); await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('a private-round link offers the round', 'Play their three' in a['text'], a['text'][:200])
        await press(s.page, 'rivalround')
        st = await store(s.page)
        check('a private round is saved as you go', bool(st and st.get('live')) and st['live']['game']['mode'] == 'table')
        for i in range(3):
            if i == 1:
                await answer(s.page, await live_answer(s.page)); await s.page.wait_for_timeout(GO); continue
            await answer(s.page, 987654)
            if i == 0:
                await s.page.reload(); await s.page.wait_for_timeout(300)
                r = await screen(s.page)
                check('refresh in a private round keeps your place', r['result'] and 'wrong' in r['text'].lower(), r['cls'] + ' | ' + r['text'][:80])
            await onward(s.page)
        e = await screen(s.page)
        check('the private round ends with the duel', 'end' in e['cls'] and ('Your friend' in e['text'] or 'your friend' in e['text']), e['text'][:200])
        await press(s.page, 'home')
        h = await screen(s.page)
        check('a played challenge is not offered again', 'Play their three' not in h['text'], h['text'][:200])
        check('no errors', not s.errors, s.errors)
    async with Site(b) as s:                      # the link is pasted into a tab that is already open
        await s.returning()
        d = await s.page.evaluate("() => window.BaitEngine.dayNumber(new Date())")
        await s.page.evaluate("d => { location.hash = '#d' + d + '-1-150'; }", d)
        await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('a link opened in an already-open tab is read', '1 of 3 in 2:30' in a['text'], a['text'][:200])
    async with Site(b) as s:
        await s.page.goto(BASE + '#numbers'); await s.page.wait_for_timeout(400)
        a = await screen(s.page)
        check('the numbers page opens', 'numbers' in a['cls'] and not s.errors, s.errors)


async def taps(b):
    print('double taps and held keys')
    async with Site(b, calm=False) as s:
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await answer(s.page, await wrong_for(s.page, qs[0]), wait=2600)
        box = await s.page.locator('[data-act="next"]').bounding_box()
        x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
        await s.page.touchscreen.tap(x, y); await s.page.touchscreen.tap(x, y); await s.page.touchscreen.tap(x, y)
        await s.page.wait_for_timeout(500)
        a = await screen(s.page)
        check('a double tap on Next question does not type into the next question', a['entry'] and a['typed'] == 'Type your answer', a['typed'])
        st = await store(s.page)
        check('a double tap does not skip a question', st['daily']['idx'] == 1 and len(st['daily']['res']) == 1, st['daily'])
        check('no errors', not s.errors, s.errors)
    async with Site(b, w=1280, h=800, mobile=False) as s:
        await s.returning()
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        pad = await s.page.evaluate("() => { const p = document.querySelector('#view .pad'); return !!p && p.getBoundingClientRect().height > 100; }")
        ring = await s.page.evaluate("() => getComputedStyle(document.getElementById('read')).boxShadow.includes('255, 210, 31')")
        check('a computer gets the keypad too, and the answer field is visibly live', pad and ring, (pad, ring))
        await s.page.click('[data-act="key"][data-k="4"]')
        await s.page.keyboard.type('2')
        t = await screen(s.page)
        check('on a computer you can click the keys or type, and both land in the same field', re.sub(r'^[^0-9]+', '', t['typed'] or '').startswith('42'), t['typed'])   # the field may open with a € or 'Day '
        await s.page.keyboard.press('Backspace'); await s.page.keyboard.press('Backspace')
        await s.page.keyboard.type(str(await wrong_for(s.page, qs[0])))
        await s.page.keyboard.down('Enter')
        for i in range(12):
            await s.page.keyboard.down('Enter'); await s.page.wait_for_timeout(60)   # the key repeats while held
        await s.page.keyboard.up('Enter'); await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('holding Enter does not skip past the verdict', a['result'] and 'wrong' in a['text'].lower(), a['cls'] + ' | ' + a['text'][:80])
        check('no errors on a laptop', not s.errors, s.errors)


async def long_road(b):
    print('endless mode')
    async with Site(b) as s:
        await s.returning()
        await play_day(s)
        await press(s.page, 'run')
        st = await store(s.page)
        live = st.get('live')
        check('endless mode is saved as you go', bool(live) and live['game']['mode'] == 'run')
        if not live: return
        await answer(s.page, await live_answer(s.page))
        await s.page.wait_for_timeout(GO)
        before = await screen(s.page)
        check('endless mode: a right answer goes straight on', before['entry'] and 'Question 2' in before['text'] and '1 green' in before['text'], before['text'][:80])
        await s.page.reload(); await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('refresh in endless mode keeps the run', a['entry'] and 'Question 2' in a['text'] and a['q'] == before['q'], a['cls'] + ' | ' + a['text'][:100])
        for i in range(3):
            await answer(s.page, 987654); await press(s.page, 'next')
        e = await screen(s.page)
        check('three reds end the run', 'end' in e['cls'] and 'Endless mode' in e['text'] and 'before three reds' in e['text'], e['text'][:160])
        st = await store(s.page)
        check('the best run is kept', st['stats'].get('runTop', 0) == 1, st['stats'])
        await s.page.reload(); await s.page.wait_for_timeout(300)
        e2 = await screen(s.page)
        check('refresh on the endless score is sensible', ('end' in e2['cls'] or 'home' in e2['cls']) and 'NaN' not in e2['text'], e2['cls'])
        await press(s.page, 'home') if 'end' in e2['cls'] else None
        await s.page.reload(); await s.page.wait_for_timeout(300)
        h = await screen(s.page)
        st = await store(s.page)
        check('going home ends the saved run and shows the finished day', not st.get('live') and 'of 3' in h['text'] and 'Next three in' in h['text'], h['text'][:100])
        check('no errors in endless mode', not s.errors, s.errors)


async def party(b):
    print('one phone passed round')
    async with Site(b) as s:
        await s.returning()
        await press(s.page, 'friends'); await press(s.page, 'party')
        ins = s.page.locator('.names input')
        await ins.nth(0).fill('<b>Ann</b>'); await ins.nth(1).fill('Bob')
        await press(s.page, 'pq-'); await press(s.page, 'pstart')
        a = await screen(s.page)
        check('names are shown as typed, never run as code', '<B>ANN</B>' in a['text'].upper() or '<b>Ann</b>' in a['text'], a['text'][:160])
        await s.page.reload(); await s.page.wait_for_timeout(300)
        a = await screen(s.page)
        check('refresh on the hand-over screen keeps the party', 'pass' in a['cls'] and 'Question 1 of 3' in a['text'], a['cls'] + ' | ' + a['text'][:100])
        if 'pass' not in a['cls']: return
        await press(s.page, 'pgo')
        q1 = await screen(s.page)
        await s.page.wait_for_timeout(2200)
        await s.page.reload(); await s.page.wait_for_timeout(300)
        q1b = await screen(s.page)
        check('refresh on a party question keeps the question and the clock', q1b['entry'] and q1b['q'] == q1['q'] and q1b['clock'] <= '0:58', (q1b['cls'], q1b['clock']))
        await answer(s.page, await live_answer(s.page))
        await press(s.page, 'pgo'); await answer(s.page, 987654)
        await press(s.page, 'preveal')
        await s.page.reload(); await s.page.wait_for_timeout(300)
        await s.page.reload(); await s.page.wait_for_timeout(300)
        r = await screen(s.page)
        g = (await store(s.page))['live']['game']
        check('refresh on the reveal does not score twice', 'rev' in r['cls'] and g['players'][0]['right'] == 1 and g['players'][1]['right'] == 0, (r['cls'], [p['right'] for p in g['players']]))
        for k in (1, 2):
            await press(s.page, 'pnext')
            for pl in range(2):
                await press(s.page, 'pgo'); await answer(s.page, 987654)
            await press(s.page, 'preveal')
        await press(s.page, 'pnext')
        f = await screen(s.page)
        check('the party reaches a winner', 'wins' in f['text'].lower() or 'dead heat' in f['text'].lower(), f['text'][:160])
        await s.page.reload(); await s.page.wait_for_timeout(300)
        f2 = await screen(s.page)
        check('refresh on the final table keeps the table', 'wins' in f2['text'].lower() or 'dead heat' in f2['text'].lower(), f2['cls'] + ' | ' + f2['text'][:100])
        check('no errors in a party', not s.errors, s.errors)


async def screens(b):
    print('small, sideways and large screens')
    sizes = [(320, 450, True, 'a very small phone'), (320, 568, True, 'an old small phone'), (360, 520, True, 'a small phone inside an app'), (375, 500, True, 'iPhone SE inside an app'),
             (667, 375, True, 'a phone on its side'), (844, 390, True, 'a big phone on its side'), (820, 1180, True, 'a tablet'), (1920, 1080, False, 'a big monitor'), (1024, 600, False, 'a small laptop')]
    for w, h, mob, name in sizes:
        async with Site(b, w=w, h=h, mobile=mob) as s:
            await s.returning()
            qs = await today_set(s.page)
            await press(s.page, 'daily')
            m = await s.page.evaluate("""() => { const de = document.scrollingElement, out = { wide: de.scrollWidth - innerWidth, need: [] };
              document.querySelectorAll('#view [data-act], #view input, #view .q, #clock').forEach(el => { const r = el.getBoundingClientRect();
                if (!r.width) return; if (r.bottom + scrollY > de.scrollHeight + 1 || r.right > innerWidth + 1 || r.left < -1) out.need.push(el.textContent.slice(0, 12)); });
              const q = document.querySelector('#view .q').getBoundingClientRect(); out.qcut = q.bottom > de.scrollHeight; return out; }""")
            check('question fits or scrolls on ' + name, m['wide'] <= 0 and not m['need'], m)
            bad = await wrong_for(s.page, qs[0])
            if mob: await answer(s.page, bad)
            else: await s.page.keyboard.type(str(bad)); await s.page.keyboard.press('Enter'); await s.page.wait_for_timeout(250)
            m2 = await s.page.evaluate("""() => { const de = document.scrollingElement, b = document.querySelector('[data-act=next]'); if (!b) return { ok: false };
              const r = b.getBoundingClientRect(); return { ok: r.bottom + scrollY <= de.scrollHeight + 1 && r.right <= innerWidth + 1 && r.width > 40, wide: de.scrollWidth - innerWidth }; }""")
            check('Next question is reachable on ' + name, m2['ok'] and m2['wide'] <= 0 and not s.errors, (m2, s.errors))


async def in_app(b):
    print("inside TikTok's browser")
    async with Site(b, ua=TIKTOK, init=(NO_SHARE,), w=390, h=660) as s:
        await s.open()
        a = await screen(s.page)
        check('opens inside TikTok', 'home' in a['cls'] and a['btns'][0] == 'Play', a['text'][:80])
        await play_day(s)
        e = await screen(s.page)
        check('the score screen offers a way to keep a streak when inside an app', 'Keep your streak' in e['text'], e['text'][:300])
        fits = await s.page.evaluate("() => document.scrollingElement.scrollHeight <= innerHeight + 1")
        check('and still fits one screen inside TikTok', fits, await s.page.evaluate("() => [document.scrollingElement.scrollHeight, innerHeight]"))
        await press(s.page, 'inapp')
        sh = await screen(s.page)
        check('which explains that the streak lives inside TikTok', sh['sheet'] and 'TikTok' in sh['sheetText'] and 'Safari' in sh['sheetText'], sh['sheetText'][:160])
        await press(s.page, 'close')
        await press(s.page, 'copy')
        sh = await screen(s.page)
        check('sharing falls back to text you can copy', sh['sheet'] and 'playnotsofast.com' in sh['sheetText'], sh['sheetText'][:120])
        check('no errors inside TikTok', not s.errors, s.errors)
    async with Site(b) as s:
        await s.returning()
        await play_day(s)
        e = await screen(s.page)
        check('no in-app note in a normal browser', 'Keep your streak' not in e['text'])


async def midnight(b):
    print('midnight and wrong clocks')
    DAY = 24 * 3600 * 1000
    async with Site(b, init=(CLOCK,)) as s:
        await s.returning()
        d = await s.page.evaluate("() => window.BaitEngine.dayNumber(new Date())")
        await play_day(s, how=('right', 'right', 'right'))
        await s.page.evaluate("d => localStorage.setItem('__shift', String(d))", DAY)
        await s.page.wait_for_timeout(1500)
        h = await screen(s.page)
        check('the score screen rolls over to the new day at midnight', 'home' in h['cls'] and h['btns'][0] == 'Play' and ('No. %d' % (d + 1)) in h['text'], h['text'][:200])
        await play_day(s, how=('right', 'wrong', 'wrong'))
        st = await store(s.page)
        check('playing the next day makes a two-day streak', st['stats']['streak'] == 2 and st['stats']['played'] == 2, st['stats'])
        await s.page.evaluate("d => localStorage.setItem('__shift', String(d))", 3 * DAY)
        await s.page.reload(); await s.page.wait_for_timeout(300)
        h = await screen(s.page)
        check('a missed day ends the streak on the front page', 'streak' not in h['text'], h['text'][:200])
        check('no errors over midnight', not s.errors, s.errors)
    async with Site(b, init=(CLOCK,)) as s:      # the front page left open overnight
        await s.returning()
        await play_day(s)
        await press(s.page, 'home')
        await s.page.evaluate("d => localStorage.setItem('__shift', String(d))", DAY)
        t2 = await s.tab(); await t2.goto('about:blank'); await s.page.bring_to_front(); await s.page.wait_for_timeout(400)
        await s.page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))"); await s.page.wait_for_timeout(300)
        h = await screen(s.page)
        check('a front page left open overnight offers the new day', h['btns'][0] == 'Play', h['btns'])
    async with Site(b, init=(CLOCK,)) as s:      # a game started a few seconds before midnight and finished after it
        await s.page.goto(BASE)
        await s.page.evaluate("() => { const n = new Date(), mid = new Date(n.getFullYear(), n.getMonth(), n.getDate() + 1); localStorage.setItem('__shift', String(mid - n - 5000)); }")
        await s.returning()
        d0 = await s.page.evaluate("() => window.BaitEngine.dayNumber(new Date())")
        qs = await today_set(s.page)
        await press(s.page, 'daily')
        await answer(s.page, qs[0]['a']); await s.page.wait_for_timeout(5500)      # midnight passes while question two is on screen
        d1 = await s.page.evaluate("() => window.BaitEngine.dayNumber(new Date())")
        await answer(s.page, qs[1]['a']); await s.page.wait_for_timeout(GO)
        await answer(s.page, 987654); await onward(s.page)
        e = await screen(s.page)
        check('a game that crosses midnight finishes as the day it began', d1 == d0 + 1 and 'end' in e['cls'] and ('No. %d' % d0) in e['text'] and '2 of 3' in e['text'] and not s.errors, (d0, d1, e['text'][:80], s.errors))
    async with Site(b, init=(CLOCK,)) as s:      # a phone whose clock says 2019
        await s.page.goto(BASE); await s.page.evaluate("localStorage.setItem('__shift', String(-7 * 365 * 24 * 3600 * 1000))")
        await s.returning(); await play_day(s)
        e = await screen(s.page)
        check('a phone with the wrong year can still play', 'end' in e['cls'] and 'No. 1' in e['text'] and not s.errors, (e['text'][:60], s.errors))


async def recovery(b):
    print('when something breaks anyway')
    async with Site(b) as s:
        await s.returning()
        await s.page.evaluate("() => window.dispatchEvent(new ErrorEvent('error', { message: 'boom from a test', filename: location.href }))")
        await s.page.wait_for_timeout(400)
        t = await s.page.evaluate("() => document.body.innerText")
        check('an unexpected error offers a way out', 'Reload' in t, t[-200:])
    async with Site(b) as s:
        await s.returning()
        await s.page.goto('about:blank'); await s.page.go_back(); await s.page.wait_for_timeout(400)
        a = await screen(s.page)
        check('coming back with the back button works', 'home' in a['cls'] and not s.errors, (a['cls'], s.errors))
    async with Site(b) as s:
        r = await s.page.goto(BASE + '404.html'); await s.page.wait_for_timeout(600)
        check('a mistyped address is sent to the game', s.page.url.rstrip('/') == BASE.rstrip('/') or 'Not So Fast' in await s.page.title(), s.page.url)
        html = await (await s.ctx.request.get(BASE)).text()
        check('there is a message for browsers with scripts off', '<noscript>' in html)


async def leaving(b):
    print('leaving a game by the logo')
    async with Site(b) as s:
        await s.returning()
        await press(s.page, 'friends'); await press(s.page, 'party'); await press(s.page, 'pstart')
        await s.page.click('.wordmark'); await s.page.wait_for_timeout(420)
        a = await screen(s.page)
        check('tapping the logo mid-party asks first', a['sheet'] and 'leave this game?' in a['sheetText'].lower(), a['sheetText'][:80])
        await press(s.page, 'close')
        a = await screen(s.page)
        check('Keep playing keeps the party', 'pass' in a['cls'] and not a['sheet'], a['cls'])
        await s.page.click('.wordmark'); await s.page.wait_for_timeout(420)
        await s.page.click('[data-act="home"][data-sure]'); await s.page.wait_for_timeout(420)
        a = await screen(s.page); st = await store(s.page)
        check('Leave goes home and forgets the party', 'home' in a['cls'] and not st.get('live'), a['cls'])
        await press(s.page, 'daily'); await s.page.click('.wordmark'); await s.page.wait_for_timeout(420)
        a = await screen(s.page)
        check('the logo mid-question goes to the front page, which offers the way back', 'home' in a['cls'] and a['btns'][0] == 'Carry on', a['btns'])
        check('no errors leaving', not s.errors, s.errors)

async def https(b):
    print('plain http addresses')
    import os
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html'), encoding='utf-8').read()
    for host in ('playnotsofast.com', 'www.playnotsofast.com'):
        seen = []
        async with Site(b) as s:
            async def serve(route):
                seen.append(route.request.url)
                await route.fulfill(status=200, content_type='text/html', body=html)
            await s.ctx.route(re.compile(r'^https?://(www\.)?playnotsofast\.com/'), serve)
            await s.page.goto('http://' + host + '/?utm_source=tiktok#tABC-1-2-300'); await s.page.wait_for_timeout(700)
            a = await screen(s.page)
            check('a plain http visit to ' + host + ' is moved to https', s.page.url.startswith('https://' + host + '/') and any(u.startswith('http://') for u in seen), (s.page.url, seen))
            check('and keeps its tracking tag and the friend link on ' + host, 'utm_source=tiktok' in s.page.url and 'Play their three' in a['text'] and not s.errors, (s.page.url, a['text'][:120], s.errors))
    async with Site(b) as s:
        await s.open()
        check('other addresses (tests, the preview copy) are left alone', s.page.url.startswith('http://localhost'), s.page.url)

async def analytics(b):
    print('analytics')
    import os
    html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html'), encoding='utf-8').read()
    STUB = "window.posthog = { init: function (k, c) { window.__phInit = [k, c]; if (c.loaded) c.loaded(window.posthog); }, register: function (p) { window.__phReg = p; }, capture: function (n, p) { (window.__ph = window.__ph || []).push([n, p]); } };"
    KEYED = "window.__NSF_PH_KEY = 'phc_test';"
    async def live(s, asked):
        async def page(route): await route.fulfill(status=200, content_type='text/html', body=html)
        async def lib(route):
            asked.append(route.request.url)
            await route.fulfill(status=200, content_type='application/javascript', headers={'access-control-allow-origin': '*'}, body=STUB)
        await s.ctx.route(re.compile(r'^https://playnotsofast\.com/'), page)
        await s.ctx.route(re.compile(r'posthog\.com/'), lib)
    cfg_file = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'analytics.json')))
    asked = []
    async with Site(b) as s:                              # the page exactly as shipped, on the live address
        await live(s, asked)
        await s.page.goto('https://playnotsofast.com/'); await s.page.wait_for_timeout(600)
        cfg = await s.page.evaluate("() => window.__phInit")
        check('the shipped page starts with the project key and host from analytics.json',
              bool(cfg) and cfg[0] == cfg_file['key'] and cfg[0].startswith('phc_') and cfg[1].get('api_host') == cfg_file['host'] == 'https://eu.i.posthog.com'
              and cfg[1].get('cookieless_mode') == 'always', cfg)
    asked = []
    async with Site(b, init=("window.__NSF_PH_KEY = '';",)) as s:   # no key set: nothing is loaded and nothing is sent
        await live(s, asked)
        await s.page.goto('https://playnotsofast.com/'); await s.page.wait_for_timeout(500)
        await play_day(s)
        check('with no key, the analytics library is never fetched', not asked and not await s.page.evaluate("() => !!window.posthog"), asked)
    asked = []
    async with Site(b, init=(KEYED,)) as s:               # a key, but not the live site: still nothing
        await live(s, asked)
        await s.open(); await play_day(s)
        check('away from the live site nothing is sent, even with a key', not asked, asked)
    asked = []
    async with Site(b, init=(KEYED,), ua=TIKTOK) as s:
        await live(s, asked)
        await s.page.goto('https://playnotsofast.com/?utm_source=tiktok&c=Maya_K'); await s.page.wait_for_timeout(600)
        cfg = await s.page.evaluate("() => window.__phInit")
        check('on the live site it loads from the EU and starts cookieless',
              bool(cfg) and cfg[0] == 'phc_test' and cfg[1].get('api_host') == 'https://eu.i.posthog.com' and cfg[1].get('cookieless_mode') == 'always'
              and cfg[1].get('person_profiles') == 'never' and cfg[1].get('autocapture') is False and cfg[1].get('disable_session_recording') is True
              and len(asked) == 1 and asked[0].startswith('https://eu-assets.i.posthog.com/static/'), (cfg, asked))
        reg = await s.page.evaluate("() => window.__phReg")
        check("PostHog's own page views carry where the visit came from too", reg == {'src': 'tiktok', 'creator': 'maya_k', 'in_app': 'TikTok', 'keypad': 'phone'}, reg)
        qs = await play_day(s, how=('right', 'bait', 'wrong'))
        await press(s.page, 'copy'); await press(s.page, 'close')
        await press(s.page, 'answers'); await press(s.page, 'close')
        ev = await s.page.evaluate("() => window.__ph || []")
        names = [e[0] for e in ev]
        check('one day of play is one clean run of events', names == ['game_start', 'question_answered', 'question_answered', 'question_answered', 'game_finish', 'share', 'answers_opened'], names)
        ans = [e[1] for e in ev if e[0] == 'question_answered']
        # A few questions count every number above the answer as the trap (a % chance that is really 0, say), so a wild guess reads as the trap there.
        want = ['right', 'trap' if qs[1]['baits'] or qs[1]['over'] else 'wrong', 'trap' if qs[2]['over'] else 'wrong']
        check('each answer says which question, how hard, and how it went',
              [a['slot'] for a in ans] == [1, 2, 3] and [a['grade'] for a in ans] == [2, 3, 4] and [a['level'] for a in ans] == ['Easy', 'Tricky', 'Hard'] and [a['verdict'] for a in ans] == want
              and all(re.match(r'^[a-z0-9]+$', a['kind']) and a['mode'] == 'daily' and isinstance(a['secs'], int) for a in ans), ans)
        check('each answer carries the number that was typed', all(isinstance(a.get('typed'), (int, float)) for a in ans) and ans[0]['typed'] == qs[0]['a'], [a.get('typed') for a in ans])
        fin = [e[1] for e in ev if e[0] == 'game_finish'][0]
        check('the finish says how the day went', fin['greens'] == 1 and fin['mode'] == 'daily' and fin['timed_out'] is False and fin['game_day'] >= 1, fin)
        check('the finish carries a streak band and first-or-returning, and each answer its question', fin.get('streak') == '1 day' and fin.get('returning') is False and [e[1] for e in ev if e[0] == 'game_start'][0].get('returning') is False and all(a.get('question') == q['q'] and a.get('answer') == q['a'] for a, q in zip(ans, qs)), fin)
        check('every event carries where the visit came from', all(e[1]['src'] == 'tiktok' and e[1]['creator'] == 'maya_k' and e[1]['in_app'] == 'TikTok' and e[1]['keypad'] in ('phone', 'computer') for e in ev), ev[0][1])
        allowed = {'src', 'creator', 'in_app', 'keypad', 'mode', 'game_day', 'slot', 'kind', 'grade', 'level', 'verdict', 'typed', 'question', 'answer', 'secs', 'clock_left', 'greens', 'timed_out', 'vs_friend', 'streak', 'returning', 'what'}
        extra = sorted({k for e in ev for k in e[1]} - allowed)
        check('no event carries anything about the person', not extra, extra)
        kept = await s.page.evaluate("() => ({ cookies: document.cookie, local: Object.keys(localStorage).sort(), session: Object.keys(sessionStorage).sort() })")
        check('nothing extra is stored on the device', kept['cookies'] == '' and kept['local'] == ['nsf.v4'] and all(k == 'nsf.field' for k in kept['session']), kept)
        check('no errors with analytics on', not s.errors, s.errors)
    asked = []
    async with Site(b, init=(KEYED,)) as s:               # a friend's link, and the library failing to load
        async def page(route): await route.fulfill(status=200, content_type='text/html', body=html)
        await s.ctx.route(re.compile(r'^https://playnotsofast\.com/'), page)
        await s.ctx.route(re.compile(r'posthog\.com/'), lambda r: r.abort())
        d = await (await s.tab()).evaluate("() => 1")
        await s.page.goto('https://playnotsofast.com/#tABC-1-2-300'); await s.page.wait_for_timeout(500)
        await play_day(s)
        e = await screen(s.page)
        check('if the analytics library cannot load, the game is untouched', 'end' in e['cls'] and not s.errors, (e['cls'], s.errors))

ALL = [analytics, https, leaving, first_visit, refresh_daily, out_of_fuel, last_seconds, two_tabs, no_storage, counters, placing, links, taps, long_road, party, screens, in_app, midnight, recovery]

async def main():
    want = sys.argv[1:]
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for fn in ALL:
            if want and fn.__name__ not in want: continue
            try:
                await fn(b)
            except Exception as ex:
                check(fn.__name__ + ' ran to the end', False, repr(ex)[:300])
        await b.close()
    bad = [r for r in RESULTS if not r[1]]
    print('\n%d checks, %d failed' % (len(RESULTS), len(bad)))
    for n, _, d in bad: print(' FAIL', n, '::', str(d)[:200])
    sys.exit(1 if bad else 0)

if __name__ == '__main__': asyncio.run(main())
