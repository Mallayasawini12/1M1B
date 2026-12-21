import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  CheckCircle2,
  Download,
  Eye,
  FileSpreadsheet,
  FileText,
  FileUp,
  Loader2,
  Search,
  Sparkles,
  Trash2,
  Upload,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { formatBytes, formatDate } from '../lib/utils'
import type { DocumentDetail, StudyDocument } from '../types'
import { Badge } from '../components/ui/Badge'
import { EmptyState } from '../components/ui/EmptyState'
import { Modal } from '../components/ui/Modal'

export function DocumentsPage() {
  const { showToast } = useToast()
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('all')
  const [subject, setSubject] = useState('Computer Science')
  const [loadingSamples, setLoadingSamples] = useState(false)
  const [inputMode, setInputMode] = useState<'file' | 'text'>('file')
  const [textTitle, setTextTitle] = useState('')
  const [textContent, setTextContent] = useState('')
  const [savingText, setSavingText] = useState(false)

  const [previewDoc, setPreviewDoc] = useState<DocumentDetail | null>(null)
  const [previewLoading, setPreviewLoading] = useState(false)
  const [deleteTarget, setDeleteTarget] = useState<StudyDocument | null>(null)
  const [deleting, setDeleting] = useState(false)

  const fetchDocs = useCallback(async () => {
    try {
      const list = await api.listDocuments(search, typeFilter)
      setDocuments(list)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load documents', 'error')
    } finally {
      setLoading(false)
    }
  }, [search, typeFilter, showToast])

  useEffect(() => {
    const t = setTimeout(() => {
      fetchDocs()
    }, 150)
    return () => clearTimeout(t)
  }, [fetchDocs])

  const handleFiles = async (files: FileList | null) => {
    if (!files || files.length === 0) return
    setUploading(true)
    const allowed = ['pdf', 'docx', 'pptx', 'ppt', 'txt']
    let successCount = 0

    for (const file of Array.from(files)) {
      const ext = file.name.split('.').pop()?.toLowerCase() || ''
      if (!allowed.includes(ext)) {
        showToast(`Unsupported file: ${file.name}. Use PDF, DOC/DOCX, PPT, PPTX, or TXT.`, 'error')
        continue
      }
      try {
        await api.uploadDocument(file, subject.trim() || 'General Studies')
        successCount += 1
      } catch (err) {
        showToast(err instanceof Error ? err.message : `Failed to upload ${file.name}`, 'error')
      }
    }

    if (successCount > 0) {
      showToast(`${successCount} document${successCount === 1 ? '' : 's'} uploaded & indexed in FAISS!`)
      await fetchDocs()
    }
    setUploading(false)
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    handleFiles(e.dataTransfer.files)
  }

  const openPreview = async (doc: StudyDocument) => {
    setPreviewLoading(true)
    setPreviewDoc({ ...doc, pages: [] })
    try {
      const detail = await api.getDocumentDetail(doc.id)
      setPreviewDoc(detail)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not open preview', 'error')
      setPreviewDoc(null)
    } finally {
      setPreviewLoading(false)
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    setDeleting(true)
    try {
      await api.deleteDocument(deleteTarget.id)
      showToast(`Deleted "${deleteTarget.filename}"`)
      setDeleteTarget(null)
      await fetchDocs()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    } finally {
      setDeleting(false)
    }
  }

  const handleLoadSamples = async () => {
    setLoadingSamples(true)
    try {
      await api.loadSampleDocuments()
      showToast('Sample ML, DBMS, and OS study documents indexed!')
      await fetchDocs()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not load samples', 'error')
    } finally {
      setLoadingSamples(false)
    }
  }

  const handleSaveText = async (e: React.FormEvent) => {
    e.preventDefault()
    if (textContent.trim().length < 10) {
      showToast('Please enter at least 10 characters of text.', 'error')
      return
    }
    setSavingText(true)
    try {
      await api.createTextDocument({
        title: textTitle.trim() || 'Pasted Notes',
        content: textContent.trim(),
        subject: subject.trim() || 'General Studies',
      })
      showToast('Text saved and indexed into FAISS!')
      setTextTitle('')
      setTextContent('')
      await fetchDocs()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save text', 'error')
    } finally {
      setSavingText(false)
    }
  }

  const getFileBadge = (ft: string) => {
    const f = ft.toLowerCase()
    if (f === 'pdf') return <Badge variant="red">PDF</Badge>
    if (f === 'docx') return <Badge variant="blue">DOCX</Badge>
    if (f === 'pptx' || f === 'ppt') return <Badge variant="amber">{f.toUpperCase()}</Badge>
    if (f === 'txt') return <Badge variant="green">TXT</Badge>
    return <Badge>{f.toUpperCase()}</Badge>
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Document Library</h2>
          <p className="mt-1 text-sm text-slate-500">
            Upload lecture notes, textbooks, and slide decks. Every file is parsed page-by-page and indexed in FAISS for grounded AI answers.
          </p>
        </div>
        {documents.length === 0 && !loading && (
          <button onClick={handleLoadSamples} disabled={loadingSamples} className="btn-secondary">
            {loadingSamples ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4 text-royal-600" />}
            Load Sample Study Kit
          </button>
        )}
      </div>

      {/* Upload / Paste Text Zone */}
      <div className="surface-card p-6">
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <p className="text-sm font-semibold text-navy-900">Add Study Material</p>
            <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
              <button
                type="button"
                onClick={() => setInputMode('file')}
                className={`rounded-md px-3 py-1 text-xs font-semibold transition-colors ${
                  inputMode === 'file' ? 'bg-navy-900 text-white shadow-sm' : 'text-slate-600 hover:text-navy-900'
                }`}
              >
                Upload File
              </button>
              <button
                type="button"
                onClick={() => setInputMode('text')}
                className={`rounded-md px-3 py-1 text-xs font-semibold transition-colors ${
                  inputMode === 'text' ? 'bg-navy-900 text-white shadow-sm' : 'text-slate-600 hover:text-navy-900'
                }`}
              >
                Paste / Type Text
              </button>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-xs font-medium text-slate-500">Subject Tag:</label>
            <input
              type="text"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g., Machine Learning"
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs text-slate-800 focus:border-royal-500 focus:outline-none"
            />
          </div>
        </div>

        {inputMode === 'text' ? (
          <form onSubmit={handleSaveText} className="space-y-3">
            <input
              type="text"
              value={textTitle}
              onChange={(e) => setTextTitle(e.target.value)}
              placeholder="Note title (e.g., DBMS Normalization Notes)"
              className="input-field"
            />
            <textarea
              rows={7}
              value={textContent}
              onChange={(e) => setTextContent(e.target.value)}
              placeholder="Paste or type your study notes, code, or text here..."
              className="input-field resize-y font-sans text-sm"
              required
            />
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-500">
                {textContent.trim() ? `${textContent.trim().split(/\s+/).length} words` : 'Minimum 10 characters'}
              </span>
              <button type="submit" disabled={savingText || textContent.trim().length < 10} className="btn-primary">
                {savingText ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Indexing Text...
                  </>
                ) : (
                  <>
                    <FileText className="h-4 w-4" />
                    Save &amp; Index Text
                  </>
                )}
              </button>
            </div>
          </form>
        ) : (
          <div
            onDragOver={(e) => {
              e.preventDefault()
              setDragActive(true)
            }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => !uploading && fileInputRef.current?.click()}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-10 text-center transition-all ${
              dragActive
                ? 'border-royal-500 bg-royal-50/70'
                : 'border-slate-200 bg-slate-50/50 hover:border-royal-300 hover:bg-royal-50/30'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".pdf,.ppt,.pptx,.docx,.txt"
              onChange={(e) => handleFiles(e.target.files)}
              className="hidden"
            />
            <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-white text-royal-600 shadow-sm ring-1 ring-slate-200">
              {uploading ? <Loader2 className="h-6 w-6 animate-spin" /> : <FileUp className="h-6 w-6" />}
            </div>
            <p className="text-sm font-semibold text-navy-900">
              {uploading ? 'Parsing & indexing document into vector store...' : 'Drag & drop files here, or click to browse'}
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Supports PDF, PPT, PPTX, DOCX, and TXT · Up to 25 MB per file
            </p>
          </div>
        )}
      </div>

      {/* Search & Filters */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by file name or subject..."
            className="input-field pl-10"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {['all', 'pdf', 'docx', 'pptx', 'ppt', 'txt'].map((ft) => (
            <button
              key={ft}
              onClick={() => {
                setTypeFilter(ft)
                if (ft === 'txt') setInputMode('text')
                else if (ft !== 'all') setInputMode('file')
              }}
              className={`rounded-lg border px-3 py-1.5 text-xs font-semibold uppercase transition-colors ${
                typeFilter === ft
                  ? 'border-navy-900 bg-navy-900 text-white'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              {ft}
            </button>
          ))}
        </div>
      </div>

      {/* Documents List */}
      {loading ? (
        <div className="flex h-40 items-center justify-center">
          <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
        </div>
      ) : documents.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-6 w-6" />}
          title="No matching documents found"
          description="Upload your course PDFs, Word documents, or presentation slides above to start asking AI questions and generating study aids."
          action={
            <button onClick={() => fileInputRef.current?.click()} className="btn-primary">
              <Upload className="h-4 w-4" />
              Upload Document
            </button>
          }
        />
      ) : (
        <div className="surface-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-medium text-slate-500">
                <tr>
                  <th className="px-6 py-3.5">File Name</th>
                  <th className="px-4 py-3.5">Type</th>
                  <th className="px-4 py-3.5">Subject</th>
                  <th className="px-4 py-3.5">Size</th>
                  <th className="px-4 py-3.5">Pages / Chunks</th>
                  <th className="px-4 py-3.5">Status</th>
                  <th className="px-4 py-3.5">Uploaded</th>
                  <th className="px-6 py-3.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {documents.map((doc) => (
                  <tr key={doc.id} className="transition-colors hover:bg-slate-50/60">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-navy-800">
                          {doc.file_type.startsWith('ppt') ? (
                            <FileSpreadsheet className="h-4 w-4" />
                          ) : (
                            <FileText className="h-4 w-4" />
                          )}
                        </div>
                        <div className="min-w-0">
                          <span className="block max-w-[260px] truncate font-medium text-navy-900" title={doc.filename}>
                            {doc.filename}
                          </span>
                          {doc.status === 'error' && doc.error_message && (
                            <span className="mt-0.5 block max-w-[280px] truncate text-[11px] text-red-600" title={doc.error_message}>
                              {doc.error_message}
                            </span>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-4">{getFileBadge(doc.file_type)}</td>
                    <td className="px-4 py-4 text-slate-600">{doc.subject}</td>
                    <td className="px-4 py-4 text-slate-500">{formatBytes(doc.file_size)}</td>
                    <td className="px-4 py-4 text-slate-600">
                      {doc.page_count}p · {doc.chunk_count} chunks
                    </td>
                    <td className="px-4 py-4">
                      {doc.status === 'ready' ? (
                        <Badge variant="green">
                          <CheckCircle2 className="h-3 w-3" />
                          Ready
                        </Badge>
                      ) : doc.status === 'error' ? (
                        <Badge variant="red">Error</Badge>
                      ) : (
                        <Badge variant="amber">Processing</Badge>
                      )}
                    </td>
                    <td className="px-4 py-4 text-xs text-slate-500">{formatDate(doc.uploaded_at)}</td>
                    <td className="px-6 py-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => openPreview(doc)}
                          className="rounded-lg p-1.5 text-slate-500 transition-colors hover:bg-royal-50 hover:text-royal-700"
                          title="View extracted text"
                        >
                          <Eye className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() =>
                            api
                              .downloadDocument(doc.id, doc.filename)
                              .catch((e) => showToast(e.message, 'error'))
                          }
                          className="rounded-lg p-1.5 text-slate-500 transition-colors hover:bg-slate-100 hover:text-navy-900"
                          title="Download file"
                        >
                          <Download className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => setDeleteTarget(doc)}
                          className="rounded-lg p-1.5 text-slate-500 transition-colors hover:bg-red-50 hover:text-red-600"
                          title="Delete document"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Preview Modal */}
      <Modal
        open={Boolean(previewDoc)}
        onClose={() => setPreviewDoc(null)}
        title={previewDoc?.filename || 'Document Preview'}
        subtitle={
          previewDoc
            ? `${previewDoc.page_count} page(s) · ${previewDoc.word_count.toLocaleString()} words · ${previewDoc.chunk_count} indexed chunks`
            : ''
        }
        maxWidth="max-w-3xl"
      >
        {previewLoading ? (
          <div className="flex h-40 items-center justify-center">
            <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
          </div>
        ) : (
          <div className="space-y-5">
            {previewDoc?.pages.map((p) => (
              <div key={p.page_number} className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                <div className="mb-2 flex items-center justify-between">
                  <h4 className="text-sm font-semibold text-navy-900">{p.heading}</h4>
                  <Badge variant="navy">Page {p.page_number}</Badge>
                </div>
                <p className="whitespace-pre-line text-sm leading-relaxed text-slate-700">
                  {p.content}
                </p>
              </div>
            ))}
          </div>
        )}
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete document?"
        subtitle="This will remove the file and its indexed vectors from FAISS."
        maxWidth="max-w-md"
      >
        <p className="text-sm text-slate-600">
          Are you sure you want to permanently delete{' '}
          <strong className="text-navy-900">{deleteTarget?.filename}</strong>?
        </p>
        <div className="mt-6 flex justify-end gap-2.5">
          <button onClick={() => setDeleteTarget(null)} className="btn-secondary">
            Cancel
          </button>
          <button
            onClick={handleDelete}
            disabled={deleting}
            className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-red-700 disabled:opacity-50"
          >
            {deleting && <Loader2 className="h-4 w-4 animate-spin" />}
            Delete
          </button>
        </div>
      </Modal>
    </div>
  )
}
