const root=document.querySelector('#app')
const escapeText=t=>String(t).replaceAll('&','&amp;').replaceAll('<','&lt;')
async function run(d,path){
 const r=await fetch(path|| (d?'/action':'/state'),d?{method:'POST',headers:{'X-Devotion':'1'},body:JSON.stringify(d)}:{})
 const out=await r.json()
 if(r.status===401){
 root.innerHTML='<form>Estate password <input type=password><button>Sign in</button></form>'
 root.querySelector('form').onsubmit=e=>{e.preventDefault();run({password:e.target[0].value},'/login')}
 return
 }
 if(!r.ok)return alert(out.error)
 if(path==='/login')return run()
 const s=out.state
 root.innerHTML='<h1>Project Devotion · '+s.release+'</h1> Hour '+s.time+' <button id=step>Advance 1 hour</button>'+Object.values(s.people).map(p=>'<article><img src="'+p.photos[0].src+'">'+escapeText(p.name)+' · '+p.room+' · '+p.activity+' <button data-id="'+p.id+'">Teach protocol</button></article>').join('')+s.tasks.map(t=>'<p>'+escapeText(t.brief)+' · '+t.state+(t.state==='Ready'?' <button data-task="'+t.id+'">Approve</button>':'')+'</p>').join('')
 root.querySelector('#step').onclick=()=>run({action:'advance',hours:1})
 root.querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{let brief=prompt('Brief');if(brief)run({action:'lesson',id:b.dataset.id,skill:'Protocol',brief,duration:1})})
 root.querySelectorAll('[data-task]').forEach(b=>b.onclick=()=>run({action:'review',task:b.dataset.task,result:'approve'}))
}
run()
