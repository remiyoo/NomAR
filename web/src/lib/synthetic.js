import { applyT } from './tracker.js'


// Dữ liệu tổng hợp có xác định (kết cấu nhiều đốm sinh bằng LCG; khung = biến đổi tương tự của kết cấu).
// Dùng cho kiểm thử và đánh giá theo dõi; ground truth biến đổi là chính xác.
function lcg(seed) {
  let s = seed >>> 0
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0
    return s / 4294967296
  }
}

export function texture(W, H, seed = 7) {
  const rnd = lcg(seed)
  const t = new Float32Array(W * H).fill(128)
  for (let k = 0; k < 900; k++) {
    const cx = rnd() * W
    const cy = rnd() * H
    const r = 1.5 + rnd() * 3.5
    const amp = (rnd() - 0.5) * 220
    for (let y = Math.max(0, Math.floor(cy - 3 * r)); y < Math.min(H, cy + 3 * r); y++) {
      for (let x = Math.max(0, Math.floor(cx - 3 * r)); x < Math.min(W, cx + 3 * r); x++) {
        const d2 = (x - cx) ** 2 + (y - cy) ** 2
        t[y * W + x] += amp * Math.exp(-d2 / (2 * r * r))
      }
    }
  }
  for (let i = 0; i < t.length; i++) t[i] = Math.min(255, Math.max(0, t[i]))
  return t
}

function bil(data, W, H, x, y) {
  if (x < 0 || y < 0 || x > W - 1 || y > H - 1) return 0
  const x0 = Math.floor(x), y0 = Math.floor(y)
  const x1 = Math.min(x0 + 1, W - 1), y1 = Math.min(y0 + 1, H - 1)
  const fx = x - x0, fy = y - y0
  return (data[y0 * W + x0] * (1 - fx) + data[y0 * W + x1] * fx) * (1 - fy)
    + (data[y1 * W + x0] * (1 - fx) + data[y1 * W + x1] * fx) * fy
}

// Khung w×h: I(p) = texture(M(p)), với M là biến đổi khung → texture.
export function warpFrame(tex, TW, TH, M, w, h) {
  const out = new Float32Array(w * h)
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const [u, v] = applyT(M, x, y)
      out[y * w + x] = bil(tex, TW, TH, u, v)
    }
  }
  return out
}

// Biến đổi M_k cho chuỗi chuyển động chậm (tịnh tiến, xoay nhỏ, phóng nhẹ).
export function motion(k) {
  const ang = 0.004 * k
  const s = 1 + 0.0015 * k
  return { a: s * Math.cos(ang), b: s * Math.sin(ang), tx: 40 + 1.3 * k, ty: 30 - 0.7 * k }
}

