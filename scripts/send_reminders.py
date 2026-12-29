#!/usr/bin/env python3
"""Daily check-in reminders by push notification.
Runs on GitHub Actions with a short-lived Google access token (keyless Workload Identity).
Reads only plain fields (settings, roster, whether a check-in exists, device addresses);
encrypted group content is never read. Sends a reminder to every approved member who has
not yet submitted this month's check-in, on the reminder days before the deadline.

Env: ACCESS_TOKEN (required), PROJECT (default puneri-katta), MODE=scheduled|test|dry,
TEST_EMAIL (MODE=test: send one test push to this member), TODAY=YYYY-MM-DD (testing only).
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

def main():
    if not TOKEN: sys.exit('ACCESS_TOKEN missing')
    mode = os.environ.get('MODE', 'scheduled')
    stats = {'sent': 0, 'removed': 0, 'failed': 0, 'pending': 0, 'reached': 0}
    cfg = get('config/tg') or {}
    if not cfg: sys.exit('config/tg not readable: check the deploy account can read Firestore')
    roster = listc('roster')
    if mode == 'test':
        email = os.environ.get('TEST_EMAIL', '').strip().lower()
        uid = (get(f'idmap/{email}') or {}).get('id') or next((u for u, c in listc('contacts').items() if c.get('email', '').lower() == email), None)
        if not uid: sys.exit(f'No member found for {email}')
        push_to(uid, {'title': 'Puneri Katta: test reminder', 'body': 'Reminders work on this device.', 'url': '/#home', 'tag': 'pk-test'}, stats)
        print('TEST', json.dumps(stats)); return stats
    cfg, admins = effective_config(cfg, roster)
    now = datetime.now(IST)
    if os.environ.get('TODAY'): now = datetime.fromisoformat(os.environ['TODAY'] + 'T09:00:00+05:30')
    ym, meet = next_meeting(now, cfg, listc('meetings'))
    deadline = meet - timedelta(hours=int(cfg.get('lockHours', 48)))
    days = (deadline.date() - now.date()).days
    remind = cfg.get('remind') or [7, 3, 2]
    print(f'next meeting {meet.isoformat()} ({ym}); deadline {deadline.isoformat()}; {days} days to go; reminder days {remind}')
    if days not in remind and mode != 'dry':
        print('Not a reminder day.'); return stats
    eff = effective_roster(roster, admins)
    members = listc('members')
    d1, t1 = fmt(deadline)
    month = datetime(int(ym[:4]), int(ym[5:]), 1).strftime('%B %Y')
    data = {'title': f'Check-in due {d1}', 'body': f'Your {month} check-in closes {d1} at {t1}. Add your numbers, how it felt and one clear ask.', 'url': '/#checkin', 'tag': f'pk-{ym}'}
    for uid, r in eff.items():
        if not r.get('ok') or r.get('role') == 'viewer' or r.get('active') is False: continue
        if (members.get(uid) or {}).get('active') is False: continue
        if get(f'checkins/{uid}/m/{ym}') is not None: continue
        stats['pending'] += 1
        if mode == 'dry': continue
        before = stats['sent']; push_to(uid, data, stats)
        if stats['sent'] > before: stats['reached'] += 1
    print('RESULT', json.dumps(stats))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a').write(f"### Check-in reminders\n{ym}: {days} days to deadline. Pending {stats['pending']}, reached {stats['reached']} (notifications sent {stats['sent']}, stale devices removed {stats['removed']}, failed {stats['failed']}).\n")
    return stats

if __name__ == '__main__':
    main()
