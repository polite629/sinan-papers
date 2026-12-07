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

function drawMarkdown(container, paper) {
  const source = paper.notes.markdown || legacyMarkdown(paper.notes);
  if (!source) { container.textContent=t('mdEmpty'); return; }
  const renderer = new marked.Renderer();
  renderer.html = token => esc(token.text);
  renderer.image = token => esc(token.text || t('image'));
  const parsed = marked.parse(source,{renderer, gfm:true});
  const fragment = DOMPurify.sanitize(parsed,{RETURN_DOM_FRAGMENT:true,
    ALLOWED_TAGS:['h1','h2','h3','h4','h5','h6','p','blockquote','ul','ol','li','strong','em','del','br','hr','pre','code','table','thead','tbody','tr','th','td','a','input'],
    ALLOWED_ATTR:['class','href','type','checked','disabled','start','align']});
  for(const a of fragment.querySelectorAll('a')){
    if(!/^(?:https?:\/\/|#)/i.test(a.getAttribute('href')||'')){a.removeAttribute('href');continue;}
    a.target='_blank';a.rel='noopener noreferrer';
  }
  const walker=document.createTreeWalker(fragment,NodeFilter.SHOW_TEXT), nodes=[];
  while(walker.nextNode())nodes.push(walker.currentNode);
  for(const node of nodes){
    if(node.parentElement?.closest('code,pre,a'))continue;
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
      detail.className='section';detail.open=count++<2;summary.textContent=child.textContent;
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
