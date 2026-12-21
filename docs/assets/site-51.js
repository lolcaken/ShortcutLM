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
 id:v.id,name:v.id==='home'?'Overview':v.id==='guide'?'How to chat':v.querySelector('.tag').textContent.split('/ ').pop(),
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
 el('launch').href='shortcuts://run-shortcut?name='+encodeURIComponent(name)
 el('setup').href=name.endsWith('56')?'#preview':name.startsWith('Micro')?'#micro-help':'#guide'
 el('promptPreview').textContent=q
 el('copyStatus').textContent='Select and copy this prompt before opening Shortcuts.'
 el('nextStep').textContent='Run '+name+'. On first use, choose Download weights or Manual • Choose file. Paste your question into the chat prompt and tap Done.'
 if(name.endsWith('56')) el('nextStep').textContent='Run '+name+'. Choose Compact or Direct, then Download weights or Manual. Paste the question when chat opens.'
 if(name==='ShortcutLM56') el('nextStep').textContent='Choose New Chat or Continue Chat. For Micro or Experimental, open Model Manager first. Paste your question when the message field appears.'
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
 actions:'Harness actions for a first-run hello reply, including setup. No device timing.',
 bytes:'Weight file size in decimal MB, excluding the shortcut.',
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
   ?'Match. This is the official Micro51 file. If Micro51 rejects it, install the new Micro shortcut above.'
   :'Checksum mismatch. Download the original Micro51.json again.'
 }catch{
  result.textContent='This browser could not check the file. Try Safari with the page open in a regular tab.'
 }
}

// Three surfaces, drawn once per viewport size. The site performs no inference.
function landscape(){
 const canvas=el('waves'), w=canvas.clientWidth, h=canvas.clientHeight
 if(!w||!h)return
 const scale=Math.min(2,window.devicePixelRatio||1)
 canvas.width=w*scale;canvas.height=h*scale
 const c=canvas.getContext('2d')
 c.scale(scale,scale)
 function palette(colors) {
   const g=c.createLinearGradient(0,0,w,h*.3)
   colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color))
   return g
 }
 c.fillStyle=palette(['#ffceb7','#fff5d1','#d4f8e5','#93cde8'])
 c.fillRect(0,0,w,h)
 const layers=[
  ['#ff9471','#ffc190','#fef1ab','#78d9c4','#1a989a'],
  ['#c93c30','#fc754e','#ffa869','#aceace','#369ac5'],
  ['#281967','#8a547c','#ff9262','#065d89','#02274e']]
 layers.forEach((colors,i)=>{
  const gradient=palette(colors)
  for(let j=0;j<=130;j++){
   const t=j/130
   c.beginPath()
   for(let x=-2;x<=w+4;x+=2){
    const u=x/w
    const a=6.28*(u+.1*i+.15*t)
    const y=h*(.36+i*.19+.78*t+.18*Math.sin(a-.9)+.12*Math.cos(a*1.63+i*.3)+.045*Math.sin(a*2.4+t*3))
    c.lineTo(x,y)
   }
   c.lineTo(w,h*2);c.lineTo(-2,h*2);c.closePath()
   c.fillStyle=gradient;c.fill()
   c.strokeStyle='rgba(255,255,255,'+(.5-.35*t)+')';c.lineWidth=.8;c.stroke()
  }
 })
}
new ResizeObserver(landscape).observe(el('waves'))

el('student56').onchange=event=>{
 for(const variant of ['Compact','Direct']){
  el('cards'+variant).hidden=variant!==event.target.value
 }
}
el('menu56').onchange=e=>{
 for (let i=0;i<e.target.options.length;i++) el('menu56-'+i).hidden = i!==e.target.selectedIndex
}
