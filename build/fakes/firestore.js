// In-memory Firestore for tests, shared between tabs via localStorage, with the
// same access rules as firestore.rules (mirrored by hand). Throws permission-denied.
import { auth as AUTH } from './auth.js';
const KEY = 'FAKEFS';
const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || '{}') } catch (e) { return {} } };
let store = load();
const subs = new Set();
const save = () => { localStorage.setItem(KEY, JSON.stringify(store)); notify() };
const notify = () => setTimeout(() => subs.forEach(f => f()), 0);
addEventListener('storage', e => { if (e.key === KEY) { store = load(); notify() } });
window.__fs = { get store() { return store }, denied: [] };

const OWNER = 'harish.ivision@gmail.com';
const deny = (p, op) => { window.__fs.denied.push(op + ' ' + p); const e = new Error('Missing or insufficient permissions. ' + op + ' ' + p); e.code = 'permission-denied'; throw e };
function ctx() {
  const u = AUTH.currentUser; if (!u || !u.emailVerified) return null;
  const email = u.email.toLowerCase();
  const im = store['idmap/' + email];
  return { email, uid: u.uid, myId: im ? im.id : u.uid, owner: email === OWNER, invited: email === OWNER || !!store['allow/' + email] };
}
function isAdmin(c) { if (!c) return false; if (c.owner) return true; const r = store['roster/' + c.myId]; return c.invited && r && r.ok === true && ['admin', 'facilitator'].includes(r.role || '') }
// mirror of firestore.rules
function allowed(path, op, c, isList) {
  const s = path.split('/'); const top = s[0];
  if (!c) return false;
  const w = op === 'write' || op === 'delete';
  if (top === 'allow') { if (!w) return isList ? isAdmin(c) : (s[1] === c.email || isAdmin(c)); if (op === 'delete') return isAdmin(c) && s[1] !== OWNER; return isAdmin(c) && s[1] === s[1].toLowerCase() }
  if (top === 'idmap') { if (!w && !isList) return s[1] === c.email || c.owner; return c.owner }
  if (top === 'profiles') return w ? (c.owner || (c.invited && s[1] === c.myId)) : c.invited;
  if (['config', 'roster', 'meetings', 'ledger'].includes(top)) return w ? c.owner : c.invited;
  if (top === 'contacts') return w ? (c.owner || (c.invited && s[1] === c.myId)) : (isAdmin(c) || (c.invited && s[1] === c.myId && !isList));
  if (top === 'members') return w ? (c.owner || (c.invited && s[1] === c.myId)) : c.invited;
  if (['checkins', 'xch', 'fin', 'notes', 'att', 'fac'].includes(top)) return w ? (c.owner || (c.invited && s[1] === c.myId)) : c.invited;
  if (top === 'data' && s[1] === 'users') return c.invited && s[2] === c.myId;
  if (top === 'fcm') return c.invited && s[1] === c.myId;
  if (top === 'early') { if (w) return isAdmin(c); if (isList) return false; return isAdmin(c) || (c.invited && ('checkins/' + c.myId + '/m/' + s[1]) in store); }
  return false;
}
export function initializeFirestore() { return { fake: true } }
export function persistentLocalCache() { return {} }
export function persistentMultipleTabManager() { return {} }
export function doc(fs, ...p) { const path = p.join('/'); if (p.length % 2) throw new Error('bad doc path ' + path); return { type: 'doc', path, id: p[p.length - 1] } }
export function collection(fs, ...p) { const path = p.join('/'); if (!(p.length % 2)) throw new Error('bad coll path ' + path); return { type: 'coll', path } }
const snap = r => ({ id: r.id, exists: () => r.path in store, data: () => JSON.parse(JSON.stringify(store[r.path])) });
const qsnap = (r, fc = false) => {
  const n = r.path.split('/').length + 1;
  const docs = Object.keys(store).filter(k => k.startsWith(r.path + '/') && k.split('/').length === n).map(k => snap({ path: k, id: k.split('/').pop() }));
  return { metadata: { fromCache: fc }, docs };
};
export async function getDoc(r) { if (!allowed(r.path, 'read', ctx(), false)) deny(r.path, 'get'); return snap(r) }
export async function getDocs(r) {
  const c = ctx(); const q = qsnap(r);
  // Firestore refuses a list query unless the rule holds for every possible result
  const probe = r.path + '/__probe__';
  if (!allowed(probe, 'read', c, true)) deny(r.path, 'list');
  return q;
}
export async function setDoc(r, d, o) {
  if (!allowed(r.path, 'write', ctx())) deny(r.path, 'set');
  store[r.path] = o?.merge ? { ...(store[r.path] || {}), ...JSON.parse(JSON.stringify(d)) } : JSON.parse(JSON.stringify(d)); save();
}
export async function deleteDoc(r) { if (!allowed(r.path, 'delete', ctx())) deny(r.path, 'delete'); delete store[r.path]; save() }
export function onSnapshot(r, next, err, err2) {
  const opts = next && typeof next === 'object' ? next : null;
  if (opts) { next = err; err = err2 }
  const c = ctx();
  const ok = r.type === 'doc' ? allowed(r.path, 'read', c, false) : allowed(r.path + '/__probe__', 'read', c, true);
  if (!ok) { setTimeout(() => { window.__fs.denied.push('listen ' + r.path); err && err(Object.assign(new Error('permission-denied'), { code: 'permission-denied' })) }); return () => {} }
  // Like real Firestore with a device cache: the first result comes from the cache, and the
  // "confirmed by the server" result only arrives if the listener asked for metadata changes.
  const meta = !!opts?.includeMetadataChanges;
  const f = () => next(r.type === 'doc' ? snap(r) : qsnap(r));
  subs.add(f);
  setTimeout(() => next(r.type === 'doc' ? snap(r) : qsnap(r, true)), 0);
  if (meta) setTimeout(f, 30);
  return () => subs.delete(f);
}
export function writeBatch() { throw new Error('not used') }
