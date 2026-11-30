const $=id=>document.getElementById(id);
const escape=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const cash=cents=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(cents/100);
let projects=[], selected=null, current=null, sequence=0, submitAction=null;
async function api(path,data){
  const response=await fetch(path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const body=await response.json(); if(!response.ok)throw Error(body.error||'Request failed.'); return body;
}
function notice(message=''){$('notice').textContent=message;}
function renderProjects(){
  $('projects').replaceChildren(...projects.map(p=>{const b=document.createElement('button');b.className='project-btn'+(p.id===selected?' active':'');b.textContent=p.name;b.setAttribute('aria-pressed',String(p.id===selected));b.onclick=()=>load(p.id).catch(e=>notice(e.message));return b;}));
}
async function load(id){
  const token=++sequence;notice('Loading project…');const result=await api('/api/projects/'+id);if(token!==sequence)return;
  selected=id;current=result;renderProjects();render();notice();
}
async function refresh(id=selected){
  projects=await api('/api/projects');renderProjects();
  if(projects.length){await load(projects.some(p=>p.id===id)?id:projects[0].id);}else{current=null;selected=null;$('empty').hidden=false;$('workspace').hidden=true;notice();}
}
function render(){
  const {project:p,summary:s,requests:r}=current;$('empty').hidden=true;$('workspace').hidden=false;$('crumb').textContent=p.name;$('project-name').textContent=p.name;$('project-client').textContent=p.client+' · Project change register';
  const metrics=[['Original budget',p.budget,'Baseline project value'],['Approved changes',s.approved,'Additional approved scope'],['Pending approval',s.pending,'Not yet committed'],['Revised budget',p.budget+s.approved,'Baseline + approved changes']];
  $('metrics').innerHTML=metrics.map(([label,value,sub],i)=>`<article class="metric ${i===3?'accent':''}"><span class="label">${label}</span><strong>${cash(value)}</strong><small>${sub}</small></article>`).join('');
  const total=p.budget+s.approved, base=total?Math.round(p.budget/total*1000):0;
  $('budget-visual').innerHTML=`<div class="bar-label"><span>Committed project value</span><strong>${cash(total)}</strong></div><svg viewBox="0 0 1000 14" preserveAspectRatio="none" width="100%" height="14" role="img" aria-label="${cash(p.budget)} original and ${cash(s.approved)} approved"><rect width="1000" height="14" rx="4" fill="#d1d7ec"/><rect width="${base}" height="14" fill="#3446bc"/><rect x="${base}" width="${total?1000-base:0}" height="14" fill="#8d9deb"/></svg><div class="legend"><span><i></i> Original ${cash(p.budget)}</span><span><i></i> Approved ${cash(s.approved)}</span></div>`;
  $('count').textContent=r.length;renderRows();
}
function renderRows(){if(!current)return;const term=$('search').value.trim().toLowerCase(),status=$('filter').value;
  const rows=current.requests.filter(r=>(status==='all'||r.status===status)&&`${r.title} ${r.description}`.toLowerCase().includes(term));
  $('rows').innerHTML=rows.length?rows.map(r=>`<tr><td><strong>${escape(r.title)}</strong><small>CR-${String(r.id).padStart(3,'0')} · ${escape(r.created.slice(0,10))}</small></td><td>${r.hours} h <small>${cash(r.rate)}/hr</small></td><td><strong>${cash(r.cost)}</strong></td><td><span class="status ${escape(r.status)}">${escape(r.status)}</span></td><td><button class="view" data-id="${r.id}" aria-label="View ${escape(r.title)}">View</button></td></tr>`).join(''):'<tr><td colspan="5">No matching change requests.</td></tr>';
  $('rows').querySelectorAll('button').forEach(b=>b.onclick=()=>detail(Number(b.dataset.id)));
}
function modal(title,fields,action,label='Save'){
  $('modal-title').textContent=title;$('fields').innerHTML=fields;$('form-error').textContent='';submitAction=action;$('submit').hidden=!action;$('submit').disabled=false;$('submit').textContent=label;$('cancel').textContent=action?'Cancel':'Close';
  if(!$('modal').open)$('modal').showModal();
}
function projectForm(){modal('Create project',`<label>Project name<input name="name" maxlength="120" required></label><label>Client<input name="client" maxlength="120" required></label><label>Original budget (USD)<input name="budget" type="number" min="0" max="10000000" step="0.01" required></label>`,async data=>{const p=await api('/api/projects',data);await refresh(p.id);},'Create project');}
function requestForm(){const id=selected;modal('New change request',`<label>Request title<input name="title" maxlength="120" required></label><label>Description<textarea name="description" rows="4" maxlength="2000" required></textarea></label><label>Estimated hours<input name="hours" type="number" min="1" max="10000" step="1" required></label><label>Hourly rate (USD)<input name="rate" type="number" min="0" max="10000000" step="0.01" required></label>`,async data=>{await api(`/api/projects/${id}/requests`,{...data,hours:Number(data.hours)});await load(id);},'Create draft');}
function detail(id){const r=current.requests.find(r=>r.id===id);if(!r)return;const actions=r.status==='draft'?['submitted']:r.status==='submitted'?['approved','rejected']:[];
  modal(r.title,`<span class="status ${escape(r.status)}">${escape(r.status)}</span><p class="detail-copy">${escape(r.description)}</p><p><strong>${cash(r.cost)}</strong> · ${r.hours} hours at ${cash(r.rate)}/hr</p><h3>Decision history</h3><ol class="history">${r.events.map(e=>`<li><strong>${escape(e.action)}</strong> · ${escape(e.created)} UTC${e.note?' — '+escape(e.note):''}</li>`).join('')}</ol>${actions.length?`<div class="detail-actions">${actions.map(s=>`<button type="button" class="btn ${s==='rejected'?'outline':'primary'}" data-status="${s}">${({submitted:'Submit for review',approved:'Record approval',rejected:'Record rejection'})[s]}</button>`).join('')}</div>`:''}`,null);
  $('fields').querySelectorAll('[data-status]').forEach(b=>b.onclick=()=>{const status=b.dataset.status,projectId=selected;modal('Record '+status,`<p class="muted">This decision is recorded permanently in the request history.</p><label>Decision note (optional)<textarea name="note" maxlength="500" rows="4"></textarea></label>`,async data=>{await api(`/api/requests/${id}/transition`,{...data,status});await load(projectId);},'Confirm');});
}
$('form').onsubmit=async e=>{e.preventDefault();if(!submitAction)return;$('submit').disabled=true;$('form-error').textContent='';try{await submitAction(Object.fromEntries(new FormData(e.target)));$('modal').close();notice('Changes saved.');}catch(error){$('form-error').textContent=error.message;}finally{$('submit').disabled=false;}};
$('close').onclick=$('cancel').onclick=()=>{$('modal').close();};$('new-project').onclick=$('side-add').onclick=projectForm;$('new-request').onclick=requestForm;$('search').oninput=renderRows;$('filter').onchange=renderRows;
// Prevent formula injection when opening user-entered text in spreadsheet apps.
function csv(value){let s=String(value??'');if(/^[\s\uFEFF]*[=+@-]|^[\t\r\n]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';}
$('export').onclick=()=>{if(!current)return;const lines=[['ID','Title','Description','Hours','Rate USD','Cost USD','Status'],...current.requests.map(r=>[r.id,r.title,r.description,r.hours,(r.rate/100).toFixed(2),(r.cost/100).toFixed(2),r.status])];const url=URL.createObjectURL(new Blob([lines.map(r=>r.map(csv).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=`scopeledger-project-${selected}.csv`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notice('CSV exported.');};
refresh().catch(e=>notice('Unable to load workspace: '+e.message));
