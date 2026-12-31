# Unit test for scripts/send_reminders.py with a fake Firestore + FCM (no network).
import os, sys, json, importlib.util
spec = importlib.util.spec_from_file_location('sr', os.path.join(os.path.dirname(__file__), '..', 'scripts', 'send_reminders.py'))
res = []
def ok(n, c): res.append(c); print(('PASS ' if c else 'FAIL ') + n)
def enc(v):
    if isinstance(v, bool): return {'booleanValue': v}
    if isinstance(v, int): return {'integerValue': str(v)}
    if isinstance(v, str): return {'stringValue': v}
    if isinstance(v, list): return {'arrayValue': {'values': [enc(x) for x in v]}}
    if isinstance(v, dict): return {'mapValue': {'fields': {k: enc(x) for k, x in v.items()}}}
    return {'nullValue': None}
def run(store, env):
    os.environ.update({'ACCESS_TOKEN': 't'}); [os.environ.pop(k, None) for k in ('MODE', 'TODAY', 'TEST_EMAIL', 'GITHUB_STEP_SUMMARY')]; os.environ.update(env)
    sr = importlib.util.module_from_spec(spec); spec.loader.exec_module(sr)
    sent, deleted = [], []
    def http(method, url, body=None):
        if 'fcm.googleapis.com' in url:
            tok = body['message']['token']; sent.append((tok, body['message']['data']))
            return (404, {'error': {'status': 'NOT_FOUND', 'details': [{'errorCode': 'UNREGISTERED'}]}}) if tok.startswith('stale') else (200, {'name': 'm'})
        path = url.split('/documents/')[1].split('?')[0]
        if method == 'DELETE': deleted.append(path); store.pop(path, None); return 200, {}
        if method == 'PATCH': store[path] = {k: list(v.values())[0] for k, v in body['fields'].items()}; return 200, {}
        if path in store: return 200, {'name': 'x/' + path, 'fields': {k: enc(v) for k, v in store[path].items()}}
        n = path.count('/') + 2
        docs = [{'name': 'projects/p/databases/(default)/documents/' + k, 'fields': {a: enc(b) for a, b in v.items()}} for k, v in store.items() if k.startswith(path + '/') and k.count('/') + 1 == n]
        return (200, {'documents': docs}) if docs or path.count('/') % 2 == 0 else (404, {})
    sr.http = http
    return sr.main(), sent, deleted
base = {
  'config/tg': {'meetWeek': 2, 'meetDay': 4, 'meetTime': '15:00', 'lockHours': 48, 'remind': [7, 3, 2], 'cfgAt': 1},
  'roster/H': {'ok': True, 'admin': True, 'at': 1},
  'roster/A': {'ok': True, 'role': 'member', 'at': 1},
  'roster/B': {'ok': True, 'role': 'viewer', 'at': 1},
  'roster/C': {'ok': True, 'role': 'finance', 'at': 1},
  'roster/D': {'ok': False, 'at': 1},
  'roster/E': {'ok': True, 'role': 'member', 'at': 1, 'active': False},
  'roster/F': {'ok': True, 'role': 'scribe', 'at': 1},
  'members/F': {'active': True},
  'checkins/C/m/2027-01': {'sec': 'x'},
  'checkins/H/m/2027-01': {'sec': 'x'},
  'fcm/A/t/a1': {'token': 'good-A'}, 'fcm/A/t/a2': {'token': 'stale-A'},
  'fcm/B/t/b1': {'token': 'good-B'}, 'fcm/C/t/c1': {'token': 'good-C'}, 'fcm/E/t/e1': {'token': 'good-E'},
  'fcm/F/t/f1': {'token': 'good-F'},
  'idmap/amol@example.com': {'id': 'A'},
}
st, sent, deleted = run(dict(base), {'TODAY': '2027-01-05'})
toks = sorted(t for t, _ in sent)
ok('7 days before the deadline (meeting Thu 14 Jan 3pm, closes Tue 12 Jan) is a reminder day', st['pending'] == 2)
ok('reminds pending members only: not viewers, inactive, unapproved or already submitted', toks == ['good-A', 'good-F', 'stale-A'])
ok('stale device address is removed', deleted == ['fcm/A/t/a2'] and st['removed'] == 1 and st['sent'] == 2 and st['reached'] == 2)
d = sent[0][1]
ok('message names the deadline and opens the check-in', d['title'] == 'Check-in due Tuesday 12 Jan' and 'January 2027' in d['body'] and '3:00 pm' in d['body'] and d['url'] == '/#checkin')
st, sent, _ = run(dict(base), {'TODAY': '2027-01-06'})
ok('other days send nothing', sent == [] and st['pending'] == 0)
st, sent, _ = run(dict(base), {'TODAY': '2027-01-10'})
ok('3 days before is a reminder day', st['pending'] == 2 and len(sent) == 3)
b2 = dict(base); b2['meetings/2027-01'] = {'date': '2027-01-21'}
st, sent, _ = run(b2, {'TODAY': '2027-01-12'})
ok('a moved meeting date (21 Jan) moves the reminders (7 days before 19 Jan)', st['pending'] == 2)
b3 = dict(base); b3['fac/H/r/B'] = {'ok': True, 'role': 'member', 'at': 5}
st, sent, _ = run(b3, {'TODAY': '2027-01-05'})
ok('role changes made by an admin are respected (viewer made member gets reminded)', 'good-B' in [t for t, _ in sent])
st, sent, _ = run(dict(base), {'MODE': 'test', 'TEST_EMAIL': 'amol@example.com'})
ok('test mode sends one test push to the named member', [t for t, _ in sent] == ['good-A', 'stale-A'] and sent[0][1]['title'].endswith('test notification'))
b4 = dict(base); st, sent, _ = run(b4, {'MODE': 'dry', 'TODAY': '2027-01-05'})
ok('dry run counts but sends nothing and saves nothing', sent == [] and st['pending'] == 2 and 'notify/state' not in b4)

# ---- notification choices and group news ----
from datetime import datetime
T = lambda day, h=9: int(datetime.fromisoformat(f'{day}T{h:02d}:00:00+05:30').timestamp() * 1000)
s1 = dict(base); s1.update({'fcm/H/t/h1': {'token': 'good-H'}, 'profiles/A': {'name': 'Amol'}, 'profiles/N': {'name': 'Neha'}, 'profiles/G': {'name': 'Gita'},
  'members/A': {'active': True}, 'members/H': {'active': True}})
st, sent, _ = run(s1, {'TODAY': '2027-01-05', 'NOW_MS': str(T('2027-01-05'))})
ok('first run: reminders go out, no news yet, what was seen is saved', len(sent) == 3 and json.loads(s1['notify/state']['json'])['daily'] == '2027-01-05' and st['events'] == 0)
# an hour later: Neha asks to join, Gita is approved, Amol submits, Amol posts on the Exchange and sets a goal
t1 = T('2027-01-05', 10)
s1.update({'members/N': {'joined': t1, 'active': True}, 'roster/G': {'ok': True, 'role': 'member', 'at': t1}, 'fcm/G/t/g1': {'token': 'good-G'},
  'checkins/A/m/2027-01': {'ym': '2027-01', 'submittedAt': t1 - 60000}, 'xch/A/p/p1': {'at': t1 - 30000}, 'checkins/A/g/g1': {'at': t1 - 20000},
  'fcm/C': {'prefs': {'checkins': False, 'goals': True}}, 'fcm/H': {'prefs': {'asks': False}}})
st, sent, _ = run(s1, {'TODAY': '2027-01-05', 'NOW_MS': str(t1 + 60000)})
by = {}
for t, d in sent: by.setdefault(t, []).append(d['title'])
ok('same day: reminders are not sent twice', not any('Check-in due' in x for v in by.values() for x in v))
ok('admins hear about a join request, members do not', 'Neha asked to join' in by.get('good-H', []) and not any('asked to join' in x for t in ('good-A', 'good-F', 'good-C') for x in by.get(t, [])))
ok('the approved person gets a welcome; others hear they joined', by.get('good-G', [None])[0] == "You're in Puneri Katta" and 'Gita joined the group' in by.get('good-F', []))
ok('check-in submitted: others hear (with names only); not the one who submitted', 'Amol submitted their January check-in' in by.get('good-F', []) and not any('Amol submitted' in x for x in by.get('good-A', [])))
dF = [d for t, d in sent if t == 'good-F' and 'submitted' in d['title']][0]; dH = [d for t, d in sent if t == 'good-H' and 'submitted' in d['title']][0]
ok('the message fits the reader: submit yours first / open the Meeting page', 'Submit yours' in dF['body'] and 'Open the Meeting page' in dH['body'])
ok('a member who turned check-in news off does not get it', not any('submitted' in x for x in by.get('good-C', [])))
ok('Exchange posts are on by default', 'Amol posted on the Exchange' in by.get('good-F', []))
ok('new goals are off by default, on for whoever chose them', 'Amol set a new goal' in by.get('good-C', []) and 'Amol set a new goal' not in by.get('good-F', []))
ok('no content in any notification, only names', not any('Revenue' in json.dumps(d) for _, d in sent))
st, sent, _ = run(s1, {'TODAY': '2027-01-05', 'NOW_MS': str(t1 + 3600000)})
ok('the next run repeats nothing', sent == [])
s1['xch/A/p/p2'] = {'at': t1 + 5400000}; s1['xch/H/p/p3'] = {'at': t1 + 5400000}; s1['checkins/H/g/g2'] = {'at': t1 + 5400000}
s1['members/M'] = {'joined': t1, 'active': True}; s1['members/D'] = {'joined': t1, 'active': True}; s1['fcm/C']['prefs']['joins'] = True
st, sent, _ = run(s1, {'TODAY': '2027-01-05', 'NOW_MS': str(t1 + 7200000)})
ok('a late-arriving post inside the look-back window still counts', 'Amol posted on the Exchange' in [d['title'] for t, d in sent if t == 'good-F'])
ok('someone whose access was removed is not shown as a join request', [d['title'] for t, d in sent if 'asked to join' in d['title']] == ['A member asked to join'])
s2 = dict(s1); s2['fcm/F'] = {'prefs': {'goals': True}}; s2['checkins/A/g/g3'] = {'at': t1 + 9000000}; s2['checkins/H/g/g4'] = {'at': t1 + 9000000}; s2['xch/A/p/p4'] = {'at': t1 + 9000000}; s2['xch/H/p/p5'] = {'at': t1 + 9000000}
st, sent, _ = run(s2, {'TODAY': '2027-01-05', 'NOW_MS': str(t1 + 9600000)})
fF = [d for t, d in sent if t == 'good-F']
ok('four updates for one person arrive as one summary', len(fF) == 1 and fF[0]['title'] == 'Puneri Katta: 4 updates')
# last day and meeting day (meeting Thu 14 Jan, check-ins close Tue 12 Jan 3 pm)
s3 = dict(base); st, sent, _ = run(s3, {'TODAY': '2027-01-12'})
ok('last-day reminder on the day check-ins close, to those not yet in', sorted(t for t, _ in sent) == ['good-A', 'good-F', 'stale-A'] and sent[0][1]['title'] == 'Last day: check-in closes 3:00 pm today')
s3['fcm/F'] = {'prefs': {'lastCall': False}}; s3.pop('notify/state'); st, sent, _ = run(s3, {'TODAY': '2027-01-12'})
ok('a member can turn the last-day reminder off', 'good-F' not in [t for t, _ in sent])
s4 = dict(base); st, sent, _ = run(s4, {'TODAY': '2027-01-14'})
ok('meeting-day note to every active member, viewers included', sorted(t for t, _ in sent) == ['good-A', 'good-B', 'good-C', 'good-F', 'stale-A'] and sent[0][1]['title'] == 'Meeting today at 3:00 pm')
s5 = dict(base); s5['fcm/A'] = {'prefs': {'remind': False}}; st, sent, _ = run(s5, {'TODAY': '2027-01-05'})
ok('a member can turn check-in reminders off', 'good-A' not in [t for t, _ in sent] and 'good-F' in [t for t, _ in sent])

# meeting changes
s6 = dict(base); st, sent, _ = run(s6, {'TODAY': '2027-01-05', 'NOW_MS': str(T('2027-01-05'))})
st, sent, _ = run(s6, {'TODAY': '2027-01-05', 'NOW_MS': str(T('2027-01-05', 10))})
ok('no meeting-change notice when nothing changed', not any('Meeting updated' in d['title'] for _, d in sent))
s6['config/tg'] = {**s6['config/tg'], 'meetTime': '16:00'}; s6['fcm/C'] = {'prefs': {'meetChange': False}}
st, sent, _ = run(s6, {'TODAY': '2027-01-05', 'NOW_MS': str(T('2027-01-05', 11))})
mc = sorted(t for t, d in sent if d['title'].startswith('Meeting updated'))
ok('when the meeting time changes, members hear "Meeting updated" with the new time', 'good-A' in mc and 'good-F' in mc and any('4:00 pm' in d['title'] for _, d in sent))
ok('a member who turned meeting changes off does not', 'good-C' not in mc)
st, sent, _ = run(s6, {'TODAY': '2027-01-05', 'NOW_MS': str(T('2027-01-05', 12))})
ok('the change is announced once', not any('Meeting updated' in d['title'] for _, d in sent))
s6['config/tg'] = {**s6['config/tg'], 'agendas': {'2027-01': [{'t': 'Centering', 'm': 10}, {'t': 'Check-ins', 'm': 150}]}}
st, sent, _ = run(s6, {'TODAY': '2027-01-05', 'NOW_MS': str(T('2027-01-05', 13))})
ok('an agenda change is announced too', any(d['title'].startswith('Meeting updated') for t, d in sent if t == 'good-A'))
print('TOTAL', sum(res), '/', len(res))
sys.exit(0 if all(res) else 1)
