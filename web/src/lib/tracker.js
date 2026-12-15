// Theo dõi quang học cục bộ: Lucas–Kanade có pyramid + ước lượng biến đổi tương tự (scale, xoay, tịnh tiến).
// Thuần JavaScript, không DOM và không phụ thuộc thư viện: chạy trong trình duyệt và trong `node --test`.
//
// Biến đổi T = { a, b, tx, ty } biểu diễn số phức: z' = (a + ib)·z + (tx + i·ty).
// Đây là quan hệ giống nhau giữa trình theo dõi, lớp phủ polygon và kiểm thử; không có homography.

export const IDENTITY = Object.freeze({ a: 1, b: 0, tx: 0, ty: 0 })

export function applyT(T, x, y) {
  return [T.a * x - T.b * y + T.tx, T.b * x + T.a * y + T.ty]
}

export function applyPoly(T, pts) {
  return pts.map(([x, y]) => applyT(T, x, y))
}

// compose(T2, T1): áp T1 trước, rồi T2.
export function compose(T2, T1) {
  const [tx, ty] = applyT(T2, T1.tx, T1.ty)
  return {
    a: T2.a * T1.a - T2.b * T1.b,
    b: T2.a * T1.b + T2.b * T1.a,
    tx,
    ty,
  }
}

// Nghịch đảo: z = (z' − t)/s, với 1/s = conj(s)/|s|².
export function invert(T) {
  const n = T.a * T.a + T.b * T.b
  const a = T.a / n
  const b = -T.b / n
  const tx = -(a * T.tx - b * T.ty)
  const ty = -(b * T.tx + a * T.ty)
  return { a, b, tx, ty }
}

export function scaleOf(T) {
  return Math.hypot(T.a, T.b)
}

// ---------- ảnh xám và pyramid ----------

// rgba: Uint8ClampedArray/Uint8Array kiểu ImageData.data (4 kênh). Trả về Float32Array độ sáng 0..255.
export function toGray(rgba, w, h) {
  const g = new Float32Array(w * h)
  for (let i = 0, p = 0; i < w * h; i++, p += 4) {
    g[i] = 0.299 * rgba[p] + 0.587 * rgba[p + 1] + 0.114 * rgba[p + 2]
  }
  return g
}

function downsample(img) {
  const w = img.w >> 1
  const h = img.h >> 1
  const d = new Float32Array(w * h)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const s = 2 * y * img.w + 2 * x
      d[y * w + x] = (img.data[s] + img.data[s + 1] + img.data[s + img.w] + img.data[s + img.w + 1]) / 4
    }
  }
  return { data: d, w, h }
}

function gradients(img) {
  const { w, h, data } = img
  const gx = new Float32Array(w * h)
  const gy = new Float32Array(w * h)
  for (let y = 1; y < h - 1; y++) {
    for (let x = 1; x < w - 1; x++) {
      const i = y * w + x
      gx[i] = 0.5 * (data[i + 1] - data[i - 1])
      gy[i] = 0.5 * (data[i + w] - data[i - w])
    }
  }
  return { ...img, gx, gy }
}

// Trả về mảng pyramid, phần tử 0 là độ phân giải gốc. Mỗi mức có data, gx, gy.
export function buildPyramid(gray, w, h, levels = 3) {
  const out = []
  let cur = { data: gray, w, h }
  for (let l = 0; l < levels; l++) {
    out.push(gradients(cur))
    if (l < levels - 1) {
      if (cur.w < 32 || cur.h < 32) break
      cur = downsample(cur)
    }
  }
  return out
}

function sample(data, w, h, x, y) {
  if (x < 0 || y < 0 || x > w - 1 || y > h - 1) return NaN
  const x0 = Math.floor(x)
  const y0 = Math.floor(y)
  const x1 = Math.min(x0 + 1, w - 1)
  const y1 = Math.min(y0 + 1, h - 1)
  const fx = x - x0
  const fy = y - y0
  const i = y0 * w + x0
  const j = y1 * w + x0
  return (data[i] * (1 - fx) + data[i + (x1 - x0)] * fx) * (1 - fy) + (data[j] * (1 - fx) + data[j + (x1 - x0)] * fx) * fy
}

// ---------- chọn điểm đặc trưng (Shi–Tomasi trên lưới) ----------

function boxSum(src, w, h, r) {
  // tổng cửa sổ (2r+1)² bằng bảng tích lũy
  const S = new Float64Array((w + 1) * (h + 1))
  for (let y = 0; y < h; y++) {
    let row = 0
    for (let x = 0; x < w; x++) {
      row += src[y * w + x]
      S[(y + 1) * (w + 1) + x + 1] = S[y * (w + 1) + x + 1] + row
    }
  }
  const out = new Float64Array(w * h)
  for (let y = 0; y < h; y++) {
    const y0 = Math.max(0, y - r)
    const y1 = Math.min(h, y + r + 1)
    for (let x = 0; x < w; x++) {
      const x0 = Math.max(0, x - r)
      const x1 = Math.min(w, x + r + 1)
      out[y * w + x] = S[y1 * (w + 1) + x1] - S[y0 * (w + 1) + x1] - S[y1 * (w + 1) + x0] + S[y0 * (w + 1) + x0]
    }
  }
  return out
}

// Chọn tối đa 1 điểm mạnh nhất trong mỗi ô lưới `step`×`step`, bỏ điểm quá sát mép.
// Ngưỡng tương đối: giữ điểm có λ_min ≥ relFrac × λ_max toàn ảnh.
export function pickFeatures(level, { step = 14, relFrac = 0.05, r = 3, margin = 6, limit = 400, mask = null } = {}) {
  const { w, h, gx, gy } = level
  const n = w * h
  const ixx = new Float64Array(n)
  const iyy = new Float64Array(n)
  const ixy = new Float64Array(n)
  for (let i = 0; i < n; i++) {
    ixx[i] = gx[i] * gx[i]
    iyy[i] = gy[i] * gy[i]
    ixy[i] = gx[i] * gy[i]
  }
  const A = boxSum(ixx, w, h, r)
  const C = boxSum(iyy, w, h, r)
  const B = boxSum(ixy, w, h, r)
  const lam = new Float64Array(n)
  let maxLam = 0
  for (let i = 0; i < n; i++) {
    const tr = A[i] + C[i]
    const det = A[i] * C[i] - B[i] * B[i]
    const disc = Math.sqrt(Math.max(0, (tr * tr) / 4 - det))
    lam[i] = tr / 2 - disc
    if (lam[i] > maxLam) maxLam = lam[i]
  }
  const thr = relFrac * maxLam
  const pts = []
  for (let cy = margin; cy < h - margin; cy += step) {
    for (let cx = margin; cx < w - margin; cx += step) {
      let best = -1
      let bi = -1
      for (let y = cy; y < Math.min(cy + step, h - margin); y++) {
        for (let x = cx; x < Math.min(cx + step, w - margin); x++) {
          const i = y * w + x
          if (mask && !mask(x, y)) continue
          if (lam[i] > best) {
            best = lam[i]
            bi = i
          }
        }
      }
      if (bi >= 0 && best >= thr && best > 0) pts.push({ x: bi % w, y: Math.floor(bi / w), score: best })
    }
  }
  pts.sort((p, q) => q.score - p.score)
  return pts.slice(0, limit).map(({ x, y }) => [x, y])
}

// ---------- Lucas–Kanade pyramid ----------

// prev, next: pyramid từ buildPyramid. pts: [[x, y]] ở độ phân giải gốc.
// Trả về { pts: [[x,y]] vị trí mới, ok: Uint8Array } (ok=0 nếu điểm không theo được).
export function trackPoints(prev, next, pts, { win = 3, iters = 15, eps = 0.02 } = {}) {
  const L = Math.min(prev.length, next.length)
  const out = new Array(pts.length)
  const ok = new Uint8Array(pts.length)
  for (let k = 0; k < pts.length; k++) {
    const [x, y] = pts[k]
    let dx = 0
    let dy = 0
    let good = true
    for (let lvl = L - 1; lvl >= 0 && good; lvl--) {
      const P = prev[lvl]
      const N = next[lvl]
      const s = 2 ** lvl
      const px = x / s
      const py = y / s
      let vx = dx / s
      let vy = dy / s
      let converged = false
      for (let it = 0; it < iters; it++) {
        let gxx = 0, gxy = 0, gyy = 0, bx = 0, by = 0, cnt = 0
        for (let v = -win; v <= win && good; v++) {
          for (let u = -win; u <= win; u++) {
            const ix = px + u
            const iy = py + v
            const I = sample(P.data, P.w, P.h, ix, iy)
            const jx = ix + vx
            const jy = iy + vy
            const J = sample(N.data, N.w, N.h, jx, jy)
            if (Number.isNaN(I) || Number.isNaN(J)) { good = false; break }
            const gx = sample(N.gx, N.w, N.h, jx, jy)
            const gy = sample(N.gy, N.w, N.h, jx, jy)
            const e = I - J
            gxx += gx * gx
            gxy += gx * gy
            gyy += gy * gy
            bx += e * gx
            by += e * gy
            cnt++
          }
        }
        if (!good) break
        const det = gxx * gyy - gxy * gxy
        if (det < 1e-6 * cnt) { good = false; break }
        const ddx = (gyy * bx - gxy * by) / det
        const ddy = (gxx * by - gxy * bx) / det
        vx += ddx
        vy += ddy
        if (Math.hypot(ddx, ddy) < eps) { converged = true; break }
      }
      if (!good) break
      if (!converged && Math.hypot(vx, vy) > 50 * (1 / s)) good = false
      dx = vx * s
      dy = vy * s
    }
    const nx = x + dx
    const ny = y + dy
    const b = next[0]
    if (good && Number.isFinite(nx) && Number.isFinite(ny) && nx >= 2 && ny >= 2 && nx <= b.w - 3 && ny <= b.h - 3) {
      out[k] = [nx, ny]
      ok[k] = 1
    } else {
      out[k] = [x, y]
    }
  }
  return { pts: out, ok }
}

// ---------- ước lượng biến đổi tương tự bền vững ----------

function solve4(M, v) {
  // Gauss với chọn trụ cột riêng phần; trả null nếu suy biến.
  const A = M.map((row, i) => [...row, v[i]])
  for (let c = 0; c < 4; c++) {
    let p = c
    for (let r = c + 1; r < 4; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r
    if (Math.abs(A[p][c]) < 1e-9) return null
    ;[A[c], A[p]] = [A[p], A[c]]
    for (let r = 0; r < 4; r++) {
      if (r === c) continue
      const f = A[r][c] / A[c][c]
      for (let k = c; k < 5; k++) A[r][k] -= f * A[c][k]
    }
  }
  return [A[0][4] / A[0][0], A[1][4] / A[1][1], A[2][4] / A[2][2], A[3][4] / A[3][3]]
}

function fitLS(src, dst, idx) {
  // x' = a x − b y + tx ; y' = b x + a y + ty
  const M = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]
  const v = [0, 0, 0, 0]
  for (const i of idx) {
    const [x, y] = src[i]
    const [X, Y] = dst[i]
    const rows = [[x, -y, 1, 0, X], [y, x, 0, 1, Y]]
    for (const r of rows) {
      for (let p = 0; p < 4; p++) {
        for (let q = 0; q < 4; q++) M[p][q] += r[p] * r[q]
        v[p] += r[p] * r[4]
      }
    }
  }
  return solve4(M, v)
}

// Biến đổi chính xác từ 2 cặp điểm (số phức: s = (d1 − d2)/(s1 − s2)).
function sim2(src, dst, i, j) {
  const dxs = src[i][0] - src[j][0], dys = src[i][1] - src[j][1]
  const dxd = dst[i][0] - dst[j][0], dyd = dst[i][1] - dst[j][1]
  const den = dxs * dxs + dys * dys
  if (den < 1e-6) return null
  const a = (dxd * dxs + dyd * dys) / den
  const b = (dyd * dxs - dxd * dys) / den
  return { a, b, tx: dst[i][0] - (a * src[i][0] - b * src[i][1]), ty: dst[i][1] - (b * src[i][0] + a * src[i][1]) }
}

// RANSAC tất định (LCG cố định) để tìm mô hình khởi đầu khi có ngoại lai.
function ransacSeed(src, dst, thr, trials = 150) {
  const n = src.length
  let rs = 12345
  const rnd = () => ((rs = (Math.imul(rs, 1664525) + 1013904223) >>> 0) / 4294967296)
  let best = null
  let bestCnt = -1
  for (let t = 0; t < trials; t++) {
    const i = Math.floor(rnd() * n)
    const j = Math.floor(rnd() * n)
    if (i === j) continue
    const m = sim2(src, dst, i, j)
    if (!m) continue
    let cnt = 0
    for (let k = 0; k < n; k++) {
      const ex = m.a * src[k][0] - m.b * src[k][1] + m.tx - dst[k][0]
      const ey = m.b * src[k][0] + m.a * src[k][1] + m.ty - dst[k][1]
      if (Math.hypot(ex, ey) <= thr) cnt++
    }
    if (cnt > bestCnt) { bestCnt = cnt; best = m }
  }
  return best
}

// src, dst: [[x,y]] tương ứng. Trả null nếu không đủ inlier.
export function fitSimilarity(src, dst, { thr = 1.5, iters = 8, minInliers = 4 } = {}) {
  const n = src.length
  let idx = [...Array(n).keys()]
  let p = null
  let inl = new Uint8Array(n)
  const seed = n >= 2 ? ransacSeed(src, dst, thr) : null
  if (seed) p = [seed.a, seed.b, seed.tx, seed.ty]
  for (let it = 0; it < iters; it++) {
    if (p && it === 0) {
      // lần đầu: lấy inlier theo mô hình RANSAC rồi mới tinh chỉnh bằng bình phương tối thiểu
    } else {
      if (idx.length < minInliers) return null
      p = fitLS(src, dst, idx)
      if (!p) return null
    }
    const [a, b, tx, ty] = p
    const next = new Uint8Array(n)
    for (let i = 0; i < n; i++) {
      const [x, y] = src[i]
      const ex = a * x - b * y + tx - dst[i][0]
      const ey = b * x + a * y + ty - dst[i][1]
      if (Math.hypot(ex, ey) <= thr) next[i] = 1
    }
    const same = next.every((v, i) => v === inl[i])
    inl = next
    idx = [...Array(n).keys()].filter((i) => inl[i])
    if (same) break
  }
  if (idx.length < minInliers) return null
  const [a, b, tx, ty] = fitLS(src, dst, idx) || [1, 0, 0, 0]
  return { T: { a, b, tx, ty }, inlier: inl, nInliers: idx.length, inlierRatio: idx.length / n }
}

// ---------- trình theo dõi liên tục ----------

// Giữ chuỗi biến đổi từ khung đầu (gốc chuỗi) tới khung hiện tại. Mất theo dõi khi:
// quá ít điểm theo được, tỷ lệ inlier thấp, hoặc tỷ lệ phóng đại mỗi bước bất thường.
export class LiveTracker {
  constructor(opts = {}) {
    this.opts = {
      levels: 3,
      step: 14,
      minPts: 14,
      minInlierRatio: 0.5,
      thr: 1.5,
      maxStepLogScale: 0.15,
      replenishBelow: 0.6,
      ...opts,
    }
    this.reset()
  }

  reset() {
    this.prev = null
    this.pts = []
    this.nInit = 0
    this.C = { ...IDENTITY }
    this.lost = false
    this.reason = null
    this.frames = 0
  }

  start(gray, w, h) {
    this.reset()
    this.prev = buildPyramid(gray, w, h, this.opts.levels)
    this.pts = pickFeatures(this.prev[0], { step: this.opts.step })
    this.nInit = this.pts.length
    if (this.nInit < this.opts.minPts) {
      this.lost = true
      this.reason = 'too_few_features'
    }
    return { n: this.nInit, ok: !this.lost }
  }

  // Trả về { T, n, inlierRatio, lost, reason }. T là biến đổi từ khung bắt đầu tới khung hiện tại.
  update(gray, w, h) {
    if (!this.prev) throw new Error('LiveTracker: gọi start() trước')
    if (this.lost) return { T: this.C, n: 0, inlierRatio: 0, lost: true, reason: this.reason }
    const pyr = buildPyramid(gray, w, h, this.opts.levels)
    const tr = trackPoints(this.prev, pyr, this.pts)
    const src = []
    const dst = []
    for (let i = 0; i < this.pts.length; i++) {
      if (tr.ok[i]) { src.push(this.pts[i]); dst.push(tr.pts[i]) }
    }
    if (src.length < this.opts.minPts) return this._lose('too_few_tracked')
    const fit = fitSimilarity(src, dst, { thr: this.opts.thr })
    if (!fit) return this._lose('fit_failed')
    if (fit.inlierRatio < this.opts.minInlierRatio) return this._lose('low_inlier_ratio')
    if (Math.abs(Math.log(scaleOf(fit.T))) > this.opts.maxStepLogScale) return this._lose('scale_jump')

    this.C = compose(fit.T, this.C)
    const nextPts = []
    for (let i = 0; i < src.length; i++) if (fit.inlier[i]) nextPts.push(dst[i])
    // Bổ sung điểm mới ở khung hiện tại khi số điểm giảm nhiều.
    if (nextPts.length < this.opts.replenishBelow * this.nInit) {
      const fresh = pickFeatures(pyr[0], { step: this.opts.step })
      for (const p of fresh) {
        if (nextPts.length >= this.nInit) break
        if (nextPts.every((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) >= this.opts.step / 2)) nextPts.push(p)
      }
    }
    this.pts = nextPts
    this.prev = pyr
    this.frames++
    return { T: this.C, n: nextPts.length, inlierRatio: fit.inlierRatio, lost: false, reason: null }
  }

  _lose(reason) {
    this.lost = true
    this.reason = reason
    return { T: this.C, n: 0, inlierRatio: 0, lost: true, reason }
  }
}
