class Debug {
  constructor({
    storageKey = typeof VARS_STORAGE_KEY !== 'undefined' ? VARS_STORAGE_KEY : 'ScriptRunner.customVars',
    panelHtml = `
      <div id="vars-panel" class="hidden">
        <div id="vars-header">
          <span>Variables (Ctrl+Shift+A)</span>
          <button id="vars-close" type="button">X</button>
        </div>
        <table id="vars-list"></table>
      </div>
    `,
  } = {}) {
    this.storageKey = storageKey;
    this._mount(panelHtml);
    this._bindEvents();
    this._installGlobals();
  }

  _mount(panelHtml) {
    let panelEl = document.getElementById('vars-panel');
    if (!panelEl) {
      const temp = document.createElement('div');
      temp.innerHTML = panelHtml.trim();
      panelEl = temp.firstElementChild;
      (document.body || document.documentElement).appendChild(panelEl);
    }

    this.panelEl = panelEl;
    this.listEl = panelEl.querySelector('#vars-list');
    this.closeBtn = panelEl.querySelector('#vars-close');
  }

  _bindEvents() {
    this.closeBtn?.addEventListener('click', () => {
      this.panelEl.classList.add('hidden');
    });

    document.addEventListener('keydown', (e) => {
      if (e.key.toLowerCase() === 'f3') {
        e.preventDefault();
        const isHidden = this.panelEl.classList.toggle('hidden');
        if (!isHidden) this.render();
      }
    });
  }

  loadSavedVars(storageKey = this.storageKey) {
    if (typeof loadSavedVars === 'function') {
      return loadSavedVars(storageKey);
    }
    try {
      const raw = localStorage.getItem(storageKey);
      if (!raw) return {};
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === 'object' ? parsed : {};
    } catch (err) {
      console.warn('[ScriptRunner] Failed to load custom vars from localStorage:', err);
      return {};
    }
  }

  render(storageKey = this.storageKey) {
    if (!this.listEl) return;
    const saved = this.loadSavedVars(storageKey);
    const keys = Object.keys(saved).sort();
    this.listEl.innerHTML = keys.length
      ? keys.map((k) => `<tr><td class="var-key">${k}</td><td class="var-val">${JSON.stringify(saved[k])}</td></tr>`).join('')
      : '<tr><td colspan="2">(empty)</td></tr>';
  }

  _installGlobals() {
    window.debug = this;
    window.renderVarsPanel = () => this.render();
  }
}

window.debug = new Debug();
console.log(window.debug);
