class Config {
  constructor(options = {}) {
    this.storageKey = options.storageKey || 'aes_saved_secret_key';
    this.cryptoClass = options.cryptoClass || window.Crypto;
    this.title = options.title || 'AES Text Encryptor';
    this.subtitle = options.subtitle || 'Encrypt and decrypt text locally with AES-256-GCM.';

    this._backdrop = null;
    this._els = {};
    this._handleKeydown = this._handleKeydown.bind(this);
  }

  open() {
    if (!this._backdrop) {
      this._build();
      this._bindEvents();
    }

    this._loadSavedKey();
    this._backdrop.classList.remove('hidden');
    document.addEventListener('keydown', this._handleKeydown);
    setTimeout(() => this._els.secretKey.focus(), 10);
  }

  close() {
    if (!this._backdrop) return;
    this._backdrop.classList.add('hidden');
    document.removeEventListener('keydown', this._handleKeydown);
  }

  _handleKeydown(e) {
    if (e.key === 'Escape') this.close();
  }

  _build() {
    const backdrop = document.createElement('div');
    backdrop.className =
      'fixed inset-0 z-50 hidden flex items-center justify-center bg-slate-950/60 backdrop-blur-xs p-4 font-[\'Inter\',sans-serif]';
    backdrop.setAttribute('role', 'dialog');
    backdrop.setAttribute('aria-modal', 'true');

    backdrop.innerHTML = `
      <div class="w-full max-w-lg bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100 rounded-2xl shadow-xl border border-slate-200 dark:border-slate-800 p-6 space-y-5 max-h-[90vh] overflow-y-auto">
        <!-- Header -->
        <div class="flex items-start justify-between gap-4">
          <div>
            <h2 class="text-xl font-semibold">${this._escapeHtml(this.title)}</h2>
            <p class="text-sm text-slate-500 dark:text-slate-400">${this._escapeHtml(this.subtitle)}</p>
          </div>
          <button
            data-ref="closeBtn"
            type="button"
            aria-label="Close modal"
            class="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 text-sm font-medium transition-colors"
          >
            ✕
          </button>
        </div>

        <!-- 1) Secret Key Input + Show/Hide + Save/Clear -->
        <div class="space-y-2">
          <label data-ref="keyLabel" class="block text-sm font-medium">Secret Key</label>
          <div class="flex flex-wrap sm:flex-nowrap gap-2">
            <div class="relative flex-1 min-w-[200px]">
              <input
                data-ref="secretKey"
                type="password"
                placeholder="Enter secret key..."
                class="w-full pl-3.5 pr-16 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
              <button
                data-ref="toggleKeyBtn"
                type="button"
                class="absolute right-2 top-1/2 -translate-y-1/2 px-2 py-1 text-xs font-medium text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200 rounded-lg"
              >
                Show
              </button>
            </div>
            <button
              data-ref="saveKeyBtn"
              type="button"
              class="px-3.5 py-2.5 rounded-xl bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700 text-sm font-medium transition-colors"
            >
              Save Key
            </button>
            <button
              data-ref="clearKeyBtn"
              type="button"
              class="px-3.5 py-2.5 rounded-xl bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700 text-sm font-medium transition-colors"
            >
              Clear
            </button>
          </div>
        </div>

        <!-- 2) Text Input Area -->
        <div class="space-y-2">
          <label data-ref="inputLabel" class="block text-sm font-medium">Text</label>
          <textarea
            data-ref="messageInput"
            rows="4"
            placeholder="Enter plain text or Base64 encrypted text..."
            class="w-full p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 resize-y"
          ></textarea>
        </div>

        <!-- 3) Encrypt & Decrypt Buttons -->
        <div class="grid grid-cols-2 gap-3">
          <button
            data-ref="encryptBtn"
            type="button"
            class="py-2.5 px-4 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium transition-colors"
          >
            Encrypt
          </button>
          <button
            data-ref="decryptBtn"
            type="button"
            class="py-2.5 px-4 rounded-xl bg-slate-800 dark:bg-slate-700 hover:bg-slate-900 dark:hover:bg-slate-600 text-white text-sm font-medium transition-colors"
          >
            Decrypt
          </button>
        </div>

        <!-- Status Message -->
        <p data-ref="statusMsg" class="hidden text-xs font-medium text-indigo-600 dark:text-indigo-400"></p>

        <!-- 4) Output Area + Copy Button -->
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <label data-ref="outputLabel" class="block text-sm font-medium">Result</label>
            <button
              data-ref="copyBtn"
              type="button"
              class="px-3 py-1 rounded-lg bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700 text-xs font-medium transition-colors"
            >
              Copy
            </button>
          </div>
          <textarea
            data-ref="outputText"
            rows="4"
            readonly
            placeholder="Output will appear here..."
            class="w-full p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-sm font-mono focus:outline-none resize-y"
          ></textarea>
        </div>
      </div>
    `;

    document.body.appendChild(backdrop);
    this._backdrop = backdrop;

    backdrop.querySelectorAll('[data-ref]').forEach(el => {
      this._els[el.getAttribute('data-ref')] = el;
    });

    // Associate labels cleanly without global ID collisions
    const uid = Math.random().toString(36).slice(2, 8);
    this._els.secretKey.id = `tem-key-${uid}`;
    this._els.keyLabel.htmlFor = this._els.secretKey.id;

    this._els.messageInput.id = `tem-in-${uid}`;
    this._els.inputLabel.htmlFor = this._els.messageInput.id;

    this._els.outputText.id = `tem-out-${uid}`;
    this._els.outputLabel.htmlFor = this._els.outputText.id;
  }

  _escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  _showStatus(text, isError = false) {
    const el = this._els.statusMsg;
    el.textContent = text;
    el.className = isError
      ? 'text-xs font-medium text-rose-600 dark:text-rose-400'
      : 'text-xs font-medium text-emerald-600 dark:text-emerald-400';
  }

  _loadSavedKey() {
    try {
      const savedKey = localStorage.getItem(this.storageKey);
      if (savedKey && !this._els.secretKey.value) {
        this._els.secretKey.value = savedKey;
      }
    } catch (e) {
      // Ignore storage errors if blocked
    }
  }

  _bindEvents() {
    const {
      closeBtn,
      toggleKeyBtn,
      saveKeyBtn,
      clearKeyBtn,
      secretKey,
      messageInput,
      encryptBtn,
      decryptBtn,
      outputText,
      copyBtn
    } = this._els;

    closeBtn.addEventListener('click', () => this.close());

    this._backdrop.addEventListener('click', e => {
      if (e.target === this._backdrop) this.close();
    });

    toggleKeyBtn.addEventListener('click', () => {
      const isHidden = secretKey.type === 'password';
      secretKey.type = isHidden ? 'text' : 'password';
      toggleKeyBtn.textContent = isHidden ? 'Hide' : 'Show';
    });

    saveKeyBtn.addEventListener('click', () => {
      const key = secretKey.value;
      if (!key) {
        this._showStatus('Enter a key first before saving.', true);
        return;
      }
      try {
        localStorage.setItem(this.storageKey, key);
        this._showStatus('Key saved to localStorage.');
      } catch (e) {
        this._showStatus('Could not save key to localStorage.', true);
      }
    });

    clearKeyBtn.addEventListener('click', () => {
      secretKey.value = '';
      try {
        localStorage.removeItem(this.storageKey);
      } catch (e) {
        // Ignore storage errors
      }
      this._showStatus('Key cleared.');
    });

    encryptBtn.addEventListener('click', async () => {
      const key = secretKey.value;
      const text = messageInput.value;

      if (!key) return this._showStatus('Please enter a secret key.', true);
      if (!text) return this._showStatus('Please enter text to encrypt.', true);

      try {
        if (!this.cryptoClass || typeof this.cryptoClass.encrypt !== 'function') {
          throw new Error('Crypto class not found');
        }
        outputText.value = await this.cryptoClass.encrypt(text, key);
        this._showStatus('Encrypted successfully.');
      } catch (err) {
        this._showStatus('Encryption failed.', true);
      }
    });

    decryptBtn.addEventListener('click', async () => {
      const key = secretKey.value;
      const payload = messageInput.value.trim();

      if (!key) return this._showStatus('Please enter a secret key.', true);
      if (!payload) return this._showStatus('Please enter Base64 text to decrypt.', true);

      try {
        if (!this.cryptoClass || typeof this.cryptoClass.decrypt !== 'function') {
          throw new Error('Crypto class not found');
        }
        outputText.value = await this.cryptoClass.decrypt(payload, key);
        this._showStatus('Decrypted successfully.');
      } catch (err) {
        outputText.value = '';
        this._showStatus('Decryption failed. Check your key or encrypted text.', true);
      }
    });

    copyBtn.addEventListener('click', async () => {
      if (!outputText.value) return this._showStatus('Nothing to copy.', true);

      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          await navigator.clipboard.writeText(outputText.value);
        } else {
          outputText.select();
          document.execCommand('copy');
          window.getSelection().removeAllRanges();
        }
        copyBtn.textContent = 'Copied!';
        setTimeout(() => {
          copyBtn.textContent = 'Copy';
        }, 1500);
      } catch (err) {
        this._showStatus('Could not copy to clipboard.', true);
      }
    });
  }

  static getKey() {
    return localStorage.getItem(this.storageKey);
  }
}
