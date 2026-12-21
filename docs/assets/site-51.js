const el=id=>document.getElementById(id)
const html=document.documentElement
const narrow=matchMedia('(max-width: 959px)')
let theme=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'
try{theme=localStorage.getItem('slm-theme')||theme}catch{}
function setTheme(t){
 html.dataset.theme=t
 el('theme').querySelector('span').textContent=t==='light'?'Dark mode':'Light mode'
}
setTheme(theme)
el('theme').onclick=()=>{
 setTheme(html.dataset.theme==='light'?'dark':'light')
 try{localStorage.setItem('slm-theme',html.dataset.theme)}catch{}
}
function menu(open){
 html.classList.toggle('closed',!open)
 el('expand').setAttribute('aria-expanded',String(open))
 el('shade').hidden=!(narrow.matches&&open)
 el('rail').inert=!open
 const modal=narrow.matches&&open
 el('main').inert=modal
 document.querySelector('header').inert=modal
}
menu(!narrow.matches)
narrow.addEventListener('change',()=>menu(!narrow.matches))
el('expand').onclick=()=>{menu(true);el('collapse').focus()}
el('shade').onclick=el('collapse').onclick=()=>{menu(false);el('expand').focus()}
el('rail').onclick=e=>{if(narrow.matches && e.target.closest('a'))menu(false)}
const views=[...document.querySelectorAll('main>section,main>#home')]
const index=views.filter(v=>v.id!=='search').map(v=>({
 id:v.id,name:v.id==='home'?'New prompt':v.id==='guide'?'How to chat':v.querySelector('.tag').textContent.split('/ ').pop(),
 body:v.textContent.replace(/\s+/g,' ').trim()
}))
function search(){
 const terms=el('query').value.toLowerCase().trim().split(/\s+/)
 const hits=index.filter(({name,body})=>terms.every(t=>(name+' '+body).toLowerCase().includes(t)))
 const results=el('results')
 results.replaceChildren()
 for(const hit of hits){
  const a=document.createElement('a'),b=document.createElement('b'),p=document.createElement('span')
  a.href='#'+hit.id
  b.textContent=hit.name
  const start=Math.max(0,hit.body.toLowerCase().indexOf(terms[0])-32)
  p.textContent=(start?'…':'')+hit.body.slice(start,start+112)+'…'
  a.append(b,p);results.append(a)
 }
 if(!hits.length) results.textContent='No matching guides. Try “Nano”, “install” or “weights”.'
}
el('query').oninput=search
el('query').onkeydown=e=>{if(e.key==='Enter')el('results').querySelector('a')?.click()}
function route(){
 const hash=location.hash.slice(1)
 const anchor=el(hash)
 const view=anchor?.closest('main>section, main>#home')||el('home')
 views.forEach(v=>v.hidden=v!==view)
 document.querySelectorAll('#nav a').forEach(a=>{
  if(a.hash==='#'+view.id)a.setAttribute('aria-current','page')
  else a.removeAttribute('aria-current')
 })
 if(view.id==='search'){search();el('query').focus()}
 if(anchor?.tagName==='DETAILS')anchor.open=true
 if(anchor&&anchor!==view&&view.contains(anchor))anchor.scrollIntoView()
 else window.scrollTo({top:0,behavior:'instant'})
}
window.addEventListener('hashchange',route)
route()
document.addEventListener('keydown',e=>{
 if(el('handoff').open)return
 if(e.key==='Escape'&&!el('shade').hidden)el('collapse').click()
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){
  e.preventDefault()
  if(narrow.matches)menu(false)
  location.hash='search'
  el('query').focus()
 }
})
const promptBox=el('question')
el('new').onclick=()=>{promptBox.value='';setTimeout(()=>promptBox.focus(),50)}
el('suggestions').onclick=e=>{
 const button=e.target.closest('button')
 if(button){promptBox.value=button.textContent.trim();promptBox.focus()}
}
promptBox.onkeydown=e=>{
 if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();el('composer').requestSubmit()}
}
el('closeDialog').onclick=el('setup').onclick=()=>el('handoff').close()
el('composer').onsubmit=async e=>{
 e.preventDefault()
 const q=promptBox.value.trim()
 if(!q){promptBox.focus();return}
 const name=el('model').value
 el('launch').href='shortcuts://run-shortcut?name='+encodeURIComponent(name+'51')
 el('setup').href=name.startsWith('Micro')?'#micro-help':'#guide'
 el('preview').textContent=q
 el('copyStatus').textContent='Select and copy this prompt before opening Shortcuts.'
 el('nextStep').textContent=name==='MicroAuto'?'Open MicroAuto51. Allow the first model download, then paste your message directly into Chat with Micro and tap Done.':(name==='Nano'?'Open Nano51. ':'Open '+name+'51, choose Open installed model and select '+name+'51.json. ')+'Tap Chat with AI, paste the prompt and tap Done.'
 el('handoff').showModal()
 try{
  await navigator.clipboard.writeText(q)
  el('copyStatus').textContent='Prompt copied to this device. Use the button below on your iPhone.'
 }catch{}
}
const registry=JSON.parse(el('registry').textContent)
const notes={
 correct:'Exact answers on the historical template test. Legacy models use the same prompts.',
 probes:'Exact answers out of 20. A small test of new wording.',
 actions:'Estimated actions for a full hello reply in each dedicated workflow. No device timing.',
 bytes:'JSON packages in decimal MB. Nano includes its weights.',
 steps:'Completed supervised optimizer steps.',
 positions:'Sampled training positions including repeats. Nano reuses V5 pretraining.'
}
function draw(){
 const metric=el('metric').value
 const rows=registry.models.filter(m=>m.shortcut).map(m=>[m.name,metric==='bytes'?registry.files[m.package].bytes:m[metric]])
 if(metric==='correct') rows.push(...Object.entries(registry.legacy).map(([n,y],i)=>[['V2 Exp.','Fast Exp.','V4 Exp.','NanoV5'][i],y]))
 const max=metric==='correct'?registry.models[0].n:metric==='probes'?20:Math.max(...rows.map(x=>x[1]))
 el('bars').replaceChildren(...rows.map(([name,n])=>{
  const row=document.createElement('div')
  row.className='bar'
  const label=document.createElement('span'), value=document.createElement('strong'), track=document.createElement('div'), bar=document.createElement('i')
  label.textContent=name
  value.textContent=metric==='correct'?(100*n/max).toFixed(1)+'%':metric==='bytes'?(n/1e6).toFixed(1)+' MB':metric==='positions'?n/1e6+'M':n.toLocaleString('en-US')
  bar.style.width=100*n/max+'%'
  track.append(bar);row.append(label,track,value)
  return row
 }))
 el('caption').textContent=notes[metric]
}
el('metric').onchange=draw
draw()
el('verifyFile').onchange=async event=>{
 const file=event.target.files[0]
 const info=registry.files['Micro51.json']
 const result=el('fileResult')
 if(!file){result.textContent='';return}
 if(file.size!==info.bytes){
  result.textContent='Different size. Expected '+info.bytes.toLocaleString('en-US')+' bytes, got '+file.size.toLocaleString('en-US')+'. Download Micro51.json again.'
  return
 }
 result.textContent='Checking the file on this device…'
 try{
  const hash=await crypto.subtle.digest('SHA-256',await file.arrayBuffer())
  if(file!==event.target.files[0])return
  const actual=Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('')
  result.textContent=actual===info.sha256
   ?'Match. This is the official Micro51 file. If Micro51 rejects it, try Micro Auto above. It fetches its own copy and verifies the text before opening chat.'
   :'Checksum mismatch. Download the original Micro51.json again.'
 }catch{
  result.textContent='This browser could not check the file. Try Safari with the page open in a regular tab.'
 }
}
