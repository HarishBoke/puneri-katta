# QA round 4 fixes (Harish's live testing, 31 Dec), applied after qa_round3.py.
import re as _re

# Q4-01 Typing in Settings (invite form, group settings, profile) is no longer wiped when the page refreshes
# itself because new data arrived (a member joined, calendar status, roster change).
R("function renderSetup(){", r"""function keepForm(sel){const el=document.querySelector(sel);if(!el)return()=>{};const v={},act=document.activeElement,aid=act&&el.contains(act)&&act.id?act.id:null;let ss=null;try{ss=aid?act.selectionStart:null}catch(x){}
 el.querySelectorAll('input,textarea,select').forEach(i=>{if(!i.id||i.type==='file'||i.type==='hidden')return;const d=i.type==='checkbox'||i.type==='radio'?i.checked!==i.defaultChecked:i.tagName==='SELECT'?[...i.options].some(o=>o.selected!==o.defaultSelected):i.value!==i.defaultValue;if(d)v[i.id]=i.type==='checkbox'||i.type==='radio'?i.checked:i.value});
 return()=>{for(const[k,x]of Object.entries(v)){const i=document.getElementById(k);if(!i)continue;if(i.type==='checkbox'||i.type==='radio')i.checked=x;else if(i.value!==x)i.value=x}if(aid){const i=document.getElementById(aid);if(i&&document.activeElement!==i){i.focus({preventScroll:true});try{if(ss!=null)i.setSelectionRange(ss,ss)}catch(x){}}}}}
function renderSetup(){const _a=keepForm('#cfgForm'),_b=keepForm('#profCol'),_c=keepForm('#grpCol');try{return renderSetup0()}finally{_a();_b();_c()}}
function renderSetup0(){""")

# Q4-02 Invites: add "Open in Gmail" (works on any computer or phone browser). The app itself never sends email.
R('href="${esc(mail)}">Open my mail app</a>',
  'href="${esc(mail)}">Open my mail app</a><a class="btn ghost sm" style="display:inline-flex;align-items:center;text-decoration:none" target="_blank" rel="noopener" href="${esc(\'https://mail.google.com/mail/?view=cm&fs=1&to=\'+encodeURIComponent(em)+\'&su=\'+encodeURIComponent(T.subject)+\'&body=\'+encodeURIComponent(T.body))}">Open in Gmail</a>')

# Q4-03 Calendar: automatic invites from the app depended on a job that no longer runs, so the switch did nothing.
# Say plainly how invites work now; keep the stored account so nothing is lost.
R("<label class=\"chk\"><input type=\"checkbox\" id=\"c-cal\" ${c.calOn?'checked':''}> Send calendar invites to members</label>", "")
R("<label for=\"c-calo\">Calendar account that sends the invites</label><input id=\"c-calo\" type=\"email\" value=\"${esc(c.calOwner||'harish.ivision@gmail.com')}\">",
  "<input id=\"c-calo\" type=\"hidden\" value=\"${esc(c.calOwner||'')}\">")
s = _re.sub(r"\$\{\(\(\)=>\{const s=calStat\(\);return s\?\.at\?.*?Not synced yet\.</p>`\}\)\(\)\}", "", s, count=1)
R("One Google Calendar sends the monthly meeting as a repeating invite, plus every group event, to all members. New members get the invites automatically when approved; changes and cancellations update everyone's calendar.",
  "The monthly meeting invite is a repeating event in the superadmin's Google Calendar with every member as a guest. When someone new joins, the superadmin adds them to that event. Anyone can also tap \u201cAdd to my calendar\u201d on the Meeting page or on any event.")
s = s.replace("S.cfg.calOn", "(false&&S.cfg.calOn)")

# Q4-04 Fund: a payment counts towards the period you choose (default: the period being shown), not the period of the payment date.
R('<label for="lBy" id="lByL">', '<label for="lQ" id="lQL">Counts towards</label><select id="lQ">${fundQOpts(E?.q||S.dueQ||quarter(today()))}</select>\n  <label for="lBy" id="lByL">')
R("document.querySelectorAll('#lKindSeg button')", "if($('#lQ')){$('#lQ').style.display=ex?'none':'';$('#lQL').style.display=ex?'none':''}document.querySelectorAll('#lKindSeg button')")
R("x.q=quarter(date)", "x.q=$('#lQ')?.value||quarter(date)")
R("function lKindUI(){", """function fundQOpts(sel){const st=(S.cfg.period||'half')==='half'?6:3,L=[];for(let i=-1;i<=3;i++){const d=new Date();d.setDate(1);d.setMonth(d.getMonth()-st*i);L.push(quarter(d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')))}if(sel&&!L.includes(sel))L.push(sel);return L.map(q=>`<option value="${q}" ${q===sel?'selected':''}>${pLabel(q)}</option>`).join('')}
function lKindUI(){""")

# Q4-05 "Who's in this month": the grey "not yet" dot is clearly visible.
R(".who span i{width:9px;height:9px;border-radius:50%;background:var(--rule)}", ".who span i{width:10px;height:10px;border-radius:50%;background:#8c8178;box-shadow:0 0 0 2px #fff}")

# Q4-06 Group sub-tabs wrap on phones, so "About Puneri Katta" is never cut off.
R(".md ul,.md ol{margin:4px 0 8px}", ".md ul,.md ol{margin:4px 0 8px}@media(max-width:600px){.gsub{flex-wrap:wrap;overflow-x:visible}}")

# Q4-07 Meeting notes keep the whole pasted summary (they were cut to 600 characters).
R("summary:raw.slice(0,600)", "summary:raw.slice(0,20000)")
R("In-app Claude is not available here. Fill the boxes below from the summary.", "The full summary is in the box below. Add decisions and action items if you like, then save.")

# Q4-08 Year in review: instead of "Needs Claude access", give a ready-to-paste prompt with the member's own year.
R("if(!sample){o.textContent='Needs Claude access for this page.';return}", r"""if(!sample){const y=String(new Date().getFullYear()),ms=Object.keys(S.full||{}).filter(m=>m.startsWith(y)).sort();if(!ms.length){o.textContent='No submitted check-ins this year yet. Your year in review is ready once you have submitted at least one.';return}
 const L=[`Please write my personal year in review for ${y}: warm and honest, about 300 words. Cover what went well, what was hard, patterns across business, personal and family life, how my feelings moved, and 3 things to focus on next year. My monthly check-ins from my founders' Trust Group follow.`,''];
 for(const m of ms){const f=S.full[m]?.form||{};L.push(`## ${ymLabel(m)}`);for(const[k,l]of AREAS){const a=f.sections?.[k]||{};L.push(`${l}: pulse ${a.pulse||'-'}/10${(a.feelings||[]).length?' · felt '+a.feelings.join(', '):''}`);for(const p of pts(a))if(p.t)L.push(`- ${p.t}${p.n?' ('+p.n+')':''}${p.i>0?' (up)':p.i<0?' (down)':''}`)}if(f.issue?.title)L.push(`Issue: ${f.issue.title}${f.issue.ask?' | ask: '+f.issue.ask:''}`);L.push('')}
 const gs=allGoals().filter(g=>g.u===S.me);if(gs.length){L.push('## My goals');for(const g of gs)L.push(`- ${g.x.title}: from ${g.x.start??'?'} to ${g.x.target??'?'} ${g.x.unit||''}`.trim())}
 o.innerHTML=`<p class="mut" style="font-size:13px;white-space:normal;margin:0 0 6px">Writing it needs an AI assistant. Copy this (only your own check-ins and goals) and paste it into Claude. Nothing leaves this page until you paste it.</p><textarea readonly id="yrTxt" aria-label="Year in review prompt" style="width:100%;min-height:160px;font-size:13px" onclick="this.select()">${esc(L.join('\n'))}</textarea>`;$('#yrCopy').textContent='Copy for Claude';$('#yrCopy').style.display='';return}""")
R("navigator.clipboard?.writeText($('#yrOut').textContent)", "navigator.clipboard?.writeText($('#yrTxt')?.value||$('#yrOut').textContent)")
R(" Admins can switch on automatic invites under Settings → Group.", "")

# Q4-04 (cont.): dues and the ledger use the chosen period first, then fall back to the payment date (older entries have no period).
s = s.replace("(l.date?quarter(l.date):l.q)", "(l.q||(l.date&&quarter(l.date)))")
s = s.replace("pLabel(l.date?quarter(l.date):l.q)", "pLabel(l.q||(l.date&&quarter(l.date)))")
# Q4-08 (cont.): use the last 12 months of check-ins (a January check-in written in December still counts).
R("if(!sample){const y=String(new Date().getFullYear()),ms=Object.keys(S.full||{}).filter(m=>m.startsWith(y)).sort();if(!ms.length){o.textContent='No submitted check-ins this year yet. Your year in review is ready once you have submitted at least one.';return}",
  "if(!sample){const ms=Object.keys(S.full||{}).sort().slice(-12),y=ms.length?(ms[0].slice(0,4)===ms[ms.length-1].slice(0,4)?ms[0].slice(0,4):ms[0].slice(0,4)+'\u2013'+ms[ms.length-1].slice(0,4)):'';if(!ms.length){o.textContent='No submitted check-ins yet. Your year in review is ready once you have submitted at least one.';return}")

# Round 5 fixes live in their own file.
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa_round5.py'), encoding='utf-8').read())
