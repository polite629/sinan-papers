'use strict';
const diagramFrames = new WeakMap();
const loadDiagram = new IntersectionObserver(entries => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    entry.target.src = '/static/diagram.html';
    loadDiagram.unobserve(entry.target);
  }
});
window.addEventListener('message', event => {
  if (event.origin !== 'null') return;
  const data = diagramFrames.get(event.source);
  if (!data || !data.frame.isConnected) return;
  if (event.data?.sinanDiagramReady) event.source.postMessage({diagram:data.source, message:t('diagramError'),
    font:getComputedStyle(document.documentElement).getPropertyValue('--font-body').trim(), scale:display.scale}, '*');
  if (Number.isFinite(event.data?.sinanDiagramHeight)) data.frame.height = Math.min(3500,Math.max(48,event.data.sinanDiagramHeight));
});

function legacyMarkdown(notes) {
  return Object.entries(sections).filter(([key])=>notes[key]).map(([key,title])=>'## '+title+'\n\n'+notes[key]).join('\n\n');
}

// Leading YAML front matter is metadata, not part of the reading view. Only simple
// `key: value` fields are read; indented lines continue the previous value.
function splitFrontMatter(md){
  const m=/^\uFEFF?\s*---[ \t]*\r?\n([\s\S]*?)\r?\n(?:---|\.\.\.)[ \t]*(?:\r?\n|$)/.exec(md);
  if(!m)return {fields:{},body:md};
  const fields={};let key=null;
  for(const line of m[1].split(/\r?\n/)){
    const f=/^([A-Za-z_][\w-]*)[ \t]*:(?:[ \t]+(.*))?$/.exec(line);
    if(f){key=f[1].toLowerCase();const v=(f[2]||'').trim();fields[key]=/^[|>][+-]?$/.test(v)?'':v;}
    else if(key&&/^[ \t]/.test(line)&&line.trim())fields[key]=(fields[key]+' '+line.trim()).trim();
  }
  for(const [k,v] of Object.entries(fields))if(v.length>1&&v[0]===v.at(-1)&&'"\''.includes(v[0]))fields[k]=v.slice(1,-1);
  return {fields,body:md.slice(m[0].length)};
}

// Math is lifted out before Markdown parsing so that `_`, `*`, `\` and `|` inside
// formulas are not read as emphasis, escapes or table cells. Each formula becomes a
// private-use placeholder that survives marked and DOMPurify, and is rendered by KaTeX
// afterwards. Fenced code and inline code spans are left untouched.
const MATH_TOKEN=/\uE000(\d+)\uE001/g;
function extractMath(source){
  const math=[], out=[];
  let fence=null, chunk=[];
  const flush=()=>{if(chunk.length){out.push(extractInlineMath(chunk.join('\n'),math));chunk=[];}};
  for(const line of source.split('\n')){
    const m=/^ {0,3}(`{3,}|~{3,})/.exec(line);
    if(fence){
      out.push(line);
      if(m&&m[1][0]===fence[0]&&m[1].length>=fence.length&&!line.slice(m[0].length).trim())fence=null;
    }else if(m&&!(m[1][0]==='`'&&line.slice(m[0].length).includes('`'))){
      flush();out.push(line);fence=m[1];
    }else chunk.push(line);
  }
  flush();
  return {text:out.join('\n'),math};
}
function extractInlineMath(s,math){
  let out='', i=0;
  const keep=(tex,display,raw)=>{math.push({tex,display,raw});return '\uE000'+(math.length-1)+'\uE001';};
  const blankLine=/\n[ \t]*\n/, blankNext=/[ \t]*(?:\n|$)/y;
  while(i<s.length){
    const c=s[i];
    if(c==='\\'){
      const n=s[i+1], lineStart=!out.slice(out.lastIndexOf('\n')+1).trim();
      if(n==='('||(n==='['&&lineStart)){
        const close=s.indexOf(n==='('?'\\)':'\\]',i+2), body=close<0?'':s.slice(i+2,close);
        if(close>=0&&body.trim()&&(n==='['||!blankLine.test(body))){out+=keep(body,n==='[',s.slice(i,close+2));i=close+2;continue;}
      }
      out+=s.slice(i,i+2);i+=2;continue;
    }
    if(c==='`'){
      let n=1;while(s[i+n]==='`')n++;
      const run='`'.repeat(n);let j=s.indexOf(run,i+n);
      while(j>=0&&s[j+n]==='`'){let k=j;while(s[k]==='`')k++;j=s.indexOf(run,k);}
      if(j<0){out+=run;i+=n;continue;}
      out+=s.slice(i,j+n);i=j+n;continue;
    }
    if(c==='$'){
      if(s[i+1]==='$'){
        const close=s.indexOf('$$',i+2), body=close<0?'':s.slice(i+2,close);
        if(close>=0&&body.trim()){out+=keep(body,true,s.slice(i,close+2));i=close+2;continue;}
        out+='$$';i+=2;continue;
      }
      if(s[i+1]&&!/\s/.test(s[i+1])){
        let j=i+1, close=-1;
        while(j<s.length){
          if(s[j]==='\\'){j+=2;continue;}
          if(s[j]==='\n'){blankNext.lastIndex=j+1;if(blankNext.test(s))break;}
          if(s[j]==='$'){if(!/\s/.test(s[j-1])&&!/\d/.test(s[j+1]||''))close=j;break;}
          j++;
        }
        if(close>0){out+=keep(s.slice(i+1,close),false,s.slice(i,close+1));i=close+1;continue;}
      }
    }
    out+=c;i++;
  }
  return out;
}
function mathElement(item){
  const el=document.createElement('span');
  el.className=item.display?'math math-display':'math';
  try{
    katex.render(item.tex,el,{displayMode:item.display,throwOnError:false,strict:'ignore',trust:false,output:'htmlAndMathml'});
  }catch{el.textContent=item.raw;el.classList.add('math-error');}
  return el;
}
function renderMath(fragment,math){
  if(!math.length)return;
  const walker=document.createTreeWalker(fragment,NodeFilter.SHOW_TEXT), nodes=[];
  while(walker.nextNode())if(walker.currentNode.data.includes('\uE000'))nodes.push(walker.currentNode);
  for(const node of nodes){
    if(node.parentElement?.closest('code,pre')||!window.katex){
      node.data=node.data.replace(MATH_TOKEN,(m,n)=>math[n]?.raw??m);continue;
    }
    const parts=document.createDocumentFragment();let last=0;
    for(const m of node.data.matchAll(MATH_TOKEN)){
      parts.append(node.data.slice(last,m.index));last=m.index+m[0].length;
      parts.append(math[m[1]]?mathElement(math[m[1]]):m[0]);
    }
    parts.append(node.data.slice(last));node.replaceWith(parts);
  }
}

function drawMarkdown(container, paper) {
  const source = paper.notes.markdown || legacyMarkdown(paper.notes);
  if (!source) { container.textContent=t('mdEmpty'); return; }
  const renderer = new marked.Renderer();
  renderer.html = token => esc(token.text);
  renderer.image = token => esc(token.text || t('image'));
  const {text, math} = extractMath(splitFrontMatter(source).body);
  const parsed = marked.parse(text,{renderer, gfm:true});
  const fragment = DOMPurify.sanitize(parsed,{RETURN_DOM_FRAGMENT:true,
    ALLOWED_TAGS:['h1','h2','h3','h4','h5','h6','p','blockquote','ul','ol','li','strong','em','del','br','hr','pre','code','table','thead','tbody','tr','th','td','a','input'],
    ALLOWED_ATTR:['class','href','type','checked','disabled','start','align']});
  for(const a of fragment.querySelectorAll('a')){
    if(!/^(?:https?:\/\/|#)/i.test(a.getAttribute('href')||'')){a.removeAttribute('href');continue;}
    a.target='_blank';a.rel='noopener noreferrer';
  }
  renderMath(fragment,math);
  // The reader already shows the paper title, so drop a leading heading that repeats it.
  const lead=fragment.firstElementChild, plain=s=>s.replace(/\s+/g,' ').trim().toLowerCase();
  if(lead?.nodeName==='H1'&&plain(lead.textContent)===plain(paper.title))lead.remove();
  const walker=document.createTreeWalker(fragment,NodeFilter.SHOW_TEXT), nodes=[];
  while(walker.nextNode())nodes.push(walker.currentNode);
  for(const node of nodes){
    if(node.parentElement?.closest('code,pre,a,.math'))continue;
    const pattern=/\[\[fig:([a-z0-9][a-z0-9._-]{0,31})\]\]|\[p\.\s*(\d+)\]/gi;
    let m,last=0; const parts=document.createDocumentFragment();
    while((m=pattern.exec(node.data))){
      parts.append(node.data.slice(last,m.index));last=pattern.lastIndex;
      if(m[1])parts.append(figureReference(paper,m[1]));
      else{const a=document.createElement('a');a.textContent=m[0];a.href='/pdf/'+paper.id+'#page='+Number(m[2]);a.target='_blank';a.rel='noopener';parts.append(a);}
    }
    if(last){parts.append(node.data.slice(last));node.replaceWith(parts);}
  }
  let body = container, count=0;
  for(const child of Array.from(fragment.childNodes)){
    if(child.nodeName==='H2'){
      const detail=document.createElement('details'), summary=document.createElement('summary');
      detail.className='section';detail.open=count++<2;summary.append(...child.childNodes);
      body=document.createElement('div');detail.append(summary,body);container.append(detail);
    } else {body.append(child);}
  }
  for(const code of container.querySelectorAll('pre > code.language-mermaid')){
    const frame=document.createElement('iframe');frame.setAttribute('sandbox','allow-scripts');frame.title=t('diagramTitle');
    frame.className='diagram';frame.height=120;
    const sourceBox=document.createElement('details'), label=document.createElement('summary');label.textContent=t('mermaidSource');
    const pre=code.parentElement;pre.before(frame,sourceBox);sourceBox.append(label,pre);
    diagramFrames.set(frame.contentWindow,{frame,source:code.textContent});loadDiagram.observe(frame);
  }
}

function figureReference(paper,label) {
  const group=document.createElement('span');group.className='figure-ref';
  const ref=paper.figures?.[label];
  if(ref){
    const a=document.createElement('a'),img=document.createElement('img');
    img.src='/api/papers/'+paper.id+'/figures/'+encodeURIComponent(label);img.alt=t('figureAlt',{label});img.loading='lazy';
    a.href='/pdf/'+paper.id+'#page='+ref.page;a.target='_blank';a.rel='noopener';a.append(img);group.append(a);
  }
  const button=document.createElement('button');button.type='button';button.dataset.figure=label;
  button.textContent=ref?t('figureSaved',{label,page:ref.page}):t('figureSelect',{label});
  group.append(button);return group;
}

let cropState=null, drag=null, pageReady=false;
function openCrop(label){
  const ref=doc.figures[label];
  const escaped=label.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  const caption=new RegExp('(?:\\b(?:figure|fig\\.?)\\s*|圖\\s*)'+escaped+'(?![a-z0-9])','i');
  const suggested=doc.pages.find(p=>caption.test(p.original))?.n || 1;
  cropState={id:doc.id,label,page:ref?.page||suggested,box:ref?.box||null};
  $('#cropTitle').textContent=t('cropTitleFor',{label});
  $('#cropPage').innerHTML=doc.pages.map(p=>'<option value="'+p.n+'">'+esc(t('pageOption',{n:p.n}))+'</option>').join('');
  $('#cropPage').value=cropState.page;
  $('#cropDialog').showModal();previewCrop();
}
function previewCrop(){
  const image=$('#cropImage');pageReady=false;drag=null;$('#cropStatus').textContent=t('cropLoading');paintCrop();
  image.onload=()=>{pageReady=true;$('#cropStatus').textContent=t('cropHint');paintCrop();};
  image.onerror=()=>{$('#cropStatus').textContent=t('cropFailed');};
  image.src='/api/papers/'+cropState.id+'/preview/'+cropState.page;
}
function paintCrop(){
  const area=$('#cropSelection'), box=cropState.box;
  area.hidden=!box;$('#saveCrop').disabled=!box||!pageReady;$('#wholePage').disabled=!pageReady;
  if(box)Object.assign(area.style,{left:box[0]*100+'%',top:box[1]*100+'%',width:(box[2]-box[0])*100+'%',height:(box[3]-box[1])*100+'%'});
}
function cropPoint(event){
  const r=$('#cropImage').getBoundingClientRect();
  return [(event.clientX-r.left)/r.width,(event.clientY-r.top)/r.height].map(v=>Math.min(1,Math.max(0,v)));
}
const stage=$('#cropStage');
stage.onpointerdown=e=>{if(!pageReady)return;e.preventDefault();drag=cropPoint(e);stage.setPointerCapture(e.pointerId);};
stage.onpointermove=e=>{
  if(!drag)return;const [x,y]=cropPoint(e);cropState.box=[Math.min(x,drag[0]),Math.min(y,drag[1]),Math.max(x,drag[0]),Math.max(y,drag[1])];paintCrop();
};
stage.onpointerup=e=>{if(drag)stage.onpointermove(e);drag=null;const b=cropState.box;if(b&&(b[2]-b[0]<.005||b[3]-b[1]<.005))cropState.box=null;paintCrop();};
stage.onpointercancel=()=>{drag=null;};
$('#cropPage').onchange=e=>{cropState.page=Number(e.target.value);cropState.box=null;previewCrop();};
$('#wholePage').onclick=()=>{cropState.box=[0,0,1,1];paintCrop();};
$('#saveCrop').onclick=async()=>{
  const {id,label,page,box}=cropState;$('#saveCrop').disabled=true;
  try{
    const ref=await api('/api/papers/'+id+'/figures/'+encodeURIComponent(label),{page,box});
    if(doc?.id===id){doc.figures[label]=ref;
      for(const b of $('#markdownView').querySelectorAll('[data-figure]'))if(b.dataset.figure===label)b.parentElement.replaceWith(figureReference(doc,label));
    }
    $('#cropDialog').close();note(t('cropSaved',{label}));
  }catch(e){$('#cropStatus').textContent=e.message;paintCrop();}
};
