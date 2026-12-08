'use strict';
// Text size and font choices. Loaded without defer so the saved choice applies before the first paint.
const DISPLAY_FONTS = {
  zh: {
    jhenghei: '"Microsoft JhengHei","PingFang TC","Noto Sans CJK TC","Noto Sans TC"',
    kai: '"DFKai-SB","BiauKai","標楷體","Kaiti TC","STKaiti","TW-Kai","AR PL UKai TW"'
  },
  // Latin fonts come first; they have no CJK glyphs, so Chinese text falls through to the zh font.
  en: {
    times: {body: '"Times New Roman",Times', display: '"Times New Roman",Times', generic: 'serif'},
    system: {body: '"Segoe UI",-apple-system,BlinkMacSystemFont,Roboto,"Helvetica Neue",Arial', display: 'Georgia', generic: 'sans-serif'}
  }
};
const DISPLAY_DEFAULTS = {scale: 1, zh: 'jhenghei', en: 'times'};
const SCALE_STEPS = [0.85, 0.9, 1, 1.1, 1.2, 1.3, 1.45, 1.6];
const display = {...DISPLAY_DEFAULTS};
try { Object.assign(display, JSON.parse(localStorage.getItem('sinan-display') || '{}')); } catch {}

function applyDisplay() {
  if (!SCALE_STEPS.includes(display.scale)) display.scale = DISPLAY_DEFAULTS.scale;
  if (!Object.hasOwn(DISPLAY_FONTS.zh, display.zh)) display.zh = DISPLAY_DEFAULTS.zh;
  if (!Object.hasOwn(DISPLAY_FONTS.en, display.en)) display.en = DISPLAY_DEFAULTS.en;
  const en = DISPLAY_FONTS.en[display.en], zh = DISPLAY_FONTS.zh[display.zh], root = document.documentElement.style;
  root.setProperty('--scale', String(display.scale));
  root.setProperty('--font-body', en.body + ',' + zh + ',' + en.generic);
  root.setProperty('--font-display', en.display + ',' + zh + ',serif');
}

function updateDisplay(change) {
  Object.assign(display, change);
  applyDisplay();
  try { localStorage.setItem('sinan-display', JSON.stringify(display)); } catch {}
}

// Column widths chosen by dragging the dividers. Each is capped by the window width,
// so a smaller window never squeezes out the reading area.
const LAYOUT_LIMITS = {rail: {min: 150, max: 480, vw: 25}, assistant: {min: 240, max: 720, vw: 40}};
const layout = {};
try { Object.assign(layout, JSON.parse(localStorage.getItem('sinan-layout') || '{}')); } catch {}

function applyLayout() {
  const root = document.documentElement.style;
  for (const [key, limit] of Object.entries(LAYOUT_LIMITS)) {
    const width = layout[key];
    if (Number.isFinite(width)) {
      layout[key] = Math.round(Math.min(limit.max, Math.max(limit.min, width)));
      root.setProperty('--' + key + '-col', 'min(' + layout[key] + 'px, ' + limit.vw + 'vw)');
    } else {
      delete layout[key];
      root.removeProperty('--' + key + '-col');
    }
  }
}

function updateLayout(change) {
  Object.assign(layout, change);
  applyLayout();
  try { localStorage.setItem('sinan-layout', JSON.stringify(layout)); } catch {}
}

applyDisplay();
applyLayout();
