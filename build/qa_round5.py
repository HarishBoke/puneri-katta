# QA round 5 fixes (Harish's live testing, 31 Dec evening), applied after qa_round4.py.

# Q5-01 Agenda editor: clicking into a box no longer redraws the editor (which threw the cursor out, so new
# items could not be typed into). After "+ Add item" the new item's name is selected, ready to type.
R("$('#agenda').addEventListener('click',async e=>{const ym=$('#mtYm').value||nextYm(),d=e.target.dataset;if(!mgr())return;",
  "$('#agenda').addEventListener('click',async e=>{if(/^(INPUT|TEXTAREA|SELECT|OPTION)$/.test(e.target.tagName))return;const ym=$('#mtYm').value||nextYm(),d=e.target.dataset;if(!mgr())return;")
R(" renderAgenda(ym)});", " renderAgenda(ym);if(e.target.id==='aeAdd'){const ins=document.querySelectorAll('#agenda [data-f=\"t\"]'),n=ins[ins.length-1];if(n){n.focus();n.select()}}});")

# Q5-02 Exchange replies show at once with a confirmation; the box is cleared and let go; no double sends;
# you can delete your own reply.
R("{const at=Date.now();await putS(`xch/${S.me}/r/${uid()}`,{at},{pid:d.rsend,owner:d.own,text:t,at})}inp.value=''}",
  "if(e.target.disabled)return;e.target.disabled=true;try{const at=Date.now(),rid=uid(),r={pid:d.rsend,owner:d.own,text:t,at};await putS(`xch/${S.me}/r/${rid}`,{at},r);S.reps[S.me]={...(S.reps[S.me]||{}),[rid]:r};inp.value='';inp.blur();renderExchange();toast('Reply sent','ok')}catch(err){toast('Could not send your reply. Check your connection and try again.','err')}finally{e.target.disabled=false}return}\n if(d.rdel){if(!await ask('Delete this reply?','It is removed for everyone.','Delete'))return;try{await del(`xch/${S.me}/r/${d.rdel}`);if(S.reps[S.me])delete S.reps[S.me][d.rdel];renderExchange();toast('Reply deleted','ok')}catch(err){toast('Could not delete the reply.','err')}return}")
R("${rs.map(r=>`<div class=\"rep\"><b>${esc(name(r.u))}:</b> ${esc(r.text)}</div>`).join('')}",
  "${rs.map(r=>`<div class=\"rep\"><b>${esc(name(r.u))}:</b> ${esc(r.text)}${r.u===S.me?` <button type=\"button\" class=\"lnk\" style=\"font-size:13px\" data-rdel=\"${esc(r.id)}\" aria-label=\"Delete my reply\">Delete</button>`:''}</div>`).join('')}")
# Enter in a reply box sends it.
R("$('#xList').addEventListener('click',async e=>{const d=e.target.dataset;",
  "$('#xList').addEventListener('keydown',e=>{if(e.key==='Enter'&&e.target.dataset?.rin){e.preventDefault();document.querySelector(`[data-rsend=\"${CSS.escape(e.target.dataset.rin)}\"]`)?.click()}});\n$('#xList').addEventListener('click',async e=>{const d=e.target.dataset;")

# Q5-03 Exchange filters: "Open needs" vs "All needs", with counts.
R("['openneed','Open needs'],...Object.entries(KINDS).map(([k,v])=>[k,v[0]+'s'])",
  "...(()=>{const A=allPosts(),n=f=>A.filter(f).length;return[['openneed',`Open needs (${n(p=>p.kind==='need'&&p.status!=='done')})`],...Object.entries(KINDS).map(([k,v])=>[k,`${k==='need'?'All needs':v[0]+'s'} (${n(p=>p.kind===k)})`])]})()")

# Q5-04 Toasts: a new message replaces "Submitting…" and any earlier version of the same message, so one action shows one toast.
R("const el=document.createElement('div');el.className='toast t-'+type;",
  "{const k=t.slice(0,40);[...box.children].forEach(c=>{const ct=c.textContent.slice(1).trim();if(c.classList.contains('t-info')||ct.slice(0,40)===k)c.remove()})}const el=document.createElement('div');el.className='toast t-'+type;")

# Q5-05 Check-in review: pulse shown as its own pill (not next to a bar), issue severity shown, and the quality bar is a
# thin blue bar labelled "quality", so "pulse 1/10" never sits above a full brown bar.
R("${k!=='issue'&&S.form?.sections?.[k]?.pulse?` <span class=\"mut\" style=\"font-weight:400;font-size:13px\">· your pulse ${esc(S.form.sections[k].pulse)}/10</span>`:''}",
  "${k!=='issue'&&S.form?.sections?.[k]?.pulse?` <span class=\"pill\" style=\"font-weight:600;font-size:12px\">Your pulse ${esc(S.form.sections[k].pulse)}/10</span>`:''}${k==='issue'&&S.form?.issue?.title?` <span class=\"pill\" style=\"font-weight:600;font-size:12px\">Severity ${esc(S.form.issue.sev||1)} · ${esc(SEV[S.form.issue.sev||1])}</span>`:''}")
R('<div class="bar"><b style="width:${Math.max(0,Math.min(10,+x.score||0))*10}%"></b></div>',
  '<div class="bar qbar" role="img" aria-label="Check-in quality ${esc(x.score)} out of 10"><b style="width:${Math.max(0,Math.min(10,+x.score||0))*10}%"></b></div>')
R(".md ul,.md ol{margin:4px 0 8px}", ".md ul,.md ol{margin:4px 0 8px}.qbar{height:5px!important;background:#e6e9f0!important}.qbar b{background:#6b84b0!important}")

# Q5-06 Meeting page: a member's goal updates for the month appear as a "Goals" section on their check-in card.
R("</p>`:''}</details>`:''}</article>`",
  "</p>`:''}</details>`:''}${(()=>{const gv=c.gv||{},G=allGoals().filter(g=>g.u===c.id&&gv[g.gid]!=null&&gv[g.gid]!=='');return G.length?`<details class=\"ciGoals\"><summary>Goals <span class=\"mut\">· ${G.length} updated</span></summary><ul class=\"tight\">${G.map(g=>`<li><b>${esc(g.x.title)}</b>: ${esc(gv[g.gid])} ${esc(g.x.unit||'')} <span class=\"mut\">(target ${esc(g.x.target)})</span></li>`).join('')}</ul></details>`:''})()}</article>`")

# Q5-07 Home "Your last pulse": says it is the pulse of the three areas, and shows the issue and its severity too.
R("+`<p class=\"mut\" style=\"font-size:13px;margin:8px 0 0\">${esc(ymLabel(fm))}${ff.ai?.overall?` · check-in quality ${esc(ff.ai.overall)}/10`:''}</p>`+myTrend()",
  "+(ff.issue?.title?`<p style=\"font-size:14px;margin:8px 0 0\"><span class=\"mut\">Issue:</span> ${esc(ff.issue.title.length>60?ff.issue.title.slice(0,60)+'\u2026':ff.issue.title)} <span class=\"pill\" style=\"font-size:12px\">Severity ${esc(ff.issue.sev||1)} · ${esc(SEV[ff.issue.sev||1])}</span></p>`:'')+`<p class=\"mut\" style=\"font-size:13px;margin:8px 0 0\">${esc(ymLabel(fm))} · how each area felt (1\u201310)${ff.ai?.overall?` · check-in quality ${esc(ff.ai.overall)}/10`:''}</p>`+myTrend()")

# Q5-08 Meeting changes: if the date, time or agenda of the next meeting changes after you saw it, a banner says so,
# with "Update my calendar" (or "Add to my calendar"). Remembered per device.
R("function renderHero(){", r"""function meetSig(ym){try{return meetingFor(ym).getTime()+'|'+agendaFor(ym).map(r=>(r.t||'')+':'+(+r.m||0)).join(',')}catch(x){return''}}
function renderMeetChange(){try{const ym=nextYm(),sig=meetSig(ym),k='pk:msig:'+ym;if(!sig||!S.me||!S.members?.[S.me])return;let seen=null;try{seen=localStorage.getItem(k)}catch(x){}
 let b=document.getElementById('mChg');if(seen==null){try{localStorage.setItem(k,sig)}catch(x){}if(b)b.remove();return}
 if(seen===sig){if(b)b.remove();return}
 const mt=meetingFor(ym),mins=agendaFor(ym).reduce((a,r)=>a+(+r.m||0),0),end=new Date(mt.getTime()+Math.max(+S.cfg.meetMins||180,mins)*60e3),had=calAdded(ym);
 const h=`<b>The ${esc(ymLabel(ym))} meeting was updated.</b> Now ${esc(fmtD(mt))}, ${esc(fmtT(mt))}\u2013${esc(fmtT(end))}. Check the agenda on the Meeting page.<div class="acts" style="margin-top:8px"><a class="btn sm" style="display:inline-flex;align-items:center;text-decoration:none" target="_blank" rel="noopener" data-mchg="cal" data-calym="${esc(ym)}" href="${esc(calUrl(ym))}">${had?'Update my calendar':'Add to my calendar'}</a><a class="btn ghost sm" style="display:inline-flex;align-items:center;text-decoration:none" href="#meeting" data-mchg="ok">See the agenda</a><button type="button" class="ghost sm" data-mchg="ok">Got it</button></div>`;
 if(!b){b=document.createElement('div');b.id='mChg';b.className='notice';b.setAttribute('role','status');b.style.margin='10px 0';const m=document.querySelector('main');if(m)m.prepend(b)}if(b.dataset.h!==h){b.innerHTML=h;b.dataset.h=h}}catch(x){}}
document.addEventListener('click',e=>{const t=e.target.closest&&e.target.closest('[data-mchg]');if(!t)return;const ym=nextYm();try{localStorage.setItem('pk:msig:'+ym,meetSig(ym))}catch(x){}setTimeout(()=>{const b=document.getElementById('mChg');if(b)b.remove()},200)});
function renderHero(){setTimeout(renderMeetChange,0);""")

# Q5-08 (cont.): members can choose a push notification for meeting changes.
R("['meetDay','Meeting day','The morning of the meeting, with the start time'],",
  "['meetDay','Meeting day','The morning of the meeting, with the start time'],\n  ['meetChange','Meeting changes','When the date, time or agenda of the next meeting changes'],")

# Round 6 fixes live in their own file.
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa_round6.py'), encoding='utf-8').read())
