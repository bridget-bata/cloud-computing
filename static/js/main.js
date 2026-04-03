document.addEventListener('DOMContentLoaded', function () {

  /* ── Auto-dismiss flash messages (4s) ──────────────────────── */
  document.querySelectorAll('.flash').forEach(function (el) {
    setTimeout(function () {
      el.style.transition = 'opacity .4s ease, transform .4s ease';
      el.style.opacity = '0'; el.style.transform = 'translateY(-8px)';
      setTimeout(() => el.remove(), 400);
    }, 4000);
  });

  /* ── Animate todo cards on load ─────────────────────────────── */
  document.querySelectorAll('.todo-card').forEach(function (card, i) {
    card.style.opacity = '0'; card.style.transform = 'translateY(14px)';
    setTimeout(function () {
      card.style.transition = 'opacity .3s ease, transform .3s ease, border-color .2s, box-shadow .2s, transform .2s';
      card.style.opacity = '1'; card.style.transform = 'translateY(0)';
    }, 50 * i);
  });

  /* ── Animate stat numbers ────────────────────────────────────── */
  document.querySelectorAll('.stat-n').forEach(function (el) {
    const target = parseInt(el.textContent, 10);
    if (isNaN(target) || target === 0) return;
    let cur = 0;
    const step = Math.max(1, Math.ceil(target / 18));
    const t = setInterval(function () {
      cur = Math.min(cur + step, target);
      el.textContent = cur;
      if (cur >= target) clearInterval(t);
    }, 35);
  });

  /* ── Animate progress bar ────────────────────────────────────── */
  const fill = document.querySelector('.prog-fill');
  if (fill) {
    const w = fill.style.width;
    fill.style.width = '0';
    setTimeout(() => fill.style.width = w, 250);
  }

  /* ── Keyboard shortcut: N → new todo ────────────────────────── */
  document.addEventListener('keydown', function (e) {
    if (e.key === 'n' && !['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName) && !e.ctrlKey && !e.metaKey) {
      window.location.href = '/new';
    }
  });

  /* ── Date input: warn if overdue ─────────────────────────────── */
  const due = document.getElementById('due_date');
  if (due) {
    const today = new Date().toISOString().split('T')[0];
    if (!due.value) due.min = today;
    due.addEventListener('change', function () {
      const past = this.value && this.value < today;
      this.style.borderColor = past ? 'rgba(239,68,68,.5)' : '';
      this.style.color       = past ? '#f87171' : '';
    });
  }

  /* ── Sidebar stat cards: hover glow ─────────────────────────── */
  document.querySelectorAll('.stat').forEach(function (el) {
    el.style.opacity = '0'; el.style.transform = 'scale(.92)';
    setTimeout(function () {
      el.style.transition = 'opacity .4s ease, transform .4s ease, border-color .2s, box-shadow .2s, transform .2s';
      el.style.opacity = '1'; el.style.transform = 'scale(1)';
    }, 120);
  });
});