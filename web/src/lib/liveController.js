// Bộ điều phối Live AR (thuần logic, không DOM): theo dõi liên tục + OCR bất đồng bộ + bù trễ.
//
// Nguyên tắc:
// - Một chuỗi theo dõi duy nhất chạy trên mọi khung. C_t là biến đổi từ khung gốc của chuỗi tới khung t.
// - Khi gửi khung a đi OCR (tối đa MỘT yêu cầu đang bay), ta lưu C_a. Khi kết quả về lúc khung b,
//   polygon được đưa về khung b bằng C_b ∘ C_a⁻¹ — đây là bù trễ (stale-response compensation).
// - Mất theo dõi: khởi động lại chuỗi từ khung hiện tại, xóa các track cũ, bỏ kết quả đang bay
//   (không còn khớp hệ tọa độ), và yêu cầu OCR ngay (tái bắt).
// - Temporal fusion: các box của mỗi lần OCR được ghép với track cũ theo IoU (cùng hệ tọa độ khung
//   hiện tại); mỗi track giữ bỏ phiếu theo văn bản, hiển thị văn bản có số phiếu cao nhất.

import { IDENTITY, applyPoly, compose, invert, LiveTracker } from './tracker.js'

export function bboxOf(points) {
  const xs = points.map((p) => p[0])
  const ys = points.map((p) => p[1])
  return { x0: Math.min(...xs), y0: Math.min(...ys), x1: Math.max(...xs), y1: Math.max(...ys) }
}

export function bboxIou(a, b) {
  const ix = Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0))
  const iy = Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0))
  const inter = ix * iy
  const areaA = (a.x1 - a.x0) * (a.y1 - a.y0)
  const areaB = (b.x1 - b.x0) * (b.y1 - b.y0)
  const union = areaA + areaB - inter
  return union > 0 ? inter / union : 0
}

export class LiveController {
  constructor({ keyframeIntervalMs = 2000, historySize = 300, matchIou = 0.3, maxMissedResults = 3, tracker = {}, compensate = true } = {}) {
    this.opts = { keyframeIntervalMs, historySize, matchIou, maxMissedResults, tracker, compensate }
    this.reset()
  }

  reset() {
    this.tracker = new LiveTracker(this.opts.tracker)
    this.started = false
    this.frameNo = 0
    this.C = { ...IDENTITY }
    this.hist = new Map()       // frameNo -> C_frameNo, trong chuỗi hiện tại
    this.tracks = []            // {id, points, frameNo, votes: Map, text, phien_am, missed}
    this.inflight = null        // {id, frameNo, sentAt}
    this.seq = 0
    this.trackSeq = 0
    this.lastSendAt = -Infinity
    this.needReacquire = true
    this.stats = {
      lost: 0, reacquired: 0, requests: 0, accepted: 0, discarded: 0,
      latencyMs: [], staleFrames: [], ious: [], lastReason: null,
    }
  }

  _restartChain(gray, w, h) {
    this.tracker = new LiveTracker(this.opts.tracker)
    const st = this.tracker.start(gray, w, h)
    this.started = st.ok
    this.C = { ...IDENTITY }
    this.hist = new Map([[this.frameNo, this.C]])
    this.tracks = []
    this.inflight = null       // yêu cầu đang bay thuộc chuỗi cũ: không còn dùng được
    return st.ok
  }

  // Gọi mỗi khung camera (đã thu xuống kích thước theo dõi). Trả về trạng thái và có cần gửi OCR không.
  step(gray, w, h, now) {
    this.frameNo++
    let lostNow = false
    if (!this.started) {
      this._restartChain(gray, w, h)
      if (!this.started) lostNow = true
    } else {
      const r = this.tracker.update(gray, w, h)
      if (r.lost) {
        lostNow = true
        this.stats.lost++
        this.stats.lastReason = r.reason
        this._restartChain(gray, w, h)
        this.needReacquire = true
      } else {
        this.C = r.T
        this.hist.set(this.frameNo, this.C)
        this._prune()
      }
    }
    const requestKeyframe = this.started && !this.inflight
      && (this.needReacquire || now - this.lastSendAt >= this.opts.keyframeIntervalMs)
    const state = lostNow || !this.started ? 'lost' : this.inflight ? 'tracking_pending' : 'tracking'
    return {
      state,
      requestKeyframe,
      overlay: this.overlay(),
      frameNo: this.frameNo,
    }
  }

  // Lớp phủ hiện tại: mỗi track được đưa về khung hiện tại.
  overlay() {
    if (!this.started) return []
    // Track thiếu khung neo trong lịch sử không được vẽ (tránh tọa độ cũ tuyệt đối bị coi là hiện tại).
    return this.tracks.filter((t) => this.hist.has(t.frameNo)).map((t) => {
      const T = compose(this.C, invert(this.hist.get(t.frameNo)))
      return { id: t.id, points: applyPoly(T, t.points), text: t.text, phien_am: t.phien_am, votes: t.votes.get(t.text) || 0 }
    })
  }

  _prune() {
    const cutoff = this.frameNo - this.opts.historySize
    for (const k of this.hist.keys()) if (k < cutoff) this.hist.delete(k)
    // Track neo ở khung đã bị cắt khỏi lịch sử không còn bù được: gỡ bỏ.
    this.tracks = this.tracks.filter((t) => t.frameNo >= cutoff)
  }

  // Gọi ngay trước khi gửi khung hiện tại đi OCR. Trả về id yêu cầu.
  beginRequest(now) {
    const id = ++this.seq
    this.inflight = { id, frameNo: this.frameNo, sentAt: now }
    this.lastSendAt = now
    this.needReacquire = false
    this.stats.requests++
    return id
  }

  // Nhận kết quả OCR. boxes: [{points, text, phien_am}] theo hệ tọa độ ảnh đã gửi.
  onResult(id, boxes, now) {
    if (!this.inflight || this.inflight.id !== id) {
      this.stats.discarded++
      return { accepted: false, reason: 'superseded' }
    }
    const { frameNo: a, sentAt } = this.inflight
    this.inflight = null
    const Ca = this.hist.get(a)
    if (!Ca) {
      this.stats.discarded++
      this.stats.lastReason = 'chain_reset'
      this.needReacquire = true
      return { accepted: false, reason: 'chain_reset' }
    }
    const Cnow = this.C
    // compensate=false chỉ dùng làm đối chứng ablation (kết quả coi như thuộc khung hiện tại)
    const toNow = this.opts.compensate ? compose(Cnow, invert(Ca)) : { ...IDENTITY }
    const wasTracking = this.tracks.length > 0
    const detections = boxes.map((b) => ({ ...b, points: applyPoly(toNow, b.points) }))

    // Ghép với track cũ (đều đang ở hệ tọa độ khung hiện tại sau khi áp dụng biến đổi hiển thị).
    const current = this.tracks.map((t) => {
      const Ct = this.hist.get(t.frameNo)
      return { t, pts: Ct ? applyPoly(compose(Cnow, invert(Ct)), t.points) : null }
    })
    const used = new Set()
    const matched = []
    const created = []
    for (const d of detections) {
      const db = bboxOf(d.points)
      let best = -1
      let bestIou = 0
      current.forEach((c, i) => {
        if (used.has(i) || !c.pts) return
        const iou = bboxIou(db, bboxOf(c.pts))
        if (iou > bestIou) { bestIou = iou; best = i }
      })
      if (best >= 0 && bestIou >= this.opts.matchIou) {
        used.add(best)
        matched.push({ i: best, iou: bestIou, d })
      } else {
        created.push(d)
      }
    }
    // Độ nhất quán tracker–detector: IoU bbox giữa track đang hiển thị và detection mới cùng hệ tọa độ.
    for (const m of matched) this.stats.ious.push(m.iou)

    for (const m of matched) {
      const tr = this.tracks[m.i]
      tr.points = m.d.points
      tr.frameNo = this.frameNo
      tr.missed = 0
      this._vote(tr, m.d)
    }
    current.forEach((c, i) => {
      if (!used.has(i)) {
        this.tracks[i].missed++
      }
    })
    this.tracks = this.tracks.filter((t) => t.missed <= this.opts.maxMissedResults)
    for (const d of created) {
      const tr = { id: ++this.trackSeq, points: d.points, frameNo: this.frameNo, votes: new Map(), text: '', phien_am: '', missed: 0 }
      this._vote(tr, d)
      this.tracks.push(tr)
    }

    const latency = now - sentAt
    const stale = this.frameNo - a
    this.stats.accepted++
    this.stats.latencyMs.push(latency)
    this.stats.staleFrames.push(stale)
    if (!wasTracking) this.stats.reacquired++
    return { accepted: true, latencyMs: latency, staleFrames: stale, matched: matched.length, created: created.length }
  }

  // Yêu cầu OCR thất bại (mạng, HTTP lỗi): giải phóng slot đang bay để thử lại ở chu kỳ sau.
  onFailure(id) {
    if (!this.inflight || this.inflight.id !== id) return { accepted: false, reason: 'superseded' }
    this.inflight = null
    this.stats.discarded++
    this.stats.lastReason = 'request_failed'
    return { accepted: false, reason: 'request_failed' }
  }

  _vote(tr, d) {
    tr.votes.set(d.text, (tr.votes.get(d.text) || 0) + 1)
    let best = null
    let bestN = -1
    for (const [txt, n] of tr.votes) if (n > bestN) { bestN = n; best = txt }
    tr.text = best
    tr.phien_am = d.phien_am || ''
  }

  // Trung bình IoU tracker–detector trên các lần ghép (dùng để báo cáo độ nhất quán, không phải độ chính xác).
  trackingDetectorIou() {
    const v = this.stats.ious
    return v.length ? v.reduce((s, x) => s + x, 0) / v.length : null
  }
}
