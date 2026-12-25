// On a computer, show the app inside a phone frame (an iframe the size of an iPhone screen).
// On a phone, or with ?frame=0, the app opens normally. ?frame=1 forces the frame.
const NAME = 'medora-phone'
const W = 390, H = 844, BEZEL = 12

export function inPhoneFrame() {
  return window.name === NAME && window.self !== window.top
}

export function wantPhoneFrame() {
  if (window.self !== window.top) return false
  const f = new URLSearchParams(location.search).get('frame')
  if (f === '0') return false
  if (f === '1') return true
  return matchMedia('(min-width: 700px) and (hover: hover) and (pointer: fine)').matches
}

const icons = `
<svg width="18" height="12" viewBox="0 0 18 12" aria-hidden="true"><rect x="0" y="8" width="3" height="4" rx="1"/><rect x="5" y="5.5" width="3" height="6.5" rx="1"/><rect x="10" y="3" width="3" height="9" rx="1"/><rect x="15" y="0" width="3" height="12" rx="1"/></svg>
<svg width="16" height="12" viewBox="0 0 16 12" aria-hidden="true"><path d="M8 2.2c2.3 0 4.4.9 6 2.4l1.2-1.3A10.4 10.4 0 0 0 8 .4C5.2.4 2.6 1.5.8 3.3L2 4.6a8.6 8.6 0 0 1 6-2.4Zm0 3.6c1.3 0 2.5.5 3.4 1.4l1.2-1.3A6.6 6.6 0 0 0 8 4c-1.8 0-3.4.7-4.6 1.9l1.2 1.3c.9-.9 2.1-1.4 3.4-1.4Zm0 3.5c-.6 0-1.1.2-1.5.6L8 11.6l1.5-1.7c-.4-.4-.9-.6-1.5-.6Z"/></svg>
<svg width="27" height="13" viewBox="0 0 27 13" aria-hidden="true"><rect x=".5" y=".5" width="23" height="12" rx="3.5" fill="none" stroke="currentColor" opacity=".45"/><rect x="2" y="2" width="20" height="9" rx="2"/><path d="M25 4.5v4c.8-.3 1.3-1.1 1.3-2s-.5-1.7-1.3-2Z" opacity=".5"/></svg>`

export function showPhoneFrame(root: HTMLElement) {
  const q = new URLSearchParams(location.search)
  q.delete('frame')
  const src = location.pathname + (q.toString() ? `?${q}` : '') + location.hash
  const plain = new URLSearchParams(location.search); plain.set('frame', '0')

  const style = document.createElement('style')
  style.textContent = `
    html, body { height: 100%; margin: 0; background: #E6EDEC; overflow: hidden; }
    .pf-wrap { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 14px; font-family: 'Inter Variable', system-ui, sans-serif; }
    .pf-phone { width: ${W + BEZEL * 2}px; height: ${H + BEZEL * 2}px; padding: ${BEZEL}px; box-sizing: border-box; border-radius: 62px; background: #18211F;
      box-shadow: 0 0 0 2px #2C3634, 0 30px 70px rgba(18,60,70,.28); transform-origin: center; flex: none; }
    .pf-screen { position: relative; width: ${W}px; height: ${H}px; border-radius: 50px; overflow: hidden; background: #F7FAFA; }
    .pf-screen iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; display: block; }
    .pf-status { position: absolute; inset: 0 0 auto 0; height: 50px; z-index: 2; pointer-events: none; display: flex; align-items: center; justify-content: space-between;
      padding: 4px 30px 0 44px; box-sizing: border-box; color: #123C46; fill: currentColor; font-weight: 600; font-size: 17px; letter-spacing: -.2px; }
    .pf-status span:last-child { display: flex; gap: 6px; align-items: center; }
    .pf-island { position: absolute; top: 11px; left: 50%; transform: translateX(-50%); width: 122px; height: 35px; border-radius: 20px; background: #0A0F0E; z-index: 3; pointer-events: none; }
    .pf-home { position: absolute; bottom: 8px; left: 50%; transform: translateX(-50%); width: 134px; height: 5px; border-radius: 3px; background: #123C46; z-index: 3; pointer-events: none; }
    .pf-plain { color: #466167; font-size: 14px; text-decoration: underline; text-underline-offset: 3px; flex: none; }
    .pf-plain:hover { color: #123C46; }
    html[data-app-theme="dark"], html[data-app-theme="dark"] body { background: #141416; }
    html[data-app-theme="dark"] .pf-screen { background: #2C2C2E; }
    html[data-app-theme="dark"] .pf-status { color: #FFFFFF; }
    html[data-app-theme="dark"] .pf-home { background: #F2F2F7; }
    html[data-app-theme="dark"] .pf-plain { color: #AEAEB2; }
    html[data-app-theme="dark"] .pf-plain:hover { color: #FFFFFF; }`
  document.head.appendChild(style)

  root.innerHTML = `
    <div class="pf-wrap">
      <div class="pf-phone">
        <div class="pf-screen">
          <div class="pf-status"><span>9:41</span><span>${icons}</span></div>
          <div class="pf-island"></div>
          <iframe name="${NAME}" title="Medora" src="${src}" allow="camera; microphone; clipboard-read; clipboard-write; web-share; screen-wake-lock; publickey-credentials-get *; publickey-credentials-create *"></iframe>
          <div class="pf-home"></div>
        </div>
      </div>
      <a class="pf-plain" href="?${plain}">Open without the phone frame</a>
    </div>`

  const phone = root.querySelector<HTMLElement>('.pf-phone')!
  const fit = () => {
    const s = Math.min(1, (innerHeight - 70) / (H + BEZEL * 2), (innerWidth - 32) / (W + BEZEL * 2))
    phone.style.transform = `scale(${s})`
    phone.style.margin = `${((H + BEZEL * 2) * (s - 1)) / 2}px 0`
  }
  fit(); addEventListener('resize', fit)
  document.title = 'Medora'
}
