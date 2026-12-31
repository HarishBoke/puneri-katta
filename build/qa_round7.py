# QA round 7: found by the end-to-end month test (tests/t_e2e.py).
# EX-1: the Exchange feed froze while ANY element in it had focus, buttons included. After tapping
#       "Update lead", "Send" or "Mark solved" the feed stopped showing new posts, deletions and lead
#       results until the person tapped elsewhere or reloaded.
#       Now it waits only while a text box or dropdown in the feed has focus, catches up as soon as focus
#       leaves, and keeps any half-typed reply or lead value across a redraw.
# EX-2: "Update lead" gave no feedback and did not show the result straight away.

R("function renderExchange(){",
  "function keepX(){const el=document.getElementById('xList');if(!el)return()=>{};const K=['rin','oval','ost','byfor'],v=[];"
  "el.querySelectorAll('[data-rin],[data-oval],[data-ost],[data-byfor]').forEach(i=>{const k=K.find(a=>i.dataset[a]!==undefined);"
  "const ch=i.tagName==='SELECT'?[...i.options].some(o=>o.selected!==o.defaultSelected):i.value!==i.defaultValue;if(ch)v.push([k,i.dataset[k],i.value])});"
  "const a=document.activeElement,ak=a&&el.contains(a)&&a.dataset?K.find(x=>a.dataset[x]!==undefined):null,av=ak?a.dataset[ak]:null;let ss=null;try{ss=ak?a.selectionStart:null}catch(x){}"
  "return()=>{v.forEach(([k,id,val])=>{const i=el.querySelector(`[data-${k}=\"${CSS.escape(id)}\"]`);if(i&&i.value!==val)i.value=val});"
  "if(ak){const i=el.querySelector(`[data-${ak}=\"${CSS.escape(av)}\"]`);if(i&&document.activeElement!==i){i.focus({preventScroll:true});try{if(ss!=null)i.setSelectionRange(ss,ss)}catch(x){}}}}}\n"
  "const xTyping=()=>{const a=document.activeElement;return !!(a&&/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)&&a.closest('#xList'))};\n"
  "function renderExchange(){const _k=keepX();try{return renderExchange0()}finally{_k()}}\n"
  "function renderExchange0(){")

R("if(v==='exchange'&&!document.activeElement?.closest?.('#xList'))renderExchange();",
  "if(v==='exchange'&&!xTyping())renderExchange();")

# catch up when the person leaves a text box or dropdown in the feed
R("$('#xList').addEventListener('click',e=>{if(e.target.id==='xMore')",
  "$('#xList').addEventListener('focusout',()=>setTimeout(()=>{if(view()==='exchange'&&!xTyping())renderExchange()},60));"
  "$('#xList').addEventListener('click',e=>{if(e.target.id==='xMore')")

R("{const at=Date.now();await putS(`xch/${S.me}/r/${uid()}`,{at},{pid:d.osave,type:'outcome',status:st,val:v,at})}}",
  "{const at=Date.now(),rid=uid(),r={pid:d.osave,type:'outcome',status:st,val:v,at};e.target.disabled=true;"
  "try{await putS(`xch/${S.me}/r/${rid}`,{at},r);S.reps[S.me]={...(S.reps[S.me]||{}),[rid]:r};vi.value='';e.target.blur();renderExchange();"
  "toast('Lead updated: '+st+(v?' '+money(v):''),'ok')}catch(x){toast('Could not update the lead. Try again.','err')}finally{e.target.disabled=false}}}")

# mark solved: show it at once and confirm
R("await putS(`xch/${S.me}/p/${d.done}`,{at:p.at},{...p,status:'done',by:by&&by!=='other'?by:null,doneAt:Date.now()})}",
  "const np={...p,status:'done',by:by&&by!=='other'?by:null,doneAt:Date.now()};try{await putS(`xch/${S.me}/p/${d.done}`,{at:p.at},np);"
  "S.posts[S.me]={...S.posts[S.me],[d.done]:{...S.posts[S.me][d.done],...np}};e.target.blur();renderExchange();toast('Marked as solved','ok')}catch(x){toast('Could not update the post. Try again.','err')}}")
