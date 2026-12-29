// Fake firebase/app and firebase/ai for tests
export function initializeApp(cfg) { window.__fbCfg = cfg; return { cfg } }
export class GoogleAIBackend {}
export function getAI() { return {} }
export function getGenerativeModel() {
  return { generateContent: async p => { window.__aiPrompts = (window.__aiPrompts || []).concat([p]); return { response: { text: () => JSON.stringify(window.__aiReply || { overall: 7, sections: { business: { score: 7, missing: [] }, personal: { score: 7, missing: [] }, family: { score: 7, missing: [] }, issue: { score: 7, missing: [] } }, tips: ['Add numbers'] }) } } } }
}
