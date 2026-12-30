# QA round 2 fixes (BUG-01 to BUG-10), applied by build/make_fb.py after its own patches.
# Each R() must match exactly once in the page, or the build stops.

# BUG-01: the review score is about how complete the check-in is, not the member's pulse.
R("/10 overall${a.stale", "/10 check-in quality${a.stale")
R("<b>${k[0].toUpperCase()+k.slice(1)}</b><span>${esc(x.score)}/10</span>",
  "<b>${k[0].toUpperCase()+k.slice(1)}${k!=='issue'&&S.form?.sections?.[k]?.pulse?` <span class=\"mut\" style=\"font-weight:400;font-size:13px\">· your pulse ${esc(S.form.sections[k].pulse)}/10</span>`:''}</b><span><span class=\"mut\" style=\"font-size:13px\">quality</span> ${esc(x.score)}/10</span>")
R("<p class=\"mut\" style=\"font-size:13px;margin-top:-4px\">Checked on your phone. Nothing is sent anywhere.</p>",
  "<p class=\"mut\" style=\"font-size:13px;margin-top:-4px\">Checked on your phone. Nothing is sent anywhere.</p><p class=\"mut\" style=\"font-size:13px\">This scores how complete and clear your check-in is (numbers, impact, feelings, a clear ask). It is not your pulse: your own 1\u201310 ratings are shown beside each area.</p>")
R("Claude quality ${esc(ff.ai.overall)}/10", "check-in quality ${esc(ff.ai.overall)}/10")

# BUG-02: "Trends" on Home opens the member's own pulse history, not the Goals page.
R('<a href="#goals">Trends ›</a>', '<a href="#home" data-trend="1">Trends ›</a>')
R("""`<p class="mut" style="font-size:13px;margin:8px 0 0">${esc(ymLabel(fm))}${ff.ai?.overall?` · check-in quality ${esc(ff.ai.overall)}/10`:''}</p>`""",
  """`<p class="mut" style="font-size:13px;margin:8px 0 0">${esc(ymLabel(fm))}${ff.ai?.overall?` · check-in quality ${esc(ff.ai.overall)}/10`:''}</p>`+myTrend()""")
R("function renderHero(){", """function myTrend(){const ms=Object.keys(S.full||{}).sort().slice(-6);if(!ms.length)return'';
 return`<details class="flog" id="hTrend" style="margin-top:10px"><summary>Your pulse, last ${ms.length} month${ms.length>1?'s':''}</summary><table class="trend" style="width:100%;border-collapse:collapse;font-size:14px;margin-top:6px"><thead><tr><th style="text-align:left">Month</th>${AREAS.map(([k,l])=>`<th>${esc(l)}</th>`).join('')}</tr></thead><tbody>${ms.map(m=>{const f=S.full[m]?.form||{};return`<tr><td>${esc(ymLabel(m))}</td>${AREAS.map(([k])=>{const v=f.sections?.[k]?.pulse;return`<td style="text-align:center">${v?esc(v):'\u2014'}</td>`}).join('')}</tr>`}).join('')}</tbody></table></details>`}
document.addEventListener('click',e=>{const t=e.target.closest&&e.target.closest('[data-trend]');if(!t)return;e.preventDefault();const d=document.getElementById('hTrend');if(d){d.open=true;d.scrollIntoView({behavior:'smooth',block:'center'})}else toast('Your trend shows after your first check-in.','info')});
function renderHero(){""")

# BUG-03: length limits on Exchange posts, long words wrap, long details fold behind "Read more".
R('<input id="xTitle" placeholder', '<input id="xTitle" maxlength="120" placeholder')
R('<textarea id="xDet" style="min-height:80px"', '<textarea id="xDet" maxlength="2000" style="min-height:80px"')
R('data-rin="${esc(p.id)}" placeholder', 'data-rin="${esc(p.id)}" maxlength="1000" placeholder')
R("${p.det?`<p>${esc(p.det)}</p>`:''}",
  "${p.det?`<p class=\"xdet${p.det.length>280||p.det.split('\\n').length>5?' clamp':''}\">${esc(p.det)}</p>${p.det.length>280||p.det.split('\\n').length>5?'<button type=\"button\" class=\"lnk\" data-more=\"1\">Read more</button>':''}`:''}")
R("$('#xList').addEventListener('click',e=>{if(e.target.id==='xMore'){xMax+=20;renderExchange()}});",
  "$('#xList').addEventListener('click',e=>{if(e.target.id==='xMore'){xMax+=20;renderExchange()}if(e.target.dataset&&e.target.dataset.more){const p=e.target.previousElementSibling;if(p){const o=p.classList.toggle('clamp');e.target.textContent=o?'Read more':'Show less'}}});")
R("$('#xPost').addEventListener('click',async()=>{const kind=$('#xKind').value,title=$('#xTitle').value.trim();if(!title)return fieldErr('#xTitle','Add a title.');",
  "$('#xPost').addEventListener('click',async()=>{const kind=$('#xKind').value,title=$('#xTitle').value.trim();if(!title)return fieldErr('#xTitle','Add a title.');if(title.length<3)return fieldErr('#xTitle','Make the title at least 3 characters.');if(title.length>120)return fieldErr('#xTitle','Keep the title under 120 characters.');if($('#xDet').value.trim().length>2000)return fieldErr('#xDet','Keep the details under 2,000 characters.');")

# BUG-04: Estimated value takes plain rupee amounts only, with a clear error otherwise.
R('<input id="xVal" type="number" inputmode="decimal">',
  '<input id="xVal" type="text" inputmode="numeric" maxlength="15" placeholder="e.g. 250000" autocomplete="off">')
R("if(kind==='lead'){p.to=$('#xTo').value;p.val=+$('#xVal').value||0;",
  "if(kind==='lead'){p.to=$('#xTo').value;const vr=$('#xVal').value.replace(/[,\\s\u20b9]/g,'');if(vr&&!/^\\d{1,10}(\\.\\d{1,2})?$/.test(vr))return fieldErr('#xVal','Enter the amount in rupees using digits only, for example 250000.');if(vr&&+vr>1e10)return fieldErr('#xVal','That is more than \u20b91,000 crore. Check the amount.');p.val=+vr||0;")
R("if(d.osave){const st=document.querySelector(`[data-ost=\"${CSS.escape(d.osave)}\"]`).value,v=+document.querySelector(`[data-oval=\"${CSS.escape(d.osave)}\"]`).value||0;",
  "if(d.osave){const st=document.querySelector(`[data-ost=\"${CSS.escape(d.osave)}\"]`).value,vi=document.querySelector(`[data-oval=\"${CSS.escape(d.osave)}\"]`),vr=String(vi.value).replace(/[,\\s\u20b9]/g,'');if(vr&&(!/^\\d{1,10}(\\.\\d{1,2})?$/.test(vr)||+vr>1e10)){toast('Enter the won value in rupees using digits only.','err');vi.focus();return}const v=+vr||0;")
R("$('#xMsg').textContent=' Posted.'", "$('#xMsg').textContent=' Posted.';setTimeout(()=>{if($('#xMsg').textContent===' Posted.')$('#xMsg').textContent=''},4000)")
R("$('#xKind').addEventListener('change',xShow);xShow();",
  "$('#xKind').addEventListener('change',xShow);xShow();$('#xPost').closest('.card').addEventListener('input',()=>{if($('#xMsg').textContent===' Posted.')$('#xMsg').textContent=''});")

# BUG-05: a deleted post leaves the feed at once.
R("toast('Post deleted','ok')", "if(S.posts?.[S.me])delete S.posts[S.me][d.xdel];renderExchange();toast('Post deleted','ok')")

# BUG-06 (and wrapping for BUG-03/10): compact, centred score pill; long words wrap inside cards.
R(".give{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;",
  ".xc h3,.xc p,.xc .rep,.ci p,.ci details{overflow-wrap:anywhere;word-break:break-word}.xdet{white-space:pre-line}.xdet.clamp{display:-webkit-box;-webkit-line-clamp:5;-webkit-box-orient:vertical;overflow:hidden}.lnk{background:none;border:0;padding:0;min-height:0;color:var(--teal);font-weight:600;cursor:pointer;box-shadow:none}.give .pill{align-self:center;justify-self:end;display:inline-flex;align-items:center;justify-content:center;min-width:34px;height:28px;padding:0 10px;line-height:1}.md h4,.md h5,.md h6{margin:12px 0 4px}.md ul,.md ol{margin:4px 0 8px}\n.give{align-items:center;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;")

# BUG-07: the calendar event runs as long as the agenda (or the set meeting length, whichever is longer),
# and the button remembers on this device that you added it.
R("e=new Date(s.getTime()+(+S.cfg.meetMins||180)*60e3)",
  "e=new Date(s.getTime()+Math.max(+S.cfg.meetMins||180,agendaFor(ym).reduce((a,r)=>a+(+r.m||0),0))*60e3)")
R('rel="noopener">Add to calendar</a>`', 'rel="noopener" data-calym="${esc(ym)}">${calAdded(ym)?\'\u2713 In your calendar\':\'Add to calendar\'}</a>`')
R('>Add to my calendar</a>`;', ' data-calym="${esc(ym)}">${calAdded(ym)?\'\u2713 In your calendar (add again)\':\'Add to my calendar\'}</a>`;')
R("function calUrl(ym){", """function calAdded(ym){try{return localStorage.getItem('pk:cal:'+ym)==='1'}catch(x){return false}}
document.addEventListener('click',e=>{const a=e.target.closest&&e.target.closest('a[data-calym]');if(!a)return;try{localStorage.setItem('pk:cal:'+a.dataset.calym,'1')}catch(x){}setTimeout(()=>{a.textContent='\u2713 In your calendar (add again)'},300)});
function calUrl(ym){""")

# BUG-08: Goals to discuss shows, for a past month, only goals that existed then, with progress as of that month.
R("function goalStat(u,gid,x){const h=goalVals(u,gid,x),ms=Object.keys(h).sort()",
  "function goalStat(u,gid,x,asOf){const h=goalVals(u,gid,x),ms=Object.keys(h).sort().filter(m=>!asOf||m<=asOf)")
R("const s=goalStat(g.u,g.gid,g.x),ms=[]", "const s=goalStat(g.u,g.gid,g.x,opts.asOf),ms=[]")
R("renderMtGoals();renderLast(ym);", "renderMtGoals(ym);renderLast(ym);")
R("function renderMtGoals(){const c=$('#mtGoals');if(!c)return;const all=allGoals();",
  "function renderMtGoals(ym){const c=$('#mtGoals');if(!c)return;const past=ym&&ym<nextYm(),ymOf=t=>{const d=new Date(+t);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')};const all=allGoals().filter(g=>!past||!(g.x.created||g.x.at)||ymOf(g.x.created||g.x.at)<=ym);if(past&&!all.length){c.innerHTML=`<p class=\"mut\">No goals had been set by ${esc(ymLabel(ym))}.</p>`;return}")
R("c.innerHTML=flag.map(({g})=>goalCard(g)).join('')}",
  "c.innerHTML=(past?`<p class=\"mut\" style=\"font-size:13px\">Goals as they stood for ${esc(ymLabel(ym))}.</p>`:'')+flag.map(({g})=>goalCard(g,past?{asOf:ym}:{})).join('')}")

# BUG-09: meeting notes render Markdown (headings, bold, lists) instead of showing # and ** marks.
R('<p style="white-space:pre-wrap">${esc(n.summary)}</p>', '${mdView(n.summary)}')
R("function notesView(n){", r"""function mdInline(t){return esc(t).replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/__(.+?)__/g,'<b>$1</b>').replace(/(^|[^*\w])\*(?!\s)([^*]+?)\*(?!\*)/g,'$1<i>$2</i>').replace(/`([^`]+)`/g,'<code>$1</code>')}
function mdView(s){const L=String(s||'').replace(/\r/g,'').split('\n');let h='',list=null;const close=()=>{if(list){h+=`</${list}>`;list=null}};
 for(const raw of L){const l=raw.replace(/\s+$/,'');let m;
  if(!l.trim()){close();continue}
  if(m=l.match(/^\s*(#{1,6})\s+(.*)$/)){close();const lv=Math.min(6,m[1].length+3);h+=`<h${lv}>${mdInline(m[2].replace(/\s*#+$/,''))}</h${lv}>`;continue}
  if(/^\s*(-{3,}|\*{3,}|_{3,})$/.test(l)){close();h+='<hr>';continue}
  if(m=l.match(/^\s*[-*\u2022]\s+(.*)$/)){if(list!=='ul'){close();h+='<ul class="tight">';list='ul'}h+=`<li>${mdInline(m[1])}</li>`;continue}
  if(m=l.match(/^\s*\d+[.)]\s+(.*)$/)){if(list!=='ol'){close();h+='<ol class="tight">';list='ol'}h+=`<li>${mdInline(m[1])}</li>`;continue}
  close();h+=`<p style="margin:4px 0">${mdInline(l)}</p>`}
 close();return`<div class="md">${h}</div>`}
function notesView(n){""")

# BUG-10: the Issue folds like the other areas, as the fourth section, with its title in the summary.
R("${c.issue?.title?`<p><b>Issue:</b> ${esc(c.issue.title)}${c.issue.ask?`<br><span class=\"mut\">Ask: ${esc(c.issue.ask)}</span>`:''}</p>`:''}\n", "")
R("<details><summary>${l} <span class=\"mut\">· pulse ${esc(s.pulse)}/10</span> ${fTags(s.feelings)}</summary>${ptsView(s)}</details>`}).join('')}</article>`",
  "<details><summary>${l} <span class=\"mut\">· pulse ${esc(s.pulse)}/10</span> ${fTags(s.feelings)}</summary>${ptsView(s)}</details>`}).join('')}${c.issue?.title?`<details class=\"ciIss\"><summary>Issue <span class=\"mut\">· ${esc(c.issue.title.length>70?c.issue.title.slice(0,70)+'\u2026':c.issue.title)}</span></summary><p><b>${esc(c.issue.title)}</b></p>${c.issue.ask?`<p style=\"white-space:pre-line\"><b>Ask:</b> ${esc(c.issue.ask)}</p>`:''}</details>`:''}</article>`")

# Go-live sweep: on phones the check-in step tabs wrap onto two lines, so "Review & submit" is never hidden off the edge.
R(".md ul,.md ol{margin:4px 0 8px}", ".md ul,.md ol{margin:4px 0 8px}@media(max-width:600px){.steps{flex-wrap:wrap;overflow-x:visible}}")

# Round 3 fixes live in their own file.
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa_round3.py'), encoding='utf-8').read())
