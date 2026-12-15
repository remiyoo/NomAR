import { test } from 'node:test'
import assert from 'node:assert/strict'
import { applyPoly, invert } from './tracker.js'
import { LiveController } from './liveController.js'
import { texture, warpFrame, motion } from './synthetic.js'

const TW = 480, TH = 360, W = 320, H = 240
const TEX = texture(TW, TH)
// Hình chữ nhật "chữ" trên kết cấu (tọa độ texture). Ground truth ở khung k: M_k^{-1}(rect).
const RECT = [[120, 100], [220, 100], [220, 150], [120, 150]]
const gtAt = (k) => applyPoly(invert(motion(k)), RECT)
const frame = (k) => warpFrame(TEX, TW, TH, motion(k), W, H)
const err = (A, B) => Math.max(...A.map((p, i) => Math.hypot(p[0] - B[i][0], p[1] - B[i][1])))
const detection = (k, text = '源思河饮') => [{ points: gtAt(k), text, phien_am: 'nguồn' }]

test('bù trễ: kết quả đến muộn vẫn khớp đúng vị trí chữ ở khung hiện tại', () => {
  const c = new LiveController({ keyframeIntervalMs: 1e9 })
  c.step(frame(0), W, H, 0)           // khởi động chuỗi
  c.step(frame(1), W, H, 33)
  c.step(frame(2), W, H, 66)
  const id = c.beginRequest(66)      // gửi khung 2
  let out
  for (let k = 3; k <= 12; k++) out = c.step(frame(k), W, H, 66 + (k - 2) * 33)
  const r = c.onResult(id, detection(2), 66 + 10 * 33)
  assert.equal(r.accepted, true)
  assert.equal(r.staleFrames, 10)
  const shown = c.overlay()[0].points
  const e = err(shown, gtAt(12))
  assert.ok(e < 2, `sai số sau bù trễ ${e.toFixed(2)} px`)
  // đối chứng: nếu không bù (dùng polygon khung 2 nguyên xi) sai số lớn hơn nhiều
  assert.ok(err(gtAt(2), gtAt(12)) > 8, 'đối chứng không bù phải lệch rõ')
  assert.equal(out.state, 'tracking_pending', 'trạng thái khi OCR vẫn đang bay')
})

test('tối đa một yêu cầu OCR đang bay; kết quả cũ bị bỏ khi đã có yêu cầu mới', () => {
  const c = new LiveController({ keyframeIntervalMs: 0 })
  c.step(frame(0), W, H, 0)
  const first = c.step(frame(1), W, H, 100)
  assert.equal(first.requestKeyframe, true)
  const id1 = c.beginRequest(100)
  const blocked = c.step(frame(2), W, H, 200)
  assert.equal(blocked.requestKeyframe, false, 'không được gửi chồng khi đang có yêu cầu')
  assert.equal(c.onResult(id1 + 99, detection(1), 250).reason, 'superseded')
  assert.equal(c.onResult(id1, detection(1), 250).accepted, true)
  assert.equal(c.step(frame(3), W, H, 300).requestKeyframe, true)
})

test('mất theo dõi: chuỗi khởi động lại, kết quả đang bay bị loại, yêu cầu tái bắt ngay', () => {
  const c = new LiveController({ keyframeIntervalMs: 1e9 })
  c.step(frame(0), W, H, 0)
  c.step(frame(1), W, H, 33)
  const id = c.beginRequest(33)
  const lost = c.step(texture(W, H, 991), W, H, 66)   // khung không liên quan
  assert.equal(lost.state, 'lost')
  assert.equal(c.stats.lost, 1)
  assert.equal(c.onResult(id, detection(1), 100).accepted, false)
  const back = c.step(frame(2), W, H, 133)
  assert.equal(back.requestKeyframe, true, 'phải tái bắt bằng OCR ngay')
  const id2 = c.beginRequest(133)
  c.step(frame(3), W, H, 166)
  assert.equal(c.onResult(id2, detection(2), 200).accepted, true)
  assert.ok(err(c.overlay()[0].points, gtAt(3)) < 2)
})

test('temporal fusion: cùng một chữ qua nhiều lần OCR thành một track, văn bản theo bỏ phiếu', () => {
  const c = new LiveController({ keyframeIntervalMs: 1e9 })
  let t = 0
  c.step(frame(0), W, H, t)
  for (const [k, txt] of [[1, '源思河饮'], [2, '源思河饮'], [3, '源思可饮']]) {
    for (let j = c.frameNo + 1; j <= k * 3; j++) c.step(frame(j), W, H, t += 33)
    const id = c.beginRequest(t)
    c.step(frame(c.frameNo + 1), W, H, t += 33)
    const r = c.onResult(id, detection(k, txt), t)
    assert.equal(r.accepted, true)
  }
  assert.equal(c.tracks.length, 1, 'cùng vị trí phải thành một track')
  assert.equal(c.tracks[0].text, '源思河饮', 'văn bản đa số thắng')
  assert.equal(c.tracks[0].votes.get('源思河饮'), 2)
  assert.ok(c.trackingDetectorIou() > 0.8)
})

test('track bị bỏ sau nhiều lần OCR không thấy lại', () => {
  const c = new LiveController({ keyframeIntervalMs: 1e9, maxMissedResults: 1 })
  c.step(frame(0), W, H, 0)
  c.step(frame(1), W, H, 33)
  let id = c.beginRequest(33)
  c.step(frame(2), W, H, 66)
  c.onResult(id, detection(1), 66)
  assert.equal(c.tracks.length, 1)
  for (let i = 0; i < 2; i++) {
    c.step(frame(3 + i), W, H, 100 + i)
    id = c.beginRequest(100 + i)
    c.step(frame(4 + i), W, H, 110 + i)
    c.onResult(id, [], 120 + i)     // OCR không thấy chữ nào
  }
  assert.equal(c.tracks.length, 0)
})

test('OCR thất bại giải phóng slot; kết quả cũ không được gắn vào khung mới', () => {
  const c = new LiveController({ keyframeIntervalMs: 0 })
  c.step(frame(0), W, H, 0)
  c.step(frame(1), W, H, 33)
  const id = c.beginRequest(33)
  assert.equal(c.onFailure(id).reason, 'request_failed')
  assert.equal(c.step(frame(2), W, H, 66).requestKeyframe, true, 'sau lỗi phải được gửi lại')
  assert.equal(c.onFailure(id).accepted, false)
})

test('track không bao giờ hiển thị với biến đổi đồng nhất sau khi lịch sử khung đã hết hạn', () => {
  // Demonstrated defect: track giữ frameNo cũ; khi lịch sử bị cắt, overlay trả về tọa độ cũ tuyệt đối.
  const c = new LiveController({ keyframeIntervalMs: 1e9, historySize: 30 })
  c.step(frame(0), W, H, 0)
  c.step(frame(1), W, H, 33)
  const id = c.beginRequest(33)
  c.step(frame(2), W, H, 66)
  c.onResult(id, detection(1), 66)
  assert.equal(c.overlay().length, 1)
  // theo dõi tiếp nhưng không có kết quả OCR mới trong thời gian dài
  for (let k = 3; k <= 80; k++) c.step(frame(k), W, H, 66 + k)
  const shown = c.overlay()
  // Hoặc track bị gỡ, hoặc vị trí vẫn đúng với chữ ở khung hiện tại (không dùng tọa độ cũ)
  if (shown.length) assert.ok(err(shown[0].points, gtAt(80)) < 5, `overlay lệch ${err(shown[0].points, gtAt(80)).toFixed(1)} px`)
})
