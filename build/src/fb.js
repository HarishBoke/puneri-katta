// Firebase layer for Puneri Katta: gives the app the same small platform
// interface it had on claude.ai (claude.use('db'|'user'|'sample'|...)),
// plus a sign-in gate and an invite list. App logic is unchanged.
import { initializeApp } from 'firebase/app';
import {
  getAuth, onAuthStateChanged, GoogleAuthProvider, signInWithRedirect,
  sendSignInLinkToEmail, isSignInWithEmailLink, signInWithEmailLink, signOut, getRedirectResult,
  setPersistence, browserLocalPersistence
} from 'firebase/auth';
import {
  initializeFirestore, persistentLocalCache, persistentMultipleTabManager,
  doc, collection, getDoc, getDocs, setDoc, deleteDoc, onSnapshot
} from 'firebase/firestore';
import { getAI, getGenerativeModel, GoogleAIBackend } from 'firebase/ai';
import { getMessaging, getToken, isSupported as messagingSupported } from 'firebase/messaging';

const VAPID_KEY = 'BAmOFTDsZIfnkVKrytHxl4KeK-7LPD9NvvaMU-z5jLIghC9gYsz7-kDO9nJZyn1UJOB8AepzX229neIYj0Q-YGM';

const OWNER_EMAIL = 'harish.ivision@gmail.com';
const LS_EMAIL = 'pk:signinEmail';

let app, auth, fs, ready, resolveReady, me = null; // me: {uid,email,id,name,photo}
ready = new Promise(r => (resolveReady = r));

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const lower = s => String(s || '').trim().toLowerCase();
const isEmail = s => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(s || '').trim());

// ---------- path helpers (app uses slash paths, like the artifact db) ----------
const segs = p => String(p).split('/').filter(Boolean);
const dref = p => { const s = segs(p); if (s.length % 2) throw new Error('Invalid document path: ' + p); return doc(fs, ...s) };
const cref = p => { const s = segs(p); if (!(s.length % 2)) throw new Error('Invalid collection path: ' + p); return collection(fs, ...s) };
const wrapDoc = s => ({ exists: s.exists(), id: s.id, data: () => (s.exists() ? JSON.parse(JSON.stringify(s.data())) : undefined) });
// Also tell listeners when cached data is confirmed by the server, so the app
// leaves its loading state on repeat visits (data first comes from the device cache).
const LIVE = { includeMetadataChanges: true };
const wrapQ = q => ({ metadata: { fromCache: !!q.metadata?.fromCache }, docs: q.docs.map(wrapDoc) });

const db = Object.freeze({
  doc: p => {
    let r; try { r = dref(p) } catch (e) {
      const fail = async () => { throw e };
      return { get: fail, set: fail, delete: fail, onSnapshot: (f, er) => { setTimeout(() => er && er(e)); return () => {} } };
    }
    return {
      get: async () => wrapDoc(await getDoc(r)),
      set: async d => setDoc(r, JSON.parse(JSON.stringify(d))),
      delete: async () => deleteDoc(r),
      onSnapshot: (f, er) => onSnapshot(r, LIVE, s => f(wrapDoc(s)), e => er && er(e)),
    };
  },
  collection: p => {
    let r; try { r = cref(p) } catch (e) {
      return { get: async () => { throw e }, onSnapshot: (f, er) => { setTimeout(() => er && er(e)); return () => {} } };
    }
    return {
      get: async () => wrapQ(await getDocs(r)),
      onSnapshot: (f, er) => onSnapshot(r, LIVE, q => f(wrapQ(q)), e => er && er(e)),
    };
  },
});

const user = Object.freeze({
  id: async () => me?.id || null,
  isOwner: async () => lower(me?.email) === OWNER_EMAIL,
  canEdit: async () => false,
  can: async () => !!me,
  me: async () => (me ? { name: me.name, email: me.email } : null),
  profiles: async ids => {
    const out = {};
    await Promise.all(ids.map(async id => {
      try { const s = await getDoc(doc(fs, 'profiles', id)); if (s.exists()) out[id] = { name: s.data().name || '' } } catch (e) {}
    }));
    return out;
  },
});

// Gemini (Firebase AI Logic). Only used when the group turns it on in Settings.
let aiModel = null;
const sample = async () => null;
sample.json = async (prompt) => {
  const cfg = await getDoc(doc(fs, 'config', 'tg')).catch(() => null);
  if (!cfg?.exists() || !cfg.data().aiOn) throw new Error('In-app AI review is switched off for this group.');
  if (!aiModel) aiModel = getGenerativeModel(getAI(app, { backend: new GoogleAIBackend() }), {
    model: 'gemini-2.5-flash', generationConfig: { responseMimeType: 'application/json', temperature: 0.2 }
  });
  const r = await aiModel.generateContent(String(prompt) + '\n\nReply with JSON only.');
  const t = r.response.text().trim().replace(/^```(json)?/i, '').replace(/```$/, '');
  return JSON.parse(t);
};


// ---------- voice check-in: speech to text ----------
// "whisper" (default): records on the device and transcribes ON the device with Whisper running in the
//   browser (model downloaded once from Hugging Face, then cached). The audio never leaves the phone.
// "browser": the browser's own speech service; instant, but Chrome sends audio to Google, Safari to Apple.
const STT_KEY = 'pk:stt';
const SR = () => window.SpeechRecognition || window.webkitSpeechRecognition;
function sttEngine() { try { return localStorage.getItem(STT_KEY) === 'browser' ? 'browser' : 'whisper' } catch (e) { return 'whisper' } }
function setSttEngine(v) { try { localStorage.setItem(STT_KEY, v === 'browser' ? 'browser' : 'whisper') } catch (e) {} }
function sttEngines() {
  const AC = window.AudioContext || window.webkitAudioContext;
  return { whisper: !!(navigator.mediaDevices?.getUserMedia && window.MediaRecorder && AC), browser: !!SR() };
}
let asrPipe = null, asrWorker = null, asrSeq = 0;
const ASR_SRC = `let p=null;
self.onmessage=async e=>{const {id,pcm,opts}=e.data;try{
 if(!p){const T=await import('https://cdn.jsdelivr.net/npm/@huggingface/transformers@3');T.env.allowLocalModels=false;
  p=await T.pipeline('automatic-speech-recognition','onnx-community/whisper-base',{dtype:'q8',device:'wasm',progress_callback:x=>{if(x&&x.status==='progress'&&x.total)self.postMessage({id,type:'load',pct:Math.round(x.loaded/x.total*100)})}})}
 const out=await p(pcm,opts);self.postMessage({id,type:'done',text:String((out&&out.text)||'')})
}catch(err){self.postMessage({id,type:'error',msg:String((err&&err.message)||err)})}};`;
// Whisper runs in a background worker so the screen stays responsive; if workers are not available it runs on the page.
function asrWorkerGet() {
  if (asrWorker === false) return null;
  if (asrWorker) return asrWorker;
  try { asrWorker = new Worker(URL.createObjectURL(new Blob([ASR_SRC], { type: 'text/javascript' })), { type: 'module' }) } catch (e) { asrWorker = false; return null }
  return asrWorker;
}
function asrRun(pcm, opts, onLoad) {
  const w = asrWorkerGet();
  if (!w) return null;
  return new Promise((res, rej) => {
    const id = ++asrSeq;
    const h = e => { const d = e.data || {}; if (d.id !== id) return; if (d.type === 'load') { onLoad && onLoad(d.pct); return } w.removeEventListener('message', h); w.removeEventListener('error', he); d.type === 'done' ? res(d.text) : rej(new Error(d.msg || 'transcription failed')) };
    const he = () => { w.removeEventListener('message', h); asrWorker = false; rej(new Error('worker failed')) };
    w.addEventListener('message', h); w.addEventListener('error', he);
    w.postMessage({ id, pcm, opts });
  });
}
async function loadWhisper(onProgress) {
  if (window.__PK_FAKE_WHISPER) return window.__PK_FAKE_WHISPER;
  if (asrPipe) return asrPipe;
  const url = 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@3';
  const T = await import(/* webpackIgnore: true */ url);
  T.env.allowLocalModels = false;
  asrPipe = await T.pipeline('automatic-speech-recognition', 'onnx-community/whisper-base', {
    dtype: 'q8', device: 'wasm',
    progress_callback: p => { if (p && p.status === 'progress' && p.total) onProgress && onProgress(Math.round(p.loaded / p.total * 100)) }
  });
  return asrPipe;
}
// Whisper sometimes "hears" words in silence or loops on a phrase. Remove noise tags and collapse a phrase repeated 3+ times.
function cleanAsr(t) {
  t = String(t || '').replace(/\[(?:inaudible|blank[_ ]audio|music|silence|noise|applause|laughter)[^\]]*\]|\((?:inaudible|music|silence|noise)[^)]*\)/gi, ' ');
  let prev; do { prev = t; t = t.replace(/\b((?:[\w'’-]+[\s,.;]+){1,8}?[\w'’-]+)(?:[\s,.;]+\1\b){2,}/gi, '$1') } while (t !== prev);
  return t.replace(/\s{2,}/g, ' ').replace(/\s+([,.;!?])/g, '$1').trim();
}
const ASR_OPTS = { language: 'english', task: 'transcribe', no_repeat_ngram_size: 6 };
const MAX_REC_MS = 5 * 60 * 1000;
async function toPcm16k(blob) {
  const AC = window.AudioContext || window.webkitAudioContext;
  const ac = new AC(); let buf;
  try { buf = await ac.decodeAudioData(await blob.arrayBuffer()) } finally { try { ac.close() } catch (e) {} }
  if (buf.sampleRate !== 16000) {
    const off = new OfflineAudioContext(1, Math.max(1, Math.ceil(buf.duration * 16000)), 16000);
    const src = off.createBufferSource(); src.buffer = buf; src.connect(off.destination); src.start(); buf = await off.startRendering();
  }
  return buf.getChannelData(0);
}
let dictation = null;
function makeDictation() {
  const L = { p: [], f: [], s: [] }; let rec = null, stream = null, chunks = [], srec = null, state = 'idle';
  const emit = (k, v) => L[k].forEach(cb => { try { cb(v) } catch (e) {} });
  const setState = st => { state = st; emit('s', { state: st }) };
  return {
    onPartial: cb => L.p.push(cb), onFinal: cb => L.f.push(cb), onState: cb => L.s.push(cb),
    get state() { return state },
    async start() {
      if (state !== 'idle') return;
      const eng = sttEngine(), av = sttEngines();
      if ((eng === 'browser' && av.browser) || (!av.whisper && av.browser)) {
        const R = SR(); srec = new R(); srec.lang = 'en-IN'; srec.interimResults = true; srec.continuous = true;
        srec.onresult = e => { let fin = '', part = ''; for (let i = e.resultIndex; i < e.results.length; i++) { const r = e.results[i]; if (r.isFinal) fin += r[0].transcript; else part += r[0].transcript } emit('p', { text: part }); if (fin.trim()) emit('f', { text: fin.trim() }) };
        srec.onerror = e => { emit('p', { text: e && e.error === 'not-allowed' ? 'Microphone not allowed.' : '' }); srec = null; setState('idle') };
        srec.onend = () => { srec = null; if (state === 'listening') setState('idle') };
        srec.start(); setState('listening'); return;
      }
      try { stream = await navigator.mediaDevices.getUserMedia({ audio: true }) }
      catch (e) { const err = new Error('Microphone not allowed'); err.code = 'not_granted'; throw err }
      chunks = []; rec = new MediaRecorder(stream);
      rec.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data) };
      let cap = null;
      rec.onstop = async () => {
        clearTimeout(cap); let note = '';
        try { stream.getTracks().forEach(t => t.stop()) } catch (e) {}
        setState('transcribing'); emit('p', { text: 'Transcribing on your phone…' });
        try {
          const pcm = await toPcm16k(new Blob(chunks, { type: rec.mimeType || 'audio/webm' }));
          // split into ~25 s parts; skip near-silent parts (Whisper invents words in silence)
          const SEG = 16000 * 25, parts = [];
          for (let i = 0; i < pcm.length; i += SEG) parts.push(pcm.subarray(i, Math.min(pcm.length, i + SEG)));
          const rms = a => { let s2 = 0; for (let i = 0; i < a.length; i += 4) s2 += a[i] * a[i]; return Math.sqrt(s2 / Math.max(1, a.length / 4)) };
          let use = parts.map((a, i) => ({ a, i, r: rms(a) })).filter(x => x.a.length > 16000 * 0.6 || parts.length === 1);
          const loud = use.filter(x => x.r > 0.004); if (loud.length) use = loud;
          if (!use.length) { setState('idle'); emit('p', { text: 'We could not hear anything. Check the microphone and try again.' }); return }
          const fake = window.__PK_FAKE_WHISPER;
          let pipe = null; const texts = []; let raw = 0;
          for (let n = 0; n < use.length; n++) {
            emit('p', { text: use.length > 1 ? `Transcribing on your phone… part ${n + 1} of ${use.length}. You can keep using the app.` : 'Transcribing on your phone… You can keep using the app.' });
            const seg = use[n].a.slice();
            let txt = null;
            if (fake) txt = String((await fake(seg, ASR_OPTS))?.text || '');
            else {
              const pr = asrRun(seg, ASR_OPTS, pct => emit('p', { text: `Getting the private voice model ready (one time only): ${pct}%` }));
              if (pr) { try { txt = await pr } catch (e) { txt = null } }
              if (txt == null) { pipe = pipe || await loadWhisper(pct => emit('p', { text: `Getting the private voice model ready (one time only): ${pct}%` })); txt = String((await pipe(seg, ASR_OPTS))?.text || '') }
            }
            raw += txt.length; texts.push(cleanAsr(txt));
            await new Promise(r => setTimeout(r, 0));
          }
          const t = cleanAsr(texts.filter(Boolean).join(' '));
          if (t) emit('f', { text: t });
          note = !t ? 'Nothing clear came through. Try again closer to the phone, in a quieter place.' : (raw > 40 && t.length < raw * 0.6 ? 'Some of that was not clear, so repeated or unclear words were removed. Check the text before sorting.' : '');
        } catch (e) { note = 'Could not transcribe on this phone. Choose "Instant" voice below, or type.' }
        setState('idle'); emit('p', { text: note });
      };
      cap = setTimeout(() => { if (rec && rec.state === 'recording') { emit('p', { text: 'Stopped at 5 minutes. Transcribing…' }); rec.stop() } }, MAX_REC_MS);
      rec.start(); setState('listening');
    },
    async stop() {
      if (srec) { try { srec.stop() } catch (e) {} srec = null; setState('idle'); return }
      if (rec && rec.state !== 'inactive') rec.stop();
    }
  };
}

async function useCap(name) {
  await ready;
  if (!me) return null;
  if (name === 'db') return db;
  if (name === 'user') return user;
  if (name === 'sample') {
    try { const c = await getDoc(doc(fs, 'config', 'tg')); return c.exists() && c.data().aiOn ? sample : null } catch (e) { return null }
  }
  if (name === 'dictation') { const av = sttEngines(); if (!av.whisper && !av.browser) return null; return dictation || (dictation = makeDictation()) }
  return null; // tts: not available outside claude.ai
}

// ---------- extra helpers the app calls in this build ----------
async function invite(email, name) {
  email = lower(email); if (!isEmail(email)) throw new Error('Enter a valid email.');
  await setDoc(doc(fs, 'allow', email), { email, name: name || '', by: me?.id || '', at: Date.now() });
}
async function uninvite(email) { email = lower(email); if (email && email !== OWNER_EMAIL) await deleteDoc(doc(fs, 'allow', email)) }
async function listInvites() { const q = await getDocs(collection(fs, 'allow')); return q.docs.map(d => d.data()) }

// ---------- push reminders ----------
const isIOS = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const isStandalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
async function registerSW() { if (!('serviceWorker' in navigator)) return null; try { return await navigator.serviceWorker.register('/sw.js') } catch (e) { return null } }
const tokenId = async t => { const h = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)); return [...new Uint8Array(h)].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('') };
async function pushState() {
  if (!('Notification' in window) || !('serviceWorker' in navigator)) return { state: isIOS() && !isStandalone() ? 'ios-install' : 'unsupported' };
  if (isIOS() && !isStandalone()) return { state: 'ios-install' };
  let ok = false; try { ok = await messagingSupported() } catch (e) {}
  if (!ok) return { state: 'unsupported' };
  if (Notification.permission === 'denied') return { state: 'blocked' };
  let on = false; try { on = localStorage.getItem('pk:push') === me?.id } catch (e) {}
  return { state: Notification.permission === 'granted' && on ? 'on' : 'off' };
}

// Google sign-in for the member's own Google Sheet (drive.file: only files this app creates).
// The token stays in this tab's memory for about an hour and is never saved anywhere.
const GOOGLE_CLIENT_ID = '997457923916-9gk7d3ouvhfge7ei8cearvv0ai461ta4.apps.googleusercontent.com';
const SHEET_SCOPE = 'https://www.googleapis.com/auth/drive.file';
let gTok = null, gExp = 0, gisReady = null;
function loadGIS() {
  if (window.__PK_FAKE_GIS) return Promise.resolve(window.__PK_FAKE_GIS);
  if (window.google?.accounts?.oauth2) return Promise.resolve(window.google.accounts.oauth2);
  if (!gisReady) gisReady = new Promise((res, rej) => {
    const sc = document.createElement('script'); sc.src = 'https://accounts.google.com/gsi/client'; sc.async = true;
    sc.onload = () => window.google?.accounts?.oauth2 ? res(window.google.accounts.oauth2) : rej(new Error('Google sign-in did not load'));
    sc.onerror = () => { gisReady = null; rej(new Error('Could not reach Google. Check your connection.')) };
    document.head.appendChild(sc);
  });
  return gisReady;
}
function hasGoogleToken() { return !!gTok && Date.now() < gExp - 60000 }
// interactive=true may show Google's window (must follow a tap); false returns '' if no token is ready.
async function googleToken(interactive) {
  if (hasGoogleToken()) return gTok;
  if (!interactive) return '';
  const oauth2 = await loadGIS();
  return new Promise((res, rej) => {
    const tc = oauth2.initTokenClient({
      client_id: GOOGLE_CLIENT_ID, scope: SHEET_SCOPE, hint: me?.email || '', prompt: '',
      callback: r => { if (r && r.access_token) { gTok = r.access_token; gExp = Date.now() + (Number(r.expires_in) || 3600) * 1000; res(gTok) } else res('') },
      error_callback: e => { if (e && (e.type === 'popup_closed' || e.type === 'popup_failed_to_open')) res(''); else rej(new Error(e?.message || 'Google sign-in failed')) }
    });
    tc.requestAccessToken({ prompt: '', login_hint: me?.email || '' });
  });
}

async function enablePush() {
  const st = await pushState(); if (st.state === 'ios-install' || st.state === 'unsupported' || st.state === 'blocked') return st;
  const perm = await Notification.requestPermission(); if (perm !== 'granted') return { state: perm === 'denied' ? 'blocked' : 'off' };
  const reg = await registerSW(); if (!reg) throw new Error('This browser could not install the reminder service.');
  const token = await getToken(getMessaging(app), { vapidKey: VAPID_KEY, serviceWorkerRegistration: reg });
  if (!token) throw new Error('Could not get a reminder address for this device.');
  await setDoc(doc(fs, 'fcm', me.id, 't', await tokenId(token)), { token, at: Date.now(), ua: navigator.userAgent.slice(0, 160), standalone: isStandalone() });
  try { localStorage.setItem('pk:push', me.id); localStorage.setItem('pk:pushTok', token) } catch (e) {}
  return { state: 'on' };
}
async function disablePush() {
  let t = null; try { t = localStorage.getItem('pk:pushTok') } catch (e) {}
  if (t) { try { await deleteDoc(doc(fs, 'fcm', me.id, 't', await tokenId(t))) } catch (e) {} }
  try { localStorage.removeItem('pk:push'); localStorage.removeItem('pk:pushTok') } catch (e) {}
  return { state: 'off' };
}

// What each person wants to hear about. Saved beside their device addresses (only they can read it);
// the hourly sender reads it with server access. Defaults match scripts/send_reminders.py.
const NOTIFY_DEFAULTS = { remind: true, lastCall: true, meetDay: true, meetChange: true, checkins: true, members: true, goals: false, asks: true, joins: true };
async function getNotifyPrefs() {
  try { const s = await getDoc(doc(fs, 'fcm', me.id)); return { ...NOTIFY_DEFAULTS, ...((s.exists() && s.data().prefs) || {}) } } catch (e) { return { ...NOTIFY_DEFAULTS } }
}
async function setNotifyPrefs(p) {
  const out = {}; for (const k of Object.keys(NOTIFY_DEFAULTS)) out[k] = p[k] !== false;
  await setDoc(doc(fs, 'fcm', me.id), { prefs: out, at: Date.now() }, { merge: true }); return out;
}

// One-time import of the export from the old claude.ai app. Owner only.
async function importOld(json, onProgress) {
  if (lower(me?.email) !== OWNER_EMAIL) throw new Error('Only the superadmin can import.');
  const data = typeof json === 'string' ? JSON.parse(json) : json;
  if (!data || data.app !== 'puneri-katta-export' || !data.docs) throw new Error('This is not an export file from the old app.');
  const ents = Object.entries(data.docs);
  // id map + invite list first, so members land on their old ids
  for (const [email, id] of Object.entries(data.idmap || {})) {
    const e = lower(email); if (!isEmail(e)) continue;
    await setDoc(doc(fs, 'idmap', e), { id, at: Date.now() });
    await setDoc(doc(fs, 'allow', e), { email: e, name: data.names?.[id] || '', by: 'import', at: Date.now() });
  }
  if (data.idmap) { const myOld = data.idmap[OWNER_EMAIL]; if (myOld && me.id !== myOld) { const stray = me.id; me.id = myOld; try { await deleteDoc(doc(fs, 'profiles', stray)) } catch (e) {} } }
  let n = 0, done = 0; const skipped = [], failed = [];
  // one write at a time: small data set, and each write is checked by the rules on its own
  for (const [p, d] of ents) {
    const s = segs(p);
    if (s.length % 2 || (s[0] === 'data' && s[1] === 'users' && s[2] !== me.id)) skipped.push(p); // others' private data stays private
    else { try { await setDoc(doc(fs, ...s), d); n++ } catch (e) { failed.push(p + ': ' + (e.code || e.message)) } }
    done++; if (onProgress && (done % 5 === 0 || done === ents.length)) onProgress(done, ents.length);
  }
  if (failed.length) throw new Error(failed.length + ' records could not be written, first: ' + failed[0]);
  return { written: n, skipped };
}

// ---------- sign-in gate ----------
function gate(html) {
  let g = $('#fbGate');
  if (!g) {
    g = document.createElement('div'); g.id = 'fbGate'; g.setAttribute('role', 'dialog'); g.setAttribute('aria-modal', 'true');
    g.style.cssText = 'position:fixed;inset:0;z-index:9999;background:var(--bg,#fdf8f1);display:flex;align-items:center;justify-content:center;padding:24px;overflow:auto';
    document.body.appendChild(g);
  }
  g.innerHTML = `<div style="max-width:420px;width:100%;text-align:center;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#2a2017">
    <img src="logo-256.png" alt="" width="88" height="88" style="border-radius:20px;margin-bottom:10px">
    <h1 style="font:600 26px/1.2 Georgia,serif;margin:0 0 4px">Puneri Katta</h1>
    <p style="margin:0 0 18px;color:#7a6a5a">ASCENT Trust Group · private check-ins</p>${html}</div>`;
  g.style.display = 'flex';
  return g;
}
const btn = (id, label, ghost) => `<button id="${id}" type="button" style="display:block;width:100%;margin:8px 0;padding:13px 16px;border-radius:12px;font:600 16px system-ui,sans-serif;cursor:pointer;${ghost ? 'background:transparent;color:#8a4520;border:1.5px solid #8a4520' : 'background:#8a4520;color:#fff;border:0'}">${label}</button>`;
const msg = t => `<p id="fbMsg" role="status" aria-live="polite" style="min-height:22px;margin:10px 0 0;color:#7a6a5a;font-size:14px">${esc(t || '')}</p>`;

function showSignIn(note) {
  const g = gate(`${note ? `<p style="background:#f5ecdd;border-radius:10px;padding:10px;font-size:14px">${esc(note)}</p>` : ''}
    ${btn('fbGoogle', 'Continue with Google')}
    <div style="margin:16px 0 6px;color:#7a6a5a;font-size:14px">or get a sign-in link by email</div>
    <label for="fbEmail" style="position:absolute;left:-9999px">Your email</label>
    <input id="fbEmail" type="email" autocomplete="email" placeholder="you@company.com" style="width:100%;box-sizing:border-box;padding:12px;border-radius:12px;border:1.5px solid #e3d6c3;font-size:16px">
    ${btn('fbLink', 'Email me a sign-in link', true)}${msg('')}
    <p style="font-size:13px;color:#7a6a5a;margin-top:14px">Invite only. Use the email your invite was sent to. This is the only link; bookmark it.</p>`);
  g.querySelector('#fbGoogle').onclick = async () => {
    const p = new GoogleAuthProvider(); p.setCustomParameters({ prompt: 'select_account' });
    // full-page redirect: works in in-app browsers (WhatsApp, Gmail), iPhone and home-screen apps, where pop-ups fail
    g.querySelector('#fbGoogle').disabled = true; g.querySelector('#fbMsg').textContent = 'Opening Google…';
    try { await signInWithRedirect(auth, p) } catch (e) { g.querySelector('#fbGoogle').disabled = false; g.querySelector('#fbMsg').textContent = 'Could not open Google sign-in: ' + (e.code || e.message) }
  };
  g.querySelector('#fbLink').onclick = async () => {
    const em = lower(g.querySelector('#fbEmail').value);
    if (!isEmail(em)) { g.querySelector('#fbMsg').textContent = 'Enter a valid email, like you@company.com.'; return }
    g.querySelector('#fbLink').disabled = true;
    try {
      await sendSignInLinkToEmail(auth, em, { url: location.origin + location.pathname, handleCodeInApp: true });
      try { localStorage.setItem(LS_EMAIL, em) } catch (x) {}
      g.querySelector('#fbMsg').textContent = `Link sent to ${em}. Open it on this device to sign in. Check spam if you don't see it in a minute.`;
    } catch (e) { g.querySelector('#fbLink').disabled = false; g.querySelector('#fbMsg').textContent = 'Could not send the link: ' + (e.code || e.message) }
  };
}

function showNotInvited(email) {
  const g = gate(`<p style="background:#f5ecdd;border-radius:10px;padding:12px;font-size:15px">You're signed in as <b>${esc(email)}</b>, but this email isn't on the group's invite list.</p>
    <p style="font-size:14px;color:#7a6a5a">If you were invited with another email, sign out and use that one. Otherwise ask Harish to invite this email.</p>
    ${btn('fbOut', 'Sign out and use another email', true)}`);
  g.querySelector('#fbOut').onclick = () => signOut(auth);
}

async function completeEmailLink() {
  if (!isSignInWithEmailLink(auth, location.href)) return;
  let em = null; try { em = localStorage.getItem(LS_EMAIL) } catch (x) {}
  if (!em) em = prompt('Confirm the email you asked the sign-in link for:');
  if (!em) return;
  try { await signInWithEmailLink(auth, lower(em), location.href); try { localStorage.removeItem(LS_EMAIL) } catch (x) {} }
  catch (e) { showSignIn('That sign-in link has expired or was already used. Ask for a new one.') }
  history.replaceState(null, '', location.pathname + location.hash);
}

async function onUser(u) {
  if (!u) { me = null; showSignIn(); return }
  const email = lower(u.email);
  if (!u.emailVerified && !(u.providerData || []).some(p => p.providerId === 'password' || p.providerId === 'emailLink')) { showSignIn('Please verify your email first.'); return }
  // invite list check (rules let you read only your own entry)
  let allowed = email === OWNER_EMAIL;
  if (!allowed) { try { allowed = (await getDoc(doc(fs, 'allow', email))).exists() } catch (e) { allowed = false } }
  if (!allowed) { me = null; showNotInvited(email); return }
  let id = u.uid;
  try { const m = await getDoc(doc(fs, 'idmap', email)); if (m.exists() && m.data().id) id = m.data().id } catch (e) {}
  me = { uid: u.uid, email, id, name: u.displayName || email.split('@')[0], photo: u.photoURL || '' };
  try { await setDoc(doc(fs, 'profiles', id), { name: me.name, at: Date.now() }, { merge: true }) } catch (e) {}
  registerSW();
  const g = $('#fbGate'); if (g) g.style.display = 'none';
  if (resolveReady) { const r = resolveReady; resolveReady = null; r() }
  else location.reload(); // switched account mid-session: start clean
}

async function start() {
  const res = await fetch('/__/firebase/init.json');
  if (!res.ok) throw new Error('Firebase config not found. Deploy with Firebase Hosting.');
  const cfg = await res.json();
  if (!cfg.appId) cfg.appId = '1:997457923916:web:b1576cbae3a830f24f89e9'; // registered web app (needed for reminders)
  // Run Google's sign-in hand-over on the app's own address, so browsers that block
  // cross-site storage (Safari, iPhone, privacy modes) keep the sign-in.
  if (location.hostname && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') cfg.authDomain = location.host;
  app = initializeApp(cfg);
  auth = getAuth(app);
  await setPersistence(auth, browserLocalPersistence);
  fs = initializeFirestore(app, { localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() }) });
  await completeEmailLink();
  try { await getRedirectResult(auth) } catch (e) { showSignIn('Google sign-in did not finish (' + (e.code || e.message) + '). Please try again, or use the email link.') ; }
  onAuthStateChanged(auth, u => { onUser(u).catch(e => showSignIn('Something went wrong: ' + (e.code || e.message))) });
}

if (!window.claude) {
  window.FB = { invite, uninvite, listInvites, importOld, pushState, enablePush, disablePush, getNotifyPrefs, setNotifyPrefs, isIOS, isStandalone, googleToken, hasGoogleToken, sttEngine, setSttEngine, sttEngines, signOut: () => signOut(auth), get email() { return me?.email || '' }, ownerEmail: OWNER_EMAIL };
  window.claude = Object.freeze({ use: name => useCap(name) });
  const go = () => start().catch(e => { gate(`${msg('')}`); $('#fbMsg').textContent = 'Could not start: ' + e.message });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go); else go();
}
