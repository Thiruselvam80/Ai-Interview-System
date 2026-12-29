const modes={
 HR:'A conversation about motivation, teamwork, communication and growth. No technical questions.',
 Technical:'Explain concepts and solve problems in the technologies relevant to your role.',
 Resume:'Connect your experience and projects to the skills in your profile.',
 Coding:'Walk through algorithms and language-specific programming decisions.',
 Cybersecurity:'Practice defensive scenarios, networking and operating systems.',
 DevOps:'Work through pipelines, containers, infrastructure and operations.'
}
const hrNames=['Specificity','Relevance','Coverage','Reflection','Clarity','Structure']
const labelFor=(mode,i)=>mode==='HR'?hrNames[i]:me.dim[i]
function modelTag(mode){
 const domain=mode==='HR'?'hr':'technical'
 return `<span class="modelTag">Local ML · ${domain==='hr'?'HR':'Technical'} v${me.model.version}</span>`
}
function modelDetails(a){
 if(!a.model)return a.model_probability==null?'':`<p>Earlier model · ${Math.round(a.model_probability*100)}% estimated concept coverage probability</p>`
 const m=a.model
 return `<div class="modelResult"><div class="between"><small>${m.domain==='hr'?'HR':'Technical'} model v${m.version}</small><b>+${m.points} points</b></div>
 <p>Estimated chance that the answer covers multiple key points</p>
 <div class="meter"><progress value="${a.model_probability}" max="1"></progress><strong>${Math.round(a.model_probability*100)}%</strong></div>
 <p>${m.coverage} of 3 points recognized · ${m.baseline} rubric points + ${m.points} from the classifier = <b>${a.score}/100</b></p>
 <details><summary>How this was scored</summary><p>Local ${esc(m.method)} trained on ${m.examples.toLocaleString()} synthetic examples. It looks at concept overlap, possible negations and word variety. The model contributes to ${m.domain==='hr'?'specificity':'correctness'} and relevance. Its contribution is the difference from scoring with the prediction set to zero. It can miss paraphrases.</p></details></div>`
}
function setup(){
 let chosen=false, uploading=false
 shell(`<div class="between"><small>INTERVIEW STUDIO · 1 OF 2</small><span id="model"></span></div><h1>Plan your interview</h1>
 <div class="uploadRow"><div><h3>Start with a resume</h3><p id="uploadStatus" role="status">Fill in a plan from a PDF, DOCX or TXT file up to 4 MB, or set up manually below.</p></div>
 <label class="upload">Upload resume<input type="file" id="resume" accept=".pdf,.txt,.docx"></label></div>
 <div class="columns"><form class="card" id="config">
 <label>Interview type<select id="mode" name="mode">${list(Object.keys(me.modes))}</select></label>
 <p class="modeText" id="summary"></p>
 <label>Target role<input name="role" id="role" placeholder="e.g. Junior DevOps engineer" maxlength="90" minlength="2" required></label>
 <label>Starting difficulty<select id="level" name="level">${list(levels)}</select></label>
 <div class="pair"><label>Questions<input id="count" name="count" type="number" min="1" max="12" value="5" required></label><label>Minutes<input id="minutes" name="minutes" type="number" min="1" max="120" value="15" required></label></div>
 <label class="check"><input type="checkbox" name="adaptive" checked>Adapt difficulty as I answer</label>
 <label>Resume summary or job description<textarea name="job" id="brief" rows="3" maxlength="6000" placeholder="Add skills and responsibilities (optional)"></textarea></label>
 <details><summary>Topics and scoring weights</summary><p>Choose topics or leave them empty for automatic selection. Each has three questions.</p><div id="topics"></div>
 <p>Weights must add up to 100.</p><div class="pair" id="weights"></div></details>
 <button class="primary wide" id="review">Review interview →</button></form>
 <aside><section id="preview" class="card"></section><section class="card"><small>Scoring</small><h3>How your answers count</h3><p id="scoring"></p><p>You can check a draft before submitting. Your timer keeps running during a check.</p></section></aside></div>
 <dialog id="confirmPlan" aria-labelledby="confirmTitle"></dialog>`,'Interview')
 const current=page
 function options(auto=false){
   const mode=$('#mode').value, s=me.profile.suggestion
   let topics=me.modes[mode]
   if(mode==='Resume'&&s)topics=[...new Set([...s.topics,...topics])]
   $('#topics').innerHTML=topics.map(t=>`<label class="check"><input type="checkbox" name="topic" value="${esc(t)}" ${auto&&s&&(mode==='Resume'||me.profile.skills.includes(t))?'checked':''}>${esc(t)}</label>`).join('')
   if(auto&&mode!=='Resume'&&document.querySelectorAll('[name=topic]:checked').length*3<Number($('#count').value)){
     document.querySelectorAll('[name=topic]').forEach(el=>el.checked=false)
   }
   $('#weights').innerHTML=me.dim.map((d,i)=>`<label>${labelFor(mode,i)}<input type="number" min="0" max="100" required name="weight" value="${(me.presets[mode]||me.default)[i]}"></label>`).join('')
   $('#summary').textContent=modes[mode]
   $('#model').innerHTML=modelTag(mode)
   $('#scoring').textContent=(mode==='HR'?'Use a personal example. Explain your response and what you learned.':'Explain the main ideas, your approach and the trade-offs.')+' A lightweight local model and a six-part rubric assess each answer.'
 }
 function apply(){
   const p=me.profile,s=p.suggestion
   if(s){
    $('#role').value=s.role
    if(!chosen)$('#mode').value=s.mode
    $('#level').value=levels[s.level]
    $('#count').value=s.count
    $('#minutes').value=s.minutes
    $('#brief').value=s.brief
    $('#uploadStatus').textContent='Resume applied. Review the suggested settings before you start.'
   }
   options(true)
   $('#preview').innerHTML=s?`<small>Resume profile</small><h3>${esc(p.name)}</h3><p>${s.role_source==='resume'?'Role found in resume':'Suggested role'} · ${esc(s.role)}</p>
   ${['skills','technologies','projects','experience','education','certifications','interests'].filter(k=>p[k]?.length).map(k=>`<p><b>${k[0].toUpperCase()+k.slice(1)}</b><br>${join(p[k])}</p>`).join('')}
   <button class="link" id="clear">Remove saved resume</button>`:
   '<small>What to expect</small><h3>Make it your own</h3><p>Choose HR to practice conversations about people and work. Choose Technical for role-specific problems.</p><p>Type an answer or record one. Edit your transcript before scoring.</p>'
   on('#clear',async()=>{me.profile=await api('resume',undefined,'DELETE');if(current===page)setup()})
 }
 apply()
 on('#mode',()=>{chosen=true;options(true)},'change')
 async function review(data){
   const plan=await api('interview/plan',data)
   if(current!==page)return
   const dialog=$('#confirmPlan')
   dialog.innerHTML=`<small>INTERVIEW STUDIO · 2 OF 2</small><h2 id="confirmTitle">Confirm your interview</h2>
   <p>${esc(plan.profile.name||me.name)} · ${esc(plan.role)}</p>
   ${plan.profile.skills?.length||plan.profile.projects?.length?`<p>From your resume · ${join([...(plan.profile.skills||[]),...(plan.profile.projects||[]).slice(0,1)])}</p>`:''}
   <div class="summaryPlan"><b>${plan.mode} interview</b><p>${modes[plan.mode]}</p>
   <b>${levels[plan.level]} · ${plan.adaptive?'Adaptive':'Fixed target'}</b><p>${plan.count} questions · ${plan.minutes} minutes</p>
   <b>Topic pool</b><p>${join(plan.pool)}</p>${modelTag(plan.mode)}</div>
   <p>${plan.profile.suggestion?'The app suggested settings from your resume. You can edit them. ':''}Your timer starts only when you confirm.</p>
   <div class="between"><button id="back">Edit plan</button><button class="primary" id="confirm">Confirm & start →</button></div><p role="alert" id="planError"></p>`
   on('#back',()=>dialog.close())
   on('#confirm',async()=>{
     $('#confirm').disabled=$('#back').disabled=true
     try{
       const r=await api('interview/create',data)
       dialog.close()
       if(current===page)interview(r)
     }catch(err){if(current===page){$('#planError').textContent=err.message;$('#confirm').disabled=$('#back').disabled=false}}
   })
   dialog.showModal()
 }
 form('#config',async({weight,topic,...data},e)=>{
   if(uploading)return
   const f=new FormData(e.target)
   await review({...data,adaptive:!!data.adaptive,level:levels.indexOf(data.level),topics:f.getAll('topic'),rubric:f.getAll('weight').map(Number)})
 })
 on('#resume',async e=>{
   const file=e.target.files[0];if(!file)return
   const f=new FormData();f.append('file',file)
   uploading=true;e.target.disabled=$('#review').disabled=true
   $('#uploadStatus').textContent='Reading resume…'
   try{
     const profile=await api('resume/upload',f)
     if(current!==page)return
     me.profile=profile;apply()
     uploading=false;$('#review').disabled=false
     $('#config').requestSubmit($('#review'))
   }catch(err){if(current===page)$('#uploadStatus').textContent=err.message}
   finally{uploading=false;if(current===page){e.target.disabled=$('#review').disabled=false;e.target.value=''}}
 },'change')
}
