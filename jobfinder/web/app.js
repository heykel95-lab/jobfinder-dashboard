'use strict';
let S=null,page='home',openId='',filter={text:'',show:'open',kind:''},letterState={},drawn='',typing=false;
const el=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ICONS={home:'M4 11l8-7 8 7v9h-5v-6H9v6H4z',jobs:'M10.5 17a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM15.5 15.5L21 21',applications:'M3 7h18v13H3zM9 7V4h6v3M3 12h18',profile:'M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21c0-9 16-9 16 0',mail:'M3 5h18v14H3zM3 6l9 7 9-7',tablet:'M5 3h14v18H5zM11 18h2',check:'M5 12.5l4.5 4.5L19 7.5'};
const icon=k=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[k]}"/></svg>`;
const PAGES={home:'Overview',jobs:'Jobs',applications:'Applications',profile:'Profile',mail:'Mailbox',tablet:'Devices'};
const STATUS={new:'New',saved:'Saved',hidden:'Hidden',sending:'Sending',check:'Please check',applied:'Applied',interview:'Interview',offer:'Offer',rejected:'Rejected'};
const KIND={rejection:'Rejection',interview:'Interview',receipt:'Received',reply:'Reply'};
const KINDS={job:['Jobs','Job'],internship:['Internships (Praktikum)','Internship'],dual:['Duales Studium at companies','Duales Studium']};
const SENT=['sending','check','applied','interview','offer','rejected'];
const btn=(act,text,{id='',main=false,off=false}={})=>`<button type="button" class="btn${main?' main':''}" data-act="${act}" data-id="${esc(id)}" ${off?'disabled':''}>${text}</button>`;
const link=(act,text,id='',bad=false)=>`<button type="button" class="link${bad?' bad':''}" data-act="${act}" data-id="${esc(id)}">${text}</button>`;
const pill=(kind,text)=>`<span class="pill ${kind}">${text}</span>`;
let toastTimer;
function toast(text,bad=false){const t=el('toast');t.textContent=text;t.className=bad?'bad':'';t.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.hidden=true,bad?7000:3500);}
async function api(path,body){
 let r;
 try{r=await fetch('/api/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});}
 catch{throw new Error('JobFinder is not running any more. Start it again.');}
 const d=await r.json();if(!r.ok)throw new Error(d.error||'Something went wrong');return d;
}
async function load(force=true){
 S=await api('state');
 const key=JSON.stringify([S,page,openId]);
 if(!force&&(key===drawn||typing))return; // a refresh never interrupts your typing
 typing=false;draw();
}
const fit=j=>`<div class="fit${(j.fit?.score||0)>=60?' good':''}" title="How well it fits your profile">${j.fit?.score??'–'}</div>`;
const kindPill=j=>KINDS[j.kind]&&j.kind!=='job'?' '+pill('',KINDS[j.kind][1]):'';
const meta=j=>[j.company,j.location,j.posted,j.source].filter(Boolean).map(esc).join(' · ');
const jobRow=j=>`<div class="job">${fit(j)}<div><button type="button" class="title" data-act="open" data-id="${j.id}">${esc(j.title)}</button>${kindPill(j)}<div class="muted small">${meta(j)}</div><div class="small">${esc((j.fit?.reasons||[]).join('. '))}</div></div>
 <div class="actions">${j.status==='new'?btn('save','Save',{id:j.id}):pill(j.status,STATUS[j.status])}${j.status==='hidden'?link('unhide','Show again',j.id):['new','saved'].includes(j.status)?link('hide','Hide',j.id):''}</div></div>`;
const searchBar=()=>S.search.running?`<div class="note info" role="status">${esc(S.search.text)} …</div>`:(S.search.text?`<div class="note info">${esc(S.search.text)}</div>`:'')+S.search.problems.map(p=>`<div class="note">${esc(p)}</div>`).join('');
const best=rows=>[...rows].sort((a,b)=>(b.fit?.score||0)-(a.fit?.score||0)||(b.posted||'').localeCompare(a.posted||''));

const VIEWS={
 home(){
  const by=f=>S.jobs.filter(f),p=S.profile,open=by(j=>['new','saved'].includes(j.status)),sent=by(j=>SENT.includes(j.status));
  const steps=[[p.first_name&&p.titles.length,'Tell JobFinder who you are and which jobs you want','profile'],[S.documents.length,'Add your CV as a PDF','profile'],[S.mail.provider,'Connect your Google or Outlook mailbox','mail'],[S.jobs.length,'Search for jobs','jobs'],[sent.length,'Send your first application','jobs']];
  const news=S.jobs.flatMap(j=>j.messages.map(m=>({...m,j}))).sort((a,b)=>b.at.localeCompare(a.at)).slice(0,4);
  const stat=(n,label,to)=>`<button type="button" class="card stat" data-act="go" data-id="${to}"><b>${n}</b>${label}</button>`;
  return `<div class="top"><div><h1>${p.first_name?'Hello '+esc(p.first_name):'Welcome to JobFinder'}</h1><div class="muted">${p.first_name?'Your job search at a glance':'Five short steps, then you are ready to apply.'}</div></div><div class="actions">${TOUR[tour-1]?'':btn('tourstart','Show the tour')}${btn('search','Search for jobs',{main:true,off:S.search.running||!p.titles.length})}</div></div>${searchBar()}
  <div class="stats">${stat(open.length,'open jobs','jobs')}${stat(sent.length,'applications','applications')}${stat(by(j=>['interview','offer'].includes(j.status)).length,'interviews and offers','applications')}${stat(by(j=>j.messages.length).length,'companies answered','applications')}</div>
  ${steps.every(s=>s[0])?'':`<section class="card"><h2>Getting started</h2><ul class="steps">${steps.map(([ok,t,to])=>`<li class="${ok?'done':''}"><div class="tick">${ok?icon('check'):''}</div><span>${t}</span>${ok?'':link('go','Open',to)}</li>`).join('')}</ul></section>`}
  <div class="cols"><section class="card"><h2>Best matches</h2>${best(open).slice(0,5).map(j=>`<div class="job">${fit(j)}<div><button type="button" class="title" data-act="open" data-id="${j.id}">${esc(j.title)}</button>${kindPill(j)}<div class="muted small">${meta(j)}</div></div></div>`).join('')||'<p class="muted">Jobs appear here after your first search.</p>'}</section>
  <section class="card"><h2>Latest answers</h2>${news.map(m=>`<div class="mail"><div class="row"><button type="button" class="link" data-act="open" data-id="${m.j.id}">${esc(m.j.company)}</button>${pill(m.kind,KIND[m.kind])}</div><div>${esc(m.subject)}</div><div class="muted small">${esc(m.at)}</div></div>`).join('')||'<p class="muted">Answers from employers appear here once your mailbox is connected.</p>'}</section></div>`;
 },
 jobs(){
  const t=filter.text.toLowerCase(),show={open:j=>['new','saved'].includes(j.status),saved:j=>j.status==='saved',hidden:j=>j.status==='hidden'}[filter.show];
  const rows=best(S.jobs.filter(show).filter(j=>!filter.kind||(j.kind||'job')===filter.kind).filter(j=>!t||`${j.title} ${j.company} ${j.location}`.toLowerCase().includes(t)));
  return `<div class="top"><div><h1>Jobs</h1><div class="muted">The number shows how well a job fits your profile, from 0 to 100.</div></div><div class="actions">${btn('addjob','Add a job')}${btn('search','Search for jobs',{main:true,off:S.search.running||!S.profile.titles.length})}</div></div>
  ${S.profile.titles.length?'':`<div class="note">Add the job titles you want to your profile first. ${link('go','Open profile','profile')}</div>`}${searchBar()}
  <div class="filters"><input type="search" id="find" placeholder="Filter by title, company or place" aria-label="Filter" value="${esc(filter.text)}"><select id="show" aria-label="Show">${[['open','New and saved'],['saved','Saved'],['hidden','Hidden']].map(([k,l])=>`<option value="${k}" ${k===filter.show?'selected':''}>${l}</option>`).join('')}</select><select id="kind" aria-label="Kind"><option value="">All kinds</option>${Object.entries(KINDS).map(([k,[l]])=>`<option value="${k}" ${k===filter.kind?'selected':''}>${l}</option>`).join('')}</select></div>
  <section class="card">${rows.slice(0,100).map(jobRow).join('')||'<p class="muted">No jobs here yet.</p>'}${rows.length>100?`<p class="muted">The best 100 of ${rows.length} are shown. Use the filter to find others.</p>`:''}</section>`;
 },
 addjob(){return `${link('go','Back to jobs','jobs')}<h1>Add a job</h1><p class="muted">For a job, an internship or a Duales Studium you found somewhere else.</p><form class="card grid" data-form="addjob">
  <label>Job title<input name="title" required></label><label>Company<input name="company" required></label><label>Place<input name="location"></label><label>Link<input name="url" type="url" placeholder="https://"></label>
  <label class="wide">Text of the ad<textarea name="description" rows="9"></textarea></label><div class="wide"><button class="btn main">Add job</button></div></form>`;},
 job(){
  const j=S.jobs.find(x=>x.id===openId);if(!j){page='jobs';return VIEWS.jobs();}
  const sent=SENT.includes(j.status),L=letterState[j.id]||={letter:j.letter,subject:'',lang:j.lang};
  const states=(sent?['applied','interview','offer','rejected']:['new','saved','applied','hidden']);if(!states.includes(j.status))states.unshift(j.status);
  return `${link('go',sent?'Back to applications':'Back to jobs',sent?'applications':'jobs')}
  <div class="top"><div><h1>${esc(j.title)}</h1><div class="muted">${meta(j)}${kindPill(j)}</div></div><div class="actions">${j.url?`<a class="btn" href="${esc(j.url)}" target="_blank" rel="noopener noreferrer">Open the ad</a>`:''}<label class="check">Status <select id="status" ${j.status==='sending'?'disabled':''}>${states.map(s=>`<option value="${s}" ${s===j.status?'selected':''} ${['sending','check'].includes(s)?'disabled':''}>${STATUS[s]}</option>`).join('')}</select></label></div></div>
  ${j.status==='check'?'<div class="note">It is not certain that this email went out. Look in the Sent folder of your mailbox, then set the status.</div>':''}
  <div class="cols"><div><section class="card"><div class="job">${fit(j)}<div><h3>Why this score</h3><div class="small">${(j.fit?.reasons||[]).map(esc).join('<br>')||'No words from your profile were found.'}</div></div></div></section>
  <section class="card"><h2>The ad</h2><div class="text">${esc(j.description)||'<span class="muted">The text is only on the employer\'s page.</span>'}</div></section></div>
  <div>${j.messages.length?`<section class="card"><h2>Emails</h2>${[...j.messages].reverse().map(m=>`<details class="mail"><summary>${pill(m.kind,KIND[m.kind])} ${esc(m.subject)}<div class="muted small">${esc(m.from)}, ${esc(m.at)}</div></summary><div class="text small">${esc(m.text)}</div></details>`).join('')}</section>`:''}
  ${sent?`<section class="card"><h2>What you sent</h2><p class="muted small">${j.applied?'Applied '+esc(j.applied):''}${j.sent_to?' to '+esc(j.sent_to):''}</p>${(j.sent_files||[]).map(f=>`<span class="pill">${esc(f)}</span>`).join(' ')}<div class="text">${esc(j.letter)}</div></section>`:applyForm(j,L)}
  <form class="card stack" data-form="note"><label>Your notes<textarea name="note">${esc(j.note)}</textarea></label><div><button class="btn">Save note</button></div></form></div></div>`;
 },
 applications(){
  const cols=[['Applied',['applied','check','sending']],['Interview',['interview']],['Offer',['offer']],['Rejected',['rejected']]];
  return `<div class="top"><div><h1>Applications</h1><div class="muted">${S.mail.checked?'Mailbox checked '+esc(S.mail.checked):'Connect your mailbox to see answers here.'}</div></div>${S.mail.provider?btn('checkmail','Check for answers',{main:true}):btn('go','Connect mailbox',{id:'mail'})}</div>
  <div class="board">${cols.map(([t,st])=>{const rows=S.jobs.filter(j=>st.includes(j.status)).sort((a,b)=>(b.applied||'').localeCompare(a.applied||''));return `<section><h2>${t}<span class="muted">${rows.length}</span></h2>${rows.map(j=>`<button type="button" class="tile" data-act="open" data-id="${j.id}"><b>${esc(j.title)}</b><span class="muted small">${esc(j.company)}<br>${esc((j.applied||'').slice(0,10))}</span>${j.status==='check'?'<br>'+pill('check',STATUS.check):''}${j.messages.length?'<br>'+pill(j.messages.at(-1).kind,KIND[j.messages.at(-1).kind]):''}</button>`).join('')||'<p class="muted small">None</p>'}</section>`;}).join('')}</div>`;
 },
 profile(){
  const p=S.profile,f=(k,l,x='')=>`<label>${l}<input name="${k}" value="${esc(p[k])}" ${x}></label>`,list=(k,l,h)=>`<label>${l}<small>${h}</small><textarea name="${k}">${esc(p[k].join('\n'))}</textarea></label>`;
  return `<div class="top"><div><h1>Profile</h1><div class="muted">Kept only on this computer${S.mail.provider==='demo'?', here in a temporary folder':', in '+esc(S.folder)}</div></div></div>
  <form data-form="profile"><section class="card"><h2>About you</h2><div class="grid">${f('first_name','First name','required')}${f('last_name','Last name','required')}${f('email','Email','type="email"')}${f('phone','Phone','type="tel"')}<div class="wide">${f('address','Address')}</div></div></section>
  <section class="card"><h2>What you are looking for</h2><fieldset><legend>Search for</legend>${Object.entries(KINDS).map(([k,[l]])=>`<label class="check"><input type="checkbox" name="kinds" value="${k}" ${p.kinds.includes(k)?'checked':''}>${l}</label>`).join('')}</fieldset><div class="grid">${list('titles','Job titles or fields','One per line, for example Nurse or Project manager. For internships and Duales Studium the field, for example Marketing or Maschinenbau')}${list('skills','Your skills','One per line. They raise the score and appear in your letter')}${list('avoid','Words to avoid in the title','One per line, for example Senior')}${list('companies','Companies to follow','Careers links from Personio, Greenhouse, Lever, Ashby or Recruitee, one per line')}
  ${f('city','City')}<label>Distance in km<input name="radius" type="number" min="0" max="200" value="${p.radius}"></label>
  <label class="check"><input type="checkbox" name="remote" ${p.remote?'checked':''}>Also remote jobs</label><label class="check"><input type="checkbox" name="everywhere" ${p.everywhere?'checked':''}>Search everywhere, not only near this city</label></div></section>
  <section class="card"><h2>Letter templates</h2><p class="muted">These words are filled in for each job: {title} {company} {name} {skills} {start}</p><div class="grid"><div class="wide">${f('start','Earliest start date','placeholder="1 March or immediately"')}</div><label>German<textarea name="letter_de" rows="13">${esc(S.templates.de)}</textarea></label><label>English<textarea name="letter_en" rows="13">${esc(S.templates.en)}</textarea></label></div></section>
  <p><button class="btn main">Save profile</button></p></form>
  <section class="card"><h2>Documents</h2><p class="muted">Your CV and certificates as PDF files, at most 10 MB each.</p>${S.documents.map(d=>`<div class="row"><a href="/document?name=${encodeURIComponent(d.name)}" target="_blank">${esc(d.name)}</a><span class="muted small">${d.kb} KB ${link('deldoc','Delete',d.name,true)}</span></div>`).join('')}<p><label>Add PDF files<input type="file" id="files" accept="application/pdf,.pdf" multiple></label></p></section>
  <form class="card stack" data-form="erase"><h2>Delete everything</h2><p class="muted">Removes your profile, jobs, documents and the mailbox connection from this computer.</p><label>Type DELETE to confirm<input name="sure" autocomplete="off"></label><div><button class="btn">Delete my data</button></div></form>`;
 },
 mail(){
  const m=S.mail;
  if(m.provider)return `<h1>Mailbox</h1><section class="card"><h2>${m.provider==='google'?'Google':m.provider==='outlook'?'Outlook':'Demo mailbox'} is connected</h2><p>${esc(m.address)}</p><p class="muted">Applications are sent from this address. For answers, JobFinder reads sender and subject of recent emails and opens only those that belong to your applications.</p><div class="actions">${btn('checkmail','Check for answers',{main:true})}${btn('disconnect','Disconnect')}</div></section>`;
  return `<h1>Mailbox</h1><p class="muted">Connect one mailbox. Your applications are sent from it, and answers from employers are found in it.</p><div class="cols">
  <form class="card stack" data-form="google"><h2>Google</h2><ol><li>Turn on 2-Step Verification in your Google account.</li><li>Create an app password on <a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener noreferrer">myaccount.google.com/apppasswords</a>.</li><li>Paste the 16 letters here.</li></ol><label>Gmail address<input name="address" type="email" autocomplete="username" required></label><label>App password<small>Not your normal password</small><input name="password" type="password" autocomplete="off" required></label><div><button class="btn main">Connect Google</button></div></form>
  <section class="card stack"><h2>Outlook</h2><p>For outlook.com, hotmail.com and live.com. You sign in on Microsoft's own page.</p>${m.outlook_ready?`<div>${btn('outlook','Sign in with Microsoft',{main:true})}</div>`:`<p class="muted">Microsoft asks for an ID once. After that you only sign in.</p><ol><li>Open <a href="https://entra.microsoft.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade" target="_blank" rel="noopener noreferrer">Microsoft App registrations</a> and press <b>New registration</b>.</li><li>Name: <b>JobFinder</b>. Account types: the option with <b>personal Microsoft accounts</b>.</li><li>Redirect URI: <b>Public client/native</b> and <code>http://localhost/oauth</code></li><li>Press <b>Register</b>, copy the <b>Application (client) ID</b> and paste it here.</li></ol><form class="stack" data-form="client"><label>Application (client) ID<input name="client_id" required placeholder="00000000-0000-0000-0000-000000000000"></label><div><button class="btn">Save ID</button></div></form>`}</section></div>`;
 },
 tablet(){
  const t=S.tablet,here=['localhost','127.0.0.1'].includes(location.hostname),out=(url,text)=>`<a href="${url}" target="_blank" rel="noopener noreferrer">${text}</a>`;
  const top='<h1>iPad, tablet and phone</h1><p class="muted">Use JobFinder on your other devices. It keeps running on your computer, and only your own devices can open it.</p>';
  if(t.url)return `${top}<section class="card"><h2>Connected</h2><p>Scan this with the camera of your iPad or phone, or open the address there. Tailscale must be switched on in both places.</p><img class="qr" src="/tablet.svg" alt="QR code with the address"><p><a href="${esc(t.url)}">${esc(t.url)}</a></p><p class="muted">In Safari, press Share, then Add to Home Screen, to open it like an app. The computer must be on and JobFinder running.</p>${here?btn('tabletoff','Disconnect devices'):''}</section>`;
  return `${top}${t.problem?`<div class="note">${esc(t.problem)}</div>`:''}<section class="card"><h2>Connect in three steps</h2><ol>
   <li>Install the free program Tailscale on this computer (${out('https://tailscale.com/download/windows','Windows')}, ${out('https://tailscale.com/download/mac','Mac')}, ${out('https://tailscale.com/download/linux','Linux')}) and sign in.${t.installed?' <b>Installed.</b>':''}</li>
   <li>Install the Tailscale app on your device (${out('https://apps.apple.com/app/tailscale/id1470499037','iPad and iPhone')}, ${out('https://play.google.com/store/apps/details?id=com.tailscale.ipn','Android')}) and sign in with the same account.</li>
   <li>Press the button. The first time, Tailscale asks you to allow it once.</li></ol>
   ${t.running?`<div class="note info" role="status">${t.link?`Tailscale needs your permission once: ${out(esc(t.link),'open the page and allow it')}. This continues by itself afterwards.`:'Connecting …'}</div>`:btn('tabletconnect','Connect my devices',{main:true,off:!t.installed||S.mail.provider==='demo'})}</section>`;
 }
};
function applyForm(j,L){
 return `<section class="card"><h2>Apply</h2><form class="stack" data-form="apply"><div class="row"><label class="check">Language <select id="lang"><option value="de" ${L.lang==='de'?'selected':''}>German</option><option value="en" ${L.lang==='en'?'selected':''}>English</option></select></label>${btn('draft',L.letter?'Write again from template':'Write the letter',{id:j.id,main:!L.letter})}</div>
 ${L.letter?`<label>Letter<textarea name="letter" rows="15">${esc(L.letter)}</textarea></label><div class="actions">${btn('pdf','Preview PDF',{id:j.id})}</div>
 <h3>Send by email</h3>${S.mail.provider?`<label>To<small>${j.contact?'Found in the ad, please check it':'Use the address from the ad'}</small><input name="to" type="email" value="${esc(L.to??j.contact)}"></label><label>Subject<input name="subject" value="${esc(L.subject)}" placeholder="Filled in when empty"></label><div class="stack">${S.documents.map(d=>`<label class="check"><input type="checkbox" name="doc" value="${esc(d.name)}" ${(L.docs?L.docs.includes(d.name):true)?'checked':''}>${esc(d.name)}</label>`).join('')||`<div class="note">Add your CV first. ${link('go','Open profile','profile')}</div>`}</div><div><button class="btn main">Send application</button></div>`:`<div class="note">Connect your mailbox to send by email. ${link('go','Open mailbox','mail')}</div>`}
 <p class="muted small">Does the employer want its own form? Open the ad, upload your documents there, then set the status to Applied.</p>`:''}</form></section>`;
}
function keepLetter(){
 const f=document.querySelector('[data-form=apply]');if(!f||!openId)return;
 const d=new FormData(f),L=letterState[openId]||={};
 if(f.elements.letter)L.letter=d.get('letter');
 if(f.elements.to)Object.assign(L,{to:d.get('to'),subject:d.get('subject'),docs:d.getAll('doc')});
}
// The first-use tour: a card that points at the real button, and moves on by itself once the step is done.
// profile.tour is 0 before it was offered, then the step, and OVER when finished or skipped.
const OVER=200;
let tour=null,wasDone=false,pointed='',saved=Promise.resolve();
const openJob=()=>S.jobs.find(j=>j.id===openId);
const inMain=s=>document.querySelector('#main '+s);
const TOUR=[
 {page:'profile',title:'Tell JobFinder about you',done:()=>S.profile.first_name&&S.profile.titles.length,
  text:()=>'Fill in the marked fields one after the other. Write each job title and each skill on its own line. Tick internships or Duales Studium if you look for those. Then press <b>Save profile</b>.',
  at:()=>['first_name','last_name','email','titles','skills','city'].map(k=>inMain(`[name=${k}]`)).find(i=>i&&!i.value.trim())||inMain('form[data-form=profile] .btn.main')},
 {page:'profile',title:'Add your CV',done:()=>S.documents.length,text:()=>'Choose your CV as a PDF file. It is attached to your applications.',at:()=>inMain('#files')},
 {page:'mail',title:'Connect your email',done:()=>S.mail.provider,
  text:()=>'Choose <b>one</b>: Google or Outlook, and follow its short list. Google is quicker. Your applications are then sent from your own address.',at:()=>inMain('.cols')},
 {page:'jobs',title:'Find jobs',done:()=>S.jobs.length&&!S.search.running,
  text:()=>S.search.running?'JobFinder is searching. This can take a minute.':S.search.text&&!S.jobs.length?'Nothing was found. Try a shorter job title or a larger distance in your profile, or press <b>Add a job</b> for one you found yourself.':'Press <b>Search for jobs</b>.',
  at:()=>S.search.running?inMain('.note.info'):inMain('[data-act=search]')},
 {page:'jobs',title:'Choose a job',done:()=>page==='job',
  text:()=>S.jobs.length?'The best matches are at the top. Press the title of a job you like.':'There are no jobs here yet. Go back one step to search, or press <b>Add a job</b>.',at:()=>inMain('.job .title')||inMain('[data-act=addjob]')},
 {page:'job',title:'Write the letter',done:()=>letterState[openId]?.letter,text:()=>'Choose the language, then press <b>Write the letter</b>. JobFinder fills in your template.',at:()=>inMain('[data-act=draft]')},
 {page:'job',title:'Read the letter',text:()=>inMain('[name=letter]')?'Read it and change what you like, so that it fits you and this job. <b>Preview PDF</b> shows how the employer sees it. Press <b>Next</b> when it is right.':'Press <b>Write the letter</b> first.',at:()=>inMain('[name=letter]')||inMain('[data-act=draft]')},
 {page:'job',title:'Send your first application',done:()=>['applied','interview','offer','rejected'].includes(openJob()?.status),
  text:()=>!S.mail.provider?'To send by email, connect your mailbox first. You can also send the letter yourself and set the status to <b>Applied</b>.'
   :!inMain('[name=letter]')?'Press <b>Write the letter</b> first.'
   :'Check the address and the ticked documents, then press <b>Send application</b>. This sends a <b>real email</b> to the employer, after you confirm. If the ad has no address, apply on the employer\'s page and set the status to <b>Applied</b>.',
  at:()=>!inMain('[name=letter]')?inMain('[data-act=draft]'):!S.mail.provider?inMain('[data-act=go][data-id=mail]'):!inMain('[name=to]')?.value.trim()?inMain('[name=to]'):inMain('form[data-form=apply] .btn.main:not([data-act])')},
 {page:'applications',title:'See the answers',text:()=>'Everything you sent is listed here. Press <b>Check for answers</b> now and then: replies from employers appear on the job.',at:()=>inMain('.top .btn')},
 {page:'tablet',title:'Use it on your iPad or phone',done:()=>S.tablet.url,
  text:()=>S.tablet.url?'Scan the code with the camera of your iPad or phone. Tailscale must be on there, with the same account.':S.tablet.running?'Wait a moment. If a link appears, open it and allow the connection once.'
   :S.tablet.installed?'Install Tailscale on your iPad or phone too and sign in with the same account. Then press <b>Connect my devices</b>.':'Install Tailscale on this computer and sign in. Then do the same on your iPad or phone. You can also skip this and come back later.',
  at:()=>inMain('.qr')||inMain('.note.info')||(S.tablet.installed?inMain('[data-act=tabletconnect]'):inMain('ol li'))},
 {title:'You are ready',text:()=>'From now on: search, open a job, send, and check for answers. You can start this tour again on <b>Overview</b>.',at:()=>null}
];
function setTour(n){
 tour=n;pointed='';wasDone=!!TOUR[n-1]?.done?.();S.profile.tour=n;drawn=JSON.stringify([S,page,openId]);
 saved=saved.then(()=>api('profile',{tour:n})).catch(e=>toast(e.message,true)); // one after the other
 if(typing)drawTour();else draw(); // never throw away what you are typing
}
function drawTour(){
 const box=el('tour'),step=TOUR[tour-1],offer=tour===0&&!S.profile.first_name;
 document.querySelectorAll('.here').forEach(x=>x.classList.remove('here'));
 box.hidden=!step&&!offer;document.body.classList.toggle('touring',!box.hidden);
 if(box.hidden)return;
 const put=html=>{if(box.dataset.html!==html){box.dataset.html=html;box.innerHTML=html;}}; // unchanged text is not read out again
 if(offer)return put(`<h2>New here?</h2><p>A short tour shows you what to press: your profile, your email, your first application, and your iPad or phone.</p><div class="actions">${btn('tourstart','Start the tour',{main:true})}${link('tourend','Not now')}</div>`);
 const done=!!step.done?.();
 if(done&&!wasDone)return setTour(tour+1);
 wasDone=done;
 const there=!step.page||page===step.page,list=step.page==='job'?'jobs':step.page;
 let target=there?step.at():page==='jobs'&&list==='jobs'?inMain('.job .title'):document.querySelector(`#nav [data-id=${list}]`);
 const text=there?step.text():page==='jobs'&&list==='jobs'?'Press the title of a job to open it.':`Press <b>${PAGES[list]}</b> in the menu.`;
 const last=tour===TOUR.length;
 put(`<div class="row"><span class="muted small">Step ${tour} of ${TOUR.length}</span>${last?'':link('tourend','End tour')}</div><h2>${step.title}</h2>${done&&there?'<p class="ok">Done.</p>':''}<p>${text}</p><div class="actions">${tour>1?btn('tourback','Back'):''}${last?btn('tourend','Finish',{main:true}):btn('tournext',done||!step.done?'Next':'Skip step',{main:done||!step.done})}</div>`);
 if(!target)return;
 target.classList.add('here');
 const spot=tour+page+(target.name||target.dataset.act||target.className);
 if(spot!==pointed){pointed=spot;if(there)target.scrollIntoView({block:target.offsetHeight>innerHeight/2?'start':'center'});}
}
function draw(){
 tour??=S.profile.tour;drawn=JSON.stringify([S,page,openId]);
 el('demo').hidden=S.mail.provider!=='demo';
 el('nav').innerHTML=Object.entries(PAGES).map(([k,t])=>`<button type="button" data-act="go" data-id="${k}" ${page===k||(page==='job'&&k==='jobs')||(page==='addjob'&&k==='jobs')?'aria-current="page"':''}>${icon(k)}${t}</button>`).join('');
 el('main').innerHTML=VIEWS[page]();document.title=(PAGES[page]||'Job')+' · JobFinder';drawTour();
}
function go(to,id=''){
 if(typing&&['profile','addjob'].includes(page)&&!confirm('Leave without saving?'))return;
 keepLetter();page=to;openId=id;typing=false;pointed='';scrollTo(0,0);draw();el('main').focus({preventScroll:true});
}
const setJob=(id,fields)=>api('job',{id,...fields}).then(()=>load());
const ACTIONS={
 tourstart(){setTour(1);},tournext(){setTour(tour+1);},tourback(){setTour(tour-1);},tourend(){setTour(OVER);},
 go:id=>go(id),open:id=>go('job',id),addjob:()=>go('addjob'),save:id=>setJob(id,{status:'saved'}),hide:id=>setJob(id,{status:'hidden'}),unhide:id=>setJob(id,{status:'new'}),
 async search(){await api('search',{});await load();},
 async draft(id){const lang=el('lang').value;keepLetter();if(letterState[id].letter&&!confirm('Replace the letter with a new one from your template?'))return;const d=await api('draft',{id,lang});Object.assign(letterState[id],d,{lang});await api('job',{id,letter:d.letter});await load();},
 async pdf(id){const w=open('about:blank');try{keepLetter();await api('job',{id,letter:letterState[id].letter});w.location='/letter.pdf?id='+id;}catch(e){w?.close();throw e;}},
 async checkmail(){toast('Reading your mailbox');const {new:n}=await api('mail/check',{});await load();toast(n?`${n} new ${n===1?'answer':'answers'}`:'No new answers');},
 async outlook(){location.href=(await api('mail/outlook',{})).url;},
 async tabletconnect(){await api('tablet/connect',{});await load();},async tabletoff(){await api('tablet/off',{});await load();toast('Your devices are disconnected');},
 async disconnect(){await api('mail/disconnect',{});await load();},
 async deldoc(name){if(!confirm(`Delete ${name}?`))return;await api('document/delete',{name});await load();}
};
const lines=t=>t.split('\n').map(x=>x.trim()).filter(Boolean);
const FORMS={
 async profile(d){const b=Object.fromEntries(d);for(const k of ['titles','skills','avoid','companies'])b[k]=lines(b[k]);b.radius=+b.radius||0;b.kinds=d.getAll('kinds');b.remote=d.has('remote');b.everywhere=d.has('everywhere');for(const k of ['de','en'])if(b['letter_'+k].replace(/\r/g,'').trim()===S.templates[k]&&!S.profile['letter_'+k])b['letter_'+k]='';await api('profile',b);await load();toast('Profile saved');},
 async addjob(d){await api('job/add',Object.fromEntries(d));typing=false;page='jobs';await load();toast('Job added');},
 async note(d){keepLetter();await api('job',{id:openId,note:d.get('note')});await load();toast('Note saved');},
 async google(d){await api('mail/google',Object.fromEntries(d));await load();toast('Google is connected');},
 async client(d){await api('mail/client',Object.fromEntries(d));await load();},
 async erase(d){await api('erase',Object.fromEntries(d));letterState={};page='home';tour=null;await load();toast('Everything was deleted');},
 async apply(){keepLetter();const id=openId,L=letterState[id];if(!L.letter)return;if(!confirm(`Send this application to ${L.to||'(no address)'}?`))return;await api('send',{id,letter:L.letter,to:L.to,subject:L.subject,documents:L.docs});await load();toast('Application sent');}
};
async function run(source,work){
 if(source?.disabled)return;if(source)source.disabled=true;
 try{await work();}catch(e){toast(e.message,true);if(document.querySelector('[data-form=apply]')){keepLetter();load().catch(()=>{});}}finally{if(source?.isConnected)source.disabled=false;}
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-act]');if(b)run(b,async()=>ACTIONS[b.dataset.act](b.dataset.id));});
document.addEventListener('submit',e=>{const f=e.target.closest('[data-form]');if(f){e.preventDefault();run(e.submitter,()=>FORMS[f.dataset.form](new FormData(f)));}});
document.addEventListener('input',e=>{if(e.target.id==='find'){filter.text=e.target.value;const at=e.target.selectionStart;draw();const i=el('find');i.focus();try{i.setSelectionRange(at,at);}catch{}}else if(e.target.closest('form'))typing=true;});
document.addEventListener('change',e=>{
 if(e.target.closest('form'))drawTour();
 if(e.target.id==='show'||e.target.id==='kind'){filter[e.target.id]=e.target.value;draw();}
 if(e.target.id==='status')run(null,()=>{keepLetter();return setJob(openId,{status:e.target.value});});
 if(e.target.id==='lang'){keepLetter();letterState[openId].lang=e.target.value;run(null,()=>api('job',{id:openId,lang:e.target.value}));}
 if(e.target.id==='files')run(null,async()=>{const unsaved=typing;for(const f of e.target.files){const data=await new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);r.onerror=no;r.readAsDataURL(f);});await api('document',{name:f.name,data});}toast('Document added');if(unsaved)toast('Document added. Save your profile to see it in the list.');else await load();});
});
const back=decodeURIComponent(location.hash.slice(1));
if(back.startsWith('mail')){page='mail';if(back.length>5)toast(back.slice(5),true);history.replaceState(null,'','/');}
load().catch(e=>toast(e.message,true));
setInterval(()=>{if(S&&(S.search.running||document.visibilityState==='visible'))load(false).catch(()=>{});},3000);
