import { createContext, useContext, type AnchorHTMLAttributes } from 'react'
import { ArrowRight } from 'lucide-react'

export const Navigation = createContext<(path: string) => void>(() => {})

export function Link({ href, onClick, ...rest }: AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) {
  const navigate = useContext(Navigation)
  return <a {...rest} href={href} onClick={event => {
    onClick?.(event)
    if (event.defaultPrevented || rest.target || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    navigate(href)
  }}/>
}

export function Next({ href, children }: { href: string; children: React.ReactNode }) {
  return <Link className="primary" href={href}>{children}<ArrowRight size={17}/></Link>
}
