const form=document.querySelector('#quiz'), cards=[...form.querySelectorAll('.question')];
const feedback=document.querySelector('#feedback');
// Hold a shared lock while this tab has pending or failed edits.
let release;
function update(){
 const dirty=cards.some(c=>c.dataset.state&&!['Saved','Unanswered'].includes(c.dataset.state));
 if(navigator.locks){
  if(dirty&&!release){
   const done=new Promise(resolve=>release=resolve);
   navigator.locks.request("mdi-edits",{mode:"shared"},()=>done);
  }else if(!dirty&&release){release();release=null}
 }
 const n=cards.filter(c=>c.dataset.state==='Saved').length;
 document.querySelector('#count').textContent=n+' of '+cards.length+' saved';
 document.querySelector('progress').value=n;
 feedback.textContent=cards.some(c=>c.dataset.state==='Failed')?'Some changes failed. Retry before submitting.':n===cards.length?'All answers saved':'';
}
const flush=cards.map(card=>{
 const [slider,number]=card.querySelectorAll('input'), status=card.querySelector('small'),retry=card.querySelector('.retry');
 let timer,chain=Promise.resolve(),version=0;
 function show(state){
  status.textContent=card.dataset.state=state;
  retry.hidden=state!=='Failed';update();
 }
 show(number.value===''?'Unanswered':'Saved');
 function queue(){
  clearTimeout(timer);
  if(card.dataset.state!=='Pending')return chain;
  const raw=number.valueAsNumber, id=version;
  show('Saving');
  chain=chain.then(async()=>{
   try{
    const res=await fetch(card.dataset.url,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':form.csrfmiddlewaretoken.value},
     body:JSON.stringify({raw,revision:card.dataset.revision})});
    if(res.status===409){if(id===version)show("This answer changed in another tab. Reload to see the saved answer.");return}
    if(!res.ok)throw Error();
    card.dataset.revision=(await res.json()).revision;
    if(id===version)show('Saved');
   }catch{if(id===version)show('Failed')}
  });
  return chain;
 }
 function edit(){
  clearTimeout(timer);version++;
  if(!number.validity.valid){show('Enter a whole number from −100 to 100');return}
  slider.value=number.value;show('Pending');timer=setTimeout(queue,300);
 }
 slider.oninput=()=>{number.value=slider.value;edit()};
 number.oninput=edit;
 card.querySelector('.neutral').onclick=()=>{number.value='0';edit()};
 retry.onclick=()=>{edit();queue()};
 return queue;
});
window.flushAnswers=async()=>{
 await Promise.all(flush.map(f=>f()));
 return cards.every(c=>['Saved','Unanswered'].includes(c.dataset.state));
};
window.addEventListener('beforeunload',e=>{
 if(!window.discardAnswers&&cards.some(c=>!['Saved','Unanswered'].includes(c.dataset.state))){e.preventDefault();e.returnValue=true}
});
form.onsubmit=async e=>{
 e.preventDefault();
 if(await window.flushAnswers()&&form.checkValidity()){for(const c of cards){const n=c.querySelector("input[type=number]");n.value=String(n.valueAsNumber)}form.submit()}
 else feedback.textContent='Check the answers marked as unsaved and try again.';
};
