'use strict';
const host = document.querySelector('#diagram');
window.addEventListener('message', async event => {
  if (event.source !== parent || event.origin !== 'http://127.0.0.1:8765' || typeof event.data?.diagram !== 'string') return;
  // Follow the page's text settings; accept only a plain font list and a sane scale.
  const font = typeof event.data.font === 'string' && event.data.font.length < 500 && !/[;{}<>\\]/.test(event.data.font) ? event.data.font : '';
  const scale = Number.isFinite(event.data.scale) ? Math.min(2, Math.max(0.5, event.data.scale)) : 1;
  if (font) document.body.style.fontFamily = font;
  document.body.style.fontSize = 14*scale + 'px';
  try {
    const source = event.data.diagram;
    if (/^\s*(?:---|%%\s*\{)/m.test(source)) throw Error();
    mermaid.initialize({startOnLoad:false, securityLevel:'strict', htmlLabels:false, flowchart:{htmlLabels:false}, suppressErrorRendering:true,
      ...(font && {fontFamily:font}), themeVariables:{...(font && {fontFamily:font}), fontSize:16*scale+'px'}});
    const result = await mermaid.render('sinan-diagram',source);
    host.innerHTML = result.svg;
  } catch {
    host.textContent = typeof event.data.message === 'string' ? event.data.message : '圖表無法繪製，請展開下方的 Mermaid 原始碼核對語法。';
  }
  const resize = () => parent.postMessage({sinanDiagramHeight: Math.ceil(host.getBoundingClientRect().height)+10},event.origin);
  new ResizeObserver(resize).observe(host);
  resize();
}, {once:true});
parent.postMessage({sinanDiagramReady:true},'http://127.0.0.1:8765');
