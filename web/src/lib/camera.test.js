import { test } from 'node:test'
import assert from 'node:assert/strict'
import { cameraSupport, explainCameraError, stopStream } from './camera.js'

const md = { getUserMedia() {} }

test('cameraSupport: ok khi có getUserMedia và secure context', () => {
  assert.deepEqual(cameraSupport({ isSecureContext: true, mediaDevices: md }), { ok: true })
})

test('cameraSupport: không secure context -> insecure, có hướng dẫn localhost/HTTPS', () => {
  const r = cameraSupport({ isSecureContext: false, mediaDevices: undefined })
  assert.equal(r.ok, false)
  assert.equal(r.reason, 'insecure')
  assert.match(r.message, /localhost|HTTPS/)
  assert.equal(cameraSupport({ isSecureContext: false, mediaDevices: md }).reason, 'insecure')
})

test('cameraSupport: thiếu mediaDevices ở secure context -> unsupported', () => {
  assert.equal(cameraSupport({ isSecureContext: true, mediaDevices: undefined }).reason, 'unsupported')
})

test('explainCameraError: phân loại các lỗi getUserMedia', () => {
  assert.equal(explainCameraError({ name: 'NotAllowedError' }).reason, 'denied')
  assert.equal(explainCameraError({ name: 'NotFoundError' }).reason, 'not_found')
  assert.equal(explainCameraError({ name: 'OverconstrainedError' }).reason, 'not_found')
  assert.equal(explainCameraError({ name: 'NotReadableError' }).reason, 'busy')
  const other = explainCameraError({ name: 'WeirdError', message: 'x' })
  assert.equal(other.reason, 'error')
  assert.match(other.message, /WeirdError/)
})

test('stopStream dừng mọi track (giải phóng camera)', () => {
  let stopped = 0
  const stream = { getTracks: () => [{ stop: () => stopped++ }, { stop: () => stopped++ }] }
  stopStream(stream)
  assert.equal(stopped, 2)
  assert.doesNotThrow(() => stopStream(null))
})
