import { test } from 'node:test'
import assert from 'node:assert/strict'
import { fitWithin, polygonBBox, fontSizeFor, labelPosition, referenceSize } from './geometry.js'

test('fitWithin: thu nhỏ theo cạnh dài, không phóng to, giữ tỷ lệ', () => {
  assert.deepEqual(fitWithin(1920, 1080, 960), { w: 960, h: 540, scale: 0.5 })
  assert.deepEqual(fitWithin(442, 694, 1280), { w: 442, h: 694, scale: 1 })
  assert.deepEqual(fitWithin(1080, 1920, 640), { w: 360, h: 640, scale: 640 / 1920 })
  assert.deepEqual(fitWithin(800, 600, null), { w: 800, h: 600, scale: 1 })
  assert.deepEqual(fitWithin(800, 600, 0), { w: 800, h: 600, scale: 1 })
})

test('polygonBBox', () => {
  assert.deepEqual(polygonBBox([[10, 20], [110, 18], [112, 60], [8, 62]]), { x0: 8, y0: 18, x1: 112, y1: 62 })
})

test('fontSizeFor có cận dưới 14', () => {
  assert.equal(fontSizeFor(200), 14)
  assert.equal(fontSizeFor(960), 24)
})

test('labelPosition: trên khung; sát mép trên thì xuống dưới; không tràn phải', () => {
  const box = [[100, 200], [300, 200], [300, 260], [100, 260]]
  const a = labelPosition(box, 960, 540, 24, 10)
  assert.equal(a.x, 100)
  assert.ok(a.y < 200 && a.y > 0)
  const top = [[100, 5], [300, 5], [300, 60], [100, 60]]
  const b = labelPosition(top, 960, 540, 24, 10)
  assert.ok(b.y > 60, 'nhãn phải nằm dưới khung khi sát mép trên')
  const right = [[900, 200], [950, 200], [950, 260], [900, 260]]
  const c = labelPosition(right, 960, 540, 24, 10)
  assert.ok(c.x + 10 * 24 <= 960 + 1e-9)
})

test('referenceSize: ưu tiên kích thước server, báo assumed khi thiếu, báo lệch tỷ lệ', () => {
  const frame = { w: 960, h: 540 }
  assert.deepEqual(referenceSize({ image_width: 960, image_height: 540 }, frame), { w: 960, h: 540, assumed: false, aspectMismatch: false })
  assert.deepEqual(referenceSize({}, frame), { w: 960, h: 540, assumed: true, aspectMismatch: false })
  assert.equal(referenceSize({ image_width: 540, image_height: 960 }, frame).aspectMismatch, true)
  // server resize đồng dạng thì không báo lệch
  assert.equal(referenceSize({ image_width: 480, image_height: 270 }, frame).aspectMismatch, false)
})
