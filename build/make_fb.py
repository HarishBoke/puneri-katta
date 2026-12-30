#!/usr/bin/env python3
"""Turn the tested claude.ai app (tg/index.html) into the Firebase build.
Every patch must match exactly once, or the build stops."""
import re, shutil, sys
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'app', 'index.html')
OUT = os.path.join(ROOT, 'public', 'index.html')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
import glob
_parts = sorted(glob.glob(os.path.join(ROOT, 'app', 'parts', 'index.html.*')))
s = ''.join(open(p, encoding='utf-8').read() for p in _parts) if _parts else open(SRC, encoding='utf-8').read()

IMPBOX = '''<div class="notice" style="margin:0 0 16px;text-align:left"><b>Moving from the old claude.ai app?</b><p class="mut" style="font-size:13px;margin:4px 0 8px">Import its export file instead of setting up again. You then unlock with your existing passphrase.</p><input type="file" data-fbimp="1" accept="application/json,.json" aria-label="Export file from the old app"><span class="mut fbImpMsg" style="display:block;font-size:13px;margin-top:6px"></span></div>'''

def R(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f'PATCH FAILED ({n} matches, wanted {count}): {old[:90]!r}')
    s = s.replace(old, new)

# 1. load the Firebase layer before the app
R('</head>', '<script src="fb.js"></script>\n</head>')

# 2. start-up messages
R("status('Open this page on claude.ai to use it.')", "status('Loading…')")
R("status('Sign in to claude.ai to use the check-in board.')", "status('Please sign in.')")

# 3. invite link and text
R("const link=S.cfg.appUrl||'https://claude.ai/artifact/JwAsWus8VocfMhHQujwkUN';",
  "const link=location.origin.replace('.firebaseapp.com','.web.app')+'/';")  # always the main address
R("2. Sign in to Claude with this email address: ${em}. It's free.\\n   Use this same Claude account on your phone AND your laptop. If you ever see \"you can't view this page\", you are signed in with a different account: tap your profile in Claude, sign out, and sign in again as ${em}.",
  "2. Sign in with this email address: ${em}. Tap \"Continue with Google\" if it is a Gmail or Google Workspace address, or ask for a sign-in link by email. No password or app needed.\\n   Use this same email on your phone AND your laptop. If the app says your email is not on the invite list, sign out and use ${em}.")
R("<p class=\"mut\" style=\"font-size:13px;margin:8px 0 0\">Also add their email under Share on claude.ai so the link opens for them, and send the passphrase separately.",
  "<p class=\"mut\" style=\"font-size:13px;margin:8px 0 0\">Inviting puts their email on the group's invite list, so only they can sign in with it. Send the passphrase separately.")
R("Invite-only: share the page with a person, they ask to join here, you approve them.",
  "Invite-only: invite a person's email (below), they sign in and ask to join here, you approve them.")

# 4. invite = add to the invite list first; no 'Let Claude email it' queue here
R("const T=inviteText(nm,em),mail=",
  "try{await window.FB.invite(em,nm)}catch(x){return fieldErr('#iEm','Could not add this email to the invite list: '+(x?.code||x?.message||x))}\n const T=inviteText(nm,em),mail=")
R("if(queue){try{await put(`data/users/${S.me}/lists/invites/${uid()}`",
  "if(queue&&!window.FB){try{await put(`data/users/${S.me}/lists/invites/${uid()}`")
R("${S.owner&&!queue?'<button class=\"ghost sm\" id=\"iQ2\">Let Claude email it</button>':''}", "")

R("""${S.owner?'<button class="ghost" id="iQ">Let Claude email it (within the hour)</button>':''}""", "")

# 5. page link setting is automatic
R("||/^https:\\/\\/claude\\.ai\\//.test($('#c-url').value.trim())||fieldErr('#c-url','The page link should start with https://claude.ai/'))", "||true)")
R('placeholder="https://claude.ai/artifact/…"', 'placeholder="https://your-app.web.app"')

# 6. who am I + sign out
R("Signed in to Claude as <b>${esc(S.myEmail)}</b>. Use this same Claude account on your phone and laptop; the link never changes.</p>",
  "Signed in as <b>${esc(S.myEmail)}</b>. Use this same email on your phone and laptop; the link never changes. <button class=\"ghost sm\" id=\"fbOutBtn\" style=\"margin-left:6px\">Sign out</button></p>")

# 7. removing access also removes them from the invite list
#    (only after the admin confirms in the dialog; Cancel changes nothing)
R("'Remove access',true))writeRoster(ru,{ok:false}).then(",
  "'Remove access',true)&&(()=>{const _rem=S.contacts[ru]?.email;if(_rem)window.FB.uninvite(_rem).catch(()=>{});return true})())writeRoster(ru,{ok:false}).then(")

# 8. "Save to my Google Sheet": each member's own check-ins in a Sheet in their own Drive.
#    Uses Google's drive.file permission (the app can only see files it created). The data is
#    written from the member's own device; nothing passes through any server of ours.
R("function sheetSetupHTML(){", r"""const GS_TABS=['Check-ins','Points','Goals','Goal values'];
function gsRows(){const AR=['business','personal','family'],AN={business:'Business',personal:'Personal',family:'Family'};
 const fl=v=>Array.isArray(v)?v.map(x=>String(x).split('/').pop()).join(', '):'';
 const ci=[['Month','Submitted','Business pulse','Business feelings','Business notes','Personal pulse','Personal feelings','Personal notes','Family pulse','Family feelings','Family notes','Issue','Severity','Ask','Private areas']];
 const pts=[['Month','Area','Impact','Point','Number']],gv=[['Month','Goal','Value']];
 const months=Object.keys(S.full||{}).sort().reverse();
 for(const ym of months){const r=S.full[ym]||{},f=r.form||{},sec=f.sections||{};const row=[ym,r.at?new Date(r.at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'}):''];
  for(const a of AR){const x=sec[a]||{};row.push(x.pulse??'',fl(x.feelings),[x.text,x.nums].filter(Boolean).join(' | '));
   for(const p of(x.points||[]))if(p&&(p.t||p.n))pts.push([ym,AN[a],p.i>0?'\u2191':p.i<0?'\u2193':'\u2022',p.t||'',p.n||''])}
  const is=f.issue||{};row.push(is.title||'',is.sev??'',is.ask||'',AR.filter(a=>sec[a]&&sec[a].share===false).map(a=>AN[a]).join(', '));ci.push(row);
  for(const[gid,v]of Object.entries(f.gv||{})){const g=(S.myGoals||{})[gid];gv.push([ym,g?.title||gid,v])}}
 const gl=[['Goal','Area','Unit','Start','Target','Shared with group','Year']];
 for(const g of Object.values(S.myGoals||{}))gl.push([g.title||'',AN[g.area]||g.area||'',g.unit||'',g.start??'',g.target??'',g.share?'Yes':'No',g.year||'']);
 return{'Check-ins':ci,'Points':pts,'Goals':gl,'Goal values':gv}}
async function gsApi(tok,method,url,body){const r=await fetch('https://sheets.googleapis.com/v4/spreadsheets'+url,{method,headers:{Authorization:'Bearer '+tok,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
 if(!r.ok){const e=new Error('Google Sheets said '+r.status);e.status=r.status;throw e}return r.json()}
async function gsSync(interactive){const tok=await window.FB.googleToken(interactive);if(!tok)return'';let id=S.mySet?.gsheetId;
 if(id){try{await gsApi(tok,'GET','/'+id+'?fields=spreadsheetId')}catch(e){if(e.status===404||e.status===403)id=null;else throw e}}
 if(!id){const c=await gsApi(tok,'POST','',{properties:{title:'Puneri Katta \u2013 my check-ins'},sheets:GS_TABS.map(t=>({properties:{title:t,gridProperties:{frozenRowCount:1}}}))});id=c.spreadsheetId;
  S.mySet={...(S.mySet||{}),gsheetId:id};await put(`data/users/${S.me}/settings`,S.mySet)}
 const rows=gsRows();await gsApi(tok,'POST','/'+id+'/values:batchClear',{ranges:GS_TABS.map(t=>`'${t}'`)});
 await gsApi(tok,'POST','/'+id+'/values:batchUpdate',{valueInputOption:'RAW',data:GS_TABS.map(t=>({range:`'${t}'!A1`,values:rows[t]}))});
 S.mySet={...S.mySet,gsheetAt:Date.now()};put(`data/users/${S.me}/settings`,S.mySet).catch(()=>{});return id}
function gsUrl(){return S.mySet?.gsheetId?`https://docs.google.com/spreadsheets/d/${S.mySet.gsheetId}/edit`:''}
document.addEventListener('click',async e=>{const id=e.target&&e.target.id;if(id!=='gsSync'&&id!=='gsOff')return;const m=$('#gsMsg');
 if(id==='gsOff'){if(!await ask('Stop updating your Google Sheet?','The Sheet stays in your Drive. Delete it there if you want it gone.','Stop updating'))return;
  const x={...S.mySet};delete x.gsheetId;delete x.gsheetAt;S.mySet=x;try{await put(`data/users/${S.me}/settings`,x);toast('Your Google Sheet will no longer be updated','info');render()}catch(err){m.textContent='Could not save. Try again.'}return}
 e.target.disabled=true;m.textContent='Opening Google\u2026';
 try{const sid=await gsSync(true);if(!sid){m.textContent='Google sign-in was cancelled. Nothing changed.';e.target.disabled=false;return}
  m.innerHTML=`Done. <a href="${gsUrl()}" target="_blank" rel="noopener">Open my Google Sheet</a>`;toast('Your Google Sheet is up to date','ok');setTimeout(render,50)}
 catch(err){m.textContent='Could not update your Sheet: '+(err?.message||err)+'. Your check-ins are safe in the app; try again.';e.target.disabled=false}});
window.__gsAuto=async()=>{if(!S.mySet?.gsheetId||!window.FB?.hasGoogleToken?.())return false;try{await gsSync(false);return true}catch(e){return false}};
function sheetSetupHTML(){const id=S.mySet?.gsheetId,at=S.mySet?.gsheetAt;
 if(!id)return`<p class="mut" style="font-size:14px;margin:0 0 8px">Keep a private copy of every check-in you submit in a Google Sheet in <b>your own</b> Drive. Only you can open it. The app can reach only this one file, never the rest of your Drive.</p><button id="gsSync">Create my Google Sheet</button><span id="gsMsg" role="status" class="mut" style="display:block;font-size:13px;margin-top:6px"></span>`;
 return`<p style="font-size:14px;margin:0 0 8px"><a href="${gsUrl()}" target="_blank" rel="noopener"><b>Open my Google Sheet</b></a>${at?` <span class="mut">\u00b7 updated ${new Date(at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'numeric',minute:'2-digit'})}</span>`:''}</p><button id="gsSync" class="sm">Update my Sheet now</button> <button id="gsOff" class="ghost sm">Stop updating</button><span id="gsMsg" role="status" class="mut" style="display:block;font-size:13px;margin-top:6px"></span>`}
function _oldSheetSetupHTML(){""")
R("Your own data (check-ins, goals, journal) syncs both ways with a Google Sheet in your Drive. Group data stays in the app.",
  "Your own check-ins and goals, in a Sheet in your own Google Drive. Group data stays in the app.")
R("S.mySet.sheetId?' Your Google Sheet updates within the hour.':''",
  "S.mySet.gsheetId?' Updating your Google Sheet\u2026':''")
R("S.subMsg=msg;$('#subMsg').textContent=msg;",
  "S.subMsg=msg;$('#subMsg').textContent=msg;if(S.mySet.gsheetId)window.__gsAuto().then(ok=>{const t=ok?msg.replace(' Updating your Google Sheet\u2026',' Your Google Sheet is updated.'):msg.replace(' Updating your Google Sheet\u2026',' Tap \u201cUpdate my Sheet now\u201d in Settings to copy it to your Google Sheet.');S.subMsg=t;const el=$('#subMsg');if(el)el.textContent=t});")

# 8b. Built-in check-in review: free and private (runs on the member's own device, nothing is sent).
#     Scores each area and the issue out of 10 and says what is missing; below the group's bar it
#     warns and lets them submit anyway. Gemini (if a group ever opts in) replaces it.
R("let aiBusy=false;", r"""function localReview(f){const AN={business:'Business',personal:'Personal',family:'Family'},sec={},tips=[];const num=t=>/\d/.test(String(t||''));const wc=t=>String(t||'').trim().split(/\s+/).filter(Boolean).length;
 for(const[k]of AREAS){const s=f.sections[k]||{};try{sync(s)}catch(x){}const P=pts(s).filter(p=>String(p.t||'').trim()||String(p.n||'').trim());const words=P.reduce((a,p)=>a+wc(p.t),0)+wc(s.text);const miss=[];let sc=0;
  if(P.length)sc+=3;else miss.push('Add at least one point about what happened this month.');
  if(P.some(p=>num(p.n)||num(p.t))||num(s.nums))sc+=2;else if(k!=='business'&&words>=20)sc+=2;else miss.push(k==='business'?'Add a number (revenue, cash, margin, hires) so the group sees the size of the change.':'Add a detail or a number that shows what changed.');
  if(P.length&&P.every(p=>+p.i!==0))sc+=1;else if(P.length)miss.push('Mark each point as up, down or steady.');
  if((s.feelings||[]).length)sc+=2;else miss.push('Pick how it felt on the feeling wheel.');
  if(+s.pulse>0)sc+=1;else miss.push('Set your pulse (1\u201310).');
  if(words>=12)sc+=1;else if(P.length)miss.push('Say what changed and why, in a sentence or two.');
  sec[k]={score:sc,missing:miss}}
 const is=f.issue||{},ask=String(is.ask||'').trim(),im=[];let sc=0;
 if(String(is.title||'').trim())sc+=3;else im.push('Name the one issue you most want help with.');
 if(ask)sc+=3;else im.push('Write a clear ask: what do you want from the group?');
 if(ask&&(/\?/.test(ask)||/^(i need|need|help|looking|advice|how|what|which|should|can|could|introduc|connect|suggest|feedback|any)/i.test(ask)))sc+=2;else if(ask)im.push('Phrase the ask as a request, e.g. \u201cCan someone introduce me to\u2026\u201d or \u201cHow should I\u2026?\u201d');
 if(+is.sev>0)sc+=1;
 if(wc(ask)>=6)sc+=1;else if(ask)im.push('Add a little context to the ask so people know how to help.');
 sec.issue={score:sc,missing:im};
 const ks=['business','personal','family','issue'];const overall=Math.round(ks.reduce((a,k)=>a+sec[k].score,0)/4);
 ks.forEach(k=>{if(sec[k].missing[0])tips.push((k==='issue'?'Issue':AN[k])+': '+sec[k].missing[0])});
 return{overall,sections:sec,tips:tips.slice(0,4),local:true,at:Date.now()}}
let aiBusy=false;""")
R("function renderAI(){\n const c=$('#aiCard'),a=S.form?.ai;\n let h=`<h3>Claude's review</h3>`;",
  "function renderAI(){\n if(!sample&&S.form)S.form.ai=localReview(S.form);const c=$('#aiCard'),a=S.form?.ai;\n let h=sample?`<h3>Claude's review</h3>`:`<h3>Check-in review</h3><p class=\"mut\" style=\"font-size:13px;margin-top:-4px\">Checked on your phone. Nothing is sent anywhere.</p>`;")
R("""if(!sample)h+=`<p class="mut">In-app review isn't available on your account here. Use your own free Claude instead: copy your check-in, open a new chat on claude.ai, paste, and read the score and tips.</p><button class="ghost" id="aiCopy">Copy check-in for Claude</button><p class="mut" id="aiCopyMsg" style="font-size:13px"></p>`;\n else if(!a)""", "if(!a)")
R("\n h+=sample?`<button id=\"aiBtn\"", "\n if(!sample)h+=`<p class=\"mut\" style=\"font-size:13px;margin:14px 0 6px\">Want deeper feedback? Copy your check-in and paste it into your own Claude.</p><button class=\"ghost\" id=\"aiCopy\">Copy check-in for Claude</button><p class=\"mut\" id=\"aiCopyMsg\" style=\"font-size:13px\"></p>`;\n h+=sample?`<button id=\"aiBtn\"")
R("const c=$('#subCard');if(!S.form){c.innerHTML='';return}\n const ym=", "const c=$('#subCard');if(!S.form){c.innerHTML='';return}\n if(!sample)S.form.ai=localReview(S.form);const ym=")
R("const f=S.form,ym=S.formYm,a=f.ai;{const has=", "if(!sample)S.form.ai=localReview(S.form);const f=S.form,ym=S.formYm,a=f.ai;{const has=")
R(" $('#ciReview').classList.toggle('show',curStep==='review');", " $('#ciReview').classList.toggle('show',curStep==='review');if(curStep==='review'&&!sample&&S.form){try{renderAI();renderSubmit()}catch(x){}}")
R("Claude review: ${f.ai?.overall??'\u2014'}/10", "Review score: ${f.ai?.overall??'\u2014'}/10", 3)
R("Claude review: ${S.form.ai?.overall??'\u2014'}/10", "Review score: ${S.form.ai?.overall??'\u2014'}/10")

# 8c. Voice check-in: real speech to text (Whisper on the phone, or the browser's instant speech),
#     then sort the transcript into Business / Personal / Family / Issue on the phone for review.
R("'Records here. English or Hindi-English mix is fine.'",
  "(window.FB?.sttEngine?.()==='browser'?'Instant voice: words appear as you speak.':'Private: transcribed on your phone. English or Hindi-English mix is fine.')")
R("esc(micCap())}</span></div>", r"""esc(micCap())}</span></div>
 ${dict&&window.FB?.sttEngines?(()=>{const av=window.FB.sttEngines(),e=window.FB.sttEngine();return`<div class="row" style="gap:8px;align-items:center;margin-top:8px"><label for="vcEng" class="mut" style="margin:0;font-size:13px">Voice</label><select id="vcEng" style="width:auto;min-height:34px;font-size:13px;padding:4px 8px">${av.whisper?`<option value="whisper" ${e!=='browser'?'selected':''}>Private (on this phone)</option>`:''}${av.browser?`<option value="browser" ${e==='browser'||!av.whisper?'selected':''}>Instant (browser)</option>`:''}</select></div><p class="mut" style="font-size:12px;margin:4px 0 0">${e==='browser'||!av.whisper?'Instant voice sends your audio to Google (Chrome) or Apple (Safari) to turn it into text.':'Your voice never leaves this phone. The first time, a private voice model (about 75 MB) downloads once; use Wi-Fi.'}</p>`})():''}""")
R("Claude turns it into your check-in and asks about anything missing. You review before submitting.",
  "${sample?'Claude turns it into your check-in and asks about anything missing.':'The app sorts it into Business, Personal, Family and your issue, right on your phone.'} You review before submitting.")
R("<div class=\"acts\">${sample?`<button id=\"vcGo\"", "<div class=\"acts\">${!sample?`<button id=\"vcSort\">Sort into my check-in</button>`:''}${sample?`<button id=\"vcGo\"")
R("if(id==='vcGo'){vcExtract();return}", "if(id==='vcGo'){vcExtract();return}if(id==='vcSort'){vcLocal();return}")
R("function vcApply(r){", r"""const VFEEL=[[/\b(overwhelm\w*)/i,'Bad/Stressed/Overwhelmed'],[/\b(stress\w*|pressure[d]?)\b/i,'Bad/Stressed'],[/\b(tired|exhausted|sleeping badly|no sleep|sleepless)\b/i,'Bad/Tired'],[/\b(busy|rushed|hectic)\b/i,'Bad/Busy'],[/\b(bored)\b/i,'Bad/Bored'],
 [/\b(worr\w*)\b/i,'Fearful/Anxious/Worried'],[/\b(anxious|anxiety)\b/i,'Fearful/Anxious'],[/\b(nervous)\b/i,'Fearful/Threatened/Nervous'],[/\b(scared|afraid|fear)\b/i,'Fearful/Scared'],[/\b(insecure)\b/i,'Fearful/Insecure'],
 [/\b(frustrat\w*|annoyed|irritated)\b/i,'Angry/Frustrated'],[/\b(angry|furious|mad at)\b/i,'Angry/Mad'],[/\b(let down|betrayed)\b/i,'Angry/Let down'],[/\b(disappoint\w*)\b/i,'Disgusted/Disappointed'],
 [/\b(sad|unhappy|low)\b/i,'Sad'],[/\b(lonely|alone)\b/i,'Sad/Lonely'],[/\b(guilty)\b/i,'Sad/Guilty'],[/\b(hurt)\b/i,'Sad/Hurt'],
 [/\b(happy|joy\w*|delighted)\b/i,'Happy/Content/Joyful'],[/\b(proud)\b/i,'Happy/Proud'],[/\b(confident)\b/i,'Happy/Proud/Confident'],[/\b(hopeful|optimistic)\b/i,'Happy/Optimistic/Hopeful'],[/\b(grateful|thankful)\b/i,'Happy/Peaceful/Thankful'],[/\b(calm|peaceful|relaxed)\b/i,'Happy/Peaceful'],
 [/\b(excited|thrilled)\b/i,'Surprised/Excited'],[/\b(confused|unsure)\b/i,'Surprised/Confused'],[/\b(shocked)\b/i,'Surprised/Startled/Shocked']];
const VKW={business:/\b(business|revenue|sales|clients?|customers?|orders?|team|hir(?:e|es|ed|ing)|employees?|staff|cash|margins?|profits?|loss|pipeline|deals?|company|products?|market|investors?|funding|lakhs?|lacs?|crores?|cr|distributors?|vendors?|office|launch\w*|growth|costs?|gst|tax|bank|loan|work|startup|turnover|ebitda|payroll|plant|factory|project)\b|\u20b9/gi,
 personal:/\b(health|sleep\w*|gym|exercise|weight|stress\w*|anxious|tired|energy|meditat\w*|reading|books?|travel\w*|personally|myself|mind|mood|burnout|doctor|diet|walk\w*|running|yoga|personal|me time|hobby)\b/gi,
 family:/\b(family|wife|husband|kids?|sons?|daughters?|child|children|parents|mother|father|mom|dad|home|marriage|brother|sister|in-laws|wedding|school|baby|exams?)\b/gi};
const VASK=/\b(i need|need (?:help|advice|some|a|an|someone|to figure)|advice|looking for|how (?:do|should|can) i|should i|can (?:someone|anyone)|anyone (?:know|suggest|recommend)|suggest|recommend|introduc\w*|intro to|connect me|my ask|help me|want help|would love help)\b/i;
function localSort(text){const out={sections:{business:{points:[],feelings:[]},personal:{points:[],feelings:[]},family:{points:[],feelings:[]}},issue:{}};
 const parts=String(text||'').replace(/\s+/g,' ').replace(/([.!?;])\s+/g,'$1\n').split('\n').flatMap(x=>x.split(/\s+(?=(?:business|at work|work-wise|personally|on the personal side|my health|family|at home|my issue|the issue|my ask|i need|i want help|can someone|can anyone)\b)/i)).map(x=>x.trim().replace(/^(and|also|but|so)\s+/i,'')).filter(x=>x.replace(/[^a-z0-9]/gi,'').length>3);
 let last='business';const asks=[];
 for(const p of parts){if(VASK.test(p)){asks.push(p);continue}
  const sc={};for(const k of Object.keys(VKW))sc[k]=(p.match(VKW[k])||[]).length;let area=Object.keys(sc).sort((a,b)=>sc[b]-sc[a])[0];if(!sc[area])area=last;last=area;
  const up=(p.match(/\b(up|grew|grow\w*|increas\w*|better|improv\w*|won|gain\w*|higher|more|record|best|great|good|fine|profit\w*|closed|signed|hired)\b/gi)||[]).length,dn=(p.match(/\b(down|lost|los(?:e|ing)|drop\w*|fell|declin\w*|worse|bad|badly|struggl\w*|lower|less|worr\w*|delay\w*|churn\w*|missed|stress\w*|tired|sick|ill)\b/gi)||[]).length;
  const nm=(p.match(/(\u20b9\s?|rs\.?\s?)?\d[\d,]*(\.\d+)?\s?(%|percent|lakhs?|lacs?|crores?|cr|k|people|clients?|orders?|kg|hours?|days?)?/i)||[''])[0].trim();
  const sec=out.sections[area];sec.points.push({t:p.slice(0,400),n:nm.slice(0,60),i:dn>up?-1:up>dn?1:0});
  for(const[re,f]of VFEEL)if(re.test(p)&&!sec.feelings.includes(f))sec.feelings.push(f)}
 if(asks.length){const a=asks[0],title=a.replace(/^(my ask is|my issue is|the issue is|i need (?:some )?(?:advice|help|inputs?) (?:on|with|about|for)|i need to|i need|i want help (?:on|with)|can (?:someone|anyone) help me (?:with|on)?|looking for)\s*/i,'').replace(/[.?!]+$/,'');
  out.issue={title:(title.charAt(0).toUpperCase()+title.slice(1)).slice(0,120),sev:3,ask:asks.join(' ').slice(0,300)}}
 return out}
function vcLocal(){const t=($('#vcT')?.value||'').trim();if(!t){S.vc.msg='';return fieldErr('#vcT','Say or type your month first.')}S.vc.text=t;
 const r=localSort(t);const ex=S.form?.issue||{};if(String(ex.title||'').trim()&&r.issue.title){const add=r.issue.ask&&!String(ex.ask||'').includes(r.issue.ask)?r.issue.ask:'';r.issue={title:ex.title,sev:ex.sev||3,ask:[String(ex.ask||'').trim(),add].filter(Boolean).join(' ').slice(0,300)}}const n=vcApply(r);
 const c=k=>(r.sections[k]?.points||[]).length,AN={business:'Business',personal:'Personal',family:'Family'};
 const sum=['business','personal','family'].filter(k=>c(k)).map(k=>`${AN[k]} ${c(k)}`).concat(r.issue?.title?['your issue']:[]).join(', ');
 S.vc.done=true;S.vc.msg=n||r.issue?.title?` Sorted on your phone: ${sum}. Check each step and move anything that landed in the wrong place, then review and submit.`:' Nothing new to add from that. Add a little more detail and try again.';renderVoice()}
document.addEventListener('change',e=>{if(e.target&&e.target.id==='vcEng'){window.FB?.setSttEngine?.(e.target.value);renderVoice()}});
function vcApply(r){""")

# 9. in-app AI (Gemini) switch, off by default, with an honest privacy note
R('<label for="c-url">', '''<div style="border-top:1px solid var(--rule);margin:14px 0 4px;padding-top:12px"><b>In-app check-in review (Gemini)</b><p class="mut" style="font-size:13px;margin:4px 0 8px">Scores check-ins inside the app using Google's free Gemini tier. On the free tier Google may use what is sent to improve its products, and people at Google may read it. Leave this off to keep check-ins private; members can still use "Copy check-in for Claude" with their own Claude.</p><label class="chk"><input type="checkbox" id="c-ai" ${c.aiOn?'checked':''}> Turn on in-app review with Gemini</label></div>
 <label for="c-url">''')
R("if(id==='cSave'){if(!mgr())return;clearErrs($('#cfgForm'));if(!validCfg())return;const n=v=>+$(v).value;const x={...S.cfg,",
  "if(id==='cSave'){if(!mgr())return;clearErrs($('#cfgForm'));if(!validCfg())return;const n=v=>+$(v).value;const x={...S.cfg,aiOn:!!$('#c-ai')?.checked,")
R("const EDITK=['name',", "const EDITK=['aiOn','name',")

# 10. owner-only one-time import + invite list view
R('<h3>Members &amp; roles <span class="vis v-adm">Admins only</span></h3>',
  '''${S.owner?`<div class="card" id="fbImpCard" style="margin:0 0 14px;padding:12px"><b>Import from the old claude.ai app</b> <span class="vis v-adm">Superadmin only</span><p class="mut" style="font-size:13px;margin:4px 0 8px">One time: choose the export file Claude made. It brings over members, roles, settings and entries, and puts existing members on the invite list.</p><input type="file" data-fbimp="1" accept="application/json,.json" aria-label="Export file from the old app"><span class="mut fbImpMsg" style="display:block;font-size:13px;margin-top:6px"></span></div>`:''}
 <h3>Members &amp; roles <span class="vis v-adm">Admins only</span></h3>''')

R("if(!S.cfg.salt){L._set=S.admin?`<h2>Set up your group</h2>",
  "if(!S.cfg.salt){L._set=S.admin?`${S.owner?`" + IMPBOX + "`:''}<h2>Set up your group</h2>")

# 11. handlers for sign out and import (delegated, like the rest of the app)
R("if(id==='joinBtn'){",
  "if(id==='fbOutBtn'){if(await ask('Sign out?','You can sign in again any time with the same email.','Sign out'))window.FB.signOut().then(()=>location.reload());return}\n if(id==='joinBtn'){")
s = s.replace('</body>', '''<script>
document.addEventListener('change',async e=>{if(!e.target.matches||!e.target.matches('[data-fbimp]')||!e.target.files[0])return;const m=e.target.parentElement.querySelector('.fbImpMsg');
 if(!(await ask('Import the old app\\'s data?','This copies members, roles, settings and entries into this app. Run it once, before members start using the new app.','Import')))return;
 try{m.textContent='Reading…';const t=await e.target.files[0].text();const r=await window.FB.importOld(t,(a,b)=>{m.textContent='Importing '+a+' of '+b+'…'});m.textContent='Done: '+r.written+' records imported'+(r.skipped.length?', '+r.skipped.length+' private records left out (members\\' own drafts stay with them)':'')+'. Reloading…';toast('Import finished','ok');setTimeout(()=>location.reload(),1800)}
 catch(x){m.textContent='Import failed: '+(x?.code||x?.message||x);toast('Import failed','err')}});
</script>
</body>''', 1)

# 12. guide / privacy wording
R('Only what you ask it to review, through your own Claude account. Turn off "Help improve Claude" in Settings → Privacy so it is not us',
  'Nothing, unless you copy your check-in into your own Claude chat yourself. If the group turns on in-app review it goes to Google Gemini instead (see Settings). In your own Claude, turn off "Help improve Claude" in Settings → Privacy so it is not us')


# 13. installable app + push reminders
R('<script src="fb.js"></script>\n</head>', '<link rel="manifest" href="/manifest.webmanifest">\n<meta name="theme-color" content="#8a4520">\n<link rel="apple-touch-icon" href="/icon-192.png">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="Puneri Katta">\n<script src="fb.js"></script>\n</head>')
R('<button class=\"ghost sm\" id=\"fbOutBtn\" style=\"margin-left:6px\">Sign out</button></p>',
  '<button class=\"ghost sm\" id=\"fbOutBtn\" style=\"margin-left:6px\">Sign out</button></p><div id=\"fbPushBox\" class=\"notice\" style=\"font-size:13px;margin:0 0 10px\"></div>')
s = s.replace('</body>', """<script>
(function(){
 const box=()=>document.getElementById('fbPushBox');
 let busy=false;
 async function paint(){const b=box();if(!b||!window.FB||!window.FB.pushState||b.dataset.busy)return;
  const st=(await window.FB.pushState()).state;const bb=box();if(!bb)return;
  const msg={on:'<b>Notifications are on</b> for this device.',
   off:'<b>Notifications</b> \u2014 get check-in reminders and group news on this device.',
   blocked:'<b>Notifications are blocked</b> in this browser. Allow notifications for this site in the browser settings, then reload.',
   'ios-install':'<b>Notifications on iPhone:</b> tap the Share button, choose <b>Add to Home Screen</b>, open Puneri Katta from your home screen, then turn notifications on here.',
   unsupported:'This browser cannot show notifications. Try Chrome, Edge or Safari, or install the app to your home screen.'}[st]||'';
  const btn=st==='off'?'<button class="sm" id="fbPushOn" style="margin-top:8px">Turn on notifications</button>':st==='on'?'<button class="ghost sm" id="fbPushOff" style="margin-top:8px">Turn off on this device</button>':'';
  if(bb.dataset.st!==st){bb.dataset.st=st;bb.innerHTML=msg+'<br>'+btn+'<span id="fbPushMsg" role="status" style="display:block;margin-top:6px"></span><div id="fbPrefs"></div>';prefs()}}
 // What to notify me about: saved per person, used on every device where notifications are on.
 const adm=()=>{try{return !!window.PK_ROLE().admin}catch(x){return false}};
 const days=()=>{try{const r=window.PK_ROLE().remind||[7,3,2];return r.slice().sort((a,b)=>b-a).join(', ').replace(/, (\\d+)$/,' and $1')}catch(x){return '7, 3 and 2'}};
 const ROWS=()=>[['remind','Check-in reminders',days()+' days before your check-in closes, until you submit'],
  ['lastCall','Last-day reminder','The morning your check-in closes, if you have not submitted'],
  ['meetDay','Meeting day','The morning of the meeting, with the start time'],
  ['checkins','Check-ins submitted','When another member submits their check-in'],
  ['members','New members','When someone new is approved'],
  ['asks','Exchange posts','When a member posts a need, lead or recommendation'],
  ['goals','New goals','When a member sets a new goal'],
  ...(adm()?[['joins','Join requests','When someone asks to join and needs your approval (admins)']]:[])];
 let P=null;
 async function prefs(){const el=document.getElementById('fbPrefs');if(!el||!window.FB||!window.FB.getNotifyPrefs)return;
  if(!P)P=await window.FB.getNotifyPrefs();const e2=document.getElementById('fbPrefs');if(!e2)return;e2.dataset.adm=adm()?'1':'0';
  e2.innerHTML='<div style="border-top:1px solid var(--rule,#e5d9cc);margin:12px 0 6px;padding-top:10px"><b>What to notify me about</b> <span class="vis v-me">Only you</span></div>'+
   ROWS().map(([k,t,d])=>'<label style="display:flex;gap:10px;align-items:flex-start;padding:6px 0;cursor:pointer"><input type="checkbox" data-np="'+k+'" '+(P[k]!==false?'checked':'')+' style="width:20px;height:20px;margin:2px 0 0;flex:none;accent-color:var(--accent,#8a4520)"><span><b>'+t+'</b><br><span class="mut">'+d+'</span></span></label>').join('')+
   '<p class="mut" style="margin:6px 0 0">Reminders come at about 8:40 am. News comes within the hour, between 8 am and 10 pm. Notifications show names only, never what anyone wrote. Your choices apply to every device where notifications are on.</p><span id="fbPrefMsg" role="status" class="mut"></span>'}
 new MutationObserver(()=>{const b=box();if(b&&!b.dataset.st)paint();const e=document.getElementById('fbPrefs');if(e&&P&&e.dataset.adm!==(adm()?'1':'0'))prefs()}).observe(document.documentElement,{childList:true,subtree:true});
 document.addEventListener('change',async e=>{const k=e.target&&e.target.dataset&&e.target.dataset.np;if(!k||!P)return;P[k]=e.target.checked;const m=document.getElementById('fbPrefMsg');
  try{P=await window.FB.setNotifyPrefs(P);if(m)m.textContent='Saved.'}catch(x){e.target.checked=!e.target.checked;P[k]=e.target.checked;if(m)m.textContent='Could not save: '+(x&&(x.code||x.message)||x)}});
 document.addEventListener('click',async e=>{const id=e.target&&e.target.id;if(id!=='fbPushOn'&&id!=='fbPushOff')return;const b=box();b.dataset.busy=1;
  const m=document.getElementById('fbPushMsg');if(m)m.textContent=id==='fbPushOn'?'Turning on\\u2026':'Turning off\\u2026';
  try{const r=id==='fbPushOn'?await window.FB.enablePush():await window.FB.disablePush();delete b.dataset.busy;b.dataset.st='';await paint();
   toast(r.state==='on'?'Notifications turned on':r.state==='off'?'Notifications turned off':'Notifications not available here',r.state==='on'?'ok':'info')}
  catch(x){delete b.dataset.busy;const mm=document.getElementById('fbPushMsg');if(mm)mm.textContent='Could not turn on notifications: '+(x&&(x.code||x.message)||x)}});
})();
</script>
</body>""", 1)

# 14. Submit to read: once a member has submitted this month's check-in, they can read the other
#     submitted check-ins straight away. The month key, sealed with the group passphrase, sits at
#     early/{month}; Google's rules let a member read it only after their own check-in exists.
#     Everyone else (and viewers) still sees them from 15 minutes before the meeting.
R("const TLC={};\nasync function openSealed(){let changed=false;",
  "const TLC={},EARLY={};\nasync function openSealed(){let changed=false;\n for(const [ym,c] of Object.entries(S.ci[S.me]||{})){if(S.relKey[ym]||!c?._raw?.tl||!KEY)continue;const st=c._raw.submittedAt||c._raw.updatedAt||1;if(EARLY[ym]===st)continue;EARLY[ym]=st;try{const d=await db.doc('early/'+ym).get();if(d.exists){const p=await unsealObj(d.data().rel);if(p?.priv){S.relKey[ym]=p.priv;changed=true}}}catch(x){}}")
R("\n if(S.owner){const facs=",
  "\n if(S.owner)for(const ym of Object.keys(S.mk)){S.earlyPub=S.earlyPub||{};if(S.earlyPub[ym]||!S.mk[ym]?.priv)continue;S.earlyPub[ym]=1;try{const d=await db.doc('early/'+ym).get();if(!d.exists)await put('early/'+ym,{rel:await seal({priv:S.mk[ym].priv}),at:Date.now()})}catch(x){}}\n if(S.owner){const facs=")
R("Submitted and sealed. The group can open it when the meeting starts on ${fmtD(meetingFor(ym))}.`",
  "Submitted and sealed for everyone who hasn't checked in yet. You can now read the check-ins others have submitted, on the Meeting page; the whole group can from 15 minutes before the meeting on ${fmtD(meetingFor(ym))}.`")
R("<b>check-in${sealedN>1?'s':''} sealed until the meeting</b></p><p class=\"mut\">Opens ${fmtD(new Date(mt.getTime()-15*60e3))}, ${fmtT(new Date(mt.getTime()-15*60e3))}. Nobody's screen, admins included, shows them before then.</p>",
  "<b>check-in${sealedN>1?'s':''} sealed for now</b></p><p class=\"mut\">Submit your own check-in to read them now. Otherwise they open for everyone ${fmtD(new Date(mt.getTime()-15*60e3))}, ${fmtT(new Date(mt.getTime()-15*60e3))}.</p>")
R("Check-ins open 15 minutes before. The agenda", "Submit yours to read the others'; everyone's open 15 minutes before. The agenda")
R("Approved members, and only from 15 minutes before the meeting.", "Members who have submitted their own check-in for that month, and every approved member from 15 minutes before the meeting.")
R("check-ins from 15 minutes before the meeting,", "check-ins once you have submitted yours (everyone from 15 minutes before the meeting),")

# 15. "How it works" page (/how-it-works/: video and screens, sample data only), linked from Help
#     and from the passphrase screen so new members can see it before they get in.
R("<p>Write once a month, Claude helps you sharpen it, and the group reads it only at the meeting.</p>",
  "<p>Write once a month, at least 48 hours before the meeting. Once you submit, you can read the others' check-ins.</p><p style=\"margin:10px 0 14px\"><a href=\"/how-it-works/\" style=\"display:inline-block;background:var(--accent,#8a4520);color:#fff;font-weight:700;text-decoration:none;padding:10px 18px;border-radius:999px\">&#9654; Watch how it works</a></p>")
R("New here? <a href=\"#guide\">See how it works</a>.", "New here? <a href=\"/how-it-works/\">See how it works</a>.")

# 16. Notification choices (My profile): the page script outside the app's block asks only whether
#     this person is an admin and what the reminder days are.
R("\ninit();\n}\n</script>", "\nwindow.PK_ROLE=()=>({admin:!!(S.owner||S.admin||isFac()),remind:(S.cfg&&S.cfg.remind)||null});\ninit();\n}\n</script>")

# QA round 2 fixes live in their own file
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa_round2.py'), encoding='utf-8').read())
open(OUT, 'w', encoding='utf-8').write(s)
import base64
for f in ('logo-256.png', 'logo-64.png'):
    open(os.path.join(ROOT, 'public', f), 'wb').write(base64.b64decode(open(os.path.join(ROOT, 'app', f + '.b64')).read()))
print('OK', len(s), 'bytes ->', OUT)
