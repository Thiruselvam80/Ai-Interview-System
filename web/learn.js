const languages={
 python:['Python','Py','Calculate totals, edit strings and write functions.'],
 java:['Java','J','Work with types, objects, arrays and methods.'],
 javascript:['JavaScript','JS','Transform values and write small browser functions.'],
 c:['C','C','Handle integers, arrays, conditions and memory sizes.']
}
const stages=['Start lesson','Knowledge check','Coding lab','Review lesson']
function trackHeading(lang){
 const [name,symbol]=languages[lang]
 return `<div class="trackHead ${lang}"><span class="monogram">${symbol}</span><b>${name}</b></div>`
}
async function courses(lang){
 const school=await api('courses')
 if(!lang){
   shell(`<small>COURSES</small><h1>Choose your language</h1>
   <p class="subhead">Learn a concept, check your understanding and finish with a hands-on coding exercise.</p>
   <div class="trackGrid">${Object.entries(school).map(([slug,rows])=>{
     const done=rows.filter(x=>x.stage===3).length
     return `<article class="card track ${slug}">${trackHeading(slug)}<p>${languages[slug][2]}</p>
     <div class="between"><b>${done} of ${rows.length} lessons</b><span>${Math.round(done/rows.length*100)}%</span></div><progress max="${rows.length}" value="${done}"></progress>
     <button data-track="${slug}" class="wide">${done===rows.length?'Review course':rows[0].stage?'Continue course':'View course'} →</button></article>`
   }).join('')}</div>`,'Courses')
   document.querySelectorAll('[data-track]').forEach(b=>b.onclick=safe(()=>courses(b.dataset.track)))
   return
 }
 const rows=school[lang],done=rows.filter(x=>x.stage===3).length
 shell(`<button class="link" id="allTracks">← All courses</button>
 <section class="banner"> <div>${trackHeading(lang)}<p>${languages[lang][2]}</p><b>${done} / ${rows.length} lessons complete</b></div><div class="orb">${wave}</div></section>
 <section class="card"><h2>Course outline</h2><p>Each lesson includes a worked example, two questions and one coding lab. Finish the lab to unlock the next lesson.</p>
 ${rows.map((r,i)=>`<button class="row" data-lesson="${i}" ${r.unlocked?'':'disabled'}><span><small>Lesson 0${i+1} ${r.stage===3?' · Complete':''}</small><h3>${esc(r.title)}</h3></span>
 <strong>${r.unlocked?stages[r.stage]+' →':'Locked'}</strong></button>`).join('')}</section>
 ${done===rows.length?'<button class="primary" id="finalQuiz">Take final review →</button>':''}`,'Courses')
 on('#allTracks',()=>courses())
 on('#finalQuiz',()=>reviewQuiz(lang))
 document.querySelectorAll('[data-lesson]').forEach(b=>b.onclick=safe(()=>lesson(lang,Number(b.dataset.lesson),rows.length,rows[b.dataset.lesson].stage%3)))
}
async function lesson(lang,i,total,step=0){
 const call=(action,payload={})=>api('courses/'+lang+'/'+i,{action,...payload})
 let info=await call('open')
 function display(section){
   shell(`<article class="lesson"><button class="link" id="outline">← ${languages[lang][0]} course</button>
   <div class="between"><small>LESSON ${i+1} OF ${total}</small>${trackHeading(lang)}</div><h1>${esc(info.title)}</h1>
   <div class="steps">${['Read','Knowledge check','Coding lab'].map((name,k)=>`<button class="${k===section?'active':''}" data-step="${k}" ${k>info.stage?'disabled':''}>${k+1}. ${name}</button>`).join('')}</div>
   <section class="card" id="activity"></section></article>`,'Courses')
   on('#outline',()=>courses(lang))
   document.querySelectorAll('[data-step]').forEach(b=>b.onclick=()=>display(Number(b.dataset.step)))
   if(section===0)read()
   if(section===1)quiz()
   if(section===2)code()
 }
 function read(){
   $('#activity').innerHTML=`<small>Key idea</small><p class="prose">${esc(info.body)}</p>
    <h3>Worked example</h3><pre><code>${esc(info.example)}</code></pre>
    <h3>Follow the values</h3><p class="prose">${esc(info.walkthrough)}</p>
    <button class="primary" id="readDone">${info.stage?'Review questions':'Complete lesson & start quiz'} →</button>`
   on('#readDone',async()=>{info=await call('read');display(1)})
 }
 function quiz(){
   const shuffle=arr=>{
     const items=arr.map((v,i)=>({v,i}))
     for(let k=items.length-1;k>0;k--){const j=Math.floor(Math.random()*(k+1));[items[k],items[j]]=[items[j],items[k]]}
     return items
   }
   $('#activity').innerHTML=`<h3>Check your understanding</h3><p>Answer both questions correctly to unlock the coding lab. You can try again.</p>
   <form id="answers">${info.quiz.map((q,n)=>`<fieldset><legend>${n+1}. ${esc(q.question)}</legend>
   ${shuffle(q.options).map(({v,i})=>`<label class="check radio"><input type="radio" name="q${n}" value="${i}" required>${esc(v)}</label>`).join('')}
   <div id="mark${n}"></div></fieldset>`).join('')}
   <button id="checkQuiz" class="primary">Check answers</button></form><div id="nextStage" aria-live="polite"></div>`
   form('#answers',async data=>{
     info=await call('quiz',{choices:info.quiz.map((_,n)=>Number(data['q'+n]))})
     info.marks.forEach((m,n)=>$('#mark'+n).innerHTML=`<p class="${m.correct?'tip':'error'}">${m.correct?'Correct':'Try again'} · ${esc(m.why)}</p>`)
     if(info.marks.every(m=>m.correct)){
       $('#checkQuiz').hidden=true
       document.querySelectorAll('#answers input').forEach(x=>x.disabled=true)
       $('#nextStage').innerHTML='<button class="primary" id="toCode">2/2 correct · Open coding lab →</button>'
       on('#toCode',()=>display(2))
     }
   })
 }
 function code(){
   const [before,after]=info.template.split('___')
   $('#activity').innerHTML=`<small>${languages[lang][0]} · Expression simulator</small><h3>${esc(info.task)}</h3>
   <p>Fill the blank with one expression. Use the names in the function. The simulator supports the operators and methods from this lesson.</p>
   <p><b>Example</b> &nbsp; <code>${esc(JSON.stringify(info.sample[0]))} → ${esc(JSON.stringify(info.sample[1]))}</code></p>
   <form id="lab"><div class="editor"><code>${esc(before)}</code><input aria-label="Your code" name="code" id="source" required maxlength="200" placeholder="Type your expression" autocomplete="off" spellcheck="false"><code>${esc(after)}</code></div>
   <button class="primary" id="runTests">Run tests</button></form><div id="cases" aria-live="polite"></div>`
   on('#source',()=>$('#cases').innerHTML='','input')
   form('#lab',async data=>{
     const result=await call('code',data)
     if($('#source')?.value!==data.code)return
     info=result
     const success=info.cases.every(c=>c.passed)
     $('#cases').innerHTML=info.cases.map(c=>`<p class="${c.passed?'tip':'error'}"><b>${c.passed?'Passed':'Try again'}</b> · ${esc(JSON.stringify(c.inputs))}<br>Expected ${esc(JSON.stringify(c.expected))} · Your result ${esc(JSON.stringify(c.actual))}</p>`).join('')+
       (success?`<h3>Lesson complete</h3><button class="primary" id="advance">${i+1<total?'Next lesson':'View completed course'} →</button>`:'<p>Check the failed inputs, edit your expression and run again.</p>')
     on('#advance',()=>i+1<total?lesson(lang,i+1,total):courses(lang))
   })
 }
 display(Math.min(step,info.stage,2))
}
