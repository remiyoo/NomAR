import test from 'node:test'
import assert from 'node:assert/strict'
import { LiveTranslation } from './liveTranslation.js'
import { setImmediate } from 'node:timers'

const flush = () => new Promise(resolve => setImmediate(resolve))

test('Translate only after two matching OCR results', async () => {
  let calls = 0

  const ctl = new LiveTranslation(() => {}, async ({ text }) => {
    calls++
    return { source: text, translation: 'Bản dịch' }
  })

  ctl.observe('http://localhost', '飲水思源')
  assert.equal(calls, 0)

  ctl.observe('http://localhost', '飲水思源')
  await flush()

  assert.equal(calls, 1)
})

test('Repeated text uses cached translation', async () => {
  let calls = 0

  const ctl = new LiveTranslation(() => {}, async ({ text }) => {
    calls++
    return { source: text, translation: 'Bản dịch' }
  })

  for (let i = 0; i < 2; i++) {
    ctl.observe('http://localhost', '飲水思源')
    ctl.observe('http://localhost', '飲水思源')

    await flush()
    ctl.reset()
  }

  assert.equal(calls, 1)
})

test('Reset discards stale translation result', async () => {
  const states = []
  let finish

  const ctl = new LiveTranslation(
    state => states.push(state),
    () => new Promise(resolve => { finish = resolve })
  )

  ctl.observe('http://localhost', '飲水思源')
  ctl.observe('http://localhost', '飲水思源')

  ctl.reset()

  finish({ translation: 'Uống nước nhớ nguồn' })
  await flush()

  assert.equal(states.at(-1).status, 'idle')
  assert.equal(states.some(s => s.status === 'done'), false)
})

test('Changed text waits for previous translation', async () => {
  const calls = []
  let finish

  const ctl = new LiveTranslation(
    () => {},
    ({ text }) => {
      calls.push(text)
      return new Promise(resolve => { finish = resolve })
    }
  )

  ctl.observe('http://localhost', '甲')
  ctl.observe('http://localhost', '甲')

  ctl.observe('http://localhost', '乙')
  ctl.observe('http://localhost', '乙')

  assert.deepEqual(calls, ['甲'])

  finish({ translation: 'Giáp' })
  await flush()

  assert.deepEqual(calls, ['甲', '乙'])

  finish({ translation: 'Ất' })
  await flush()
})