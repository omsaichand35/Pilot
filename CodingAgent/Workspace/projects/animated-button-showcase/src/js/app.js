/**
 * Animated Button Showcase — Application Logic
 * Vanilla ES Module, no dependencies
 */

// ============================================================================
// Configuration — Button Variants Data
// ============================================================================

const buttonConfig = [
  // --- Hover & Focus ---
  {
    id: 'ripple',
    category: 'hover',
    title: 'Ripple',
    description: 'Material-style radial ripple on hover, centered on cursor.',
    animation: 'ripple',
    html: `<button class="demo-btn" data-animation="ripple">Ripple</button>`,
    css: `[data-animation="ripple"] {
  --btn-bg: var(--accent);
  --btn-fg: var(--bg);
}
[data-animation="ripple"]::before {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at var(--ripple-x, 50%) var(--ripple-y, 50%), rgba(255,255,255,0.3), transparent 70%);
  opacity: 0;
  transform: scale(0);
  transition: transform var(--duration-slow) var(--ease-out), opacity var(--duration-fast) var(--ease-out);
  pointer-events: none;
}
[data-animation="ripple"]:hover::before {
  opacity: 1;
  transform: scale(2.5);
}
[data-animation="ripple"]:active::before {
  transition-duration: 0ms;
  transform: scale(3);
  opacity: 0.5;
}`
  },
  {
    id: 'slide-reveal',
    category: 'hover',
    title: 'Slide Reveal',
    description: 'Background slides in from left on hover/focus, text color swaps.',
    animation: 'slide-reveal',
    html: `<button class="demo-btn" data-animation="slide-reveal">Slide Reveal</button>`,
    css: `[data-animation="slide-reveal"] {
  --btn-bg: transparent;
  --btn-fg: var(--accent);
  --btn-border: var(--accent);
}
[data-animation="slide-reveal"]::before {
  content: '';
  position: absolute;
  inset: 0;
  background: var(--accent);
  transform: translateX(-101%);
  transition: transform var(--duration-normal) var(--ease-out);
  z-index: 0;
}
[data-animation="slide-reveal"]:hover::before,
[data-animation="slide-reveal"]:focus-visible::before {
  transform: translateX(0);
}
[data-animation="slide-reveal"]:hover,
[data-animation="slide-reveal"]:focus-visible {
  --btn-fg: var(--bg);
}`
  },
  {
    id: 'glow-pulse',
    category: 'hover',
    title: 'Glow Pulse',
    description: 'Subtle animated glow behind button on hover/focus.',
    animation: 'glow-pulse',
    html: `<button class="demo-btn" data-animation="glow-pulse">Glow Pulse</button>`,
    css: `[data-animation="glow-pulse"] {
  --btn-bg: var(--accent);
  --btn-fg: var(--bg);
}
[data-animation="glow-pulse"]::after {
  content: '';
  position: absolute;
  inset: -4px;
  background: var(--accent);
  border-radius: var(--radius-md);
  opacity: 0;
  filter: blur(8px);
  transition: opacity var(--duration-normal) var(--ease-out);
  z-index: -1;
}
[data-animation="glow-pulse"]:hover::after,
[data-animation="glow-pulse"]:focus-visible::after {
  opacity: 0.5;
  animation: glowPulse var(--duration-slow) var(--ease-in-out) infinite;
}
@keyframes glowPulse {
  0%, 100% { transform: scale(1); opacity: 0.3; }
  50% { transform: scale(1.15); opacity: 0.6; }
}`
  },
  {
    id: 'border-draw',
    category: 'hover',
    title: 'Border Draw',
    description: 'Border draws in from left on hover/focus using transform.',
    animation: 'border-draw',
    html: `<button class="demo-btn" data-animation="border-draw">Border Draw</button>`,
    css: `[data-animation="border-draw"] {
  --btn-bg: transparent;
  --btn-fg: var(--accent);
  --btn-border: var(--accent);
}
[data-animation="border-draw"]::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: var(--radius-md);
  border: 2px solid var(--accent);
  transform: scaleX(0);
  transform-origin: left;
  transition: transform var(--duration-normal) var(--ease-out);
  pointer-events: none;
}
[data-animation="border-draw"]:hover::before,
[data-animation="border-draw"]:focus-visible::before {
  transform: scaleX(1);
}`
  },
  {
    id: 'lift-shadow',
    category: 'hover',
    title: 'Lift & Shadow',
    description: 'Button lifts up and shadow deepens on hover/focus.',
    animation: 'lift-shadow',
    html: `<button class="demo-btn" data-animation="lift-shadow">Lift Shadow</button>`,
    css: `[data-animation="lift-shadow"] {
  --btn-bg: var(--bg-elevated);
  --btn-fg: var(--fg);
  --btn-border: var(--border);
  --btn-shadow: var(--shadow-sm);
  transition: transform var(--duration-normal) var(--ease-out),
              box-shadow var(--duration-normal) var(--ease-out),
              border-color var(--duration-fast) var(--ease-out);
}
[data-animation="lift-shadow"]:hover,
[data-animation="lift-shadow"]:focus-visible {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
  border-color: var(--accent);
}
[data-animation="lift-shadow"]:active {
  transform: translateY(-1px);
  box-shadow: var(--shadow-md);
}`
  },

  // --- Click & Press ---
  {
    id: 'bounce-spring',
    category: 'click',
    title: 'Bounce Spring',
    description: 'Springy scale animation on click release.',
    animation: 'bounce-spring',
    html: `<button class="demo-btn" data-animation="bounce-spring">Bounce Spring</button>`,
    css: `[data-animation="bounce-spring"] {
  --btn-bg: var(--success);
  --btn-fg: var(--bg);
  transition: transform var(--duration-fast) var(--ease-spring),
              box-shadow var(--duration-fast) var(--ease-out);
}
[data-animation="bounce-spring"]:active {
  transform: scale(0.92);
}
[data-animation="bounce-spring"]:not(:active) {
  animation: bounceSpring var(--duration-slow) var(--ease-spring);
}
@keyframes bounceSpring {
  0% { transform: scale(0.92); }
  50% { transform: scale(1.04); }
  100% { transform: scale(1); }
}`
  },
  {
    id: 'morph-scale',
    category: 'click',
    title: 'Morph Scale',
    description: 'Pill-to-rectangle morph on press via border-radius & padding.',
    animation: 'morph-scale',
    html: `<button class="demo-btn" data-animation="morph-scale">Morph Scale</button>`,
    css: `[data-animation="morph-scale"] {
  --btn-bg: var(--accent);
  --btn-fg: var(--bg);
  border-radius: var(--radius-full);
  padding-left: var(--space-xl);
  padding-right: var(--space-xl);
  transition: border-radius var(--duration-normal) var(--ease-spring),
              padding var(--duration-normal) var(--ease-spring),
              background var(--duration-fast) var(--ease-out);
}
[data-animation="morph-scale"]:active {
  border-radius: var(--radius-md);
  padding-left: var(--space-lg);
  padding-right: var(--space-lg);
  background: var(--accent-hover);
}`
  },
  {
    id: 'particle-burst',
    category: 'click',
    title: 'Particle Burst',
    description: 'Particles explode from click position (JS-assisted).',
    animation: 'particle-burst',
    html: `<button class="demo-btn" data-animation="particle-burst">Particle Burst</button>`,
    css: `[data-animation="particle-burst"] {
  --btn-bg: var(--danger);
  --btn-fg: var(--bg);
}
[data-animation="particle-burst"] .particle {
  position: absolute;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--fg);
  pointer-events: none;
  opacity: 0;
  transform: translate(-50%, -50%) scale(0);
}
[data-animation="particle-burst"].bursting .particle {
  animation: particleBurst 600ms var(--ease-out) forwards;
}
@keyframes particleBurst {
  0% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
  100% { opacity: 0; transform: translate(var(--tx), var(--ty)) scale(0); }
}`
  },
  {
    id: 'text-shuffle',
    category: 'click',
    title: 'Text Shuffle',
    description: 'Characters shuffle up and down on click.',
    animation: 'text-shuffle',
    html: `<button class="demo-btn" data-animation="text-shuffle"><span class="btn-content"><span class="btn-text">Shuffle</span></span></button>`,
    css: `[data-animation="text-shuffle"] {
  --btn-bg: var(--warning);
  --btn-fg: var(--bg);
  --btn-border: transparent;
}
[data-animation="text-shuffle"] .btn-text {
  display: inline-block;
  overflow: hidden;
  vertical-align: bottom;
}
[data-animation="text-shuffle"] .char {
  display: inline-block;
  transform: translateY(0);
  transition: transform var(--duration-fast) var(--ease-out), opacity var(--duration-fast) var(--ease-out);
}
[data-animation="text-shuffle"].shuffling .char {
  animation: charShuffle 300ms var(--ease-out) forwards;
}
[data-animation="text-shuffle"].shuffling .char:nth-child(1) { animation-delay: 0ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(2) { animation-delay: 30ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(3) { animation-delay: 60ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(4) { animation-delay: 90ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(5) { animation-delay: 120ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(6) { animation-delay: 150ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(7) { animation-delay: 180ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(8) { animation-delay: 210ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(9) { animation-delay: 240ms; }
[data-animation="text-shuffle"].shuffling .char:nth-child(10) { animation-delay: 270ms; }
@keyframes charShuffle {
  0% { transform: translateY(0) rotate(0); opacity: 1; }
  50% { transform: translateY(-1.2em) rotate(180deg); opacity: 0; }
  51% { transform: translateY(1.2em) rotate(-180deg); opacity: 0; }
  100% { transform: translateY(0) rotate(0); opacity: 1; }
}`
  },

  // --- Loading & Async ---
  {
    id: 'spinner-inline',
    category: 'loading',
    title: 'Spinner Inline',
    description: 'Inline spinner replaces text when loading.',
    animation: 'spinner-inline',
    html: `<button class="demo-btn" data-animation="spinner-inline" data-loading="false" aria-busy="false"><span class="btn-content"><span class="btn-text">Submit</span><svg class="spinner" aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-dasharray="31 31"/></svg></span></button>`,
    css: `[data-animation="spinner-inline"] {
  --btn-bg: var(--accent);
  --btn-fg: var(--bg);
}
[data-animation="spinner-inline"][data-loading="true"] {
  pointer-events: none;
}
[data-animation="spinner-inline"][data-loading="true"] .btn-text {
  opacity: 0;
  transform: translateY(-10px);
}
[data-animation="spinner-inline"] .spinner {
  position: absolute;
  width: 1.2em;
  height: 1.2em;
  border: 2px solid transparent;
  border-top-color: currentColor;
  border-radius: 50%;
  opacity: 0;
  transform: scale(0.5);
  transition: opacity var(--duration-fast) var(--ease-out),
              transform var(--duration-fast) var(--ease-out);
}
[data-animation="spinner-inline"][data-loading="true"] .spinner {
  opacity: 1;
  transform: scale(1);
  animation: spin 800ms linear infinite;
}
@keyframes spin {
  to { transform: scale(1) rotate(360deg); }
}`
  },
  {
    id: 'progress-fill',
    category: 'loading',
    title: 'Progress Fill',
    description: 'Background fills horizontally to show progress.',
    animation: 'progress-fill',
    html: `<button class="demo-btn" data-animation="progress-fill" data-loading="false" aria-busy="false"><span class="btn-content">Processing</span></button>`,
    css: `[data-animation="progress-fill"] {
  --btn-bg: var(--bg-elevated);
  --btn-fg: var(--fg);
  --btn-border: var(--border);
  overflow: hidden;
}
[data-animation="progress-fill"]::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, var(--accent), var(--accent-hover));
  transform: translateX(-100%);
  z-index: 0;
  transition: transform var(--duration-slow) var(--ease-out);
}
[data-animation="progress-fill"][data-loading="true"]::before {
  transform: translateX(0);
  transition-duration: 2s;
  transition-timing-function: linear;
}
[data-animation="progress-fill"] .btn-content {
  z-index: 1;
}`
  },
  {
    id: 'skeleton-pulse',
    category: 'loading',
    title: 'Skeleton Pulse',
    description: 'Shimmer skeleton while content loads.',
    animation: 'skeleton-pulse',
    html: `<button class="demo-btn" data-animation="skeleton-pulse" data-loading="true" aria-busy="true" disabled></button>`,
    css: `[data-animation="skeleton-pulse"] {
  --btn-bg: var(--bg-elevated);
  --btn-fg: transparent;
  --btn-border: var(--border);
  min-width: 140px;
}
[data-animation="skeleton-pulse"][data-loading="true"] {
  background: linear-gradient(90deg, var(--bg-elevated) 25%, var(--bg-hover) 50%, var(--bg-elevated) 75%);
  background-size: 200% 100%;
  animation: skeletonPulse 1.5s var(--ease-in-out) infinite;
  pointer-events: none;
}
@keyframes skeletonPulse {
  0% { background-position: 200% 0; }
  100% { background-position: -200% 0; }
}`
  },

  // --- State Transitions ---
  {
    id: '3d-flip',
    category: 'transition',
    title: '3D Flip',
    description: 'Flips on Y-axis to reveal alternate state.',
    animation: '3d-flip',
    html: `<button class="demo-btn" data-animation="3d-flip" data-flipped="false" aria-pressed="false"><span class="btn-content"><span class="btn-front">Follow</span><span class="btn-back">Following</span></span></button>`,
    css: `[data-animation="3d-flip"] {
  --btn-bg: var(--accent);
  --btn-fg: var(--bg);
  perspective: 1000px;
  transform-style: preserve-3d;
}
[data-animation="3d-flip"] .btn-content {
  transform-style: preserve-3d;
  transition: transform var(--duration-normal) var(--ease-in-out);
  backface-visibility: hidden;
}
[data-animation="3d-flip"] .btn-front,
[data-animation="3d-flip"] .btn-back {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  backface-visibility: hidden;
  border-radius: var(--radius-md);
}
[data-animation="3d-flip"] .btn-back {
  transform: rotateY(180deg);
  background: var(--accent-hover);
}
[data-animation="3d-flip"][data-flipped="true"] .btn-content {
  transform: rotateY(180deg);
}`
  },
  {
    id: 'slide-swap',
    category: 'transition',
    title: 'Slide Swap',
    description: 'Horizontal slide between two states.',
    animation: 'slide-swap',
    html: `<button class="demo-btn" data-animation="slide-swap" data-swapped="false" aria-pressed="false"><span class="btn-content"><span class="btn-state">Save</span><span class="btn-state">Saved</span></span></button>`,
    css: `[data-animation="slide-swap"] {
  --btn-bg: var(--bg-elevated);
  --btn-fg: var(--fg);
  --btn-border: var(--border);
  overflow: hidden;
}
[data-animation="slide-swap"] .btn-content {
  display: flex;
  transition: transform var(--duration-normal) var(--ease-in-out);
}
[data-animation="slide-swap"] .btn-state {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-sm);
  min-width: 100%;
  flex-shrink: 0;
  padding: 0 var(--space-lg);
}
[data-animation="slide-swap"][data-swapped="true"] .btn-content {
  transform: translateX(-100%);
}`
  },
  {
    id: 'icon-morph',
    category: 'transition',
    title: 'Icon Morph',
    description: 'Icon rotates and swaps on state change.',
    animation: 'icon-morph',
    html: `<button class="demo-btn" data-animation="icon-morph" data-morphed="false" aria-pressed="false"><span class="btn-content"><svg class="icon icon-primary" aria-hidden="true" viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z"/></svg><svg class="icon icon-secondary" aria-hidden="true" viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M19 13H5v-2h14v2z"/></svg><span>Toggle</span></span></button>`,
    css: `[data-animation="icon-morph"] {
  --btn-bg: var(--accent);
  --btn-fg: var(--bg);
}
[data-animation="icon-morph"] .icon {
  transition: transform var(--duration-normal) var(--ease-spring),
              opacity var(--duration-fast) var(--ease-out);
}
[data-animation="icon-morph"] .icon-primary {
  transform: scale(1) rotate(0);
  opacity: 1;
}
[data-animation="icon-morph"] .icon-secondary {
  position: absolute;
  transform: scale(0.5) rotate(-90deg);
  opacity: 0;
}
[data-animation="icon-morph"][data-morphed="true"] .icon-primary {
  transform: scale(0.5) rotate(90deg);
  opacity: 0;
}
[data-animation="icon-morph"][data-morphed="true"] .icon-secondary {
  transform: scale(1) rotate(0);
  opacity: 1;
}`
  }
];

// ============================================================================
// Utility Functions
// ============================================================================

const escapeHtml = (str) => str
  .replace(/&/g, '&')
  .replace(/</g, '<')
  .replace(/>/g, '>')
  .replace(/"/g, '"')
  .replace(/'/g, '&#039;');

const highlightCode = (code, lang = 'css') => {
  // Simple syntax highlighting for CSS/HTML
  if (lang === 'css') {
    return code
      .replace(/(<[^&]+>)/g, '<span class="token selector">$1</span>')
      .replace(/(\{[^}]+\})/g, (m) => m
        .replace(/([\w-]+)(\s*:)/g, '<span class="token property">$1</span>$2')
        .replace(/(:)([^;}]+)(;?)/g, '$1<span class="token attr-value">$2</span>$3')
        .replace(/(var\(--[\w-]+\))/g, '<span class="token function">$1</span>')
        .replace(/(#[0-9a-fA-F]+)/g, '<span class="token string">$1</span>')
        .replace(/(\b\d+(\.\d+)?(px|em|rem|ms|s|%)\b)/g, '<span class="token string">$1</span>')
        .replace(/(@keyframes\s+\w+)/g, '<span class="token keyword">$1</span>')
        .replace(/\b(var|calc|linear-gradient|radial-gradient|rgba?|translate[X,Y]?|scale|rotate[XYZ]?)\b/g, '<span class="token function">$1</span>')
      )
      .replace(/\/\*[\s\S]*?\*\//g, '<span class="token comment">$&</span>');
  }
  if (lang === 'html') {
    return code
      .replace(/(<\/?[\w-]+)/g, '<span class="token keyword">$1</span>')
      .replace(/(\s[\w-]+=)/g, ' <span class="token attr-name">$1</span>')
      .replace(/=("([^"]*)")/g, '=<span class="token attr-value">$1</span>')
      .replace(/(>)/g, '<span class="token keyword">$1</span>')
      .replace(/(<\!--[\s\S]*?-->)/g, '<span class="token comment">$1</span>');
  }
  return escapeHtml(code);
};

// ============================================================================
// Theme Management
// ============================================================================

const ThemeManager = (() => {
  const STORAGE_KEY = 'abs-theme';
  const themes = ['dark', 'light', 'system'];
  let currentIndex = 0;

  const applyTheme = (theme) => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem(STORAGE_KEY, theme);
    updateToggleIcon(theme);
  };

  const updateToggleIcon = (theme) => {
    const toggle = document.getElementById('theme-toggle');
    if (!toggle) return;
    toggle.querySelectorAll('svg').forEach(svg => svg.classList.remove('active'));
    const iconMap = { dark: 'icon-moon', light: 'icon-sun', system: 'icon-system' };
    const activeIcon = toggle.querySelector(`.${iconMap[theme]}`);
    if (activeIcon) activeIcon.classList.add('active');
    toggle.setAttribute('aria-label', `Current theme: ${theme}. Click to cycle.`);
  };

  const init = () => {
    const saved = localStorage.getItem(STORAGE_KEY);
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    let initial = 'system';

    if (saved && themes.includes(saved)) {
      initial = saved;
    }

    applyTheme(initial);
    currentIndex = themes.indexOf(initial);

    const toggle = document.getElementById('theme-toggle');
    toggle?.addEventListener('click', () => {
      currentIndex = (currentIndex + 1) % themes.length;
      applyTheme(themes[currentIndex]);
    });

    // Listen for system preference changes
    window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
      if (document.documentElement.dataset.theme === 'system') {
        updateToggleIcon('system');
      }
    });
  };

  return { init, applyTheme, getCurrent: () => themes[currentIndex] };
})();

// ============================================================================
// Reduced Motion Management
// ============================================================================

const ReducedMotionManager = (() => {
  const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  const badge = document.querySelector('.rm-badge');
  const toggleBtn = document.getElementById('rm-toggle');
  let forced = false;

  const updateBadge = () => {
    const prefersReduced = mediaQuery.matches;
    const effective = prefersReduced || forced;

    if (effective) {
      document.documentElement.classList.add('force-reduced-motion');
    } else {
      document.documentElement.classList.remove('force-reduced-motion');
    }

    if (badge) {
      badge.dataset.state = forced ? 'forced-reduced' : (prefersReduced ? 'reduced' : 'normal');
      badge.textContent = forced ? 'Motion: Forced Reduced' : (prefersReduced ? 'Motion: Reduced (OS)' : 'Motion: Normal');
    }
    if (toggleBtn) {
      toggleBtn.disabled = prefersReduced;
      toggleBtn.textContent = forced ? 'Disable Force' : 'Force Reduced';
      toggleBtn.setAttribute('aria-pressed', forced.toString());
    }
  };

  const init = () => {
    updateBadge();

    mediaQuery.addEventListener('change', updateBadge);

    toggleBtn?.addEventListener('click', () => {
      forced = !forced;
      updateBadge();
    });
  };

  return { init, isReduced: () => mediaQuery.matches || forced };
})();

// ============================================================================
// Demo Card Renderer
// ============================================================================

const DemoRenderer = (() => {
  const categoryGrids = new Map();

  const createCard = (config) => {
    const article = document.createElement('article');
    article.className = 'demo-card';
    article.dataset.animation = config.animation;

    // Header
    const header = document.createElement('div');
    header.className = 'demo-card-header';
    header.innerHTML = `
      <h3 class="demo-card-title">${escapeHtml(config.title)}</h3>
      <p class="demo-card-desc">${escapeHtml(config.description)}</p>
    `;

    // Demo wrapper
    const wrapper = document.createElement('div');
    wrapper.className = 'demo-btn-wrapper';
    wrapper.innerHTML = config.html;

    // Code panel
    const details = document.createElement('details');
    details.className = 'code-panel';
    details.innerHTML = `
      <summary>Show Code</summary>
      <div class="code-tabs">
        <div class="code-tab" data-lang="html">
          <pre><code class="language-html">${highlightCode(config.html, 'html')}</code></pre>
          <button class="copy-btn" data-target="html" type="button">Copy HTML</button>
        </div>
        <div class="code-tab" data-lang="css">
          <pre><code class="language-css">${highlightCode(config.css, 'css')}</code></pre>
          <button class="copy-btn" data-target="css" type="button">Copy CSS</button>
        </div>
      </div>
    `;

    article.append(header, wrapper, details);
    return article;
  };

  const init = () => {
    // Group configs by category
    const byCategory = new Map();
    buttonConfig.forEach(cfg => {
      if (!byCategory.has(cfg.category)) byCategory.set(cfg.category, []);
      byCategory.get(cfg.category).push(cfg);
    });

    // Render into grids
    byCategory.forEach((configs, category) => {
      const grid = document.querySelector(`.demo-grid[data-category="${category}"]`);
      if (!grid) return;

      configs.forEach(cfg => {
        const card = createCard(cfg);
        grid.appendChild(card);
      });

      categoryGrids.set(category, grid);
    });

    // Attach event listeners for interactive demos
    attachDemoInteractions();

    // Attach code copy listeners
    attachCopyListeners();
  };

  const attachDemoInteractions = () => {
    // Particle Burst
    document.querySelectorAll('[data-animation="particle-burst"]').forEach(btn => {
      btn.addEventListener('click', (e) => {
        if (ReducedMotionManager.isReduced()) return;
        triggerParticleBurst(btn, e);
      });
    });

    // Text Shuffle
    document.querySelectorAll('[data-animation="text-shuffle"]').forEach(btn => {
      const textEl = btn.querySelector('.btn-text');
      if (textEl && !textEl.dataset.shuffled) {
        // Split text into chars
        const text = textEl.textContent;
        textEl.innerHTML = '';
        [...text].forEach((char, i) => {
          const span = document.createElement('span');
          span.className = 'char';
          span.textContent = char === ' ' ? '\u00A0' : char;
          span.style.transitionDelay = `${i * 30}ms`;
          textEl.appendChild(span);
        });
        textEl.dataset.shuffled = 'true';
      }

      btn.addEventListener('click', () => {
        if (ReducedMotionManager.isReduced()) return;
        btn.classList.add('shuffling');
        setTimeout(() => btn.classList.remove('shuffling'), 600);
      });
    });

    // 3D Flip
    document.querySelectorAll('[data-animation="3d-flip"]').forEach(btn => {
      btn.addEventListener('click', () => {
        const flipped = btn.dataset.flipped === 'true';
        btn.dataset.flipped = (!flipped).toString();
        btn.setAttribute('aria-pressed', (!flipped).toString());
      });
    });

    // Slide Swap
    document.querySelectorAll('[data-animation="slide-swap"]').forEach(btn => {
      btn.addEventListener('click', () => {
        const swapped = btn.dataset.swapped === 'true';
        btn.dataset.swapped = (!swapped).toString();
        btn.setAttribute('aria-pressed', (!swapped).toString());
      });
    });

    // Icon Morph
    document.querySelectorAll('[data-animation="icon-morph"]').forEach(btn => {
      btn.addEventListener('click', () => {
        const morphed = btn.dataset.morphed === 'true';
        btn.dataset.morphed = (!morphed).toString();
        btn.setAttribute('aria-pressed', (!morphed).toString());
      });
    });

    // Loading demos - simulate async
    document.querySelectorAll('[data-animation="spinner-inline"], [data-animation="progress-fill"]').forEach(btn => {
      btn.addEventListener('click', async () => {
        if (btn.dataset.loading === 'true') return;
        btn.dataset.loading = 'true';
        btn.setAttribute('aria-busy', 'true');
        btn.disabled = true;

        // Simulate async operation
        await new Promise(r => setTimeout(r, 2500));

        btn.dataset.loading = 'false';
        btn.setAttribute('aria-busy', 'false');
        btn.disabled = false;
      });
    });

    // Ripple - track mouse position for ripple origin
    document.querySelectorAll('[data-animation="ripple"]').forEach(btn => {
      btn.addEventListener('mousemove', (e) => {
        const rect = btn.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        btn.style.setProperty('--ripple-x', `${x}px`);
        btn.style.setProperty('--ripple-y', `${y}px`);
      });
    });
  };

  const triggerParticleBurst = (btn, event) => {
    // Remove existing particles
    btn.querySelectorAll('.particle').forEach(p => p.remove());

    const rect = btn.getBoundingClientRect();
    const centerX = event.clientX - rect.left;
    const centerY = event.clientY - rect.top;
    const particleCount = 12;

    for (let i = 0; i < particleCount; i++) {
      const particle = document.createElement('span');
      particle.className = 'particle';
      const angle = (i / particleCount) * Math.PI * 2;
      const distance = 40 + Math.random() * 30;
      const tx = Math.cos(angle) * distance;
      const ty = Math.sin(angle) * distance;
      particle.style.setProperty('--tx', `${tx}px`);
      particle.style.setProperty('--ty', `${ty}px`);
      particle.style.left = `${centerX}px`;
      particle.style.top = `${centerY}px`;
      btn.appendChild(particle);
    }

    btn.classList.add('bursting');
    setTimeout(() => {
      btn.classList.remove('bursting');
      btn.querySelectorAll('.particle').forEach(p => p.remove());
    }, 600);
  };

  const attachCopyListeners = () => {
    document.querySelectorAll('.copy-btn').forEach(btn => {
      btn.addEventListener('click', async () => {
        const tab = btn.closest('.code-tab');
        const codeEl = tab.querySelector('code');
        const text = codeEl.textContent;

        try {
          await navigator.clipboard.writeText(text);
          btn.classList.add('copied');
          btn.textContent = 'Copied!';
          setTimeout(() => {
            btn.classList.remove('copied');
            btn.textContent = `Copy ${btn.dataset.target.toUpperCase()}`;
          }, 2000);
        } catch (err) {
          console.error('Copy failed:', err);
          btn.textContent = 'Failed';
          setTimeout(() => btn.textContent = `Copy ${btn.dataset.target.toUpperCase()}`, 2000);
        }
      });
    });
  };

  return { init };
})();

// ============================================================================
// Initialize Application
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
  ThemeManager.init();
  ReducedMotionManager.init();
  DemoRenderer.init();

  // Announce theme changes to screen readers
  const observer = new MutationObserver((mutations) => {
    mutations.forEach(m => {
      if (m.attributeName === 'data-theme') {
        const theme = document.documentElement.dataset.theme;
        announceToScreenReader(`Theme changed to ${theme}`);
      }
    });
  });
  observer.observe(document.documentElement, { attributes: true });
});

function announceToScreenReader(message) {
  const liveRegion = document.createElement('div');
  liveRegion.setAttribute('role', 'status');
  liveRegion.setAttribute('aria-live', 'polite');
  liveRegion.setAttribute('aria-atomic', 'true');
  liveRegion.className = 'visually-hidden';
  liveRegion.textContent = message;
  document.body.appendChild(liveRegion);
  setTimeout(() => liveRegion.remove(), 1000);
}

// Export for potential testing
export { buttonConfig, ThemeManager, ReducedMotionManager, DemoRenderer };