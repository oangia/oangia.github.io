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

function Log(item, args, color, bold = true) {
  const list = Array.isArray(args) ? args : [args];
  const [first, ...rest] = list;
  if (item == null) {
    item = {data:{playbackSpot:{lineIndex: '#'}}, rid: '.'};
  }
  if (!color && !bold) {
    console.log(...list);
    return;
  }

  // Browser DevTools (%c)
  if (typeof window !== 'undefined' || typeof document !== 'undefined') {
    const style = [
      color ? `color: ${color}` : '',
      bold ? 'font-weight: bold' : '',
    ].filter(Boolean).join('; ');
    console.log(`%c${(item.data.playbackSpot?.lineIndex || '0') + ' ' + first}`, style, ...rest, item.rid);
    return;
  }

  // Node / terminal ANSI fallback
  const ansi = {
    black: 30, red: 31, green: 32, yellow: 33, blue: 34,
    magenta: 35, cyan: 36, white: 37, gray: 90, grey: 90,
    lime: 92,
  };
  const code = ansi[String(color).toLowerCase()];
  const codes = [bold ? 1 : null, code ?? null].filter(Boolean);
  if (codes.length) {
    console.log(`\x1b[${codes.join(';')}m${first}\x1b[0m`, ...rest);
  } else {
    console.log(first, ...rest);
  }
}
