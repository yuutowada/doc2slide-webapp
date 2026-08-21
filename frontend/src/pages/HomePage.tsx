import { useCallback, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { UploadOptions } from '../types/job'

const ACCEPT_TYPES = '.pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document'
const MAX_FILE_SIZE = 20 * 1024 * 1024 // 20MB

export default function HomePage() {
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [dragActive, setDragActive] = useState(false)
  const [options, setOptions] = useState<UploadOptions>({
    theme: 'business',
    totalMinutes: 10,
    slideCount: undefined,
  })
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleFile = useCallback((selected: File | null) => {
    setError(null)
    if (!selected) return
    const ext = selected.name.split('.').pop()?.toLowerCase()
    if (ext !== 'pdf' && ext !== 'docx') {
      setError('PDF または Word (.docx) ファイルを選択してください')
      setFile(null)
      return
    }
    if (selected.size > MAX_FILE_SIZE) {
      setError('ファイルサイズは 20MB 以下にしてください')
      setFile(null)
      return
    }
    setFile(selected)
  }, [])

  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragActive(true)
  }, [])

  const onDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragActive(false)
  }, [])

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragActive(false)
    if (e.dataTransfer.files.length > 0) {
      handleFile(e.dataTransfer.files[0])
    }
  }, [handleFile])

  const onInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    handleFile(e.target.files?.[0] ?? null)
  }, [handleFile])

  const onSubmit = useCallback(async () => {
    if (!file) return
    setSubmitting(true)
    setError(null)
    navigate('/processing', { state: { file, options } })
  }, [file, options, navigate])

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <header className="bg-white border-b border-slate-200">
        <div className="max-w-5xl mx-auto px-6 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold text-indigo-600">Doc2Slide</h1>
          <nav className="text-sm text-slate-500">文書からプレゼンを自動生成</nav>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-6 py-12">
        <section className="text-center mb-10">
          <h2 className="text-3xl font-bold mb-3">資料をアップロードするだけ</h2>
          <p className="text-slate-600">
            PDF / Word 文書から、PowerPoint スライドと発表原稿を AI が自動生成します。
          </p>
        </section>

        <section className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 mb-8">
          <div
            onClick={() => inputRef.current?.click()}
            onDragOver={onDragOver}
            onDragLeave={onDragLeave}
            onDrop={onDrop}
            className={[
              'border-2 border-dashed rounded-lg p-10 text-center cursor-pointer transition',
              dragActive ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300 hover:border-indigo-400',
            ].join(' ')}
          >
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPT_TYPES}
              className="hidden"
              onChange={onInputChange}
            />
            <div className="text-4xl mb-3">📄</div>
            <p className="font-medium mb-1">
              {file ? file.name : 'ファイルをドラッグ＆ドロップ、またはクリックして選択'}
            </p>
            <p className="text-sm text-slate-500">対応形式: PDF, Word (.docx)</p>
          </div>

          {error && (
            <div className="mt-4 p-3 bg-red-50 text-red-700 rounded-md text-sm">{error}</div>
          )}
        </section>

        <section className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 mb-8">
          <h3 className="text-lg font-semibold mb-4">生成オプション</h3>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">テーマ</label>
              <select
                value={options.theme}
                onChange={(e) => setOptions({ ...options, theme: e.target.value })}
                className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="business">ビジネス</option>
                <option value="academic">アカデミック</option>
                <option value="simple">シンプル</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">発表時間（分）</label>
              <input
                type="number"
                min={1}
                value={options.totalMinutes ?? ''}
                onChange={(e) =>
                  setOptions({
                    ...options,
                    totalMinutes: e.target.value === '' ? undefined : Number(e.target.value),
                  })
                }
                className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">スライド枚数（任意）</label>
              <input
                type="number"
                min={1}
                value={options.slideCount ?? ''}
                onChange={(e) =>
                  setOptions({
                    ...options,
                    slideCount: e.target.value === '' ? undefined : Number(e.target.value),
                  })
                }
                className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>
        </section>

        <div className="text-center">
          <button
            onClick={onSubmit}
            disabled={!file || submitting}
            className="inline-flex items-center justify-center px-8 py-3 bg-indigo-600 text-white font-semibold rounded-lg shadow hover:bg-indigo-700 disabled:bg-slate-300 disabled:cursor-not-allowed transition"
          >
            {submitting ? '開始しています…' : 'スライドを生成'}
          </button>
        </div>
      </main>
    </div>
  )
}
