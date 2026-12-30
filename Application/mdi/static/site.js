for(const a of document.querySelectorAll("nav a")) if(a.pathname===location.pathname)a.setAttribute("aria-current","page");
const closeForm=document.querySelector('#close'),message=document.querySelector('#message');
const palette=document.querySelector('#palette');
let prefs;
const groups={
 'Text':{pageInk:'Page text',panelInk:'Panel text',secondary:'Hints and slider labels'},
 'Borders and focus':{line:'Panels and dividers',inputBorder:'Input borders',focus:'Keyboard focus ring'},
 'Menu and standard buttons':{text:'Menu text',fill:'Menu fill',border:'Menu outline'},
 'Primary buttons':{primaryInk:'Button text',primaryFill:'Button fill',primaryBorder:'Button outline'},
 'Inputs and warnings':{inputInk:'Input text',warning:'Warnings and deletion'}
};
const labels=Object.assign({page:'Page background',paper:'Panel background'},...Object.values(groups));
const baseKeys=['page','paper','text','fill','border'];
function valuesForMode(){
 const mode=prefs.mode,dark=mode==='dark';
 const base=Object.fromEntries(baseKeys.map(k=>[k,prefs[mode+'_'+k]]));
 const panelDark=luminosity(base.paper)<=.179;
 const accent=dark?'#B4D7EB':'#284B60';
 return {...base,
  pageInk:luminosity(base.page)>.179?'#000000':'#FFFFFF',
  panelInk:panelDark?'#FFFFFF':'#000000',secondary:panelDark?'#F1F5F9':'#263442',
  line:dark?'#50667A':'#BFCCD5',inputBorder:dark?'#BACBDD':'#475D6D',focus:'#248CD1',
  inputInk:panelDark?'#FFFFFF':'#000000',warning:panelDark?'#FFAFBA':'#971428',
  primaryInk:dark?'#121C2C':'#FFFFFF',primaryFill:accent,primaryBorder:accent,
  ...prefs.overrides[mode]};
}
const properties=Object.keys(labels);
const root=document.documentElement;

function rgb(hex){
 return [1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
}
function colour(values){
 return '#'+values.map(n=>Math.round(n).toString(16).padStart(2,'0')).join('').toUpperCase();
}
function luminosity(hex){
 const [r,g,b]=rgb(hex).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4);
 return .2126*r+.7152*g+.0722*b;
}
function apply(name,value){
 root.style.setProperty('--'+name,value);
 if(name==='page'||name==='paper'){
  const lum=luminosity(value);
  root.dataset[name]=lum>.179?'light':'dark';
  if(name==='paper')root.classList.toggle('medium-paper',lum>.06&&lum<.65);
 }
}
function checkContrast(){
 const checks=[
  ['Page text','pageInk','page'],['Panel text','panelInk','paper'],
  ['Hints','secondary','paper'],['Inputs','inputInk','paper'],
  ['Menu','text','fill'],['Primary buttons','primaryInk','primaryFill'],
  ['Warnings','warning','paper']
 ];
 const low=checks.filter(([label,fg,bg])=>{
  const [a,b]=[fg,bg].map(k=>luminosity(root.style.getPropertyValue('--'+k)));
  return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)<4.5;
 });
 const notice=low.length?'Low contrast: '+low.map(([label])=>label).join(', ')+'.':'';
 document.querySelector('#contrast').textContent=notice||'Text contrast looks good.';
 return notice;
}

// Keep hue and saturation even at black or white so the strip can restore colour.
function picker(name,initial){
 const box=document.querySelector('#picker').content.firstElementChild.cloneNode(true);
 box.querySelector('legend').textContent=labels[name];
 const hex=box.querySelector('.hex input'),map=box.querySelector('.map');
 const light=box.querySelector('.lightness'),cursor=map.firstElementChild;
 hex.name=name;
 hex.addEventListener('invalid',()=>{const group=box.closest('details');if(group)group.open=true});
 let hue=0,saturation=1,level=.5;
 const channels=['Red','Green','Blue'].map(label=>{
  const row=document.createElement('label'),slider=document.createElement('input');
  slider.type='range';
  slider.max=255;
  row.append(label,slider);
  box.querySelector('.channels').append(row);
  slider.oninput=()=>fromRGB(channels.map(s=>s.valueAsNumber));
  return slider;
 });
 function render(values,editing=false){
  const value=colour(values);
  if(!editing)hex.value=value;
  channels.forEach((slider,i)=>{
   slider.value=values[i];
   const end=n=>colour(values.map((v,j)=>i===j?n:v));
   slider.style.backgroundImage='linear-gradient(to right,'+end(0)+','+end(255)+')';
  });
  cursor.style.left=hue/3.6+'%';
  cursor.style.top=(1-saturation)*100+'%';
  light.value=Math.round(level*1000);
  light.setAttribute('aria-valuetext',Math.round(level*100)+'%');
  light.style.setProperty('--middle','hsl('+hue+' '+saturation*100+'% 50%)');
  box.querySelector('.swatch').style.backgroundColor=value;
  apply(name,value);
  document.querySelector('#colour-status').textContent=checkContrast()||'Unsaved changes';
 }
 function fromRGB(values,editing=false){
  const [r,g,b]=values.map(v=>v/255);
  const max=Math.max(r,g,b),min=Math.min(r,g,b),range=max-min;
  level=(max+min)/2;
  if(range){
   hue=(360+60*(max===r?(g-b)/range:max===g?2+(b-r)/range:4+(r-g)/range))%360;
  }
  if(level>0&&level<1)saturation=range/(1-Math.abs(2*level-1));
  render(values,editing);
 }
 function fromHSL(){
  const c=(1-Math.abs(2*level-1))*saturation;
  const x=c*(1-Math.abs((hue/60)%2-1));
  const parts=[[c,x,0],[x,c,0],[0,c,x],[0,x,c],[x,0,c],[c,0,x]][Math.floor(hue/60)%6];
  render(parts.map(v=>Math.round(255*(v+level-c/2))));
 }
 function point(e){
  if(level===0||level===1)level=.5;
  const rect=map.getBoundingClientRect();
  hue=Math.max(0,Math.min(360,360*(e.clientX-rect.left)/rect.width));
  saturation=Math.max(0,Math.min(1,1-(e.clientY-rect.top)/rect.height));
  fromHSL();
 }
 map.onpointerdown=e=>{map.setPointerCapture(e.pointerId);point(e)};
 map.onpointermove=e=>{if(map.hasPointerCapture(e.pointerId))point(e)};
 map.onkeydown=e=>{
  if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return;
  e.preventDefault();
  if(e.key==='ArrowLeft')hue=Math.max(0,hue-1);
  if(e.key==='ArrowRight')hue=Math.min(360,hue+1);
  if(e.key==='ArrowUp')saturation=Math.min(1,saturation+.01);
  if(e.key==='ArrowDown')saturation=Math.max(0,saturation-.01);
  fromHSL();
 };
 light.oninput=()=>{level=light.valueAsNumber/1000;fromHSL()};
 hex.oninput=()=>{if(hex.validity.valid)fromRGB(rgb(hex.value),true)};
 fromRGB(rgb(initial));
 return box;
}
function buildFields(values){
 const holder=document.querySelector('#groups'), backgrounds=document.querySelector('#backgrounds');
 const expanded=new Set([...holder.querySelectorAll('details[open]')].map(el=>el.dataset.group));
 holder.replaceChildren();
 backgrounds.querySelectorAll('fieldset').forEach(f=>f.remove());
 for(const key of ['page','paper'])backgrounds.insertBefore(picker(key,values[key]),backgrounds.lastElementChild);
 for(const [title,options] of Object.entries(groups)){
  const section=document.createElement('details'),summary=document.createElement('summary');
  section.dataset.group=title;
  section.open=expanded.has(title);
  summary.textContent=title;
  const fields=document.createElement('div');
  fields.className='pickers';
  for(const key of Object.keys(options)){
   const item=picker(key,values[key]);
   const dot=document.createElement('span');
   dot.className='dot';
   dot.style.backgroundColor='var(--'+key+')';
   summary.append(dot);
   fields.append(item);
  }
  section.append(summary,fields);
  holder.append(section);
 }
 document.querySelector('#editing').textContent='Editing '+prefs.mode+' mode';
 document.querySelector('#colour-status').textContent='';
 palette.onsubmit=e=>{e.preventDefault();theme(prefs.mode,'save',Object.fromEntries(new FormData(palette)))};
 document.querySelector('#reset').onclick=()=>theme(prefs.mode,'reset');
}

async function theme(mode,action,changes={}){
 try{
  const opts=mode?{method:'POST',body:new URLSearchParams({mode,action,...changes,csrfmiddlewaretoken:closeForm.csrfmiddlewaretoken.value})}:{};
  const response=await fetch('/palette/',opts);
  if(!response.ok)throw Error();
  prefs=await response.json();
  if(!mode&&!prefs.chosen)return theme(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light','initial');
  const root=document.documentElement;
  root.dataset.mode=prefs.mode;
  document.querySelector('#mode').textContent=prefs.mode;
  const values=valuesForMode();
  for(const k of properties)apply(k,values[k]);
  if(palette)buildFields(values);
  if(['save','reset'].includes(action))message.textContent='Preferences saved.';
 }catch{message.textContent='We couldn’t load or save your settings. Check your available space and try again.'}
}
for(const b of document.querySelectorAll('[data-mode]'))b.onclick=()=>{b.closest('details').open=false;theme(b.dataset.mode,'switch')};
theme();
const tabs=new BroadcastChannel('mdi-shutdown');
tabs.onmessage=()=>{message.textContent='Another tab is preparing to close MDI. Finish your work now.'};
closeForm.onsubmit=async e=>{
 e.preventDefault();
 tabs.postMessage('closing');
 if(!confirm('Close MDI for all tabs? Check that changes in other tabs are saved first.'))return;
 if(window.flushAnswers&&!await window.flushAnswers()){
  if(!confirm('Some answers were not saved. Choose OK to lose those changes and close. Choose Cancel to go back and retry.'))return;
  window.discardAnswers=true;
 }
 if(navigator.locks){
  const locks=await navigator.locks.query();
  const otherEdits=locks.held.filter(l=>l.name==='mdi-edits').length>(window.discardAnswers?1:0);
  if(otherEdits){
   window.discardAnswers=false;
   alert("Another tab has unsaved answers. Save or discard those changes in that tab first.");
   return;
  }
 }
 closeForm.submit();
};

for(const link of document.querySelectorAll('a[download]')){
 link.onclick=async event=>{
  event.preventDefault();
  message.textContent='Preparing export…';
  try{
   const response=await fetch(link.href);
   if(!response.ok)throw Error();
   const blob=URL.createObjectURL(await response.blob());
   const a=document.createElement('a');
   a.href=blob;
   a.download=response.headers.get('Content-Disposition').split('"')[1];
   a.click();
   setTimeout(()=>URL.revokeObjectURL(blob),60000);
   message.textContent='Check your browser’s downloads for your file.';
  }catch{message.textContent='Export failed. Your saved project is unchanged.'}
 };
}
