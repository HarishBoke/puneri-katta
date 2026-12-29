// Fake Firebase Auth for tests. The test sets window.__fakeUser (who "Google" signs in as).
export const auth = { currentUser: null };
const cbs = [];
const persisted = () => { try { return JSON.parse(sessionStorage.getItem('FAKEAUTH') || 'null') } catch (e) { return null } };
const setUser = u => { auth.currentUser = u; try { sessionStorage.setItem('FAKEAUTH', JSON.stringify(u)) } catch (e) {} cbs.forEach(f => f(u)) };
window.__auth = { links: [], setUser };
export function getAuth() { return auth }
export const browserLocalPersistence = {};
export async function setPersistence() {}
export function onAuthStateChanged(a, f) { cbs.push(f); auth.currentUser = persisted(); setTimeout(() => f(auth.currentUser), 0); return () => {} }
export class GoogleAuthProvider { setCustomParameters() {} }
export async function signInWithPopup() {
  const u = window.__fakeUser; if (!u) { const e = new Error('popup closed'); e.code = 'auth/popup-closed-by-user'; throw e }
  setUser({ uid: u.uid, email: u.email, emailVerified: true, displayName: u.name || null, photoURL: null, providerData: [{ providerId: 'google.com' }] });
}
export async function signInWithRedirect() { return signInWithPopup() }
export async function sendSignInLinkToEmail(a, email, s) { window.__auth.links.push({ email, url: s.url }) }
export function isSignInWithEmailLink(a, href) { return /[?&]fakeLink=/.test(href) }
export async function signInWithEmailLink(a, email) { setUser({ uid: 'L_' + email.replace(/\W/g, ''), email, emailVerified: true, displayName: null, photoURL: null, providerData: [{ providerId: 'emailLink' }] }) }
export async function getRedirectResult() { return null }
export async function signOut() { setUser(null) }
