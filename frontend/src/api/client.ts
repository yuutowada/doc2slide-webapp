import type { JobResult, JobStatus, UploadOptions } from '../types/job'

const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const text = await response.text().catch(() => 'Unknown error')
    let message = text || `HTTP ${response.status}`
    try {
      const parsed = JSON.parse(text)
      if (parsed.detail) {
        message = typeof parsed.detail === 'string' ? parsed.detail : JSON.stringify(parsed.detail)
      }
    } catch {
      // テキストをそのまま利用
    }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export async function uploadFile(file: File, options: UploadOptions): Promise<JobResult> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('theme', options.theme)
  if (options.totalMinutes != null) {
    formData.append('total_minutes', String(options.totalMinutes))
  }
  if (options.slideCount != null) {
    formData.append('slide_count', String(options.slideCount))
  }

  const response = await fetch(`${API_BASE}/api/jobs`, {
    method: 'POST',
    body: formData,
  })
  return handleResponse<JobResult>(response)
}

export async function getJob(jobId: string): Promise<JobStatus> {
  const response = await fetch(`${API_BASE}/api/jobs/${jobId}`)
  return handleResponse<JobStatus>(response)
}

export function downloadUrl(jobId: string, type: 'pptx' | 'script'): string {
  return `${API_BASE}/api/jobs/${jobId}/download/${type}`
}

export async function downloadFile(jobId: string, type: 'pptx' | 'script', filename?: string): Promise<void> {
  const response = await fetch(downloadUrl(jobId, type))
  if (!response.ok) {
    const text = await response.text().catch(() => 'Unknown error')
    throw new Error(text || `HTTP ${response.status}`)
  }
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename || `${jobId}_${type === 'pptx' ? 'presentation.pptx' : 'script.md'}`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}
