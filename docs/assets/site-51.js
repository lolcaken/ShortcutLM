const el = id => document.getElementById(id)
const html = document.documentElement
html.dataset.theme = localStorage.getItem('slm-theme') || (matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light')
el('theme').onclick=()=>{
  html.dataset.theme = html.dataset.theme==='dark'?'light':'dark'
  localStorage.setItem('slm-theme',html.dataset.theme)
}
function menu(open){
  el('expand').setAttribute('aria-expanded',String(open))
  el('nav').classList.toggle('open',open)
}
el('expand').onclick=()=>menu(!el('nav').classList.contains('open'))
el('nav').onclick=()=>menu(false)
document.addEventListener('keydown',e=>{if(e.key==='Escape' && el('nav').classList.contains('open')){menu(false);el('expand').focus()}})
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
