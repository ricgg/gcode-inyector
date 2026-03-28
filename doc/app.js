'use strict';

// ── Navigation ────────────────────────────────────────────────────────────────

const navLinks  = document.querySelectorAll('.nav-link');
const sections  = document.querySelectorAll('.section');
const sidebar   = document.getElementById('sidebar');
const menuBtn   = document.getElementById('menuBtn');
const main      = document.getElementById('main');

function activateSection(id) {
  sections.forEach(s => s.classList.toggle('active', s.id === id));
  navLinks.forEach(a => {
    a.classList.toggle('active', a.dataset.section === id);
  });
  // Update URL hash without scroll
  history.replaceState(null, '', '#' + id);
  // Scroll main to top
  main.scrollTo({ top: 0, behavior: 'instant' });
}

navLinks.forEach(link => {
  link.addEventListener('click', e => {
    e.preventDefault();
    const target = link.dataset.section;
    if (target) {
      activateSection(target);
      // Close mobile sidebar
      sidebar.classList.remove('open');
    }
  });
});

// Handle initial hash
const initialHash = location.hash.slice(1);
if (initialHash && document.getElementById(initialHash)) {
  activateSection(initialHash);
} else {
  activateSection('inicio');
}

// ── Mobile sidebar toggle ─────────────────────────────────────────────────────

if (menuBtn) {
  menuBtn.addEventListener('click', () => {
    sidebar.classList.toggle('open');
  });
  // Close on outside click
  document.addEventListener('click', e => {
    if (sidebar.classList.contains('open') &&
        !sidebar.contains(e.target) &&
        !menuBtn.contains(e.target)) {
      sidebar.classList.remove('open');
    }
  });
}

// ── Simulator ─────────────────────────────────────────────────────────────────

const simInterval = document.getElementById('sim-interval');
const simTotal    = document.getElementById('sim-total');
const simFrom     = document.getElementById('sim-from');
const simTo       = document.getElementById('sim-to');
const layerGrid   = document.getElementById('layerGrid');
const simSummary  = document.getElementById('simSummary');

function updateSimDisplay(id, value) {
  const el = document.getElementById(id);
  if (el) el.textContent = value;
}

function runSimulator() {
  if (!simInterval) return; // Simulator section may not be rendered yet

  const interval = parseInt(simInterval.value, 10);
  const total    = parseInt(simTotal.value, 10);
  const from     = parseInt(simFrom.value, 10);
  const to       = parseInt(simTo.value, 10);

  updateSimDisplay('iv',  interval);
  updateSimDisplay('tv',  total);
  updateSimDisplay('fv',  from  || '—');
  updateSimDisplay('tov', to    || '—');

  // Update max for from/to sliders to match total
  simFrom.max = total;
  simTo.max   = total;

  layerGrid.innerHTML = '';
  let injectCount = 0;

  for (let i = 0; i <= total; i++) {
    const dot = document.createElement('div');
    dot.className = 'layer-dot';
    dot.title = `Capa ${i}`;
    dot.textContent = i;

    if (i === 0) {
      dot.classList.add('ld-skip');
      dot.title = 'Capa 0 — siempre omitida';
    } else {
      const inRange = (!from || i >= from) && (!to || i <= to);
      const firesInterval = (i % interval === 0);

      if (firesInterval && inRange) {
        dot.classList.add('ld-inject');
        dot.title = `Capa ${i} — inyección`;
        injectCount++;
      } else if (!inRange) {
        dot.classList.add('ld-outrange');
        dot.title = `Capa ${i} — fuera de rango`;
      }
    }

    layerGrid.appendChild(dot);
  }

  const pct = total > 0 ? Math.round((injectCount / total) * 100) : 0;
  simSummary.textContent =
    `${injectCount} inyección${injectCount !== 1 ? 'es' : ''} en ${total} capas (${pct}% de las capas).`;
}

if (simInterval) {
  [simInterval, simTotal, simFrom, simTo].forEach(el => {
    el.addEventListener('input', runSimulator);
  });
  runSimulator();
}

// ── Copy-to-clipboard for code blocks ────────────────────────────────────────

function addCopyButtons() {
  document.querySelectorAll('.code-block').forEach(block => {
    // Skip if already has button
    if (block.querySelector('.copy-btn')) return;

    const btn = document.createElement('button');
    btn.className = 'copy-btn';
    btn.textContent = 'Copiar';
    btn.setAttribute('aria-label', 'Copiar código');

    btn.style.cssText = [
      'position:absolute',
      'top:8px',
      'right:8px',
      'padding:3px 10px',
      'font-size:10px',
      'font-family:var(--mono)',
      'background:var(--bg3)',
      'color:var(--text3)',
      'border:1px solid var(--border)',
      'border-radius:4px',
      'cursor:pointer',
      'opacity:0',
      'transition:opacity .15s',
      'letter-spacing:.04em',
    ].join(';');

    block.style.position = 'relative';

    block.addEventListener('mouseenter', () => { btn.style.opacity = '1'; });
    block.addEventListener('mouseleave', () => { btn.style.opacity = '0'; });

    btn.addEventListener('click', () => {
      const pre = block.querySelector('pre');
      const text = pre ? pre.textContent : block.textContent;
      navigator.clipboard.writeText(text).then(() => {
        btn.textContent = '✓ Copiado';
        btn.style.color = 'var(--green)';
        setTimeout(() => {
          btn.textContent = 'Copiar';
          btn.style.color = 'var(--text3)';
        }, 1800);
      }).catch(() => {
        // Fallback for older browsers / insecure contexts
        const ta = document.createElement('textarea');
        ta.value = pre ? pre.textContent : block.textContent;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
        btn.textContent = '✓ Copiado';
        setTimeout(() => { btn.textContent = 'Copiar'; }, 1800);
      });
    });

    block.appendChild(btn);
  });
}

// Run once immediately, then observe for dynamically shown sections
addCopyButtons();

const observer = new MutationObserver(mutations => {
  mutations.forEach(m => {
    if (m.target.classList && m.target.classList.contains('section')) {
      addCopyButtons();
    }
  });
});

sections.forEach(s => observer.observe(s, { attributes: true, attributeFilter: ['class'] }));

// ── Keyboard navigation ───────────────────────────────────────────────────────

const sectionOrder = [
  'inicio','instalacion','quickstart','interfaz',
  'reglas','bloque','simulador','perfiles',
  'configuracion','flujos','fragmentos','tecnica','problemas'
];

document.addEventListener('keydown', e => {
  // Arrow keys only when not focused on an input
  if (document.activeElement.tagName === 'INPUT') return;

  const current = sectionOrder.findIndex(id => {
    const sec = document.getElementById(id);
    return sec && sec.classList.contains('active');
  });

  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
    e.preventDefault();
    const next = sectionOrder[current + 1];
    if (next) activateSection(next);
  } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
    e.preventDefault();
    const prev = sectionOrder[current - 1];
    if (prev) activateSection(prev);
  }
});

// ── Re-run simulator when its section becomes visible ────────────────────────

const simSection = document.getElementById('simulador');
if (simSection) {
  const simObserver = new MutationObserver(() => {
    if (simSection.classList.contains('active')) {
      runSimulator();
    }
  });
  simObserver.observe(simSection, { attributes: true, attributeFilter: ['class'] });
}
