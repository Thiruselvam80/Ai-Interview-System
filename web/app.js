const $=s=>document.querySelector(s), root=$('#app')
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const levels=['Foundation','Intermediate','Advanced']
const join=a=>a.map(esc).join(' · ')||'—'
const date=s=>new Date(s*1000).toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'})
const list=(a,chosen)=>a.map(v=>`<option ${v===chosen?'selected':''}>${esc(v)}</option>`).join('')
const wave=`<svg viewBox="0 0 100 100" aria-hidden="true">${[16,36,60,38,75,47,29,12].map((v,i)=>`<rect x="${9+11*i}" y="${50-v/2}" width="6" height="${v}" rx="3" fill="currentColor"/>`).join('')}</svg>`
const logo=`<b class="logo"><i>${wave}</i>SkillUp</b>`
let me, timer, mic, video, recorder, timeout, alertTimer, page=0
function warn(msg){
 const box=$('#alert');box.textContent=msg;box.hidden=false
 clearTimeout(alertTimer);alertTimer=setTimeout(()=>box.hidden=true,5500)
}
function stop(){
 clearInterval(timer);clearTimeout(timeout)
 for(let stream of [mic,video]) stream?.getTracks().forEach(t=>t.stop())
 if(recorder)recorder.onstop=null
 recorder=mic=video=null
 window.speechSynthesis?.cancel()
}
window.addEventListener('pagehide',stop)
async function api(path,data,method){
 const headers={},form=data instanceof FormData
 if(sessionStorage.ticket)headers.Authorization='Bearer '+sessionStorage.ticket
 if(data&&!form)headers['Content-Type']='application/json'
 const res=await fetch('/api/'+path,{method:method||(data?'POST':'GET'),headers,body:form?data:JSON.stringify(data)})
 const body=await res.json().catch(()=>({}))
 if(!res.ok){
   if(res.status===401&&sessionStorage.ticket){delete sessionStorage.ticket;auth()}
   throw Error(Array.isArray(body.detail)?body.detail[0].msg:body.detail||'Request failed. Please try again.')
 }
 return body
}
const safe=fn=>async e=>{try{await fn(e)}catch(err){warn(err.message)}}
function on(s,fn,type='click'){const el=$(s);if(el)el.addEventListener(type,safe(fn))}
function form(s,fn){on(s,async e=>{
 e.preventDefault();let b=e.submitter;if(b)b.disabled=true
 try{await fn(Object.fromEntries(new FormData(e.target)),e)}finally{if(b)b.disabled=false}
},'submit')}
function render(html){
 stop();page++;root.innerHTML=html;window.scrollTo(0,0);$('#alert').hidden=true
}
function auth(create=false){
 render(`<main class="welcome"><section class="poster">${logo}
 <div class="art"><div class="orb">${wave}</div><span class="star">✦</span><span class="dot">✦</span></div>
 <div><div class="eyebrow">SMART INTERVIEW EVALUATOR</div>
 <h1>Practice out loud.<br>See what to improve.</h1>
 <p>Turn a job description into a mock interview. Review your answers, spot missing concepts and track your progress.</p></div></section>
 <section class="access"><form id="auth"><small>${create?'GET STARTED':'YOUR WORKSPACE'}</small><h2>${create?'Create account':'Welcome back'}</h2>
 ${create?' <label>Name<input name="name" autocomplete="name" required maxlength="80"></label><label>Account type<select name="role"><option value="candidate">Candidate</option><option value="reviewer">Reviewer</option></select></label>':''}
 <label>Email<input name="email" type="email" autocomplete="email" required placeholder="you@example.com"></label>
 <label>Password<input name="password" type="password" autocomplete="${create?'new':'current'}-password" placeholder="At least 8 characters" required minlength="8" maxlength="128"></label>
 <button class="primary wide">${create?'Create account':'Sign in'} &nbsp; →</button>
 <p>${create?'Already registered?':'New to SkillUp?'} <button type="button" id="swap" class="link">${create?'Sign in':'Create account'}</button></p>
 </form></section></main>`)
 on('#swap',()=>auth(!create))
 form('#auth',async data=>{sessionStorage.ticket=(await api('auth/'+(create?'register':'login'),data)).token;await init()})
}
function shell(content,active='Overview'){
 const nav=me.role==='reviewer'?['Reviews']:['Overview','Interview','Courses','Progress']
 render(`<header>${logo}<nav>${nav.map(x=>`<button class="${x===active?'selected':''}" data-nav="${x}">${x}</button>`).join('')}</nav>
 <button id="logout" class="light">Sign out</button></header><main class="container">${content}</main>`)
 document.querySelectorAll('[data-nav]').forEach(b=>b.onclick=safe(()=>({Overview:dashboard,Reviews:dashboard,Interview:setup,Courses:courses,Progress:()=>dashboard(true)}[b.dataset.nav]())))
 on('#logout',async()=>{await api('auth/logout',{});delete sessionStorage.ticket;auth()})
}
const bars=obj=>Object.entries(obj).map(([k,v])=>`<div class="bar"><div class="between">${esc(k)}<b>${v}%</b></div><progress max="100" value="${v}"></progress></div>`).join('')
async function dashboard(progress=false){
 const rows=await api('candidate/progress'),review=me.role==='reviewer'
 const past=rows.filter(r=>r.score!=null&&r.done)
 const skill={}
 for(let r of past)for(let [k,v] of Object.entries(r.skills))(skill[k]??=[]).push(v)
 shell(`<small>${review?'REVIEWER WORKSPACE':progress?'PRACTICE ANALYTICS':'CANDIDATE WORKSPACE'}</small>
 <h1>${progress?'Your progress':review?'Shared interviews':'Hello, '+esc(me.name.split(' ')[0])}</h1>
 ${review?`<section class="card"><h3>Your reviewer code</h3><code>${me.code}</code><p>Give this code to candidates who want to share a report. Scores are coaching estimates. Review the actual responses and discuss any gaps.</p></section>`:
 progress?'':`<section class="banner"><div><small>INTERVIEW STUDIO</small><h2>Ready for a practice round?</h2><p>Choose a role and answer by voice or text.</p><button id="start" class="primary">Set up interview &nbsp; →</button></div><div class="orb">${wave}</div></section>`}
 ${!review?`<div class="stats">${[['Completed',past.length],['Average score',past.length?Math.round(past.reduce((a,r)=>a+r.score,0)/past.length)+'%':'—'],['Topics practiced',Object.keys(skill).length]].map(([k,v])=>`<div class="card"><small>${k}</small><h2>${v}</h2></div>`).join('')}</div>`:''}
 ${progress&&past.length?`<section class="card"><h3>Last 10 sessions · oldest first</h3><div class="chart">${past.slice(0,10).reverse().map(r=>`<div title="${date(r.started)} · ${esc(r.role)}"><b>${r.score}%</b><div style="height:${r.score}px"></div></div>`).join('')}</div>
 <h3>Latest score by topic</h3>${bars(Object.fromEntries(Object.entries(skill).map(([k,a])=>[k+(a.length>1?' (previous '+a[1]+'%)':''),a[0]])))}</section>`:''}
 <section class="card"><h3>${review?'Candidate reports':'Interview history'}</h3>
 ${rows.map((r,i)=>`<button class="row" data-i="${i}"><span><b>${review?esc(r.name)+' · ':''}${esc(r.role)}</b><p>${date(r.started)} · ${r.mode} · ${r.done}/${r.count} answered ${r.shared&&!review?' · Shared':''}</p></span>
 <strong>${r.question?'Resume':r.done?r.score+'%':'No answers'} &nbsp; →</strong></button>`).join('')||'<p>No sessions yet. Completed interviews will appear here.</p>'}</section>`,review?'Reviews':progress?'Progress':'Overview')
 on('#start',setup)
 document.querySelectorAll('[data-i]').forEach(b=>b.onclick=safe(()=>{let r=rows[b.dataset.i];return r.question?interview(r):report(r.id)}))
}
async function init(){me=await api('me');await dashboard()}
function setup(){
 shell(`<small>NEW SESSION</small><h1>Set up your interview</h1><div class="columns"><form class="card" id="config">
 <label>Target role<input required name="role" placeholder="e.g. Junior DevOps engineer" maxlength="90" minlength="2"></label>
 <div class="pair"><label>Interview type<select name="mode" id="mode">${list(Object.keys(me.modes))}</select></label>
 <label>Starting difficulty<select name="level">${list(levels)}</select></label></div>
 <div class="pair"><label>Questions<input name="count" type="number" min="1" max="12" value="5" required></label><label>Minutes<input name="minutes" type="number" min="1" max="120" value="15" required></label></div>
 <label class="check"><input type="checkbox" name="adaptive" checked>Adapt difficulty as I answer</label>
 <label>Job description · optional<textarea name="job" rows="3" maxlength="6000" placeholder="Paste responsibilities or required skills"></textarea></label>
 <details><summary>Topics and scoring weights</summary><p>Leave topics empty for automatic selection. Each topic has three questions.</p><div id="topics"></div>
 <p>Weights must add up to 100.</p><div class="pair" id="weights"></div></details>
 <button class="primary wide">Start interview &nbsp; →</button></form>
 <aside class="card"><h3>Personalize with a resume</h3><p>Upload a text PDF, DOCX or TXT up to 4 MB. Only extracted fields are saved. Check the preview before starting.</p>
 <label class="upload">Choose resume<input type="file" id="resume" accept=".pdf,.txt,.docx"></label><div id="preview"></div></aside></div>`,'Interview')
 function preview(){
  $('#preview').innerHTML=Object.keys(me.profile).length?Object.entries(me.profile).map(([k,v])=>`<p><b>${esc(k)}</b><br>${Array.isArray(v)?join(v):esc(v)}</p>`).join('')+'<button class="link" id="clear">Remove saved profile</button>':''
  on('#clear',async()=>{me.profile=await api('resume',undefined,'DELETE');preview()})
 }
 preview()
 on('#resume',async e=>{const f=new FormData();f.append('file',e.target.files[0]);me.profile=await api('resume/upload',f);preview()},'change')
 function options(){
  const mode=$('#mode').value
  $('#topics').innerHTML=me.modes[mode].map(t=>`<label class="check"><input type="checkbox" name="topic" value="${esc(t)}">${esc(t)}</label>`).join('')
  $('#weights').innerHTML=me.dim.map((d,i)=>`<label>${d}<input type="number" min="0" max="100" required name="weight" value="${(me.presets[mode]||me.default)[i]}"></label>`).join('')
 }
 options();on('#mode',options,'change')
 form('#config',async({weight,topic,...data},e)=>{
  const f=new FormData(e.target)
  await interview(await api('interview/create',{...data,adaptive:!!data.adaptive,level:levels.indexOf(data.level),topics:f.getAll('topic'),rubric:f.getAll('weight').map(Number)}))
 })
}
function interview(r){
 let q=r.question,speech=null,busy=false
 shell(`<div class="between"><small>${esc(r.role)} · ${r.mode}</small><b id="time"></b></div><progress value="${r.done}" max="${r.count}"></progress>
 <section class="card session"><div class="between"><small>QUESTION ${r.done+1} OF ${r.count}</small><span class="pill">${q.topic} · ${levels[q.level]}</span></div>
 <h2>${esc(q.prompt)}</h2><button class="link" id="read">▶ Read aloud</button>
 <label>Your answer<textarea id="text" rows="7" maxlength="8000" placeholder="Type here or record a response…"></textarea></label>
 <div class="tools"><button id="mic">Record voice</button><label class="upload">Upload audio<input id="audio" type="file" accept="audio/*"></label><button id="camera">Camera preview</button></div>
 <video hidden muted autoplay playsinline></video>
 ${me.ser?'<label class="check"><input type="checkbox" id="tone">Private tone estimate for this recording (experimental)</label>':''}
 <p id="status">Voice clips are transcribed on the server and discarded. Review the text before submitting. Camera preview stays on this device.</p>
 <div class="between"><button class="link" id="end">End early</button><button class="primary" id="submit">${r.done+1===r.count?'Finish & view report':'Submit & continue'} →</button></div></section>
 ${r.match.length||r.gaps.length?`<p>Resume matches · ${join(r.match)}<br>Job topics missing from resume · ${join(r.gaps)}</p>`:''}`,'Interview')
 const current=page
 async function send(finish=false){
   if(busy)return
   busy=true
   try{
    const result=await api('interview/answer',{id:r.id,revision:r.revision,text:$('#text').value,speech,finish})
    if(current!==page)return
    if(result.question)interview(result);else await report(r.id)
   }finally{busy=false}
 }
 function clock(){
   let s=Math.max(0,r.expires-Math.floor(Date.now()/1000))
   $('#time').textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0')
   if(!s&&!busy){clearInterval(timer);safe(()=>send(true))()}
 }
 timer=setInterval(clock,1000);clock()
 on('#submit',()=>send());on('#end',()=>{if(confirm('Finish now? Only submitted answers and the current text will count.'))return send(true)})
 on('#read',()=>{speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(q.prompt))})
 on('#camera',async()=>{
   if(video){video.getTracks().forEach(t=>t.stop());video=null;$('video').hidden=true;$('#camera').textContent='Camera preview';return}
   let stream=await navigator.mediaDevices.getUserMedia({video:true})
   if(current!==page)return stream.getTracks().forEach(t=>t.stop())
   video=stream;$('video').srcObject=video;$('video').hidden=false;$('#camera').textContent='Stop camera'
 })
 async function decode(file){
   if(current!==page)return
   busy=true;$('#status').textContent='Transcribing on the server…'
   try{
    const f=new FormData();f.append('audio',file,'answer')
    const {tone,...info}=await api('interview/transcribe?tone='+!!$('#tone')?.checked,f)
    if(current!==page)return
    speech=info;$('#text').value=info.text
    $('#status').textContent=info.wpm+' words/min · '+info.pauses+' pauses. Edit any errors before submitting.'+(tone?' Experimental tone label: '+tone+' (private, excluded from scoring).':'')
   }catch(e){if(current===page)$('#status').textContent=e.message}
   finally{busy=false}
 }
 on('#audio',e=>{if(!busy)return decode(e.target.files[0])},'change')
 on('#mic',async()=>{
   if(recorder?.state==='recording'){recorder.stop();return}
   if(busy)return
   let stream=await navigator.mediaDevices.getUserMedia({audio:true})
   if(current!==page)return stream.getTracks().forEach(t=>t.stop())
   mic=stream;const chunks=[]
   try{recorder=new MediaRecorder(mic)}catch(e){mic.getTracks().forEach(t=>t.stop());throw e}
   recorder.ondataavailable=e=>chunks.push(e.data)
   recorder.onstop=()=>{clearTimeout(timeout);stream.getTracks().forEach(t=>t.stop());$('#mic').textContent='Record voice';decode(new Blob(chunks))}
   recorder.start();busy=true;$('#mic').textContent='■ Stop recording';$('#status').textContent='Recording · 3 minute limit'
   timeout=setTimeout(()=>recorder?.stop(),178000)
 })
}

const resources={
 'Python':['Python tutorial','https://docs.python.org/3/tutorial/'],
 'Databases':['PostgreSQL tutorial','https://www.postgresql.org/docs/current/tutorial.html'],
 'Networking':['Networking fundamentals','https://developer.mozilla.org/en-US/docs/Learn_web_development/Howto/Web_mechanics'],
 'Cybersecurity':['OWASP prevention guides','https://cheatsheetseries.owasp.org/'],
 'Linux':['Linux command line','https://ubuntu.com/tutorials/command-line-for-beginners'],
 'CI/CD':['GitHub Actions','https://docs.github.com/en/actions'],
 'Docker':['Docker basics','https://docs.docker.com/get-started/'],
 'Machine learning':['Model evaluation','https://scikit-learn.org/stable/modules/model_evaluation.html'],
 'Algorithms':['Open Data Structures','https://opendatastructures.org/']}
async function report(id){
 const r=await api('interview/'+id+'/report'),own=me.role==='candidate'
 shell(`<div class="between"><small>INTERVIEW REPORT · ${date(r.started)}</small><button id="print">Print / PDF</button></div>
 <section class="banner"><div><h1>${esc(r.role)}</h1><p>${esc(r.name)} · ${r.mode} · ${r.done} of ${r.count} answered ${r.expired?'· Time expired':''}</p></div>
 <h1 class="big">${r.done?r.score+'%':'—'}</h1></section>
 <p>Practice estimate based on submitted answers only. Review each explanation before drawing conclusions. Speech and tone metrics do not affect scores.</p>
 <div class="columns"><section class="card"><h3>By topic</h3>${bars(r.skills)}
 <p><b>Strengths</b><br>${join(r.strengths)}</p><p><b>Practice next</b><br>${join(r.practice)}</p>
 ${r.practice.map(k=>resources[k]?`<p><a href="${resources[k][1]}" target="_blank" rel="noopener">${resources[k][0]} ↗</a></p>`:'<p>Describe the situation, your task, the action you took and its result.</p>').join('')}</section>
 <section class="card"><h3>Rubric breakdown</h3>${bars(Object.fromEntries(Object.entries(r.dimensions).map(([k,v],i)=>[k+' · '+r.weights[i]+'% weight',v])))}</section></div>
 <h2>Answer review</h2>
 ${r.history.map((a,i)=>`<details class="card" ${i===0?'open':''}><summary>${i+1}. ${a.topic} · ${levels[a.level]} · ${a.score}%</summary>
 <h3>${esc(a.prompt)}</h3><blockquote>${esc(a.text)}</blockquote>
 <p><b>Evidence</b><br>${a.matched.map(([k,v])=>esc(k)+' — “'+esc(v)+'”').join('<br>')||'No complete concepts recognized.'}</p>
 <p><b>Missing or unclear</b><br>${join(a.missing)}</p>
 <p class="tip">${esc(a.feedback)}</p><p>${join(a.grammar)||''} ${a.fillers} filler words.</p>
 ${a.speech?`<p>${a.speech.seconds}s · ${a.speech.wpm} words/min · ${a.speech.pauses} pauses (${a.speech.pause_seconds}s) · ${Math.round(a.speech.confidence*100)}% transcription confidence · ${a.speech.clipped_percent}% clipping · ${a.speech.edit_rate==null?'—':Math.round(a.speech.edit_rate*100)+'%'} transcript edit rate</p>`:''}
 <p>${Object.entries(a.parts).map(([k,v])=>esc(k)+' '+v).join(' · ')}</p></details>`).join('')||'<p>No answers were submitted.</p>'}
 ${own?`<section class="card private"><h3>${r.shared?'Shared with a reviewer':'Private report'}</h3><p>A reviewer can see your name, questions, transcripts, scores and speech metrics. Only share with someone you trust.</p>
 ${r.shared?'<button id="revoke">Revoke access</button>':'<form id="share"><label>Reviewer code<input name="code" required minlength="24" maxlength="24"></label><button>Share report</button></form>'}
 <button id="delete" class="link danger">Delete interview</button></section>`:''}`,own?'Progress':'Reviews')
 on('#print',()=>{document.querySelectorAll('details').forEach(d=>d.open=true);window.print()})
 async function share(data){await api('interview/'+id+'/share',data,'PUT');await report(id)}
 form('#share',share);on('#revoke',()=>share({code:''}))
 on('#delete',async()=>{if(confirm('Permanently delete this interview and all responses?')){await api('interview/'+id,undefined,'DELETE');await dashboard()}})
}
async function courses(){
 const all=await api('courses')
 shell(`<small>SKILLUP COURSES</small><h1>Programming practice</h1><p>Quick quizzes from the original SkillUp collection. Quiz results are separate from interview history.</p>
 <div class="tools">${Object.keys(all).map(k=>`<button data-lang="${k}">${({python:'Python',java:'Java',c:'C',javascript:'JavaScript'})[k]}</button>`).join('')}</div>
 <section id="quiz" class="card"></section>`,'Courses')
 function quiz(lang){
  const qs=all[lang];let i=0,score=0
  function show(){
   const q=qs[i]
   if(!q){$('#quiz').innerHTML=`<h2>${score} of ${qs.length} correct</h2><button id="retry">Practice again</button>`;on('#retry',()=>quiz(lang));return}
   const options=q.options.slice()
   for(let j=options.length-1;j>0;j--){let k=Math.floor(Math.random()*(j+1));[options[j],options[k]]=[options[k],options[j]]}
   $('#quiz').innerHTML=`<small>${lang.toUpperCase()} · ${i+1} OF ${qs.length}</small><h3>${esc(q.question)}</h3>${options.map((v,k)=>`<button class="choice" data-choice="${k}">${esc(v)}</button>`).join('')}<div id="result"></div>`
   document.querySelectorAll('[data-choice]').forEach(b=>b.onclick=()=>{
    document.querySelectorAll('[data-choice]').forEach(x=>x.disabled=true)
    const correct=options[b.dataset.choice]===q.answer
    score+=Number(correct);i++
    $('#result').innerHTML=`<p><b>${correct?'Correct':'Answer · '+esc(q.answer)}</b><br>${esc(q.explanation)}</p><button id="next" class="primary">Continue →</button>`
    on('#next',show)
   })
  }
  show()
 }
 document.querySelectorAll('[data-lang]').forEach(b=>b.onclick=()=>quiz(b.dataset.lang))
 quiz('python')
}
if(sessionStorage.ticket)init().catch(e=>{auth();warn(e.message)})
else auth()
