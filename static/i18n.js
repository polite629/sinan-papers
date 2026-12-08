'use strict';
// Interface strings. Stored data (topics, relation kinds, notes) is not translated.
const BRAND = 'Sinan · 論文司南';
const I18N = {
  'zh-TW': {
    docTitle: BRAND, workspace: '個人研究工作區', langButton: 'EN', langLabel: 'Switch to English',
    notices: '任務通知', topics: '研究主題', importPaper: '＋ 匯入論文', paperList: '論文清單', analysisPrompt: '論文分析 Prompt',
    allPapers: '全部論文', mapTab: '關聯圖譜', readerTab: '分層閱讀', relations: '論文關係', addRelation: '＋ 建立關係',
    chat: '研究對話', scope: '檢索範圍', scopeOne: '目前論文', scopeTopic: '目前圖譜（最多 12 篇）',
    askPlaceholder: '比較研究方法，或請 AI 新增一則筆記…', ask: '送出問題 ↗',
    promptIntro: '將 PDF 與下方 Prompt 一起交給你慣用的 AI，再貼上 Markdown 或匯入 .md 檔。', fixedPrompt: '固定 Prompt',
    copyPrompt: '複製 Prompt', close: '關閉', cancel: '取消',
    sourcePdf: '原始 PDF', paperTitle: '論文名稱', titlePlaceholder: '留白以讀取 PDF 標題', topic: '研究主題',
    topicPlaceholder: '例如 GPU branch divergence', importNotes: '一併匯入自己的 AI 筆記', chooseMd: '選取 Markdown 檔',
    pasteMd: '或貼上 Markdown（亦接受舊版 JSON）', import: '匯入',
    addEdgeTitle: '建立論文關係', from: '起點論文', kind: '關係', to: '終點論文', reason: '理由與出處',
    reasonPlaceholder: '例如：起點論文在 §4.2 把終點論文作為 baseline。', saveRelation: '儲存關係',
    'kind.共同問題': '共同問題', 'kind.延伸方法': '延伸方法', 'kind.引用': '引用', 'kind.比較基準': '比較基準', 'kind.研究假設': '研究假設',
    recentNotices: '最近任務通知', noNotices: '目前沒有已完成的任務。',
    cropTitle: '框選 PDF 原圖', cropTitleFor: '框選 PDF 原圖 {label}', pdfPage: 'PDF 頁面', pageImageAlt: '原始 PDF 頁面',
    saveCrop: '儲存框選', wholePage: '使用整頁', pageOption: '第 {n} 頁', cropLoading: '載入原頁…',
    cropHint: '拖曳框選圖與圖說，或使用整頁。', cropFailed: '原頁預覽載入失敗，請重新選頁。', cropSaved: '已儲存 PDF 原圖 {label}。',
    badData: '資料格式有誤，請檢查欄位。', working: '處理中…', connected: 'ChatGPT 已連線', paperCount: '{n} 篇',
    emptyTitle: '從第一篇論文開始', emptyBody: '匯入 PDF，建立你的研究圖譜。', importPdf: '匯入 PDF', openNotes: '開啟論文筆記',
    readerEmpty: '匯入 PDF 後可開始閱讀。', analyze: '產生分層筆記', analyzing: '分析全文中…', openPdf: '開啟 PDF ↗',
    editMd: '匯入或編輯 Markdown', chooseMdFile: '選取 .md 檔', mdSource: 'Markdown 原文', saveMd: '儲存 Markdown',
    personal: '個人筆記', personalPlaceholder: '記下你的判斷…', savePersonal: '儲存筆記', fullText: '全文對照', page: '頁面',
    translated: '已譯 {done} / {total} 個文字頁', viewPage: '查看原版面 ↗', original: '擷取原文', noTextLayer: '本頁沒有文字層。',
    translatePage: '翻譯本頁', translateAll: '續譯全部文字頁', noTranslation: '尚無本頁譯文。',
    taskAll: '《{title}》全文翻譯', taskPage: '《{title}》第 {n} 頁翻譯', translatingPage: '翻譯第 {n} 頁…',
    taskDone: '{task}已完成，已儲存 {n} 頁。', taskFailed: '{task}未完成，本次已儲存 {n} 頁。{error}',
    analyzeFailed: '《{title}》分層筆記產生失敗。{error}', analyzeDone: '《{title}》分層筆記已完成並儲存。',
    reopenToLoad: '筆記已儲存，請重新打開論文以載入。', promptUnavailable: '無法讀取固定 Prompt。',
    copied: '已複製，可以貼到你的 AI 對話中。', selectedForCopy: '已選取全文，請手動複製。', mdUnreadable: '無法讀取 Markdown 檔案。',
    saved: '已儲存。', imported: '已匯入論文。', relationSaved: '已儲存關係。', scopeLimit: '請選擇包含 1 到 12 篇論文的研究主題。',
    sources: '本次檢索段落', proposeNote: '新增筆記：', proposeEdge: '新增關係：', applyProposal: '套用提案',
    proposalSaved: '提案已儲存。', answering: '檢索與回答中…',
    help: '使用說明',
    resizeRail: '拖曳調整左欄寬度；雙擊恢復預設', resizeAssistant: '拖曳調整右欄寬度；雙擊恢復預設',
    exportNotes: '匯出筆記', exportPick: '選擇論文', selectAll: '全選', selectNone: '全不選', exportFormat: '格式',
    formatZip: '筆記包（.zip）：每篇一個 Markdown 檔與裁切原圖，可直接放進 Obsidian 或 Notion',
    formatMerged: '合併為單一 Markdown：筆記與論文關係集中在一份，方便寫 Related Work 或交給其他 AI',
    includePersonal: '包含個人筆記', includePdf: '附上原始 PDF（檔案較大）', download: '下載', copyMerged: '複製到剪貼簿',
    exportCount: '已選 {n} 篇', exported: '已匯出 {n} 篇論文。', copiedMerged: '已複製合併的 Markdown。', clipboardFailed: '無法存取剪貼簿，請改用下載。',
    connectAi: '連線 AI', aiTitle: 'AI 連線', chatgptHelp: '以 ChatGPT 帳號登入，使用該帳號已授權的方案額度。', useChatgpt: '改用 ChatGPT 帳號',
    apiTitle: 'API 金鑰（OpenAI 相容）', apiHelp: '適用 OpenAI、OpenRouter，或本機的 Ollama、vLLM。金鑰只存在你的資料目錄。',
    apiBase: 'API 網址（base URL）', apiKey: 'API 金鑰', apiModel: '模型名稱', apiSave: '儲存並使用 API', apiClearKey: '清除已存金鑰',
    apiKeySaved: '已存金鑰；留白則沿用', apiKeyEmpty: '本機模型可留白', aiTest: '測試連線', aiTesting: '測試中…',
    aiTestOk: '連線成功，模型回覆：{reply}', aiSaved: '已改用 API：{model}', keyCleared: '已清除儲存的金鑰。',
    usingApi: '目前使用 API：{model}（{base}）', usingChatgpt: '目前使用 ChatGPT 帳號 {email}', usingNone: '尚未設定 AI。匯入 Markdown 筆記不需要 AI。',
    uncategorized: '未分類', editInfo: '編輯論文資訊', saveInfo: '儲存', useNoteTitle: '使用筆記標題：{title}', infoSaved: '已更新論文資訊。',
    mdEmpty: '匯入 Markdown，或點「產生分層筆記」。', image: '圖片', diagramTitle: 'AI 教學流程圖', mermaidSource: 'Mermaid 原始碼',
    figureAlt: '論文原圖 {label}', figureSaved: '原圖 {label} · p.{page} · 調整框選', figureSelect: '框選 PDF 原圖 {label}',
    diagramError: '圖表無法繪製，請展開下方的 Mermaid 原始碼核對語法。',
    displayTitle: '字體設定', fontSize: '字體大小', smaller: '縮小字體', larger: '放大字體', zhFont: '中文字體', enFont: '英文字體',
    zhJhenghei: '微軟正黑體（原始）', zhKai: '標楷體', enSystem: '系統字體（原始）', reset: '恢復預設',
    fontSample: '研究方法比較 Research method comparison 0123'
  },
  en: {
    docTitle: BRAND, workspace: 'Personal research workspace', langButton: '中文', langLabel: '切換為中文',
    notices: 'Notifications', topics: 'Topics', importPaper: '＋ Import paper', paperList: 'Papers', analysisPrompt: 'Analysis prompt',
    allPapers: 'All papers', mapTab: 'Relation map', readerTab: 'Layered reading', relations: 'Relations', addRelation: '＋ Add relation',
    chat: 'Research chat', scope: 'Search scope', scopeOne: 'Current paper', scopeTopic: 'Current map (up to 12 papers)',
    askPlaceholder: 'Compare methods, or ask the AI to add a note…', ask: 'Ask ↗',
    promptIntro: 'Give the PDF and the prompt below to the AI you use, then paste its Markdown answer or import the .md file.', fixedPrompt: 'Prompt',
    copyPrompt: 'Copy prompt', close: 'Close', cancel: 'Cancel',
    sourcePdf: 'Source PDF', paperTitle: 'Title', titlePlaceholder: 'Leave blank to use the PDF title', topic: 'Topic',
    topicPlaceholder: 'e.g. GPU branch divergence', importNotes: 'Also import your own AI notes', chooseMd: 'Choose a Markdown file',
    pasteMd: 'Or paste Markdown (legacy JSON also accepted)', import: 'Import',
    addEdgeTitle: 'Add a relation', from: 'From paper', kind: 'Relation', to: 'To paper', reason: 'Reason and source',
    reasonPlaceholder: 'e.g. The first paper uses the second as a baseline in §4.2.', saveRelation: 'Save relation',
    'kind.共同問題': 'Shared problem', 'kind.延伸方法': 'Extends method', 'kind.引用': 'Cites', 'kind.比較基準': 'Baseline', 'kind.研究假設': 'Hypothesis',
    recentNotices: 'Recent notifications', noNotices: 'No finished tasks yet.',
    cropTitle: 'Select a figure in the PDF', cropTitleFor: 'Select figure {label} in the PDF', pdfPage: 'PDF page', pageImageAlt: 'Original PDF page',
    saveCrop: 'Save selection', wholePage: 'Use whole page', pageOption: 'Page {n}', cropLoading: 'Loading page…',
    cropHint: 'Drag to select the figure and its caption, or use the whole page.', cropFailed: 'Could not load the page preview. Choose the page again.', cropSaved: 'Saved figure {label}.',
    badData: 'Invalid data. Please check the fields.', working: 'Working…', connected: 'ChatGPT connected', paperCount: '{n} papers',
    emptyTitle: 'Start with your first paper', emptyBody: 'Import a PDF to start your research map.', importPdf: 'Import PDF', openNotes: 'Open paper notes',
    readerEmpty: 'Import a PDF to start reading.', analyze: 'Generate layered notes', analyzing: 'Analyzing full text…', openPdf: 'Open PDF ↗',
    editMd: 'Import or edit Markdown', chooseMdFile: 'Choose a .md file', mdSource: 'Markdown source', saveMd: 'Save Markdown',
    personal: 'Personal notes', personalPlaceholder: 'Write down your thoughts…', savePersonal: 'Save notes', fullText: 'Side-by-side text', page: 'Page',
    translated: 'Translated {done} / {total} text pages', viewPage: 'View original page ↗', original: 'Extracted text', noTextLayer: 'This page has no text layer.',
    translatePage: 'Translate this page', translateAll: 'Translate remaining pages', noTranslation: 'No translation for this page yet.',
    taskAll: '“{title}” full translation', taskPage: '“{title}” page {n} translation', translatingPage: 'Translating page {n}…',
    taskDone: '{task} finished; saved {n} pages.', taskFailed: '{task} did not finish; saved {n} pages this run. {error}',
    analyzeFailed: 'Layered notes for “{title}” failed. {error}', analyzeDone: 'Layered notes for “{title}” are ready and saved.',
    reopenToLoad: 'Notes saved. Reopen the paper to load them.', promptUnavailable: 'Could not load the prompt.',
    copied: 'Copied. Paste it into your AI chat.', selectedForCopy: 'Text selected. Copy it manually.', mdUnreadable: 'Could not read the Markdown file.',
    saved: 'Saved.', imported: 'Paper imported.', relationSaved: 'Relation saved.', scopeLimit: 'Choose a topic with 1 to 12 papers.',
    sources: 'Retrieved passages', proposeNote: 'Add note: ', proposeEdge: 'Add relation: ', applyProposal: 'Apply proposal',
    proposalSaved: 'Proposal saved.', answering: 'Searching and answering…',
    help: 'Help',
    resizeRail: 'Drag to resize the left column; double-click to reset', resizeAssistant: 'Drag to resize the right column; double-click to reset',
    exportNotes: 'Export notes', exportPick: 'Papers', selectAll: 'All', selectNone: 'None', exportFormat: 'Format',
    formatZip: 'Notes package (.zip): one Markdown file per paper plus cropped figures, ready for Obsidian or Notion',
    formatMerged: 'One merged Markdown file: notes and relations together, for writing related work or giving context to another AI',
    includePersonal: 'Include personal notes', includePdf: 'Include the original PDFs (larger file)', download: 'Download', copyMerged: 'Copy to clipboard',
    exportCount: '{n} selected', exported: 'Exported {n} papers.', copiedMerged: 'Copied the merged Markdown.', clipboardFailed: 'Could not use the clipboard. Download the file instead.',
    connectAi: 'Connect AI', aiTitle: 'AI connection', chatgptHelp: 'Sign in with a ChatGPT account to use its authorized plan allowance.', useChatgpt: 'Use the ChatGPT account',
    apiTitle: 'API key (OpenAI-compatible)', apiHelp: 'Works with OpenAI, OpenRouter, or local Ollama and vLLM. The key stays in your data directory.',
    apiBase: 'API base URL', apiKey: 'API key', apiModel: 'Model name', apiSave: 'Save and use the API', apiClearKey: 'Clear saved key',
    apiKeySaved: 'Key saved; leave blank to keep it', apiKeyEmpty: 'Local models can leave this blank', aiTest: 'Test connection', aiTesting: 'Testing…',
    aiTestOk: 'Connected. The model replied: {reply}', aiSaved: 'Now using the API: {model}', keyCleared: 'Saved key cleared.',
    usingApi: 'Using the API: {model} ({base})', usingChatgpt: 'Using the ChatGPT account {email}', usingNone: 'No AI is set up. Importing Markdown notes needs no AI.',
    uncategorized: 'Uncategorized', editInfo: 'Edit paper info', saveInfo: 'Save', useNoteTitle: 'Use note title: {title}', infoSaved: 'Paper info updated.',
    mdEmpty: 'Import Markdown, or click “Generate layered notes”.', image: 'Image', diagramTitle: 'AI diagram', mermaidSource: 'Mermaid source',
    figureAlt: 'Paper figure {label}', figureSaved: 'Figure {label} · p.{page} · adjust selection', figureSelect: 'Select figure {label} in the PDF',
    diagramError: 'The diagram could not be drawn. Open the Mermaid source below to check its syntax.',
    displayTitle: 'Text settings', fontSize: 'Text size', smaller: 'Smaller text', larger: 'Larger text', zhFont: 'Chinese (CJK) font', enFont: 'English font',
    zhJhenghei: 'Microsoft JhengHei (original)', zhKai: 'DFKai-SB (標楷體)', enSystem: 'System font (original)', reset: 'Reset',
    fontSample: 'Research method comparison 研究方法比較 0123'
  }
};
// A saved choice wins; otherwise Chinese browsers get Traditional Chinese and everyone else English.
function browserLanguage() {
  const first = (navigator.languages && navigator.languages[0]) || navigator.language || '';
  return /^zh\b/i.test(first) ? 'zh-TW' : 'en';
}
let lang = browserLanguage();
try { const saved = localStorage.getItem('sinan-lang'); if (saved === 'en' || saved === 'zh-TW') lang = saved; } catch {}
// The server reads this cookie to localize its messages and AI output.
function shareLanguage() { document.cookie = 'sinan_lang=' + lang + '; path=/; max-age=31536000; samesite=strict'; }
shareLanguage();
const locale = () => lang === 'en' ? 'en-US' : 'zh-TW';

function t(key, vars = {}) {
  const text = I18N[lang][key] ?? I18N['zh-TW'][key] ?? key;
  return text.replace(/\{(\w+)\}/g, (m, name) => name in vars ? vars[name] : m);
}
// The server files papers without a topic under 未分類; show that name in the interface language.
const topicLabel = name => (name === '未分類' ? t('uncategorized') : name);
const kindLabel = kind => (I18N[lang]['kind.' + kind] ? t('kind.' + kind) : kind);

function applyI18n(root = document) {
  document.documentElement.lang = lang === 'en' ? 'en' : 'zh-Hant-TW';
  document.title = t('docTitle');
  for (const el of root.querySelectorAll('[data-i18n]')) el.textContent = t(el.dataset.i18n);
  for (const el of root.querySelectorAll('[data-i18n-placeholder]')) el.placeholder = t(el.dataset.i18nPlaceholder);
  for (const el of root.querySelectorAll('[data-i18n-alt]')) el.alt = t(el.dataset.i18nAlt);
  for (const el of root.querySelectorAll('[data-i18n-aria]')) { el.setAttribute('aria-label', t(el.dataset.i18nAria)); el.title = t(el.dataset.i18nAria); }
  for (const el of root.querySelectorAll('[data-kind]')) el.textContent = kindLabel(el.dataset.kind);
  // Show the font that matters most for the interface language first.
  const zhFont = document.getElementById('zhFont')?.closest('label'), enFont = document.getElementById('enFont')?.closest('label');
  if (zhFont && enFont) lang === 'en' ? zhFont.before(enFont) : enFont.before(zhFont);
  const toggle = document.getElementById('lang');
  if (toggle) { toggle.textContent = t('langButton'); toggle.setAttribute('aria-label', t('langLabel')); toggle.title = t('langLabel'); }
}

function setLanguage(next) {
  lang = next === 'en' ? 'en' : 'zh-TW';
  try { localStorage.setItem('sinan-lang', lang); } catch {}
  shareLanguage();
  applyI18n();
}
