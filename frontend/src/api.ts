export type Decision = 'SAFE' | 'HATEFUL' | 'UNKNOWN'

export interface DetectResult {
  decision: Decision
  analysis: string
  raw: string
  seconds: number
}

export async function detect(file: File): Promise<DetectResult> {
  const body = new FormData()
  body.append('file', file)
  const res = await fetch('/api/detect', { method: 'POST', body })
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`
    try {
      const data = await res.json()
      if (data?.detail) detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
    } catch {
      /* not JSON */
    }
    throw new Error(detail)
  }
  return res.json()
}

export async function health(): Promise<boolean> {
  try {
    const res = await fetch('/api/health')
    return res.ok
  } catch {
    return false
  }
}
