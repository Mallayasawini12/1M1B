import { jsPDF } from 'jspdf'

export function formatBytes(bytes: number): string {
  if (!bytes || bytes <= 0) return '0 B'
  const units = ['B', 'KB', 'MB', 'GB']
  const i = Math.min(units.length - 1, Math.floor(Math.log(bytes) / Math.log(1024)))
  const value = bytes / Math.pow(1024, i)
  return `${value.toFixed(value >= 10 || i === 0 ? 0 : 1)} ${units[i]}`
}

function parseUtcDate(iso: string): Date {
  // SQLite returns naive ISO strings in UTC without a trailing 'Z'
  const hasZone = /[Zz]|[+-]\d{2}:\d{2}$/.test(iso)
  return new Date(hasZone ? iso : `${iso}Z`)
}

export function formatDate(iso?: string | null): string {
  if (!iso) return '—'
  try {
    const d = parseUtcDate(iso)
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
  } catch {
    return iso
  }
}

export function formatRelativeTime(iso?: string | null): string {
  if (!iso) return 'Just now'
  const diffSec = Math.floor((Date.now() - parseUtcDate(iso).getTime()) / 1000)
  if (diffSec < 60) return 'Just now'
  if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`
  if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`
  if (diffSec < 604800) return `${Math.floor(diffSec / 86400)}d ago`
  return formatDate(iso)
}

export function downloadTextFile(filename: string, content: string, mime = 'text/markdown;charset=utf-8') {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export function downloadPdfFile(filename: string, title: string, markdownContent: string, subtitle?: string) {
  const doc = new jsPDF({ unit: 'pt', format: 'a4' })
  const pageWidth = doc.internal.pageSize.getWidth()
  const pageHeight = doc.internal.pageSize.getHeight()
  const margin = 48
  const maxWidth = pageWidth - margin * 2
  let y = 52

  const ensureSpace = (needed: number) => {
    if (y + needed > pageHeight - 52) {
      doc.addPage()
      y = 52
    }
  }

  // Title
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(17)
  doc.setTextColor(11, 23, 48)
  const titleLines = doc.splitTextToSize(title, maxWidth) as string[]
  ensureSpace(titleLines.length * 22 + 12)
  doc.text(titleLines, margin, y)
  y += titleLines.length * 22

  if (subtitle) {
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9.5)
    doc.setTextColor(100, 116, 139)
    const subLines = doc.splitTextToSize(subtitle, maxWidth) as string[]
    ensureSpace(subLines.length * 14 + 8)
    doc.text(subLines, margin, y)
    y += subLines.length * 14 + 4
  }

  doc.setDrawColor(226, 232, 240)
  doc.line(margin, y, pageWidth - margin, y)
  y += 18

  const stripInlineMd = (s: string) =>
    s
      .replace(/\*\*(.+?)\*\*/g, '$1')
      .replace(/\*(.+?)\*/g, '$1')
      .replace(/`(.+?)`/g, '$1')

  for (const rawLine of markdownContent.split('\n')) {
    const line = rawLine.trimEnd()
    if (!line.trim()) {
      y += 8
      continue
    }

    if (line.startsWith('### ')) {
      const text = stripInlineMd(line.slice(4).trim())
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(11.5)
      doc.setTextColor(37, 99, 235)
      const wrapped = doc.splitTextToSize(text, maxWidth) as string[]
      ensureSpace(wrapped.length * 16 + 10)
      y += 6
      doc.text(wrapped, margin, y)
      y += wrapped.length * 16 + 4
    } else if (line.startsWith('## ')) {
      const text = stripInlineMd(line.slice(3).trim())
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(13)
      doc.setTextColor(11, 23, 48)
      const wrapped = doc.splitTextToSize(text, maxWidth) as string[]
      ensureSpace(wrapped.length * 18 + 12)
      y += 8
      doc.text(wrapped, margin, y)
      y += wrapped.length * 18 + 4
    } else if (line.startsWith('# ')) {
      const text = stripInlineMd(line.slice(2).trim())
      doc.setFont('helvetica', 'bold')
      doc.setFontSize(14.5)
      doc.setTextColor(11, 23, 48)
      const wrapped = doc.splitTextToSize(text, maxWidth) as string[]
      ensureSpace(wrapped.length * 20 + 12)
      y += 8
      doc.text(wrapped, margin, y)
      y += wrapped.length * 20 + 6
    } else if (/^\s*[-*]\s+/.test(line)) {
      const text = stripInlineMd(line.replace(/^\s*[-*]\s+/, ''))
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(10.5)
      doc.setTextColor(30, 41, 59)
      const wrapped = doc.splitTextToSize(`•  ${text}`, maxWidth - 10) as string[]
      ensureSpace(wrapped.length * 15 + 4)
      doc.text(wrapped, margin + 8, y)
      y += wrapped.length * 15 + 3
    } else {
      const text = stripInlineMd(line.trim())
      doc.setFont('helvetica', 'normal')
      doc.setFontSize(10.5)
      doc.setTextColor(30, 41, 59)
      const wrapped = doc.splitTextToSize(text, maxWidth) as string[]
      ensureSpace(wrapped.length * 15 + 4)
      doc.text(wrapped, margin, y)
      y += wrapped.length * 15 + 4
    }
  }

  const totalPages = doc.getNumberOfPages()
  for (let p = 1; p <= totalPages; p++) {
    doc.setPage(p)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(8.5)
    doc.setTextColor(148, 163, 184)
    doc.text(`EduGuide AI • Page ${p} of ${totalPages}`, pageWidth - margin, pageHeight - 24, {
      align: 'right',
    })
  }

  doc.save(filename.toLowerCase().endsWith('.pdf') ? filename : `${filename}.pdf`)
}

export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(' ')
}
