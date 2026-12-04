type Session = { token: string; onUnauthorized: () => void }

let session: Session | null = null

export function setApiSession(next: Session | null) {
  session = next
}

export async function apiRequest(path: string, options: RequestInit = {}, authenticated = true): Promise<Response> {
  if (!path.startsWith('/') || path.startsWith('//')) throw new Error('Invalid API path.')
  const activeSession = session
  if (authenticated && !activeSession) throw new Error('Please sign in again.')
  const headers = new Headers(options.headers)
  if (authenticated && activeSession) headers.set('Authorization', `Bearer ${activeSession.token}`)
  const response = await fetch(path, { ...options, headers, redirect: 'error' })
  if (authenticated && session !== activeSession) throw new DOMException('Session ended.', 'AbortError')
  if (authenticated && response.status === 401 && activeSession) activeSession.onUnauthorized()
  return response
}

export async function apiError(response: Response): Promise<string> {
  if (response.status === 403) return 'You do not have permission to perform this action.'
  if (response.status === 401) return 'Your session has ended. Please sign in again.'
  if (response.status === 422) return 'Please check the information you entered.'
  return `Request failed with HTTP ${response.status}.`
}