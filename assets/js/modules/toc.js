// Aktuellen Abschnitt im Inhaltsverzeichnis markieren.
export function initToc() {
  const toc = document.querySelector('[data-toc]');
  if (!toc || !('IntersectionObserver' in window)) return;
  const links = [...toc.querySelectorAll('a[href^="#"]')];
  const byId = new Map(links.map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
  const headings = [...byId.keys()].map((id) => document.getElementById(id)).filter(Boolean);
  const visible = new Set();
  const list = toc.querySelector('ol');
  // Zeigt per weichem Auslauf, dass oben oder unten noch Kapitel folgen
  const fade = () => {
    list.classList.toggle('more-above', list.scrollTop > 2);
    list.classList.toggle('more-below', list.scrollHeight - list.clientHeight - list.scrollTop > 2);
  };
  list.addEventListener('scroll', fade, { passive: true });
  window.addEventListener('resize', fade);
  document.fonts?.ready.then(fade); // die Schrift kann die Höhe noch ändern
  fade();
  const update = () => {
    const current = headings.find((h) => visible.has(h)) ||
      [...headings].reverse().find((h) => h.getBoundingClientRect().top < 120);
    links.forEach((a) => a.removeAttribute('aria-current'));
    const link = current && byId.get(current.id);
    if (!link) return;
    link.setAttribute('aria-current', 'true');
    // Lange Verzeichnisse scrollen in sich: aktuelles Kapitel sichtbar halten (ohne die Seite zu bewegen)
    const box = list.getBoundingClientRect(), r = link.getBoundingClientRect();
    if (r.top < box.top + 48 || r.bottom > box.bottom - 48) list.scrollTop += r.top - box.top - box.height / 2;
  };
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => (e.isIntersecting ? visible.add(e.target) : visible.delete(e.target)));
    update();
  }, { rootMargin: '-80px 0px -60% 0px' });
  headings.forEach((h) => io.observe(h));
}
