import React from 'react'

function renderInline(text: string): React.ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g)
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**')) {
      return (
        <strong key={idx} className="font-semibold text-navy-900">
          {part.slice(2, -2)}
        </strong>
      )
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return (
        <code
          key={idx}
          className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[12px] text-navy-800"
        >
          {part.slice(1, -1)}
        </code>
      )
    }
    if (part.startsWith('*') && part.endsWith('*')) {
      return (
        <em key={idx} className="italic text-slate-700">
          {part.slice(1, -1)}
        </em>
      )
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>
  })
}

export function MarkdownContent({ content }: { content: string }) {
  const lines = content.split('\n')
  const elements: React.ReactNode[] = []
  let bullets: string[] = []

  const flushBullets = (key: string) => {
    if (bullets.length > 0) {
      elements.push(
        <ul key={key} className="my-2 space-y-1.5 pl-4">
          {bullets.map((b, i) => (
            <li key={i} className="relative pl-2 text-sm leading-relaxed text-slate-700 before:absolute before:-left-2.5 before:top-2 before:h-1.5 before:w-1.5 before:rounded-full before:bg-royal-500">
              {renderInline(b)}
            </li>
          ))}
        </ul>
      )
      bullets = []
    }
  }

  lines.forEach((rawLine, idx) => {
    const line = rawLine.trim()
    if (!line) {
      flushBullets(`b-${idx}`)
      return
    }
    if (line.startsWith('- ') || line.startsWith('* ')) {
      bullets.push(line.slice(2).trim())
      return
    }
    flushBullets(`b-${idx}`)
    if (line.startsWith('### ')) {
      elements.push(
        <h4 key={idx} className="mb-1.5 mt-3 text-sm font-semibold text-navy-900 first:mt-0">
          {renderInline(line.slice(4))}
        </h4>
      )
    } else if (line.startsWith('## ')) {
      elements.push(
        <h3 key={idx} className="mb-2 mt-4 text-base font-semibold text-navy-900 first:mt-0">
          {renderInline(line.slice(3))}
        </h3>
      )
    } else if (line.startsWith('# ')) {
      elements.push(
        <h2 key={idx} className="mb-2 mt-4 text-lg font-bold text-navy-900 first:mt-0">
          {renderInline(line.slice(2))}
        </h2>
      )
    } else {
      elements.push(
        <p key={idx} className="my-1.5 text-sm leading-relaxed text-slate-700">
          {renderInline(line)}
        </p>
      )
    }
  })

  flushBullets('b-end')
  return <div className="space-y-0.5">{elements}</div>
}
