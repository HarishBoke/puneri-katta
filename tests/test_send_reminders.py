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
ok('test mode sends one test push to the named member', [t for t, _ in sent] == ['good-A', 'stale-A'] and sent[0][1]['title'].endswith('test reminder'))
st, sent, _ = run(dict(base), {'MODE': 'dry', 'TODAY': '2027-01-06'})
ok('dry run counts but sends nothing', sent == [] and st['pending'] == 2)
print('TOTAL', sum(res), '/', len(res))
sys.exit(0 if all(res) else 1)
