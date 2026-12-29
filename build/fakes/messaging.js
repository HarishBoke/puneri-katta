// Fake firebase/messaging for tests
export async function isSupported() { return true }
export function getMessaging() { return {} }
export async function getToken(m, o) { window.__vapid = o && o.vapidKey; return 'fake-token-' + (window.__fakeUser ? window.__fakeUser.uid : 'x') }
