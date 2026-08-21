import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { uploadFile } from '../api/client'
import type { JobResult, UploadOptions } from '../types/job'

interface ProcessingLocationState {
  file: File
  options: UploadOptions
}

export default function ProcessingPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const state = location.state as ProcessingLocationState | null
  const [progress, setProgress] = useState(0)
  const [status, setStatus] = useState('アップロードしています…')
  const [error, setError] = useState<string | null>(null)
  const cancelledRef = useRef(false)

  useEffect(() => {
    if (!state) {
      navigate('/', { replace: true })
      return
    }

    const steps = [
      { at: 10, message: '文書を解析しています…' },
      { at: 35, message: 'スライド構成を生成しています…' },
      { at: 60, message: 'PowerPoint を作成しています…' },
      { at: 80, message: '発表原稿を作成しています…' },
      { at: 95, message: '完了処理を行っています…' },
    ]

    const progressTimer = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 90) return prev
        const next = prev + Math.random() * 8
        return Math.min(next, 90)
      })
    }, 600)

    const statusTimer = setInterval(() => {
      setProgress((prev) => {
        const step = steps.findLast((s) => prev >= s.at)
        if (step) setStatus(step.message)
        return prev
      })
    }, 700)

    uploadFile(state.file, state.options)
      .then((result: JobResult) => {
        if (cancelledRef.current) return
        clearInterval(progressTimer)
        clearInterval(statusTimer)
        setProgress(100)
        setStatus('完了しました')
        setTimeout(() => {
          navigate(`/result/${result.job_id}`, { state: { result } })
        }, 400)
      })
      .catch((err: unknown) => {
        if (cancelledRef.current) return
        clearInterval(progressTimer)
        clearInterval(statusTimer)
        setError(err instanceof Error ? err.message : '処理中にエラーが発生しました')
      })

    return () => {
      cancelledRef.current = true
      clearInterval(progressTimer)
      clearInterval(statusTimer)
    }
  }, [navigate, state])

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-6 py-4">
          <h1 className="text-xl font-bold text-indigo-600">Doc2Slide</h1>
        </div>
      </header>

      <main className="flex-1 flex items-center justify-center px-6">
        <div className="w-full max-w-xl bg-white rounded-xl shadow-sm border border-slate-200 p-8">
          {error ? (
            <div className="text-center">
              <div className="text-4xl mb-3">⚠️</div>
              <h2 className="text-xl font-semibold text-red-700 mb-2">エラーが発生しました</h2>
              <p className="text-slate-600 mb-6">{error}</p>
              <button
                onClick={() => navigate('/')}
                className="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition"
              >
                トップに戻る
              </button>
            </div>
          ) : (
            <div className="text-center">
              <div className="text-4xl mb-4 animate-pulse">✨</div>
              <h2 className="text-xl font-semibold mb-2">{status}</h2>
              <p className="text-sm text-slate-500 mb-6">
                そのままお待ちください。自動的に結果画面に進みます。
              </p>
              <div className="w-full bg-slate-200 rounded-full h-3 overflow-hidden">
                <div
                  className="bg-indigo-600 h-full rounded-full transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <p className="mt-2 text-sm text-slate-500">{Math.round(progress)}%</p>
            </div>
          )}
        </div>
      </main>
    </div>
  )
}
