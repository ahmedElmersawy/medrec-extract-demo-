() => {
  const W = innerWidth, out = {sideways: document.documentElement.scrollWidth > W + 1, off: [], cut: [], small: [], targets: []};
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el) || el.closest('.sr-only')) continue;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!el.closest('[data-scroll-x]') && (r.right > W + 1 || r.left < -1) && own) out.off.push(el.textContent.trim().slice(0, 40));
    if (own && parseFloat(cs.fontSize) < 13 * (parseFloat(getComputedStyle(document.documentElement).fontSize) / 16) - 0.01) out.small.push(el.textContent.trim().slice(0, 30) + ' ' + cs.fontSize);
    if (own && (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis') && (el.scrollWidth > el.clientWidth + 1)) out.cut.push(el.textContent.trim().slice(0, 40));
  }
  for (const el of document.querySelectorAll('button, a, input, [role=tab]')) {
    if (!vis(el)) continue; const r = el.getBoundingClientRect();
    if (r.height < 47.5 || r.width < 47.5) out.targets.push((el.getAttribute('aria-label') || el.textContent.trim()).slice(0, 30) + ` ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  out.text = document.body.innerText;
  return out;
}