import { GraduationCap } from 'lucide-react'

interface LogoProps {
  compact?: boolean
  dark?: boolean
}

export function Logo({ compact = false, dark = false }: LogoProps) {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-navy-900 text-white shadow-sm ring-1 ring-royal-500/20">
        <GraduationCap className="h-5 w-5 text-royal-100" />
      </div>
      {!compact && (
        <div className="flex flex-col leading-none">
          <span className={`text-[15px] font-bold tracking-tight ${dark ? 'text-white' : 'text-navy-900'}`}>
            EduGuide <span className="text-royal-600">AI</span>
          </span>
          <span className={`text-[10px] font-medium tracking-wide ${dark ? 'text-slate-400' : 'text-slate-500'}`}>
            Smart Learning Assistant
          </span>
        </div>
      )}
    </div>
  )
}
