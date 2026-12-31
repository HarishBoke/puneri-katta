# QA round 6: RBAC fixes from the Viewer-role permission test (31 Dec), applied after qa_round5.py.

# R6-01 board_view ("Read check-ins at the meeting") off: the Meeting page hides who has checked in,
# the speaking order in the agenda, and Goals to discuss.
R("if(!can('board_view')){$('#mtCards')", "if(!can('board_view')){$('#mtHead').querySelectorAll('.who,.who+p').forEach(e=>e.remove());$('#mtCards')")
R("${r.ci?(o.list.length?", "${r.ci&&!can('board_view')?'<span class=\"agn\">The check-in order is shown to members who can read check-ins.</span>':''}${r.ci&&can('board_view')?(o.list.length?")
R("function renderMtGoals(ym){const c=$('#mtGoals');if(!c)return;", "function renderMtGoals(ym){const c=$('#mtGoals');if(!c)return;if(!can('board_view')){c.innerHTML='<p class=\"mut\">Not part of your role.</p>';return}")

# R6-02 att_view ("See attendance and discipline") off: the attendance grid shows only your own row
# (or a notice if you are not a member who attends), never everyone's.
R("function renderAtt(){const ids=active(),", "function renderAtt(){if(!can('att_view')&&!active().includes(S.me)){$('#attMain').innerHTML='<p class=\"mut\">Attendance is not part of your role.</p>';return}const ids=can('att_view')?active():active().filter(i=>i===S.me),")

# R6-03 analytics_view ("See group analytics") off: no group KPIs, Who's in, others' goals or group pulse.
R("[`${subN}/${ids.length||0}`,'checked in','#meeting'],", "...(can('analytics_view')?[[`${subN}/${ids.length||0}`,'checked in','#meeting']]:[]),")
R("[openNeeds,openNeeds===1?'open need':'open needs','#exchange'],", "...(can('exchange_view')?[[openNeeds,openNeeds===1?'open need':'open needs','#exchange']]:[]),")
R(":[money(S.cfg.quarterly),`contribution ${perWord()}`,'#discipline'])].map(", ":(can('fund_view')?[money(S.cfg.quarterly),`contribution ${perWord()}`,'#discipline']:null))].filter(Boolean).map(")
R("$('#hWho')._set=ids.length?", "$('#hWho')._set=!can('analytics_view')?'<p class=\"mut\">Not part of your role.</p>':ids.length?")
R("const gs=allGoals().slice(0,5);", "const gs=allGoals().filter(g=>g.mine||can('analytics_view')).slice(0,5);")
R("$('#tgGoals').innerHTML=others.length?", "$('#tgGoals').innerHTML=!can('analytics_view')?'<p class=\"mut\">Other members\u2019 goals are not part of your role.</p>':others.length?")
R("if(!can('analytics_view')){$('#tgPulse').", "{const dd=$('#tgPulse')?.closest('details');if(dd)dd.style.display=can('analytics_view')?'':'none'}if(!can('analytics_view')){$('#tgPulse').")

# R6-04 No events or meeting dates in the past: today's events must start later than now; date pickers start at today.
R('<input id="eD" type="date" value="${esc(E?.date||\'\')}">', '<input id="eD" type="date" ${E?\'\':`min="${new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,10)}"`} value="${esc(E?.date||\'\')}">')
R("if(!S.evEdit&&d<today())return fieldErr('#eD','The date has already passed.');",
  "if(!S.evEdit&&d<today())return fieldErr('#eD','The date has already passed.');if(!S.evEdit&&d===today()&&$('#eS').value){const n=new Date(),hm=String(n.getHours()).padStart(2,'0')+':'+String(n.getMinutes()).padStart(2,'0');if($('#eS').value<=hm)return fieldErr('#eS','That time has already passed today.')}")
R("const x={ym:S.vEdit,venue:", "if(mgr()&&$('#vDate')&&$('#vDate').value&&$('#vDate').value!==(S.cfg.dates?.[S.vEdit]||'')&&$('#vDate').value<today())return fieldErr('#vDate','Pick a meeting date from today on. Past meetings keep their date.');const x={ym:S.vEdit,venue:")

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'qa_round7.py'), encoding='utf-8').read())
