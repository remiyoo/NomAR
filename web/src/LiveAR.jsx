import { useEffect, useRef, useState } from 'react'
import { postFrame } from './lib/api.js'
import { cameraSupport, explainCameraError, startStream, stopStream } from './lib/camera.js'
import { LiveController } from './lib/liveController.js'
import { toGray } from './lib/tracker.js'
import { LiveTranslation } from './lib/liveTranslation.js'

// Live AR (thử nghiệm, P1): preview liên tục; theo dõi cục bộ trên mọi khung; OCR GPU bất đồng bộ
// theo chu kỳ (tối đa 1 yêu cầu đang bay). Đây KHÔNG phải nhận dạng thời gian thực trên mọi khung.
const TRACK_W = 640          // độ phân giải xử lý theo dõi và gửi OCR (cùng hệ tọa độ polygon)
const TRACK_FPS = 12         // tần suất chạy theo dõi (khung/giây)
const KEYFRAME_MS = 2000     // chu kỳ gửi OCR khi đang theo dõi bình thường
const JPEG_Q = 0.85
const FACING = 'environment'

export default function LiveAR({ base, huong }) {
  const videoRef = useRef(null)
  const viewRef = useRef(null)     // canvas hiển thị
  const workRef = useRef(null)     // canvas xử lý (ẩn)
  const streamRef = useRef(null)
  const rafRef = useRef(0)
  const runningRef = useRef(false)
  const ctlRef = useRef(null)
  const lastTrackRef = useRef(0)
  const busyRef = useRef(false)
  const abortRef = useRef(null)
  const latestRef = useRef({ base, huong })
  const [cam, setCam] = useState({ state: 'off', message: '' })
  const [hud, setHud] = useState({ state: 'idle', frameMs: 0, boxes: 0, keyAgeMs: null, lastLatency: null, stats: null, lastTs: 0, error: '' })
  const [translation, setTranslation] = useState({
  status: 'idle',
  })
  const translationRef = useRef(null)

  useEffect(() => {
    latestRef.current = { base, huong }
    translationRef.current?.reset()
  }, [base, huong])

  useEffect(() => () => stopAll(), [])   // rời chế độ: giải phóng camera và hủy yêu cầu

  function stopAll() {
    translationRef.current?.reset(false)
    runningRef.current = false
    cancelAnimationFrame(rafRef.current)
    abortRef.current?.abort()
    stopStream(streamRef.current)
    streamRef.current = null
    if (videoRef.current) videoRef.current.srcObject = null
  }

  async function start() {
    const support = cameraSupport({ isSecureContext: window.isSecureContext, mediaDevices: navigator.mediaDevices })
    if (!support.ok) { setCam({ state: 'error', message: support.message }); return }
    setCam({ state: 'starting', message: 'Đang mở camera…' })
    try {
      const stream = await startStream(FACING)
      streamRef.current = stream
      const v = videoRef.current
      v.srcObject = stream
      await v.play()
      ctlRef.current = new LiveController({ keyframeIntervalMs: KEYFRAME_MS })
      if (!translationRef.current) {
        translationRef.current = new LiveTranslation(setTranslation)
      }
      busyRef.current = false
      runningRef.current = true
      setCam({ state: 'live', message: stream.getVideoTracks()[0]?.label || 'camera' })
      rafRef.current = requestAnimationFrame(loop)
    } catch (err) {
      stopStream(streamRef.current)
      streamRef.current = null
      setCam({ state: 'error', message: explainCameraError(err).message })
    }
  }

  function stop() {
    stopAll()
    setTranslation({ status: 'idle' })
    setCam({ state: 'off', message: '' })
    setHud((h) => ({ ...h, state: 'idle', boxes: 0 }))
  }

  function loop(ts) {
    if (!runningRef.current) return
    rafRef.current = requestAnimationFrame(loop)
    const v = videoRef.current
    if (!v || v.readyState < 2 || !v.videoWidth) return
    const TH = Math.round((TRACK_W * v.videoHeight) / v.videoWidth)
    const work = workRef.current
    work.width = TRACK_W
    work.height = TH
    const wctx = work.getContext('2d', { willReadFrequently: true })
    wctx.drawImage(v, 0, 0, TRACK_W, TH)

    // Hiển thị: preview trực tiếp + lớp phủ theo tọa độ khung xử lý
    const view = viewRef.current
    view.width = TRACK_W
    view.height = TH
    const vctx = view.getContext('2d')
    vctx.drawImage(work, 0, 0)

    const ctl = ctlRef.current
    const minGap = 1000 / TRACK_FPS
    if (ts - lastTrackRef.current < minGap) { drawOverlay(vctx, ctl); return }
    lastTrackRef.current = ts
    const t0 = performance.now()
    const gray = toGray(wctx.getImageData(0, 0, TRACK_W, TH).data, TRACK_W, TH)
    const out = ctl.step(gray, TRACK_W, TH, ts)
    if (out.state === 'lost' || out.overlay.length === 0) {
      translationRef.current?.reset()
    }
    const frameMs = performance.now() - t0

    if (out.requestKeyframe && !busyRef.current) sendKeyframe(work, ctl, ts)

    drawOverlay(vctx, ctl)
    const lastSend = ctl.lastSendAt
    setHud((h) => ({
      ...h,
      state: out.state === 'lost' ? 'mất theo dõi – đang nhận dạng lại' : busyRef.current ? 'đang theo dõi · OCR đang chạy' : 'đang theo dõi',
      lastTs: ts,
      frameMs: Math.round(frameMs * 10) / 10,
      boxes: out.overlay.length,
      keyAgeMs: lastSend > -Infinity ? Math.round(ts - lastSend) : null,
      stats: { requests: ctl.stats.requests, accepted: ctl.stats.accepted, discarded: ctl.stats.discarded, lost: ctl.stats.lost, reacquired: ctl.stats.reacquired },
    }))
  }

  async function sendKeyframe(work, ctl, now) {
    busyRef.current = true

    const id = ctl.beginRequest(now)
    const cfg = latestRef.current
    const ac = new AbortController()

    abortRef.current = ac

    try {
      const blob = await new Promise((res) =>
        work.toBlob(res, 'image/jpeg', JPEG_Q)
      )

      if (!runningRef.current || ctlRef.current !== ctl) {
        return
      }

      const { data, timings } = await postFrame({
        base: cfg.base,
        huong: cfg.huong,
        blob,
        signal: ac.signal,
      })

      if (!runningRef.current || ctlRef.current !== ctl) {
        return
      }

      if (cfg !== latestRef.current) {
        ctl.onFailure(id)
        return
      }

      const r = ctl.onResult(
        id,
        data.boxes,
        performance.now()
      )

      if (r.accepted && !data.mock && data.boxes.length) {
        translationRef.current?.observe(
          cfg.base,
          data.text
        )
      } else {
        translationRef.current?.reset()
      }

      setHud((h) => ({
        ...h,
        lastLatency: timings.request_total_ms,
        error: '',
      }))

      return r
    } catch (err) {
      ctl.onFailure(id)

      if (runningRef.current && ctlRef.current === ctl) {
        translationRef.current?.reset()

        setHud((h) => ({
          ...h,
          error: err.userMessage || String(err),
        }))
      }
    } finally {
      if (abortRef.current === ac) {
        busyRef.current = false
        abortRef.current = null
      }
    }
  }

  function drawOverlay(ctx, ctl) {
    const view = viewRef.current
    const scale = view.width / TRACK_W
    for (const b of ctl.overlay()) {
      ctx.beginPath()
      b.points.forEach(([x, y], i) => (i ? ctx.lineTo(x * scale, y * scale) : ctx.moveTo(x * scale, y * scale)))
      ctx.closePath()
      ctx.strokeStyle = '#e11d48'
      ctx.lineWidth = 2
      ctx.stroke()
      const label = `${b.text}${b.phien_am ? ' – ' + b.phien_am : ''}`
      const [x0, y0] = b.points[0]
      ctx.font = '16px "Noto Serif CJK SC","Songti SC",serif'
      const w = ctx.measureText(label).width + 8
      ctx.fillStyle = 'rgba(0,0,0,0.7)'
      ctx.fillRect(x0 * scale, Math.max(0, y0 * scale - 22), w, 20)
      ctx.fillStyle = '#fff'
      ctx.fillText(label, x0 * scale + 4, Math.max(14, y0 * scale - 7))
    }
  }

  return (
    <div className="live">
      <p className="hint">Live AR (thử nghiệm): theo dõi chuyển động cục bộ giữa các lần nhận dạng. Overlay bám chữ trong lúc camera chạy; kết quả OCR được bù theo chuyển động từ khung đã gửi. Đây là theo dõi cục bộ, không phải nhận dạng trên mọi khung.</p>
      <div className="row wrap">
        {cam.state !== 'live'
          ? <button onClick={start} disabled={cam.state === 'starting'} data-testid="live-on">Bật Live AR</button>
          : <button onClick={stop} data-testid="live-off">Tắt Live AR</button>}
        <span data-testid="live-state">Trạng thái: <b>{cam.state === 'live' ? hud.state : cam.state === 'starting' ? 'đang mở camera' : cam.state === 'error' ? 'lỗi camera' : 'tắt'}</b></span>
      </div>
      {cam.message && <p className="status">Camera: {cam.message}</p>}
      {hud.error && <p className="error" role="alert" data-testid="live-error">❌ {hud.error}</p>}
      <div className="stagewrap">
        <video ref={videoRef} playsInline muted autoPlay className="hidden" />
        <canvas ref={viewRef} className="preview live-canvas" data-testid="live-canvas" />
        <canvas ref={workRef} className="hidden" />
      </div>
      {cam.state === 'live' && (
        <section className="translation-panel">
          <h3>Dịch nghĩa trực tiếp</h3>

          {translation.status === 'idle' && (
            <p>Đang chờ văn bản…</p>
          )}

          {translation.status === 'waiting' && (
            <p>Đang xác nhận văn bản ổn định…</p>
          )}

          {translation.status === 'loading' && (
            <p className="busy">Đang dịch…</p>
          )}

          {translation.status === 'error' && (
            <p className="error">{translation.error}</p>
          )}

          {translation.status === 'done' && (
            <>
              <p className="meta">
                Nguyên văn: {translation.result.source}
              </p>

              <p className="translation-text">
                {translation.result.translation}
              </p>

              <p className="meta">
                {translation.cached
                  ? 'Kết quả từ cache'
                  : `Suy luận: ${translation.result.latency_ms} ms`}
              </p>

              {translation.result.truncated && (
                <p className="warn">
                  Bản dịch có thể chưa đầy đủ.
                </p>
              )}

              <p className="meta">
                Bản dịch tự động dựa trên kết quả OCR.
              </p>
            </>
          )}
        </section>
      )}
      <p className="meta" data-testid="live-hud">
        Số khung được ghi nhận: {hud.boxes} · khoảng cách từ khóa OCR gần nhất: {hud.keyAgeMs ?? '—'} ms ·
        thời gian theo dõi mỗi khung: {hud.frameMs} ms · độ trễ OCR gần nhất (client): {hud.lastLatency ?? '—'} ms
      </p>
      {hud.stats && (
        <p className="meta" data-testid="live-stats">
          Đã gửi: {hud.stats.requests} · nhận hợp lệ: {hud.stats.accepted} · bỏ: {hud.stats.discarded} ·
          mất theo dõi: {hud.stats.lost} · tái bắt: {hud.stats.reacquired}
        </p>
      )}
    </div>
  )
}
