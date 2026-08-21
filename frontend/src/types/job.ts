export interface SlidePreview {
  slide_number: number
  layout: string
  title: string
  bullets: string[]
  notes: string
  estimated_seconds: number
}

export interface JobPreview {
  title: string
  slides: SlidePreview[]
  total_seconds: number
  total_minutes: number
}

export interface JobResult {
  job_id: string
  status: string
  pptx_path: string
  script_md_path: string
  script_txt_path: string
  preview: JobPreview
}

export interface JobStatus {
  job_id: string
  status: string
  preview: JobPreview
}

export interface UploadOptions {
  theme: string
  totalMinutes?: number
  slideCount?: number
}
