// The sound line on the recording screen: a thin zigzag whose peaks are the microphone's real loudness, moment by
// moment. Silence is a flat line; speech gives sharp peaks. It scrolls from right to left and fades at the left edge.
// Paused: it stops and dims (nothing is being recorded). Reduce Motion: no scrolling; the zigzag still rises and
// falls with the sound, a few times a second. Drawn in the text colour of where it sits (currentColor).
import { useEffect, useRef } from 'react'
import { cx } from './ui'

const STEP = 4          // px between peaks
const PER_SEC = 30      // new peaks a second (scrolls STEP * PER_SEC px a second)
const FLOOR_DB = -58    // quieter than this is a flat line
const TOP_DB = -4       // this loud or more reaches the top
const CURVE = 1.6       // above 1: louder moments stand out more from the rest

/** Loudness of one stretch of samples, 0 to 1, on a decibel scale (as the ear hears it). */
function loudness(buf: Float32Array): number {
  let peak = 0, sum = 0
  for (let i = 0; i < buf.length; i++) { const v = Math.abs(buf[i]); if (v > peak) peak = v; sum += buf[i] * buf[i] }
  const rms = Math.sqrt(sum / buf.length)
  const db = 20 * Math.log10(Math.max(1e-6, 0.6 * peak + 0.4 * rms))
  return Math.min(1, Math.max(0, (db - FLOOR_DB) / (TOP_DB - FLOOR_DB))) ** CURVE
}

export function Waveform({ ctx, stream, active, className }: { ctx: AudioContext | null; stream: MediaStream | null; active: boolean; className?: string }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const activeRef = useRef(active)
  useEffect(() => { activeRef.current = active }, [active])

  useEffect(() => {
    const cv = canvas.current
    if (!cv) return
    const g = cv.getContext('2d')
    if (!g) return
    const still = matchMedia('(prefers-reduced-motion: reduce)')
    let analyser: AnalyserNode | null = null, source: MediaStreamAudioSourceNode | null = null
    if (ctx && stream) {
      source = ctx.createMediaStreamSource(stream)
      analyser = ctx.createAnalyser()
      analyser.fftSize = 1024
      analyser.smoothingTimeConstant = 0
      source.connect(analyser) // not to the speakers: nothing is played back
      void ctx.resume().catch(() => undefined)
    }
    const buf = new Float32Array(analyser?.fftSize ?? 1024)
    let w = 0, h = 0, dpr = 1
    const size = () => {
      dpr = Math.min(3, window.devicePixelRatio || 1)
      const r = cv.getBoundingClientRect(); w = r.width; h = r.height
      cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr)
    }
    size()
    const ro = new ResizeObserver(size); ro.observe(cv)

    let levels: number[] = []       // newest last
    let level = 0                   // smoothed loudness
    let last = performance.now(), carry = 0, lastStill = 0, raf = 0

    const read = () => {
      if (!analyser) return 0
      analyser.getFloatTimeDomainData(buf)
      const v = loudness(buf)
      level = v > level ? v : level * 0.55 + v * 0.45 // quick to rise, a little slower to fall
      return level
    }

    const draw = (offset: number, pts: number[]) => {
      g.setTransform(dpr, 0, 0, dpr, 0, 0)
      g.clearRect(0, 0, w, h)
      const mid = h / 2, amp = mid - 1.5
      g.strokeStyle = getComputedStyle(cv).color
      g.lineWidth = 1.5; g.lineJoin = 'miter'; g.miterLimit = 8; g.lineCap = 'round'
      g.beginPath()
      const n = pts.length
      for (let i = 0; i < n; i++) {
        const x = w - (n - 1 - i) * STEP - offset
        // Alternate up and down around the middle: a symmetrical zigzag, each peak as tall as that moment was loud.
        const y = mid + (i % 2 ? -1 : 1) * Math.max(0.6, pts[i] * amp)
        if (i === 0) g.moveTo(x, y); else g.lineTo(x, y)
      }
      g.stroke()
      // Fade the oldest sound out at the left edge.
      g.globalCompositeOperation = 'destination-out'
      const fade = g.createLinearGradient(0, 0, w * 0.22, 0)
      fade.addColorStop(0, 'rgba(0,0,0,1)'); fade.addColorStop(1, 'rgba(0,0,0,0)')
      g.fillStyle = fade; g.fillRect(0, 0, w * 0.22, h)
      g.globalCompositeOperation = 'source-over'
    }

    const frame = (now: number) => {
      raf = requestAnimationFrame(frame)
      const dt = Math.min(0.1, (now - last) / 1000); last = now
      const cap = Math.ceil(w / STEP) + 2
      if (still.matches) {
        // No scrolling: the same real sound, collected as usual but redrawn only four times a second.
        if (activeRef.current) {
          carry += dt * PER_SEC
          while (carry >= 1) { carry -= 1; levels.push(read()) }
          if (levels.length > cap) levels = levels.slice(-cap)
        }
        if (now - lastStill < 250) return
        lastStill = now
        draw(0, levels.length ? levels : [0, 0])
        return
      }
      if (activeRef.current) {
        carry += dt * PER_SEC
        while (carry >= 1) { carry -= 1; levels.push(read()) }
        if (levels.length > cap) levels = levels.slice(-cap)
      }
      draw(activeRef.current ? carry * STEP : 0, levels.length ? levels : [0, 0])
    }
    raf = requestAnimationFrame(frame)
    return () => { cancelAnimationFrame(raf); ro.disconnect(); source?.disconnect(); analyser?.disconnect() }
  }, [ctx, stream])

  return <canvas ref={canvas} aria-hidden className={cx('block h-12 w-full transition-opacity duration-300', active ? 'opacity-90' : 'opacity-40', className)} />
}
