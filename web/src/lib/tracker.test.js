import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  IDENTITY, applyT, compose, invert, buildPyramid, pickFeatures, trackPoints, fitSimilarity, LiveTracker, toGray,
} from './tracker.js'
import { texture, warpFrame, motion } from './synthetic.js'


const TW = 480, TH = 360, W = 320, H = 240
const TEX = texture(TW, TH)

test('compose / invert / apply khớp nhau', () => {
  const T1 = { a: 0.9, b: 0.2, tx: 5, ty: -3 }
  const T2 = { a: 1.1, b: -0.1, tx: -2, ty: 7 }
  const p = [13, 21]
  const seq = applyT(T2, ...applyT(T1, ...p))
  const c = applyT(compose(T2, T1), ...p)
  assert.ok(Math.abs(seq[0] - c[0]) < 1e-9 && Math.abs(seq[1] - c[1]) < 1e-9)
  const back = applyT(invert(T1), ...applyT(T1, ...p))
  assert.ok(Math.abs(back[0] - p[0]) < 1e-9 && Math.abs(back[1] - p[1]) < 1e-9)
  const id = compose(IDENTITY, IDENTITY)
  assert.deepEqual(id, IDENTITY)
})

test('pickFeatures: tìm được điểm trên kết cấu và không vượt limit', () => {
  const g = warpFrame(TEX, TW, TH, motion(0), W, H)
  const pyr = buildPyramid(g, W, H, 3)
  const pts = pickFeatures(pyr[0], { step: 14 })
  assert.ok(pts.length > 100, `số điểm ${pts.length}`)
  assert.ok(pickFeatures(pyr[0], { step: 14, limit: 10 }).length <= 10)
})

test('trackPoints: theo dõi tịnh tiến nhỏ với sai số dưới 0,3 px', () => {
  const g0 = warpFrame(TEX, TW, TH, motion(0), W, H)
  const g1 = warpFrame(TEX, TW, TH, motion(1), W, H)
  const p0 = buildPyramid(g0, W, H, 3)
  const p1 = buildPyramid(g1, W, H, 3)
  const pts = pickFeatures(p0[0], { step: 20 })
  const { pts: out, ok } = trackPoints(p0, p1, pts)
  // sự thật: điểm khung 0 → khung 1 = M_1^{-1}(M_0(p))
  const G = compose(invert(motion(1)), motion(0))
  let worst = 0, cnt = 0
  for (let i = 0; i < pts.length; i++) {
    if (!ok[i]) continue
    const t = applyT(G, ...pts[i])
    worst = Math.max(worst, Math.hypot(out[i][0] - t[0], out[i][1] - t[1]))
    cnt++
  }
  assert.ok(cnt > pts.length * 0.8, `điểm theo được ${cnt}/${pts.length}`)
  assert.ok(worst < 0.3, `sai số lớn nhất ${worst.toFixed(3)} px`)
})

test('fitSimilarity: phục hồi đúng khi có 30% ngoại lai', () => {
  const T = { a: 1.02 * Math.cos(0.05), b: 1.02 * Math.sin(0.05), tx: 4, ty: -6 }
  const src = []
  const dst = []
  for (let i = 0; i < 80; i++) {
    const p = [10 + (i * 37) % 300, 10 + (i * 53) % 220]
    src.push(p)
    dst.push(i % 10 < 3 ? [p[0] + 60 + i, p[1] - 40] : applyT(T, ...p))
  }
  const fit = fitSimilarity(src, dst, { thr: 1.0 })
  assert.ok(fit, 'phải có kết quả')
  assert.ok(Math.abs(fit.T.a - T.a) < 1e-3 && Math.abs(fit.T.tx - T.tx) < 1e-2)
  assert.ok(fit.inlierRatio > 0.65 && fit.inlierRatio < 0.75)
})

test('LiveTracker: tích lũy biến đổi qua 40 khung khớp chuyển động thật (sai số < 1 px)', () => {
  const tr = new LiveTracker()
  const g0 = warpFrame(TEX, TW, TH, motion(0), W, H)
  const st = tr.start(g0, W, H)
  assert.equal(st.ok, true)
  let res
  for (let k = 1; k <= 40; k++) {
    res = tr.update(warpFrame(TEX, TW, TH, motion(k), W, H), W, H)
    assert.equal(res.lost, false, `mất theo dõi tại khung ${k}: ${res.reason}`)
  }
  const G = compose(invert(motion(40)), motion(0))
  const c = applyT(res.T, 160, 120)
  const t = applyT(G, 160, 120)
  assert.ok(Math.hypot(c[0] - t[0], c[1] - t[1]) < 1, `sai số ${Math.hypot(c[0] - t[0], c[1] - t[1]).toFixed(3)} px`)
})

test('LiveTracker: phát hiện mất theo dõi khi khung không liên quan', () => {
  const tr = new LiveTracker()
  tr.start(warpFrame(TEX, TW, TH, motion(0), W, H), W, H)
  const other = texture(W, H, 991)            // kết cấu khác hoàn toàn
  const res = tr.update(other, W, H)
  assert.equal(res.lost, true)
  assert.ok(['low_inlier_ratio', 'too_few_tracked', 'fit_failed', 'scale_jump'].includes(res.reason), res.reason)
  // sau khi mất theo dõi, cập nhật tiếp tục trả lost cho đến khi start lại
  assert.equal(tr.update(warpFrame(TEX, TW, TH, motion(1), W, H), W, H).lost, true)
  tr.start(warpFrame(TEX, TW, TH, motion(2), W, H), W, H)
  assert.equal(tr.update(warpFrame(TEX, TW, TH, motion(3), W, H), W, H).lost, false)
})

test('toGray: độ sáng theo trọng số BT.601 trên dữ liệu RGBA', () => {
  const rgba = new Uint8ClampedArray([255, 0, 0, 255, 0, 255, 0, 255])
  const g = toGray(rgba, 2, 1)
  assert.ok(Math.abs(g[0] - 0.299 * 255) < 1e-3)
  assert.ok(Math.abs(g[1] - 0.587 * 255) < 1e-3)
})
