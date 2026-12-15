// Đánh giá theo dõi Live AR trên chuỗi tổng hợp từ ảnh thật (ground truth biến đổi là chính xác).
//
//   node scripts/eval_tracking.mjs            (chạy từ thư mục web/)
//
// Đối chiếu ba biến thể trên cùng chuỗi và cùng lịch OCR (độ trễ bộ phát hiện cố định):
//   snapshot_static : kết quả giữ nguyên tại vị trí khung gửi (baseline không theo dõi)
//   live_no_comp    : theo dõi, nhưng KHÔNG bù trễ (đối chứng ablation)
//   live_full       : theo dõi + bù trễ (cấu hình đưa vào ứng dụng)
// Bộ phát hiện giả lập hoàn hảo (chỉ tách ảnh hưởng của theo dõi) hoặc có nhiễu góc ±σ px.
// Kết quả là SYNTHETIC: chỉ kiểm tra thuật toán trên chuyển động đã biết, không phải hiện trường.

import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { applyPoly, invert, IDENTITY } from '../src/lib/tracker.js'
import { LiveController, bboxOf, bboxIou } from '../src/lib/liveController.js'
import { warpFrame, texture } from '../src/lib/synthetic.js'

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '../..')
const TRK = resolve(ROOT, 'results/tracking')
const cfg = JSON.parse(readFileSync(resolve(TRK, 'config.json'), 'utf-8'))
const meta = JSON.parse(readFileSync(resolve(TRK, '_cache/ct004_gray.json'), 'utf-8'))
const buf = readFileSync(resolve(TRK, '_cache/ct004_gray.u8'))
const TEX = Float32Array.from(buf)
const TW = meta.w, TH = meta.h
const [W, H] = cfg.frame_size
const N = cfg.frames
const L = cfg.detector_latency_frames
const EVERY = cfg.keyframe_every
const [lossA, lossB] = cfg.loss_segment
const RECT = cfg.reference_rect_texture_px

function M(t) {
  const ang = cfg.motion.angle_rad_amp * Math.sin((2 * Math.PI * t) / cfg.motion.angle_period)
  const s = 1 + cfg.motion.scale_amp * Math.sin((2 * Math.PI * t) / cfg.motion.scale_period)
  return {
    a: s * Math.cos(ang),
    b: s * Math.sin(ang),
    tx: cfg.motion.tx[0] + cfg.motion.tx[1] * Math.sin((2 * Math.PI * t) / cfg.motion.tx[2]),
    ty: cfg.motion.ty[0] + cfg.motion.ty[1] * Math.sin((2 * Math.PI * t) / cfg.motion.ty[2]),
  }
}

// Ground truth đa giác (tọa độ khung t) = M_t^{-1}(hình chữ nhật tham chiếu trên ảnh)
const gt = (t) => applyPoly(invert(M(t)), RECT)
const inLoss = (t) => t >= lossA && t <= lossB

// Khung: ảnh thật theo chuyển động; trong đoạn mất theo dõi là nhiễu nhấp nháy (khung không liên quan).
function frameAt(t) {
  if (inLoss(t)) return texture(W, H, 1000 + t)
  return warpFrame(TEX, TW, TH, M(t), W, H)
}

// Nhiễu góc tất định cho bộ phát hiện.
function noisy(poly, sigma, seed) {
  if (sigma === 0) return poly
  let s = seed >>> 0
  const r = () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296 - 0.5) * 2
  return poly.map(([x, y]) => [x + sigma * r(), y + sigma * r()])
}

// Bộ phát hiện giả lập: trả về chữ (ground truth) tại khung khóa; trong đoạn mất không có chữ.
const TRUTH = '源思河饮'
const WRONG = '源思可饮'
// textNoise > 0: một phần lần OCR trả sai chữ (tất định theo khung), dùng cho thí nghiệm hợp nhất.
function detect(t, sigma, textNoise = 0) {
  if (inLoss(t)) return []
  const corrupt = textNoise > 0 && ((t * 2654435761) >>> 0) % 1000 < textNoise * 1000
  return [{ points: noisy(gt(t), sigma, 7919 * (t + 1)), text: corrupt ? WRONG : TRUTH, phien_am: 'nguồn' }]
}

function metrics(samples) {
  // samples: [{t, shown: poly|null}] ; đánh giá trên khung có kết quả và trên toàn bộ khung
  const shownFrames = samples.filter((s) => s.shown)
  const errs = shownFrames.map((s) => {
    const g = gt(s.t)
    const c1 = avg(s.shown), c2 = avg(g)
    return Math.hypot(c1[0] - c2[0], c1[1] - c2[1])
  })
  const ious = samples.map((s) => (s.shown ? bboxIou(bboxOf(s.shown), bboxOf(gt(s.t))) : 0))
  const good = ious.filter((v) => v >= 0.5).length
  return {
    frames: samples.length,
    frames_with_result: shownFrames.length,
    coverage: shownFrames.length / samples.length,
    center_err_mean_px: round(mean(errs)),
    center_err_p95_px: round(percentile(errs, 0.95)),
    iou_mean: round(mean(ious)),
    frames_iou_ge_0_5: good,
    frac_iou_ge_0_5: round(good / samples.length),
  }
}

const avg = (pts) => [pts.reduce((s, p) => s + p[0], 0) / pts.length, pts.reduce((s, p) => s + p[1], 0) / pts.length]
const mean = (v) => (v.length ? v.reduce((s, x) => s + x, 0) / v.length : NaN)
const percentile = (v, p) => {
  if (!v.length) return NaN
  const s = [...v].sort((a, b) => a - b)
  return s[Math.max(0, Math.ceil(p * s.length) - 1)]
}
const round = (x) => (Number.isFinite(x) ? Math.round(x * 1000) / 1000 : null)

// Biến thể baseline: giữ nguyên kết quả đã nhận, không theo dõi.
let snapshotAcceptedAt = []
function runSnapshot(sigma) {
  const samples = []
  let shown = null
  const pending = []
  const accepted = []
  for (let t = 0; t < N; t++) {
    if (t % EVERY === 0) pending.push({ at: t + L, key: t, poly: detect(t, sigma)[0]?.points ?? null })
    for (const p of pending.filter((q) => q.at === t)) if (p.poly) { shown = p.poly; accepted.push(p.key) }
    samples.push({ t, shown })
  }
  snapshotAcceptedAt = accepted
  return samples
}

// Biến thể theo dõi (có hoặc không bù trễ), chạy qua đúng LiveController.
function runLive(sigma, compensate, textNoise = 0, staticScene = false) {
  const c = new LiveController({ keyframeIntervalMs: (EVERY * 1000) / cfg.fps, compensate })
  const samples = []
  const pending = []
  const times = []
  const acceptedAt = []
  let latestText = null
  const textShownFused = []
  const textLatest = []
  let frameTimes = []
  for (let t = 0; t < N; t++) {
    const now = (t * 1000) / cfg.fps
    const t0 = performance.now()
    const out = c.step(frameAt(t), W, H, now)
    frameTimes.push(performance.now() - t0)
    if (out.requestKeyframe) {
      const id = c.beginRequest(now)
      // khung khóa là khung vừa xử lý: frameNo = t + 1
      pending.push({ at: t + L, id, key: t })
    }
    for (const p of pending.filter((q) => q.at === t)) {
      const r = c.onResult(p.id, detect(p.key, sigma), now)
      if (r.accepted) { acceptedAt.push(p.key); latestText = detect(p.key, sigma, textNoise)[0]?.text ?? latestText }
    }
    const ov = out.overlay.length ? out.overlay[0].points : null
    samples.push({ t, shown: ov })
    if (out.overlay.length) { textShownFused.push(out.overlay[0].text === TRUTH) ; textLatest.push(latestText === TRUTH) }
    times.push(out.state)
  }
  return { samples, stats: c.stats, frameMs: frameTimes, states: times, ious: c.trackingDetectorIou(), acceptedAt, textShownFused, textLatest }
}

const results = {}
for (const sigma of cfg.detector_noise_px) {
  const key = sigma === 0 ? 'detector_exact' : `detector_noise_${sigma}px`
  const snap = runSnapshot(sigma)
  const noComp = runLive(sigma, false)
  const full = runLive(sigma, true)
  results[key] = {
    snapshot_static: metrics(snap),
    live_no_comp: { ...metrics(noComp.samples), stale_frames_mean: round(mean(noComp.stats.staleFrames)), lost_events: noComp.stats.lost },
    live_full: {
      ...metrics(full.samples),
      stale_frames_mean: round(mean(full.stats.staleFrames)),
      lost_events: full.stats.lost,
      accepted_results: full.stats.accepted,
      discarded_results: full.stats.discarded,
      tracking_detector_iou_mean: round(full.ious),
      frame_ms_mean: round(mean(full.frameMs)),
      frame_ms_p95: round(percentile(full.frameMs, 0.95)),
      frames_state: countStates(full.states),
    },
  }
}

function countStates(states) {
  const o = {}
  for (const s of states) o[s] = (o[s] || 0) + 1
  return o
}

// Số khung từ khi đoạn mất theo dõi kết thúc đến khi có KẾT QUẢ MỚI (khóa sau lossB) được hiển thị.
// Không dùng "IoU≥0,5" vì kết quả cũ có thể tình cờ còn chồng khớp.
function freshRecovery(samples, acceptedAt) {
  const key = acceptedAt.find((x) => x > lossB)
  return key === undefined ? null : key + L - lossB   // thời điểm HIỂN THỊ = khóa + độ trễ bộ phát hiện
}
const fullLoss = runLive(0, true)
const snapLoss = runSnapshot(0)
const snapAccepted = snapshotAcceptedAt
results.loss_recovery = {
  live_full_frames_to_fresh_result: freshRecovery(fullLoss.samples, fullLoss.acceptedAt),
  snapshot_static_frames_to_fresh_result: freshRecovery(snapLoss, snapAccepted),
  note: 'số khung từ khi đoạn mất theo dõi kết thúc đến khi kết quả mới được HIỂN THỊ (khung khóa + độ trễ bộ phát hiện − cuối đoạn mất); null = không có',
}

// Jitter (chỉ diễn giải khi camera đứng yên): độ lệch chuẩn dịch chuyển tâm polygon giữa khung liên tiếp,
// chuẩn hóa theo đường chéo khung. Cảnh tĩnh: ảnh cố định, không chuyển động.
const STATIC_T = 0
// Khung tĩnh + nhiễu cảm biến tất định (±3 mức xám, mô phỏng hạt sáng của camera).
function staticFrame(t) {
  const base = warpFrame(TEX, TW, TH, M(STATIC_T), W, H)
  let seed = (t + 1) * 2654435761
  for (let i = 0; i < base.length; i++) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0
    base[i] = Math.min(255, Math.max(0, base[i] + ((seed / 4294967296) * 6 - 3)))
  }
  return base
}
function runStatic() {
  const c = new LiveController({ keyframeIntervalMs: 1e9 })
  const centers = []
  c.step(staticFrame(0), W, H, 0)
  let id = c.beginRequest(0)
  for (let t = 1; t <= 200; t++) {
    const out = c.step(staticFrame(t), W, H, (t * 1000) / cfg.fps)
    if (t === L) c.onResult(id, detect(0, 0), (t * 1000) / cfg.fps)
    if (out.overlay.length) centers.push(avg(out.overlay[0].points))
  }
  const diag = Math.hypot(W, H)
  const d = []
  for (let i = 1; i < centers.length; i++) d.push(Math.hypot(centers[i][0] - centers[i - 1][0], centers[i][1] - centers[i - 1][1]) / diag)
  const m = mean(d)
  const sd = Math.sqrt(mean(d.map((x) => (x - m) ** 2)))
  return { frames_with_overlay: centers.length, step_disp_norm_mean: m, jitter_std_norm: sd, jitter_std_px: round(sd * diag), noise_gray_levels: 3, unit: 'px (đã chuyển từ chuẩn hóa theo đường chéo khung)' }
}
results.static_jitter = runStatic()

const fusedFull = runLive(0, true, 0.3)
const fusion = {
  ocr_text_corruption: 0.3,
  shown_text_accuracy_fused: round(mean(fusedFull.textShownFused.map((x) => (x ? 1 : 0)))),
  shown_text_accuracy_latest_result: round(mean(fusedFull.textLatest.map((x) => (x ? 1 : 0)))),
  frames: fusedFull.textShownFused.length,
  note: 'Tỷ lệ khung hiển thị đúng chữ (TRUTH). Hợp nhất = văn bản đa số theo track; latest = văn bản của kết quả OCR mới nhất.',
}
results.temporal_fusion = fusion

const stamp = new Date().toISOString().replace(/[:.]/g, '').slice(0, 15)
const out = {
  status: 'SYNTHETIC',
  description: 'Theo dõi trên chuỗi biến đổi đã biết từ ảnh thật (hoành phi, ct-004). Ground truth chính xác; bộ phát hiện giả lập (ground truth ± nhiễu). Không phải đánh giá hiện trường.',
  config: cfg,
  frames: N,
  latency_frames: L,
  keyframe_every: EVERY,
  results,
}
mkdirSync(TRK, { recursive: true })
writeFileSync(resolve(TRK, `eval_tracking_${stamp}.json`), JSON.stringify(out, null, 1), 'utf-8')
writeFileSync(resolve(TRK, `eval_tracking_${stamp}.md`), renderMd(out, stamp), 'utf-8')
console.log(JSON.stringify(results, null, 1))

function renderMd(o, stamp) {
  const L2 = [`# Đánh giá theo dõi Live AR (SYNTHETIC) — ${stamp}`, '',
    '> Chuỗi tổng hợp từ ảnh thật, ground truth biến đổi chính xác. Bộ phát hiện giả lập hoàn hảo hoặc có nhiễu. Đây là đánh giá thuật toán, **không** phải bằng chứng hiện trường hay camera.', '',
    `Khung: ${o.frames} · độ trễ bộ phát hiện: ${o.latency_frames} khung · chu kỳ khóa: ${o.keyframe_every} khung · tham chiếu: hình chữ nhật chú thích thủ công.`, '']
  for (const [cond, r] of Object.entries(o.results)) {
    if (['loss_recovery', 'static_jitter', 'temporal_fusion'].includes(cond)) continue
    L2.push(`## ${cond}`, '', '| biến thể | khung có kết quả | center err TB (px) | center err p95 (px) | IoU TB | khung IoU≥0,5 | ghi chú |', '|---|---|---|---|---|---|---|')
    for (const name of ['snapshot_static', 'live_no_comp', 'live_full']) {
      const m = r[name]
      const note = name === 'live_full' ? `stale TB ${m.stale_frames_mean} khung; lost ${m.lost_events}; tracker–detector IoU ${m.tracking_detector_iou_mean}` : name === 'live_no_comp' ? `stale TB ${m.stale_frames_mean}; lost ${m.lost_events}` : ''
      L2.push(`| ${name} | ${m.frames_with_result}/${m.frames} (${(m.coverage * 100).toFixed(1)}%) | ${m.center_err_mean_px} | ${m.center_err_p95_px} | ${m.iou_mean} | ${m.frames_iou_ge_0_5}/${m.frames} (${(m.frac_iou_ge_0_5 * 100).toFixed(1)}%) | ${note} |`)
    }
    const f = r.live_full
    L2.push('', `Thời gian mỗi khung (live_full, Node): TB ${f.frame_ms_mean} ms, p95 ${f.frame_ms_p95} ms. Trạng thái: ${JSON.stringify(f.frames_state)}.`, '')
  }
  const fu = o.results.temporal_fusion
  const js = o.results.static_jitter
  const lr = o.results.loss_recovery
  L2.push('## Jitter (cảnh tĩnh)', '', `- độ lệch chuẩn dịch chuyển tâm: ${js.jitter_std_px} px (${js.frames_with_overlay} khung có lớp phủ) — ${js.unit}`, '')
  L2.push('## Hợp nhất văn bản (OCR nhiễu 30%)', '', `- khung hiển thị đúng chữ, hợp nhất theo track: ${fu.shown_text_accuracy_fused} (${fu.frames} khung)`, `- khung hiển thị đúng chữ, dùng kết quả mới nhất: ${fu.shown_text_accuracy_latest_result}`, '')
  L2.push('## Mất theo dõi và tái bắt', '', `- live_full: khung đến kết quả mới = ${lr.live_full_frames_to_fresh_result}`, `- snapshot_static: khung đến kết quả mới = ${lr.snapshot_static_frames_to_fresh_result}`, `- ${lr.note}`, '')
  return L2.join('\n') + '\n'
}
