'use strict';
// The short tutorial in the Help dialog. The text is written here, not taken from user
// data, so it is inserted as HTML.
const HELP = {
  'zh-TW': `
<h3>1. 匯入論文</h3>
<p>點左欄「<b>＋ 匯入論文</b>」，選擇 PDF 並指定研究主題。匯入只在你的電腦擷取文字，不會呼叫 AI。</p>
<h3>2. 取得筆記（擇一）</h3>
<ul>
  <li><b>用自己慣用的 AI：</b>點左下角「<b>論文分析 Prompt</b>」複製 Prompt，連同 PDF 交給 ChatGPT、Claude、Gemini 等，再把回覆的 Markdown 貼到「分層閱讀 → <b>匯入或編輯 Markdown</b>」。不需要登入。</li>
  <li><b>在網站內產生：</b>右上角「<b>連線 AI</b>」登入 ChatGPT 或填入 API 金鑰（OpenAI、OpenRouter、Ollama 等），再到「分層閱讀」點「<b>產生分層筆記</b>」。</li>
</ul>
<h3>3. 閱讀筆記</h3>
<ul>
  <li>每個二級標題是一個可展開、收合的段落。</li>
  <li><code>[p.3]</code> 會開啟 PDF 第 3 頁，方便核對原文。</li>
  <li>筆記中的 <code>[[fig:2]]</code> 會出現「框選 PDF 原圖」按鈕：選頁、拖曳框住架構圖並儲存，之後原圖就顯示在段落旁。</li>
  <li>表格、LaTeX 數學式（<code>$x$</code>、<code>$$...$$</code>）與 Mermaid 圖會直接呈現。</li>
  <li>閱讀頁最下方的「<b>編輯論文資訊</b>」可修改論文名稱與研究主題。</li>
</ul>
<h3>4. 建立論文關係</h3>
<p>在「<b>關聯圖譜</b>」點「<b>＋ 建立關係</b>」，選起點、終點與關係種類並寫下理由。方向由起點指向終點，例如「B 以 A 為比較基準」記為 B → A。點左欄的研究主題，可只看該主題的圖譜。</p>
<h3>5. 跨篇提問（需連線 AI）</h3>
<p>在右欄「<b>研究對話</b>」選擇檢索範圍（目前論文，或目前圖譜最多 12 篇）後提問。回答會附上原文段落出處；AI 提議的筆記或關係，按「<b>套用提案</b>」才會寫入。</p>
<h3>6. 匯出筆記</h3>
<p>左欄「<b>匯出筆記</b>」可選單篇、多篇或整個主題：<b>筆記包（.zip）</b>含 Markdown 與裁切原圖，可放進 Obsidian 或 Notion；<b>合併 Markdown</b> 方便寫 Related Work 或交給其他 AI。</p>
<h3>小技巧</h3>
<ul>
  <li><b>Aa</b> 調整字體大小與字型；<b>EN / 中文</b> 切換介面語言。</li>
  <li>拖曳左、右欄的邊界可調整寬度，雙擊邊界恢復預設。</li>
  <li>翻譯與分析在背景進行，完成後可在「<b>任務通知</b>」查看。</li>
  <li>所有資料存在啟動時選擇的資料目錄裡的 <code>papers.sqlite3</code>；停止服務後複製這個檔案即可備份。</li>
</ul>
<p><a href="https://github.com/polite629/sinan-papers/blob/main/README.zh-TW.md" target="_blank" rel="noopener noreferrer">完整說明（README）↗</a></p>`,
  en: `
<h3>1. Import a paper</h3>
<p>Click <b>＋ Import paper</b> in the left column, choose a PDF and give it a research topic. Importing extracts the text on your computer and makes no AI call.</p>
<h3>2. Get notes (either way)</h3>
<ul>
  <li><b>With the AI you already use:</b> click <b>Analysis prompt</b> at the bottom left, copy it, give it to ChatGPT, Claude, Gemini or another AI together with the PDF, then paste the Markdown reply into <b>Layered reading → Import or edit Markdown</b>. No sign-in needed.</li>
  <li><b>Inside Sinan:</b> open <b>Connect AI</b> at the top right, sign in with ChatGPT or enter an API key (OpenAI, OpenRouter, Ollama, …), then click <b>Generate layered notes</b> in Layered reading.</li>
</ul>
<h3>3. Read the notes</h3>
<ul>
  <li>Each level-two heading is a section you can expand or collapse.</li>
  <li><code>[p.3]</code> opens page 3 of the PDF so you can check the source.</li>
  <li><code>[[fig:2]]</code> in the notes shows a <b>Select figure</b> button: pick the page, drag over the architecture figure and save; the original figure then appears next to the paragraph.</li>
  <li>Tables, LaTeX math (<code>$x$</code>, <code>$$...$$</code>) and Mermaid diagrams render in place.</li>
  <li><b>Edit paper info</b> at the bottom of the reader changes the title and topic.</li>
</ul>
<h3>4. Relate papers</h3>
<p>In <b>Relation map</b>, click <b>＋ Add relation</b>, choose the two papers and the kind of relation, and write the reason. The arrow points from the first paper to the second: "B uses A as a baseline" is recorded as B → A. Click a topic in the left column to see only its map.</p>
<h3>5. Ask across papers (needs an AI)</h3>
<p>In <b>Research chat</b> on the right, choose the scope (the current paper, or the current map of up to 12 papers) and ask. Answers cite the source passages; a note or relation the AI proposes is saved only when you click <b>Apply proposal</b>.</p>
<h3>6. Export</h3>
<p><b>Export notes</b> in the left column takes one paper, several, or whole topics: the <b>notes package (.zip)</b> has Markdown and cropped figures for Obsidian or Notion; the <b>merged Markdown</b> file is handy for writing related work or giving another AI the context.</p>
<h3>Tips</h3>
<ul>
  <li><b>Aa</b> sets the text size and fonts; <b>中文 / EN</b> switches the interface language.</li>
  <li>Drag the edge of the left or right column to resize it; double-click the edge to reset.</li>
  <li>Translation and analysis run in the background; <b>Notifications</b> shows when they finish.</li>
  <li>Everything is stored in <code>papers.sqlite3</code> in the data directory you chose at startup; stop the server and copy that file to back up.</li>
</ul>
<p><a href="https://github.com/polite629/sinan-papers#readme" target="_blank" rel="noopener noreferrer">Full guide (README) ↗</a></p>`
};

function showHelp() {
  document.getElementById('helpBody').innerHTML = HELP[lang] || HELP['zh-TW'];
  try { localStorage.setItem('sinan-help-seen', '1'); } catch {}
  const dialog = document.getElementById('helpDialog');
  if (!dialog.open) dialog.showModal();
}

// Show the tutorial once to a new user whose library is still empty.
function offerHelp(papers) {
  let seen = false;
  try { seen = localStorage.getItem('sinan-help-seen') === '1'; } catch {}
  if (!seen && !papers.length && !document.querySelector('dialog[open]')) showHelp();
}
