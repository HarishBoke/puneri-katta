#!/usr/bin/env python3
"""Push notifications for Puneri Katta: check-in reminders and group news.
Runs on GitHub Actions every hour from 08:38 to 21:38 IST, with a short-lived Google access token
(keyless Workload Identity). Reads only plain fields: settings, roster, display names, whether a
check-in, goal or Exchange post exists and when it was made, device addresses and each person's
notification choices. Encrypted group content is never read, so notifications carry names only.

Once a day (first run after 08:00 IST): check-in reminders on the reminder days, a last-day
reminder on the day check-ins close, and a meeting-day note on the morning of the meeting.
Every run: join requests (to admins), newly approved members (welcome to them, news to others), a change to the
next meeting's date, time or agenda,
check-ins submitted, new goals and new Exchange posts, to whoever has that choice turned on.
Each person's choices live at fcm/{id}.prefs; what was already sent lives at notify/state.

Env: ACCESS_TOKEN (required), PROJECT (default puneri-katta), MODE=scheduled|test|dry,
TEST_EMAIL (MODE=test: send one test push to this member), TODAY=YYYY-MM-DD and NOW_MS (testing only).
"""
import json, os, sys, urllib.request, urllib.error, hashlib
from datetime import datetime, timedelta, timezone, date
IST = timezone(timedelta(hours=5, minutes=30))
P = os.environ.get('PROJECT', 'puneri-katta')
DB = f'https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents'
APP_URL = f'https://{P}.web.app'
TOKEN = os.environ.get('ACCESS_TOKEN', '')

def http(method, url, body=None):
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
        headers={'Authorization': 'Bearer ' + TOKEN, 'Content-Type': 'application/json', 'x-goog-user-project': P})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return r.status, json.loads(r.read() or b'{}')
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read() or b'{}')
        except Exception: return e.code, {}

def dec(v):
    k, x = next(iter(v.items()))
    if k == 'integerValue': return int(x)
    if k == 'doubleValue': return float(x)
    if k == 'arrayValue': return [dec(i) for i in x.get('values', [])]
    if k == 'mapValue': return {a: dec(b) for a, b in x.get('fields', {}).items()}
    if k == 'nullValue': return None
    return x
def fields(d): return {k: dec(v) for k, v in d.get('fields', {}).items()}

def get(path):
    s, r = http('GET', f'{DB}/{path}')
    return fields(r) if s == 200 else None
def listc(path):
    out, tok = {}, ''
    while True:
        s, r = http('GET', f'{DB}/{path}?pageSize=300' + (f'&pageToken={tok}' if tok else ''))
        if s != 200: return out
        for d in r.get('documents', []): out[d['name'].split('/')[-1]] = fields(d)
        tok = r.get('nextPageToken')
        if not tok: return out
def delete(path): http('DELETE', f'{DB}/{path}')
def put_state(st):
    return http('PATCH', f'{DB}/notify/state', {'fields': {'json': {'stringValue': json.dumps(st)}}})

def nth_weekday(y, m, week, wd):  # wd: 0=Sunday..6=Saturday (app convention); week 5 = last
    first = date(y, m, 1)
    py = (wd - 1) % 7  # Python Monday=0
    days = [first + timedelta(d) for d in range(31) if (first + timedelta(d)).month == m and (first + timedelta(d)).weekday() == py]
    return days[-1] if week >= 5 else days[min(week, len(days)) - 1]

def meeting_for(y, m, cfg, meetings):
    ym = f'{y:04d}-{m:02d}'
    hh, mm = [int(x) for x in str(cfg.get('meetTime', '15:00')).split(':')[:2]]
    d = (cfg.get('dates') or {}).get(ym) or (meetings.get(ym) or {}).get('date')
    day = date.fromisoformat(d) if d else nth_weekday(y, m, int(cfg.get('meetWeek', 2)), int(cfg.get('meetDay', 4)))
    return ym, datetime(day.year, day.month, day.day, hh, mm, tzinfo=IST)

def next_meeting(now, cfg, meetings):
    ym, mt = meeting_for(now.year, now.month, cfg, meetings)
    if mt < now - timedelta(hours=6):
        y, m = (now.year + (now.month == 12), now.month % 12 + 1)
        ym, mt = meeting_for(y, m, cfg, meetings)
    return ym, mt

def effective_config(cfg, roster):
    admins = [u for u, r in roster.items() if r.get('ok') and (r.get('admin') or r.get('role') in ('admin', 'facilitator'))]
    best, at = dict(cfg), cfg.get('cfgAt', 0) or 0
    for a in admins:
        o = get(f'fac/{a}/c/cfg')
        if o and (o.get('at', 0) or 0) > at and isinstance(o.get('cfg'), dict):
            best, at = {**cfg, **o['cfg']}, o.get('at', 0)
    return best, admins

def effective_roster(roster, admins):
    eff = {u: dict(r) for u, r in roster.items()}
    for a in admins:
        for u, o in listc(f'fac/{a}/r').items():
            base = roster.get(u, {})
            if base.get('admin') or u in admins: continue
            if (o.get('at', 0) or 0) > (base.get('roleAt') or base.get('at') or 0): eff[u] = {**base, **o}
    return eff

def send(token, data):
    body = {'message': {'token': token, 'data': data,
            'webpush': {'headers': {'Urgency': 'high', 'TTL': '86400'}, 'fcm_options': {'link': APP_URL + data.get('url', '/')}}}}
    return http('POST', f'https://fcm.googleapis.com/v1/projects/{P}/messages:send', body)

def push_to(uid, data, stats):
    for tid, t in listc(f'fcm/{uid}/t').items():
        s, r = send(t.get('token', ''), data)
        if s == 200: stats['sent'] += 1
        else:
            err = json.dumps(r)
            if s == 404 or 'UNREGISTERED' in err or ('INVALID_ARGUMENT' in err and 'token' in err.lower()):
                delete(f'fcm/{uid}/t/{tid}'); stats['removed'] += 1
            else: stats['failed'] += 1; print('send failed', s, err[:200])

def fmt(dt): return dt.strftime('%A %-d %b'), dt.strftime('%-I:%M %p').lower()

# What each person hears about, unless they change it in My profile.
PREFS = {'remind': True, 'lastCall': True, 'meetDay': True, 'meetChange': True, 'checkins': True, 'members': True, 'goals': False, 'asks': True, 'joins': True}
MARGIN = 2 * 3600 * 1000   # look back this far past the last run, for late-arriving writes; 'sent' stops repeats

def is_admin(r): return bool(r.get('ok')) and (bool(r.get('admin')) or r.get('role') in ('admin', 'facilitator'))

class Run:
    def __init__(self, mode):
        self.mode, self.prefc, self.out = mode, {}, {}
        self.stats = {'sent': 0, 'removed': 0, 'failed': 0, 'pending': 0, 'reached': 0, 'events': 0, 'people': 0}
    def pref(self, uid, key):
        if uid not in self.prefc: self.prefc[uid] = ((get(f'fcm/{uid}') or {}).get('prefs') or {})
        v = self.prefc[uid].get(key, PREFS[key]); return v is not False
    def add(self, uid, data, key=None):
        if key and not self.pref(uid, key): return False
        self.out.setdefault(uid, []).append(data); return True
    def deliver(self):
        for uid, msgs in self.out.items():
            if len(msgs) > 3:   # many at once: one summary instead of a stack
                msgs = [{'title': f'Puneri Katta: {len(msgs)} updates', 'body': ' · '.join(m['title'] for m in msgs[:4]) + (' …' if len(msgs) > 4 else ''), 'url': '/#home', 'tag': 'pk-digest'}]
            if self.mode == 'dry': continue
            before = self.stats['sent']
            for m in msgs: push_to(uid, m, self.stats)
            if self.stats['sent'] > before: self.stats['people'] += 1

def main():
    if not TOKEN: sys.exit('ACCESS_TOKEN missing')
    mode = os.environ.get('MODE', 'scheduled')
    R = Run(mode); stats = R.stats
    cfg = get('config/tg') or {}
    if not cfg: sys.exit('config/tg not readable: check the deploy account can read Firestore')
    roster = listc('roster')
    if mode == 'test':
        email = os.environ.get('TEST_EMAIL', '').strip().lower()
        uid = (get(f'idmap/{email}') or {}).get('id') or next((u for u, c in listc('contacts').items() if c.get('email', '').lower() == email), None)
        if not uid: sys.exit(f'No member found for {email}')
        push_to(uid, {'title': 'Puneri Katta: test notification', 'body': 'Notifications work on this device.', 'url': '/#home', 'tag': 'pk-test'}, stats)
        print('TEST', json.dumps(stats)); return stats
    cfg, admins = effective_config(cfg, roster)
    now = datetime.now(IST)
    if os.environ.get('TODAY'): now = datetime.fromisoformat(os.environ['TODAY'] + 'T09:00:00+05:30')
    now_ms = int(os.environ.get('NOW_MS') or now.timestamp() * 1000)
    ym, meet = next_meeting(now, cfg, listc('meetings'))
    deadline = meet - timedelta(hours=int(cfg.get('lockHours', 48)))
    days = (deadline.date() - now.date()).days
    remind = cfg.get('remind') or [7, 3, 2]
    eff = effective_roster(roster, admins)
    members = listc('members')
    names = {u: (p.get('name') or '').strip() for u, p in listc('profiles').items()}
    nm = lambda u: names.get(u) or 'A member'
    active = lambda u: bool(eff.get(u, {}).get('ok')) and eff[u].get('active') is not False and (members.get(u) or {}).get('active') is not False
    people = [u for u in eff if active(u)]
    checks = [u for u in people if eff[u].get('role') != 'viewer']
    submitted = {u for u in people if get(f'checkins/{u}/m/{ym}') is not None}
    state = None
    try: d = get('notify/state'); state = json.loads(d['json']) if d and d.get('json') else None
    except Exception: state = None
    st = state or {'ok': [], 'pend': [], 'sent': {}, 'daily': '', 'lo': now_ms}
    month = datetime(int(ym[:4]), int(ym[5:]), 1).strftime('%B')
    msig = meet.isoformat() + '|' + json.dumps((cfg.get('agendas') or {}).get(ym) or cfg.get('agendaT') or 'standard', sort_keys=True)
    print(f'next meeting {meet.isoformat()} ({ym}); deadline {deadline.isoformat()}; {days} days to go; reminder days {remind}; first run {state is None}')

    # Once a day: reminders
    today = now.date().isoformat()
    if now.hour >= 8 and (st.get('daily') != today or mode == 'dry'):
        st['daily'] = today
        d1, t1 = fmt(deadline)
        if days in remind or days == 0:
            last = days == 0 and days not in remind
            data = ({'title': f'Last day: check-in closes {t1} today', 'body': f'Your {month} check-in closes today at {t1}. Add your numbers, how it felt and one clear ask.', 'url': '/#checkin', 'tag': f'pk-{ym}'} if last else
                    {'title': f'Check-in due {d1}', 'body': f'Your {month} {ym[:4]} check-in closes {d1} at {t1}. Add your numbers, how it felt and one clear ask.', 'url': '/#checkin', 'tag': f'pk-{ym}'})
            for u in checks:
                if u in submitted: continue
                stats['pending'] += 1
                before = len(R.out.get(u, []))
                R.add(u, data, 'lastCall' if last else 'remind')
                if len(R.out.get(u, [])) > before: stats['reached'] += 1
        if meet.date() == now.date():
            _, mt = fmt(meet)
            data = {'title': f'Meeting today at {mt}', 'body': f'The {month} meeting is today at {mt}. The agenda and check-ins are on the Meeting page.', 'url': '/#meeting', 'tag': f'pk-meet-{ym}'}
            for u in people: R.add(u, data, 'meetDay')
    elif state is not None:
        print('Reminders already sent today.')

    # Every run: group news since the last run
    # A join request: a profile card with no roster entry yet (people whose access was removed keep one).
    pend = [u for u, m in members.items() if u not in eff and m.get('active') is not False]
    if state is not None:
        lo, sent = st.get('lo', now_ms), st.setdefault('sent', {})
        def event(key, at):
            if key in sent or not isinstance(at, (int, float)) or at < lo or at > now_ms + 600000: return False
            sent[key] = now_ms; stats['events'] += 1; return True
        for u in pend:
            if u in st.get('pend', []): continue
            stats['events'] += 1
            for a in people:
                if is_admin(eff.get(a, {})) or a in admins:
                    R.add(a, {'title': f'{nm(u)} asked to join', 'body': 'Open Settings → Group to approve them.', 'url': '/#setup', 'tag': f'pk-join-{u}'}, 'joins')
        for u in people:
            if u in st.get('ok', []): continue
            stats['events'] += 1
            R.add(u, {'title': "You're in Puneri Katta", 'body': 'An admin approved you. Add your photo and see the group.', 'url': '/#home', 'tag': 'pk-welcome'})
            for o in people:
                if o != u: R.add(o, {'title': f'{nm(u)} joined the group', 'body': 'Say hello at the next meeting. Their profile is on the People page.', 'url': '/#people', 'tag': f'pk-new-{u}'}, 'members')
        for u in sorted(submitted):
            c = get(f'checkins/{u}/m/{ym}') or {}
            if not event(f'ci:{u}:{ym}', c.get('submittedAt')): continue
            for o in people:
                if o == u: continue
                body = 'Open the Meeting page to read it.' if o in submitted or eff[o].get('role') == 'viewer' else 'Submit yours to read it before the meeting.'
                R.add(o, {'title': f'{nm(u)} submitted their {month} check-in', 'body': body, 'url': '/#meeting', 'tag': f'pk-ci-{ym}-{u}'}, 'checkins')
        for u in people:
            for gid, g in listc(f'checkins/{u}/g').items():
                if event(f'goal:{u}:{gid}', g.get('at')):
                    for o in people:
                        if o != u: R.add(o, {'title': f'{nm(u)} set a new goal', 'body': 'See it on the Goals page.', 'url': '/#goals', 'tag': f'pk-goal-{gid}'}, 'goals')
            for pid, x in listc(f'xch/{u}/p').items():
                if event(f'xch:{u}:{pid}', x.get('at')):
                    for o in people:
                        if o != u: R.add(o, {'title': f'{nm(u)} posted on the Exchange', 'body': 'A new need, lead or recommendation. Can you help?', 'url': '/#exchange', 'tag': f'pk-xch-{pid}'}, 'asks')
        # the next meeting's date, time or agenda changed since the last run
        if st.get('msig', {}).get(ym) and st['msig'][ym] != msig:
            stats['events'] += 1
            d2, t2 = fmt(meet)
            for o in people:
                R.add(o, {'title': f'Meeting updated: {d2}, {t2}', 'body': 'The date, time or agenda of the next meeting changed. Open the Meeting page and update your calendar.', 'url': '/#meeting', 'tag': f'pk-mchg-{ym}'}, 'meetChange')
        for k in [k for k, t in sent.items() if t < now_ms - 14 * 86400000]: sent.pop(k)
    st['ok'], st['pend'], st['lo'] = sorted(people), sorted(pend), now_ms - MARGIN if state is not None else now_ms
    st.setdefault('msig', {})[ym] = msig
    R.deliver()
    if mode != 'dry': put_state(st)
    print('RESULT', json.dumps(stats))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(f"### Notifications\n{ym}: {days} days to the check-in deadline. Pending check-ins reminded {stats['reached']} of {stats['pending']}; group events {stats['events']}; people notified {stats['people']} (sent {stats['sent']}, stale devices removed {stats['removed']}, failed {stats['failed']}).\n")
    return stats

if __name__ == '__main__':
    main()
