import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  Check,
  Copy,
  FileText,
  Loader2,
  MessageSquarePlus,
  Paperclip,
  Send,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import type { ChatMessage, Citation, Conversation, StudyDocument } from '../types'
import { MarkdownContent } from '../components/ui/MarkdownContent'
import { Badge } from '../components/ui/Badge'

const STARTER_PROMPTS = [
  'Explain the main concepts covered in my uploaded notes.',
  'Compare supervised learning and unsupervised learning.',
  'What are the ACID properties of database transactions?',
  'Explain deadlock conditions and how systems avoid them.',
]

export function ChatPage() {
  const { showToast } = useToast()
  const bottomRef = useRef<HTMLDivElement | null>(null)
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([])
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [activeConvId, setActiveConvId] = useState<number | null>(null)
  const [messages, setMessages] = useState<ChatMessage[]>([])

  const [input, setInput] = useState('')
  const [loadingInit, setLoadingInit] = useState(true)
  const [sending, setSending] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [copiedId, setCopiedId] = useState<number | null>(null)
  const [activeCitation, setActiveCitation] = useState<Citation | null>(null)

  const loadInitial = useCallback(async () => {
    try {
      const [docs, convs] = await Promise.all([api.listDocuments(), api.listConversations()])
      setDocuments(docs.filter((d) => d.status === 'ready'))
      setConversations(convs)
      if (convs.length > 0) {
        const detail = await api.getConversation(convs[0].id)
        setActiveConvId(detail.id)
        setMessages(detail.messages)
        setSelectedDocIds(detail.document_ids || [])
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load chat workspace', 'error')
    } finally {
      setLoadingInit(false)
    }
  }, [showToast])

  useEffect(() => {
    loadInitial()
  }, [loadInitial])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const selectConversation = async (id: number) => {
    setActiveCitation(null)
    try {
      const detail = await api.getConversation(id)
      setActiveConvId(detail.id)
      setMessages(detail.messages)
      setSelectedDocIds(detail.document_ids || [])
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to open chat', 'error')
    }
  }

  const startNewChat = async () => {
    setActiveCitation(null)
    try {
      const created = await api.createConversation('New Conversation', selectedDocIds)
      setConversations((prev) => [created, ...prev])
      setActiveConvId(created.id)
      setMessages([])
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not create conversation', 'error')
    }
  }

  const deleteConv = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation()
    try {
      await api.deleteConversation(id)
      const remaining = conversations.filter((c) => c.id !== id)
      setConversations(remaining)
      if (activeConvId === id) {
        if (remaining.length > 0) {
          await selectConversation(remaining[0].id)
        } else {
          setActiveConvId(null)
          setMessages([])
        }
      }
      showToast('Conversation deleted')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not delete chat', 'error')
    }
  }

  const handleSend = async (promptOverride?: string) => {
    const text = (promptOverride ?? input).trim()
    if (!text || sending) return
    setInput('')
    setSending(true)

    try {
      let convId = activeConvId
      if (!convId) {
        const created = await api.createConversation('New Conversation', selectedDocIds)
        setConversations((prev) => [created, ...prev])
        convId = created.id
        setActiveConvId(convId)
      }

      const tempUserMsg: ChatMessage = {
        id: Date.now(),
        role: 'user',
        content: text,
        citations: [],
        created_at: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, tempUserMsg])

      const res = await api.sendMessage(convId, text, selectedDocIds)
      setMessages((prev) => [
        ...prev.filter((m) => m.id !== tempUserMsg.id),
        res.user_message,
        res.assistant_message,
      ])
      setConversations((prev) =>
        prev.map((c) => (c.id === convId ? { ...c, title: res.conversation_title, updated_at: new Date().toISOString() } : c))
      )
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to get AI response', 'error')
    } finally {
      setSending(false)
    }
  }

  const handleInlineUpload = async (files: FileList | null) => {
    if (!files || files.length === 0) return
    setUploading(true)
    try {
      const uploaded = await api.uploadDocument(files[0], 'Chat Upload')
      setDocuments((prev) => [uploaded, ...prev])
      setSelectedDocIds((prev) => [...prev, uploaded.id])
      showToast(`Uploaded & scoped "${uploaded.filename}"`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Upload failed', 'error')
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const toggleDocScope = (id: number) => {
    setSelectedDocIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  const copyAnswer = async (msg: ChatMessage) => {
    await navigator.clipboard.writeText(msg.content)
    setCopiedId(msg.id)
    showToast('Answer copied to clipboard')
    setTimeout(() => setCopiedId(null), 2000)
  }

  if (loadingInit) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  return (
    <div className="grid h-[calc(100vh-8rem)] min-h-[540px] gap-4 lg:grid-cols-12">
      {/* Left History Sidebar */}
      <div className="surface-card flex flex-col overflow-hidden lg:col-span-3">
        <div className="border-b border-slate-100 p-3">
          <button onClick={startNewChat} className="btn-primary w-full py-2 text-xs">
            <MessageSquarePlus className="h-4 w-4" />
            New Conversation
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2">
          <p className="px-2 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Chat History
          </p>
          {conversations.length === 0 ? (
            <p className="px-2 py-4 text-xs text-slate-400">No conversations yet.</p>
          ) : (
            <div className="space-y-1">
              {conversations.map((c) => (
                <div
                  key={c.id}
                  onClick={() => selectConversation(c.id)}
                  className={`group flex cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-xs transition-colors ${
                    activeConvId === c.id
                      ? 'bg-royal-50 font-semibold text-royal-700'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-navy-900'
                  }`}
                >
                  <span className="truncate pr-2">{c.title}</span>
                  <button
                    onClick={(e) => deleteConv(e, c.id)}
                    className="opacity-0 transition-opacity hover:text-red-600 group-hover:opacity-100"
                    title="Delete conversation"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Document Scope Filter */}
        <div className="border-t border-slate-100 bg-slate-50/70 p-3">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Source Scope
            </span>
            {selectedDocIds.length > 0 && (
              <button
                onClick={() => setSelectedDocIds([])}
                className="text-[11px] font-medium text-royal-600 hover:underline"
              >
                Use All
              </button>
            )}
          </div>
          <div className="max-h-36 space-y-1 overflow-y-auto">
            {documents.length === 0 ? (
              <p className="text-[11px] text-slate-400">Upload a document to enable RAG answers.</p>
            ) : (
              documents.map((d) => {
                const checked = selectedDocIds.includes(d.id)
                return (
                  <label
                    key={d.id}
                    className="flex cursor-pointer items-center gap-2 rounded-md px-1.5 py-1 text-xs text-slate-700 hover:bg-white"
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleDocScope(d.id)}
                      className="h-3.5 w-3.5 rounded border-slate-300 text-royal-600 focus:ring-royal-500"
                    />
                    <span className="truncate" title={d.filename}>
                      {d.filename}
                    </span>
                  </label>
                )
              })
            )}
          </div>
          <p className="mt-1.5 text-[10px] text-slate-400">
            {selectedDocIds.length === 0
              ? 'Searching across all indexed documents.'
              : `Scoped to ${selectedDocIds.length} selected document(s).`}
          </p>
        </div>
      </div>

      {/* Main Chat Panel */}
      <div className="surface-card flex flex-col overflow-hidden lg:col-span-9">
        {/* Header Bar */}
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-900 text-white">
              <Sparkles className="h-4 w-4 text-royal-200" />
            </div>
            <div>
              <p className="text-sm font-semibold text-navy-900">EduGuide AI Study Assistant</p>
              <p className="text-[11px] text-slate-500">
                Grounded RAG answers with document name &amp; page citations
              </p>
            </div>
          </div>
          <Badge variant="blue">
            {selectedDocIds.length === 0
              ? `${documents.length} Docs Active`
              : `${selectedDocIds.length} Selected`}
          </Badge>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto px-5 py-5">
          {messages.length === 0 ? (
            <div className="mx-auto flex h-full max-w-xl flex-col items-center justify-center text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-royal-50 text-royal-600 ring-1 ring-royal-100">
                <Sparkles className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-navy-900">Ask anything from your study materials</h3>
              <p className="mt-1.5 text-sm text-slate-500">
                Select documents in the left panel or upload a new file directly below. Every answer cites exact source pages.
              </p>
              <div className="mt-6 grid w-full gap-2 sm:grid-cols-2">
                {STARTER_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => handleSend(p)}
                    className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-left text-xs font-medium text-slate-700 transition-colors hover:border-royal-200 hover:bg-royal-50/50 hover:text-navy-900"
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-5">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
                >
                  {msg.role === 'user' ? (
                    <div className="max-w-[80%] rounded-2xl rounded-br-sm bg-navy-900 px-4 py-3 text-sm leading-relaxed text-white shadow-sm">
                      {msg.content}
                    </div>
                  ) : (
                    <div className="flex w-full max-w-[92%] items-start gap-3">
                      <div className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-royal-50 text-royal-600 ring-1 ring-royal-100">
                        <Sparkles className="h-4 w-4" />
                      </div>
                      <div className="min-w-0 flex-1 rounded-2xl rounded-tl-sm border border-slate-200 bg-white px-5 py-4 shadow-sm">
                        <MarkdownContent content={msg.content} />

                        {/* Citation Chips */}
                        {msg.citations && msg.citations.length > 0 && (
                          <div className="mt-4 border-t border-slate-100 pt-3">
                            <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                              Citations
                            </p>
                            <div className="flex flex-wrap gap-2">
                              {msg.citations.map((cit, i) => (
                                <button
                                  key={`${msg.id}-c-${i}`}
                                  onClick={() => setActiveCitation(cit)}
                                  className="inline-flex items-center gap-1.5 rounded-md border border-royal-200 bg-royal-50/70 px-2.5 py-1 text-[11px] font-medium text-royal-800 transition-colors hover:bg-royal-100"
                                >
                                  <FileText className="h-3 w-3 shrink-0" />
                                  <span className="max-w-[180px] truncate">{cit.document_name}</span>
                                  <span className="text-royal-600">p. {cit.page_number}</span>
                                </button>
                              ))}
                            </div>
                          </div>
                        )}

                        <div className="mt-3 flex items-center justify-end">
                          <button
                            onClick={() => copyAnswer(msg)}
                            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-slate-500 transition-colors hover:bg-slate-100 hover:text-navy-900"
                          >
                            {copiedId === msg.id ? (
                              <>
                                <Check className="h-3.5 w-3.5 text-emerald-600" />
                                Copied
                              </>
                            ) : (
                              <>
                                <Copy className="h-3.5 w-3.5" />
                                Copy answer
                              </>
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ))}

              {sending && (
                <div className="flex items-start gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-royal-50 text-royal-600">
                    <Loader2 className="h-4 w-4 animate-spin" />
                  </div>
                  <div className="rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-500">
                    Searching FAISS index &amp; synthesizing cited answer...
                  </div>
                </div>
              )}
              <div ref={bottomRef} />
            </div>
          )}
        </div>

        {/* Active Citation Drawer */}
        {activeCitation && (
          <div className="border-t border-royal-200 bg-royal-50/70 px-5 py-3">
            <div className="flex items-start justify-between gap-4">
              <div className="min-w-0">
                <p className="text-xs font-semibold text-navy-900">
                  {activeCitation.document_name} · Page {activeCitation.page_number}
                  {activeCitation.heading ? ` — ${activeCitation.heading}` : ''}
                </p>
                <p className="mt-1 text-xs leading-relaxed text-slate-700">
                  “{activeCitation.snippet}”
                </p>
              </div>
              <button
                onClick={() => setActiveCitation(null)}
                className="shrink-0 text-xs font-medium text-royal-700 hover:underline"
              >
                Close
              </button>
            </div>
          </div>
        )}

        {/* Composer */}
        <div className="border-t border-slate-100 bg-white px-4 py-3">
          <form
            onSubmit={(e) => {
              e.preventDefault()
              handleSend()
            }}
            className="mx-auto flex max-w-3xl items-center gap-2"
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.pptx,.ppt,.txt"
              className="hidden"
              onChange={(e) => handleInlineUpload(e.target.files)}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-500 transition-colors hover:bg-slate-50 hover:text-royal-600"
              title="Upload document directly to chat"
            >
              {uploading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Paperclip className="h-4 w-4" />}
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask a question about your uploaded study notes..."
              className="input-field py-2.5"
              disabled={sending}
            />

            <button
              type="submit"
              disabled={!input.trim() || sending}
              className="btn-primary h-10 shrink-0 px-4"
            >
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
