/* =====================================================================
   Mirror Haven — theme switch (dark by default)
   Loaded synchronously in <head> so the saved theme is applied before
   first paint (no white flash). The mirror kiosk does not use this.
   ===================================================================== */
(function () {
  'use strict';

  const STORAGE_KEY = 'mh-theme';
  const root = document.documentElement;

  function readSaved() {
    try {
      return localStorage.getItem(STORAGE_KEY);
    } catch {
      return null; 
    }
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;      
    root.dataset.bsTheme = theme;   
    const btn = document.getElementById('theme-toggle');
    if (btn) {
      const label = theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';
      btn.setAttribute('aria-label', label);
      btn.setAttribute('title', label);
    }
  }

  applyTheme(readSaved() === 'light' ? 'light' : 'dark');

  document.addEventListener('DOMContentLoaded', () => {
    applyTheme(root.dataset.theme);
    document.getElementById('theme-toggle')?.addEventListener('click', () => {
      const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
      applyTheme(next);
      try {
        localStorage.setItem(STORAGE_KEY, next);
      } catch {
      }
    });
  });
})();
