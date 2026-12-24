import { useEffect, useRef, useState } from 'react'
import { postTranslation } from './lib/translation.js'

export default function TranslationPanel({ base, text }) {
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const abortRef = useRef(null)

  useEffect(() => {
    return () => abortRef.current?.abort()
  }, [])

  const source = (text || '').trim()
  const tooLong = [...source].length > 500

  async function translate() {
    if (abortRef.current || !source || tooLong) return

    const ctl = new AbortController()
    abortRef.current = ctl

    setBusy(true)
    setError('')
    setResult(null)

    try {
      const data = await postTranslation({
        base,
        text: source,
        signal: ctl.signal,
      })

      if (!ctl.signal.aborted) {
        setResult(data)
      }
    } catch (err) {
      if (!ctl.signal.aborted) {
        setError(err.message)
      }
    } finally {
      if (abortRef.current === ctl) {
        abortRef.current = null

        if (!ctl.signal.aborted) {
          setBusy(false)
        }
      }
    }
  }

  return (
    <section className="translation-panel">
      <h3>Dịch nghĩa tiếng Việt</h3>

      <button
        className="primary"
        onClick={translate}
        disabled={busy || !source || !base || tooLong}
      >
        {busy ? 'Đang dịch…' : result ? 'Dịch lại' : 'Dịch nghĩa'}
      </button>

      {tooLong && (
        <p className="warn">
          Văn bản vượt quá giới hạn 500 ký tự.
        </p>
      )}

      {error && (
        <p className="error" role="alert">{error}</p>
      )}

      {result && (
        <>
          <p className="translation-text">
            {result.translation}
          </p>

          <p className="meta">
            Mô hình: {result.model}
            {' · '}
            Suy luận: {result.latency_ms} ms
          </p>

          {result.truncated && (
            <p className="warn">
              Kết quả dịch có thể chưa đầy đủ.
            </p>
          )}

          <p className="meta">
            Bản dịch tự động từ kết quả OCR, có thể sai nghĩa.
          </p>
        </>
      )}
    </section>
  )
}