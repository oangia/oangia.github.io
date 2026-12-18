function toast(message, options = {}) {
  const {
    type = 'info', // 'info' | 'success' | 'error' | 'warning'
    duration = 3000,
    position = 'bottom-right' // 'bottom-right' | 'bottom-left' | 'top-right' | 'top-left'
  } = typeof options === 'number' ? { duration: options } : options;

  const themes = {
    info: '#1e293b',
    success: '#15803d',
    error: '#b91c1c',
    warning: '#b45309'
  };

  const positions = {
    'bottom-right': { bottom: '20px', right: '20px', top: 'auto', left: 'auto' },
    'bottom-left': { bottom: '20px', left: '20px', top: 'auto', right: 'auto' },
    'top-right': { top: '20px', right: '20px', bottom: 'auto', left: 'auto' },
    'top-left': { top: '20px', left: '20px', bottom: 'auto', right: 'auto' }
  };

  let container = document.getElementById('__auto_toast_container__');
  if (!container) {
    container = document.createElement('div');
    container.id = '__auto_toast_container__';
    Object.assign(container.style, {
      position: 'fixed',
      zIndex: '999999',
      display: 'flex',
      flexDirection: 'column',
      gap: '8px',
      pointerEvents: 'none',
      maxWidth: 'calc(100vw - 32px)',
      ...(positions[position] || positions['bottom-right'])
    });
    document.body.appendChild(container);
  }

  const el = document.createElement('div');
  el.textContent = String(message);
  Object.assign(el.style, {
    background: themes[type] || themes.info,
    color: '#fff',
    padding: '10px 16px',
    borderRadius: '8px',
    fontFamily: 'system-ui, -apple-system, sans-serif',
    fontSize: '14px',
    lineHeight: '1.4',
    boxShadow: '0 6px 20px rgba(0, 0, 0, 0.2)',
    opacity: '0',
    transform: 'translateY(8px)',
    transition: 'opacity 180ms ease, transform 180ms ease',
    pointerEvents: 'auto',
    wordBreak: 'break-word'
  });

  container.appendChild(el);

  requestAnimationFrame(() => {
    el.style.opacity = '1';
    el.style.transform = 'translateY(0)';
  });

  if (duration > 0) {
    setTimeout(() => {
      el.style.opacity = '0';
      el.style.transform = 'translateY(8px)';
      el.addEventListener('transitionend', () => {
        el.remove();
        if (!container.childElementCount) container.remove();
      }, { once: true });
      setTimeout(() => {
        if (el.isConnected) el.remove();
        if (container.isConnected && !container.childElementCount) container.remove();
      }, 400);
    }, duration);
  }

  return el;
}
