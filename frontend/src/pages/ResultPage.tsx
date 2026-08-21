import { useEffect, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { downloadFile, getJob } from '../api/client'
import type { JobResult, JobStatus, SlidePreview } from '../types/job'

interface ResultLocationState {
  result?: JobResult
}

export default function ResultPage() {
  const { jobId } = useParams<{ jobId: string }>()
  const navigate = useNavigate()
  const location = useLocation()
  const initialState = (location.state as ResultLocationState | null)?.result
  const [job, setJob] = useState<JobResult | null>(initialState ?? null)
  const [loading, setLoading] = useState(!initialState)
  const [error, setError] = useState<string | null>(null)
  const [activeSlide, setActiveSlide] = useState<number>(0)
  const [downloading, setDownloading] = useState<'pptx' | 'script' | null>(null)

  useEffect(() => {
    if (!jobId) return
    if (initialState) return

    getJob(jobId)
      .then((status: JobStatus) => {
        setJob({
          job_id: status.job_id,
          status: status.status,
          preview: status.preview,
          pptx_path: '',
          script_md_path: '',
          script_txt_path: '',
        })
        setLoading(false)
      })
      .catch((err: unknown) => {
        setError(err instanceof Error ? err.message : '結果の取得に失敗しました')
        setLoading(false)
      })
  }, [jobId, initialState])

  const handleDownload = async (type: 'pptx' | 'script') => {
    if (!jobId) return
    setDownloading(type)
    try {
      await downloadFile(jobId, type)
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'ダウンロードに失敗しました')
    } finally {
      setDownloading(null)
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center text-slate-600">
        読み込み中…
      </div>
    )
  }

  if (error || !job || !jobId) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center px-6">
        <p className="text-red-700 mb-4">{error || 'ジョブが見つかりません'}</p>
        <button
          onClick={() => navigate('/')}
          className="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition"
        >
          トップに戻る
        </button>
      </div>
    )
  }

  const slides = job.preview.slides
  const current: SlidePreview | undefined = slides[activeSlide]

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold text-indigo-600">Doc2Slide</h1>
          <button
            onClick={() => navigate('/')}
            className="text-sm text-slate-600 hover:text-indigo-600"
          >
            新しいファイルをアップロード
          </button>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        <div className="mb-6">
          <h2 className="text-2xl font-bold">{job.preview.title}</h2>
          <p className="text-sm text-slate-500">
            全 {slides.length} 枚 / 想定発表時間 {job.preview.total_minutes} 分 (
            {job.preview.total_seconds} 秒)
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-4">
            <h3 className="font-semibold mb-3">スライド一覧</h3>
            <ul className="space-y-2 max-h-[60vh] overflow-y-auto pr-1">
              {slides.map((slide, index) => (
                <li key={slide.slide_number}>
                  <button
                    onClick={() => setActiveSlide(index)}
                    className={[
                      'w-full text-left px-3 py-2 rounded-md text-sm transition',
                      index === activeSlide
                        ? 'bg-indigo-50 text-indigo-700 font-medium'
                        : 'hover:bg-slate-100',
                    ].join(' ')}
                  >
                    <span className="text-slate-400 mr-2">{slide.slide_number}</span>
                    {slide.title}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <div className="lg:col-span-2 space-y-6">
            {current && (
              <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
                <div className="flex items-start justify-between mb-4">
                  <div>
                    <p className="text-xs text-slate-400 uppercase tracking-wide">
                      Slide {current.slide_number} · {current.layout}
                    </p>
                    <h3 className="text-xl font-bold mt-1">{current.title}</h3>
                  </div>
                  <span className="text-xs text-slate-500">
                    {current.estimated_seconds} 秒
                  </span>
                </div>

                {current.bullets.length > 0 && (
                  <ul className="list-disc list-inside space-y-1 text-slate-700 mb-4">
                    {current.bullets.map((bullet, idx) => (
                      <li key={idx}>{bullet}</li>
                    ))}
                  </ul>
                )}

                <div className="bg-slate-50 rounded-lg p-4">
                  <p className="text-sm font-medium text-slate-600 mb-1">原稿</p>
                  <p className="text-sm text-slate-800 whitespace-pre-line">{current.notes}</p>
                </div>
              </div>
            )}

            <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6">
              <h3 className="font-semibold mb-4">ダウンロード</h3>
              <div className="flex flex-wrap gap-3">
                <button
                  onClick={() => handleDownload('pptx')}
                  disabled={downloading !== null}
                  className="inline-flex items-center px-5 py-2.5 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:bg-slate-300 transition"
                >
                  {downloading === 'pptx' ? 'ダウンロード中…' : 'PowerPoint (.pptx)'}
                </button>
                <button
                  onClick={() => handleDownload('script')}
                  disabled={downloading !== null}
                  className="inline-flex items-center px-5 py-2.5 bg-white border border-slate-300 text-slate-700 rounded-lg hover:bg-slate-50 disabled:bg-slate-100 transition"
                >
                  {downloading === 'script' ? 'ダウンロード中…' : '原稿 (Markdown)'}
                </button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}
