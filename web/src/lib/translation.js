import { normalizeBase } from './api.js'

export async function postTranslation({
  base,
  text,
  signal,
  fetchImpl = fetch,
  timeoutMs = 90000,
}) {
  const source = (text || '').trim()

  if (!normalizeBase(base)) {
    throw new Error('Chưa nhập URL server.')
  }

  if (!source) {
    throw new Error('Không có văn bản để dịch.')
  }

  if ([...source].length > 500) {
    throw new Error('Văn bản vượt quá 500 ký tự.')
  }

  const ctl = new AbortController()
  const onAbort = () => ctl.abort()

  if (signal?.aborted) ctl.abort()
  signal?.addEventListener('abort', onAbort)

  const timer = setTimeout(() => ctl.abort(), timeoutMs)

  try {
    const res = await fetchImpl(
      `${normalizeBase(base)}/translate`,
      {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ text: source }),
        signal: ctl.signal,
      }
    )

    if (!res.ok) {
      throw new Error(`API dịch trả HTTP ${res.status}`)
    }

    const data = await res.json()

    if (
      data.source !== source ||
      typeof data.translation !== 'string' ||
      !data.translation.trim()
    ) {
      throw new Error('Phản hồi dịch không hợp lệ.')
    }

    return data
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', onAbort)
  }
}