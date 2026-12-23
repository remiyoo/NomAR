import { postTranslation } from './translation.js'
import { normalizeBase } from './api.js'

export class LiveTranslation {
  constructor(publish, translate = postTranslation) {
    this.publish = publish
    this.translate = translate
    this.cache = new Map()
    this.candidate = null
    this.inflight = false
  }

  reset(notify = true) {
    const hadCandidate = this.candidate !== null
    this.candidate = null

    if (notify && hadCandidate) {
      this.publish({ status: 'idle' })
    }
  }

  observe(base, text) {
    base = normalizeBase(base)
    text = (text || '').trim()

    if (!base || !text || [...text].length > 500) {
      this.reset()
      return
    }

    const key = JSON.stringify([base, text])

    if (this.candidate?.key === key) {
      this.candidate.count++
    } else {
      this.candidate = {
        key,
        base,
        text,
        count: 1,
        started: false,
      }

      this.publish({ status: 'waiting', text })
    }

    this.pump()
  }

  async pump() {
    const current = this.candidate

    if (
      !current ||
      current.count < 2 ||
      current.started ||
      this.inflight
    ) return

    current.started = true

    if (this.cache.has(current.key)) {
      this.publish({
        status: 'done',
        result: this.cache.get(current.key),
        cached: true,
      })
      return
    }

    this.inflight = true
    this.publish({ status: 'loading', text: current.text })

    try {
      const result = await this.translate({
        base: current.base,
        text: current.text,
      })

      if (!result.truncated) {
        if (this.cache.size >= 100) {
          this.cache.delete(this.cache.keys().next().value)
        }

        this.cache.set(current.key, result)
      }

      if (this.candidate === current) {
        this.publish({
          status: 'done',
          result,
          cached: false,
        })
      }
    } catch (err) {
      if (this.candidate === current) {
        this.publish({
          status: 'error',
          error: err.message,
        })
      }
    } finally {
      this.inflight = false
      this.pump()
    }
  }
}