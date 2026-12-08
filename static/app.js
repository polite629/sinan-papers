'use strict';
const $ = s => document.querySelector(s);
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const sections = {gist:'一句話重點', summary:'研究重點與結果', method:'技術特點', explanation:'完整解釋', limitations:'限制與未解問題'};
let state = {papers:[],edges:[],account:{}}, topic = '', doc = null, tab = 'map', pageNo = 1, selectionTicket = 0;
const analyses = new Set();
let history = [], translating = false, activeChat = '', noticeTimer;
const inTopic = () => state.papers.filter(p => !topic || p.topic === topic);
function note(msg) {
  clearTimeout(noticeTimer); const el = $('#notice'); el.textContent = msg; el.hidden = false;
  noticeTimer = setTimeout(() => el.hidden = true, 6500);
}
let events = [];
try {events = JSON.parse(localStorage.getItem('sinan-events') || '[]');} catch {}
function updateNotices() {
  const unread = events.filter(e=>!e.read).length;
  $('#notices').textContent = unread ? t('notices')+' ('+unread+')' : t('notices');
  try {localStorage.setItem('sinan-events',JSON.stringify(events));} catch {}
}
function finished(message) {
  events.unshift({message,time:Date.now(),read:false});
  events=events.slice(0,25);updateNotices();note(message);
}
updateNotices();
function openNotices() {
  $('#noticeList').innerHTML=events.length ? events.map(e=>'<p><small>'+esc(new Date(e.time).toLocaleString(locale()))+'</small><br>'+esc(e.message)+'</p>').join('') : '<p>'+esc(t('noNotices'))+'</p>';
  events.forEach(e=>e.read=true);updateNotices();$('#noticesDialog').showModal();
}
async function api(url, payload) {
  const opts = {};
  if (payload !== undefined) {
    opts.method = 'POST'; opts.headers = {'X-Sinan':'1'};
    if (payload instanceof FormData) opts.body = payload;
    else {opts.headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(payload);}
  }
  const res = await fetch(url, opts), data = await res.json();
  if (!res.ok) throw Error(typeof data.detail === 'string' ? data.detail : t('badData'));
  return data;
}
async function run(btn, fn, waiting=t('working')) {
  const label = btn.textContent, dialog = btn.closest('dialog');
  dialog?.querySelector('.inlineError')?.remove(); btn.disabled = true; btn.textContent = waiting;
  try { await fn(); } catch(e) {
    if (dialog?.open) {const err=document.createElement('p');err.className='inlineError';err.textContent=e.message;dialog.querySelector('form').append(err);}
    else note(e.message);
  } finally {btn.disabled=false;btn.textContent=label;}
}
function selectTab(next) {
  tab = next; $('#mapview').hidden = tab !== 'map'; $('#reader').hidden = tab !== 'reader';
  $('#mapTab').classList.toggle('active',tab === 'map'); $('#readerTab').classList.toggle('active',tab === 'reader');
}
function resetChat() {
  const key = $('#scope').value === 'one' ? 'one:'+doc?.id : 'topic:'+topic;
  if (key !== activeChat) {activeChat=key;history=[];$('#chat').replaceChildren();}
}
async function openPaper(id, reading=true) {
  const ticket = ++selectionTicket, next = id ? await api('/api/papers/'+id) : null;
  if (ticket !== selectionTicket) return;
  doc=next;pageNo=1;render();if(reading) selectTab('reader');
}
async function refresh(id, reading=false) {
  state = await api('/api/state'); await openPaper(id || inTopic()[0]?.id, reading);
}
function updateAiButton() {
  const a=state.account;
  $('#aiButton').textContent=!a.enabled ? t('connectAi') : a.provider==='api' ? 'AI · '+a.model : (a.email||t('connected'));
}
function showAi() {
  const f=$('#aiForm'),a=state.account;f.reset();f.querySelector('.inlineError')?.remove();
  f.elements.base_url.value=a.base_url||'https://api.openai.com/v1';f.elements.model.value=a.model||'';
  f.elements.api_key.placeholder=a.has_key?t('apiKeySaved'):t('apiKeyEmpty');
  $('#clearKey').hidden=!a.has_key;$('#useChatgpt').hidden=!(a.chatgpt&&a.provider!=='chatgpt');
  $('#aiStatus').textContent=!a.enabled?t('usingNone'):a.provider==='api'?t('usingApi',{model:a.model,base:a.base_url}):t('usingChatgpt',{email:a.email});
  if(!$('#aiDialog').open)$('#aiDialog').showModal();
}
function render(keepDrafts=false) {
  updateAiButton();
  const topics = [...new Set(state.papers.map(p=>p.topic))];
  $('#topics').innerHTML=['',...topics].map(name=>'<button class="'+(name===topic?'picked':'')+'" data-topic="'+esc(name)+'">'+esc(name?topicLabel(name):t('allPapers'))+'</button>').join('');
  $('#existing').innerHTML=topics.map(name=>'<option value="'+esc(name)+'">').join('');
  const papers=inTopic();
  $('#papers').innerHTML=papers.map(p=>'<button class="paperlink '+(doc?.id===p.id?'picked':'')+'" data-paper="'+p.id+'">'+esc(p.title)+'</button>').join('');
  $('#headline').textContent=topic?topicLabel(topic):t('allPapers'); $('#stats').textContent=t('paperCount',{n:papers.length});
  drawGraph(papers); keepDrafts?renderReaderPreservingDrafts():renderReader(); resetChat(); selectTab(tab);
}
function drawGraph(papers) {
  const map=$('#map'), ids=new Set(papers.map(p=>p.id));
  const edges=state.edges.filter(e=>ids.has(e.src)&&ids.has(e.dst));
  $('#addEdge').disabled=state.papers.length<2;
  if(!papers.length){
    map.style.width='';map.style.height='';
    map.innerHTML='<div class="empty"><span class="mark">◈</span><strong>'+esc(t('emptyTitle'))+'</strong><p>'+esc(t('emptyBody'))+'</p><div class="actions"><button data-import>'+esc(t('importPdf'))+'</button><button data-help>'+esc(t('help'))+'</button></div></div>';
  }else{
    // Lay out each connected component separately. Edges follow source -> target.
    const positions=new Map();let offset=0, width=0;
    // Card size and spacing follow the text size (see .node in style.css).
    const s=display.scale, W=198*s, H=102*s, gapX=260*s, gapY=125*s, hw=W/2, hh=H/2;
    for(const first of papers){
      if(positions.has(first.id))continue;
      let level=[first.id],depth=0,rows=1; const seen=new Set(level);
      while(level.length){
        const next=[]; rows=Math.max(rows,level.length);
        level.forEach((id,j)=>{
          positions.set(id,{x:20+depth*gapX,y:offset+22+j*gapY});
          for(const e of edges){
            const peer=e.src===id?e.dst:e.dst===id?e.src:null;
            if(peer!==null&&!seen.has(peer)){seen.add(peer);next.push(peer);}
          }
        });
        width=Math.max(width,42+W+depth*gapX);level=next;depth++;
      }
      offset+=rows*gapY+16;
    }
    map.style.width=width+'px';map.style.height=Math.max(330,offset+10)+'px';
    const lines=edges.map(e=>{
      const a=positions.get(e.src),b=positions.get(e.dst), dx=b.x-a.x,dy=b.y-a.y;
      const k=Math.max(Math.abs(dx)/hw,Math.abs(dy)/hh);
      return '<line x1="'+(a.x+hw+dx/k)+'" y1="'+(a.y+hh+dy/k)+'" x2="'+(b.x+hw-dx/k)+'" y2="'+(b.y+hh-dy/k)+'" stroke="#648978" stroke-width="2" marker-end="url(#arrow)"/>';
    }).join('');
    map.innerHTML='<svg width="100%" height="100%" aria-hidden="true"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10z" fill="#648978"/></marker></defs>'+lines+'</svg>'+papers.map(p=>{
      const a=positions.get(p.id);return '<button class="node" style="left:'+a.x+'px;top:'+a.y+'px" data-paper="'+p.id+'"><b>'+esc(p.title)+'</b><span>'+esc(p.gist||t('openNotes'))+'</span></button>';
    }).join('');
  }
  const names=new Map(papers.map(p=>[p.id,p.title]));
  $('#relations').innerHTML=edges.map(e=>'<article><b>'+esc(names.get(e.src))+' → '+esc(names.get(e.dst))+'</b><p>'+esc(kindLabel(e.kind))+' · '+esc(e.reason)+'</p></article>').join('');
}
function cited(text,pid) {
  return esc(text).replace(/\[p\.\s*(\d+)\]/gi,(_,n)=>'<a target="_blank" rel="noopener" href="/pdf/'+pid+'#page='+Number(n)+'">[p.'+n+']</a>');
}
function renderReader() {
  const el=$('#reader');
  if(!doc){el.innerHTML='<p>'+esc(t('readerEmpty'))+'</p>';return;}
  const p=doc.pages[pageNo-1], done=doc.pages.filter(x=>x.translation).length, readable=doc.pages.filter(x=>x.original.trim()).length;
  el.innerHTML='<h2>'+esc(doc.title)+'</h2><div class="readtools"><button id="analyze">'+esc(t('analyze'))+'</button><a target="_blank" rel="noopener" href="/pdf/'+doc.id+'">'+esc(t('openPdf'))+'</a></div>'+
    '<div id="markdownView" class="prose"></div>'+
    '<details class="section"><summary>'+esc(t('editMd'))+'</summary><label>'+esc(t('chooseMdFile'))+'<input type="file" data-md-target="mdSource" accept=".md,.markdown,text/markdown"></label><textarea id="mdSource" aria-label="'+esc(t('mdSource'))+'" rows="10">'+esc(doc.notes.markdown||legacyMarkdown(doc.notes))+'</textarea><button id="saveMarkdown">'+esc(t('saveMd'))+'</button></details>'+
    '<details class="section" open><summary>'+esc(t('personal'))+'</summary><textarea id="personal" rows="3" placeholder="'+esc(t('personalPlaceholder'))+'">'+esc(doc.personal)+'</textarea><button id="savePersonal">'+esc(t('savePersonal'))+'</button></details>'+
    '<div class="section"><h3>'+esc(t('fullText'))+'</h3><div class="pagebar"><label>'+esc(t('page'))+'<select id="page">'+doc.pages.map(x=>'<option '+(x.n===pageNo?'selected':'')+' value="'+x.n+'">'+x.n+'</option>').join('')+'</select></label><span>'+esc(t('translated',{done,total:readable}))+'</span></div><a target="_blank" rel="noopener" href="/pdf/'+doc.id+'#page='+pageNo+'">'+esc(t('viewPage'))+'</a><details><summary>'+esc(t('original'))+'</summary><pre>'+esc(p.original||t('noTextLayer'))+'</pre></details><div class="readtools"><button id="translate">'+esc(t('translatePage'))+'</button><button id="translateAll">'+esc(t('translateAll'))+'</button></div><p class="pre">'+esc(p.translation||t('noTranslation'))+'</p></div>'+
    '<div class="readfoot"><button id="editInfo" class="quiet">'+esc(t('editInfo'))+'</button></div>';
  drawMarkdown($('#markdownView'),doc);
  $('#analyze').disabled=analyses.has(doc.id);
  if(analyses.has(doc.id))$('#analyze').textContent=t('analyzing');
  $('#translate').disabled=translating||!p.original.trim()||!!p.translation;$('#translateAll').disabled=translating||done===readable;
}
async function translate(all, btn){
  const target=doc, pages=all?target.pages.filter(p=>p.original.trim()&&!p.translation):[target.pages[pageNo-1]];
  if(translating)return;
  translating=true;$('#translate').disabled=true;$('#translateAll').disabled=true;
  const task=all?t('taskAll',{title:target.title}):t('taskPage',{title:target.title,n:pages[0].n});
  let count=0;
  try {
    for(const p of pages){
      btn.textContent=t('translatingPage',{n:p.n});
      const res=await api('/api/papers/'+target.id+'/translate/'+p.n,{});
      p.translation=res.translation;count++;
    }
    finished(t('taskDone',{task,n:count}));
  } catch(e) {
    finished(t('taskFailed',{task,n:count,error:e.message}));
  } finally {
    translating=false;
    if(doc?.id===target.id){
      for(const p of target.pages)if(p.translation)doc.pages[p.n-1].translation=p.translation;
    }
    renderReaderPreservingDrafts();
  }

}
function renderReaderPreservingDrafts(){
  if(!doc)return;
  const oldPersonal=$('#personal')?.value, oldMarkdown=$('#mdSource')?.value;
  const wasEditing=$('#mdSource')?.closest('details')?.open;
  renderReader();
  if(oldPersonal!=null)$('#personal').value=oldPersonal;
  if(wasEditing&&oldMarkdown!=null){$('#mdSource').value=oldMarkdown;$('#mdSource').closest('details').open=true;}
}
async function analyzeCurrent(){
  const paper=doc;
  if(analyses.has(paper.id))return;
  analyses.add(paper.id);
  const btn=$('#analyze');btn.disabled=true;btn.textContent=t('analyzing');
  try{
    await api('/api/papers/'+paper.id+'/analyze',{});
  }catch(e){finished(t('analyzeFailed',{title:paper.title,error:e.message}));return;}
  finally{analyses.delete(paper.id);if(doc?.id===paper.id){$('#analyze').disabled=false;$('#analyze').textContent=t('analyze');}}
  finished(t('analyzeDone',{title:paper.title}));
  try {
    const fresh=await api('/api/papers/'+paper.id);
    const card=state.papers.find(p=>p.id===paper.id);if(card)card.gist=fresh.notes.gist;
    drawGraph(inTopic());
    if(doc?.id===paper.id){doc=fresh;renderReaderPreservingDrafts();}
  } catch(e){note(t('reopenToLoad'));}
}
function bubble(text, mine=false) {
  const div=document.createElement('div');div.className='bubble'+(mine?' mine':'');div.textContent=text;$('#chat').append(div);div.scrollIntoView({block:'nearest'});return div;
}
function syncDisplayControls(){
  $('#fontScale').value=Math.round(display.scale*100)+'%';
  $('#fontSmaller').disabled=display.scale===SCALE_STEPS[0];$('#fontLarger').disabled=display.scale===SCALE_STEPS.at(-1);
  $('#zhFont').value=display.zh;$('#enFont').value=display.en;
}
function changeDisplay(change){
  updateDisplay(change);syncDisplayControls();
  // Redraw so map cards and diagrams pick up the new size and fonts.
  render(true);
}
// The notes' front matter title or first level-one heading, usually the paper's real title.
function noteTitle(){
  const {fields,body}=splitFrontMatter(doc?.notes.markdown||'');let fence=false;
  if(fields.title)return fields.title;
  for(const line of body.split('\n')){
    if(/^ {0,3}(```|~~~)/.test(line)){fence=!fence;continue;}
    const m=!fence&&/^ {0,3}# +(.+?)(?: +#+)? *$/.exec(line);
    if(m)return m[1].replace(/[*_`]/g,'').trim();
  }
  return '';
}
function showInfo(){
  const f=$('#infoForm'),suggested=noteTitle();f.reset();f.querySelector('.inlineError')?.remove();
  f.elements.title.value=doc.title;f.elements.topic.value=doc.topic;
  const b=$('#useNoteTitle');b.dataset.title=suggested;b.textContent=t('useNoteTitle',{title:suggested});
  $('#titleSuggestion').hidden=!suggested||suggested===doc.title;$('#infobox').showModal();
}
// Export: pick papers (grouped by topic) and download a .zip or one merged Markdown file.
function showExport(){
  $('#exportForm').querySelector('.inlineError')?.remove();
  const chosen=new Set(topic?inTopic().map(p=>p.id):doc?[doc.id]:state.papers.map(p=>p.id));
  const topics=[...new Set(state.papers.map(p=>p.topic))];
  $('#exportList').innerHTML=topics.map(name=>'<div class="export-topic"><label class="choice"><input type="checkbox" data-topic-all="'+esc(name)+'"><b>'+esc(topicLabel(name))+'</b></label>'+
    state.papers.filter(p=>p.topic===name).map(p=>'<label class="choice paper"><input type="checkbox" name="paper" value="'+p.id+'"'+(chosen.has(p.id)?' checked':'')+'><span>'+esc(p.title)+'</span></label>').join('')+'</div>').join('');
  syncExport();$('#exportDialog').showModal();
}
const exportIds=()=>[...$('#exportList').querySelectorAll('input[name=paper]:checked')].map(i=>Number(i.value));
function syncExport(){
  for(const box of $('#exportList').querySelectorAll('[data-topic-all]')){
    const items=[...box.closest('.export-topic').querySelectorAll('input[name=paper]')],n=items.filter(i=>i.checked).length;
    box.checked=n===items.length;box.indeterminate=n>0&&n<items.length;
  }
  const f=$('#exportForm'),merged=f.elements.format.value==='markdown',n=exportIds().length;
  $('#pdfChoice').hidden=merged;$('#copyExport').hidden=!merged;$('#exportCount').textContent=t('exportCount',{n});
  f.querySelector('button.primary').disabled=!n;$('#copyExport').disabled=!n;
}
async function fetchExport(){
  const f=$('#exportForm');
  const res=await fetch('/api/export',{method:'POST',headers:{'X-Sinan':'1','Content-Type':'application/json'},body:JSON.stringify({
    ids:exportIds(),format:f.elements.format.value,include_pdf:f.elements.include_pdf.checked,include_personal:f.elements.include_personal.checked})});
  if(!res.ok){let message=t('badData');try{const d=await res.json();if(typeof d.detail==='string')message=d.detail;}catch{}throw Error(message);}
  return res;
}
function showImport(){const f=$('#uploadForm');f.reset();f.elements.topic.value=topic;$('#upload').showModal();}
document.addEventListener('click',async e=>{
  const btn=e.target.closest('button');if(!btn)return;
  if(btn.hasAttribute('data-close')){btn.closest('dialog').close();return;}
  if(btn.hasAttribute('data-topic')){topic=btn.dataset.topic;await openPaper(inTopic()[0]?.id,false);selectTab('map');return;}
  if(btn.dataset.paper){await openPaper(Number(btn.dataset.paper));return;}
  if(btn.id==='import'||btn.hasAttribute('data-import'))return showImport();
  if(btn.id==='helpButton'||btn.hasAttribute('data-help'))return showHelp();
  if(btn.id==='notices')return openNotices();
  if(btn.id==='displayButton'){syncDisplayControls();$('#displayDialog').showModal();return;}
  if(btn.id==='fontSmaller'||btn.id==='fontLarger'){
    const i=SCALE_STEPS.indexOf(display.scale)+(btn.id==='fontLarger'?1:-1);
    if(i>=0&&i<SCALE_STEPS.length)changeDisplay({scale:SCALE_STEPS[i]});return;
  }
  if(btn.id==='displayReset')return changeDisplay({...DISPLAY_DEFAULTS});
  if(btn.id==='lang'){setLanguage(lang==='en'?'zh-TW':'en');updateNotices();render(true);if($('#helpDialog').open)showHelp();return;}
  if(btn.dataset.figure)return openCrop(btn.dataset.figure);
  if(btn.id==='mapTab')return selectTab('map');
  if(btn.id==='readerTab')return selectTab('reader');
  if(btn.id==='connect')return run(btn,async()=>{const r=await api('/api/connect',{});location.assign(r.url);});
  if(btn.id==='aiButton')return showAi();
  if(btn.id==='exportButton')return showExport();
  if(btn.id==='exportAll'||btn.id==='exportNone'){
    for(const box of $('#exportList').querySelectorAll('input[name=paper]'))box.checked=btn.id==='exportAll';
    return syncExport();
  }
  if(btn.id==='copyExport')return run(btn,async()=>{
    const text=await(await fetchExport()).text();
    try{await navigator.clipboard.writeText(text);}catch{throw Error(t('clipboardFailed'));}
    note(t('copiedMerged'));});
  if(btn.id==='useChatgpt'||btn.id==='clearKey')return run(btn,async()=>{
    const change=btn.id==='useChatgpt'?{active:'chatgpt'}:{active:state.account.provider,clear_key:true};
    state.account=await api('/api/provider',change);updateAiButton();showAi();note(btn.id==='clearKey'?t('keyCleared'):t('saved'));});
  if(btn.id==='testAi')return run(btn,async()=>{
    const r=await api('/api/provider/test',{});$('#aiStatus').textContent=t('aiTestOk',{reply:r.reply});},t('aiTesting'));
  if (btn.id === 'openPrompt') {
    try {
      const res=await fetch(lang==='en'?'/static/prompt.en.md':'/static/prompt.zh-TW.md');
      if(!res.ok)throw Error();
      $('#promptText').value=await res.text();
    }catch{note(t('promptUnavailable'));return;}
    $('#copyStatus').textContent = '';
    $('#promptDialog').showModal();
    return;
  }
  if (btn.id === 'copyPrompt') {
    const field = $('#promptText');
    try {
      await navigator.clipboard.writeText(field.value);
      $('#copyStatus').textContent = t('copied');
    } catch {
      field.focus();
      field.select();
      $('#copyStatus').textContent = t('selectedForCopy');
    }
    return;
  }
  if(btn.id==='addEdge'){
    const f=$('#edgeForm'),opts=state.papers.map(p=>'<option value="'+p.id+'">'+esc(p.title)+'</option>').join('');
    f.elements.src.innerHTML=opts;f.elements.dst.innerHTML=opts;f.elements.src.value=doc?.id||state.papers[0].id;
    f.elements.dst.value=state.papers.find(p=>p.id!==Number(f.elements.src.value)).id;$('#edgebox').showModal();return;
  }
  const id=doc?.id;
  if(btn.id==='analyze')return analyzeCurrent();
  if(btn.id==='editInfo')return showInfo();
  if(btn.id==='useNoteTitle'){$('#infoForm').elements.title.value=btn.dataset.title;$('#titleSuggestion').hidden=true;return;}
  if(btn.id==='savePersonal'||btn.id==='saveMarkdown')return run(btn,async()=>{
    const change=btn.id==='savePersonal'?{personal:$('#personal').value}:{source:$('#mdSource').value};
    await api('/api/papers/'+id+'/save',{revision:doc.revision,...change});await refresh(id,true);note(t('saved'));});
  if(btn.id==='translate'||btn.id==='translateAll')return translate(btn.id==='translateAll',btn);
});
document.addEventListener('change',async e=>{
  if(e.target.closest('#exportForm')){
    if(e.target.dataset.topicAll!==undefined)
      for(const box of e.target.closest('.export-topic').querySelectorAll('input[name=paper]'))box.checked=e.target.checked;
    return syncExport();
  }
  if(e.target.dataset.mdTarget){
    const file=e.target.files[0],field=document.getElementById(e.target.dataset.mdTarget);
    if(file && field){
      try{field.value=await file.text();}catch{note(t('mdUnreadable'));}
    }
    return;
  }
if(e.target.id==='zhFont'||e.target.id==='enFont'){changeDisplay({[e.target.id==='zhFont'?'zh':'en']:e.target.value});return;}
if(e.target.id==='page'){pageNo=Number(e.target.value);renderReader();}if(e.target.id==='scope')resetChat();});
$('#uploadForm').onsubmit=e=>{
  e.preventDefault();const f=e.target;run(e.submitter,async()=>{const r=await api('/api/import',new FormData(f));topic='';await refresh(r.id,true);$('#upload').close();note(t('imported'));});
};
$('#infoForm').onsubmit=e=>{
  e.preventDefault();const f=e.target,id=doc.id;run(e.submitter,async()=>{
    await api('/api/papers/'+id+'/save',{revision:doc.revision,title:f.elements.title.value,topic:f.elements.topic.value});
    const [nextState,next]=await Promise.all([api('/api/state'),api('/api/papers/'+id)]);
    state=nextState;
    if(topic&&next.topic!==topic)topic='';
    // Redraw without reloading the reader, so unsaved Markdown and personal drafts stay.
    if(doc?.id===id)doc=next;
    render(true);
    $('#infobox').close();note(t('infoSaved'));});
};
$('#exportForm').onsubmit=e=>{
  e.preventDefault();run(e.submitter,async()=>{
    const n=exportIds().length,res=await fetchExport(),blob=await res.blob();
    const name=/filename="([^"]+)"/.exec(res.headers.get('Content-Disposition')||'')?.[1]||'sinan-export';
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),10000);note(t('exported',{n}));});
};
$('#aiForm').onsubmit=e=>{
  e.preventDefault();const f=e.target;run(e.submitter,async()=>{
    state.account=await api('/api/provider',{active:'api',base_url:f.elements.base_url.value,api_key:f.elements.api_key.value,model:f.elements.model.value});
    updateAiButton();$('#aiDialog').close();note(t('aiSaved',{model:state.account.model}));});
};
$('#edgeForm').onsubmit=e=>{
  e.preventDefault();run(e.submitter,async()=>{const form=Object.fromEntries(new FormData(e.target));await api('/api/edges',form);await refresh(doc?.id);$('#edgebox').close();note(t('relationSaved'));});
};
$('#ask').onsubmit=e=>{
  e.preventDefault();const q=$('#question').value.trim(), ids=$('#scope').value==='one'?(doc?[doc.id]:[]):inTopic().map(p=>p.id);
  if(!ids.length||ids.length>12)return note(t('scopeLimit'));
  if(!q)return;
  const key=activeChat;
  run(e.submitter,async()=>{
    bubble(q,true);const r=await api('/api/ask',{question:q,ids,history:history.slice(-6)});
    if(activeChat!==key)return;
    history.push(q,r.answer);$('#question').value='';
    const box=bubble(r.answer);
    if(r.sources.length){const details=document.createElement('details');const label=document.createElement('summary');label.textContent=t('sources');details.append(label);
      for(const s of r.sources){const a=document.createElement('a');a.href='/pdf/'+s.id+'#page='+s.page;a.target='_blank';a.rel='noopener';a.textContent='['+s.key+'] '+s.title;details.append(a,document.createElement('br'));}
      box.append(details);}
    if(r.proposal){
      const p=r.proposal, preview=document.createElement('p'),apply=document.createElement('button');
      preview.textContent=p.type==='note'?t('proposeNote')+p.text:t('proposeEdge')+kindLabel(p.kind)+' · '+p.reason;apply.textContent=t('applyProposal');
      box.append(preview,apply);apply.onclick=()=>run(apply,async()=>{
        if(p.type==='note'){const d=await api('/api/papers/'+p.id);await api('/api/papers/'+p.id+'/save',{revision:d.revision,personal:[d.personal,p.text].filter(Boolean).join('\n\n')});}
        else await api('/api/edges',p);
        apply.remove();await refresh(doc?.id);note(t('proposalSaved'));
      });
    }
  },t('answering'));
};
// Column dividers: drag to resize, double-click or Home to reset, arrow keys to nudge.
for(const handle of document.querySelectorAll('.resizer')){
  const key=handle.dataset.resize, pane=handle.parentElement, limit=LAYOUT_LIMITS[key];
  const largest=()=>Math.min(limit.max,innerWidth*limit.vw/100);
  const sync=()=>{
    handle.setAttribute('aria-valuemin',limit.min);handle.setAttribute('aria-valuemax',Math.round(largest()));
    handle.setAttribute('aria-valuenow',Math.round(pane.getBoundingClientRect().width));
  };
  const resize=width=>{updateLayout({[key]:Math.min(largest(),width)});sync();};
  handle.onpointerdown=e=>{
    if(e.button!==0)return;
    e.preventDefault();handle.setPointerCapture?.(e.pointerId);handle.classList.add('dragging');document.body.classList.add('resizing');
    handle.onpointermove=m=>{const r=pane.getBoundingClientRect();resize(key==='rail'?m.clientX-r.left:r.right-m.clientX);};
    handle.onpointerup=handle.onpointercancel=()=>{handle.onpointermove=null;handle.classList.remove('dragging');document.body.classList.remove('resizing');};
  };
  handle.ondblclick=()=>{updateLayout({[key]:null});sync();};
  handle.onkeydown=e=>{
    const step=e.shiftKey?48:16, width=pane.getBoundingClientRect().width, wider=key==='rail'?'ArrowRight':'ArrowLeft';
    if(e.key==='Home'){updateLayout({[key]:null});sync();}
    else if(e.key==='ArrowLeft'||e.key==='ArrowRight')resize(width+(e.key===wider?step:-step));
    else return;
    e.preventDefault();
  };
  sync();
}
applyI18n();
document.addEventListener('DOMContentLoaded',()=>refresh().then(()=>offerHelp(state.papers)).catch(e=>note(e.message)));
const message=new URLSearchParams(location.search).get('message');if(message){note(message);window.history.replaceState({},'',location.pathname);}
