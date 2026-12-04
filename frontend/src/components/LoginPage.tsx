import { useState } from 'react'
import type { FormEvent } from 'react'
import { Eye, EyeOff, Network, ArrowRight } from 'lucide-react'
import { useAuth } from '../AuthContext'

export function LoginPage() {
  const { login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      await login(username, password)
      setPassword('')
    } catch (caught) {
      setPassword('')
      setError(caught instanceof TypeError ? 'Unable to reach the service. Please try again.' :
        'Unable to sign in. Check your credentials and try again.')
    } finally {
      setLoading(false)
    }
  }

  return <main className="login-page">
    <div className="login-topbar"><div className="login-brand"><span className="login-brand-mark"><Network size={20} /></span>NetPulse</div><span>NETWORK OPERATIONS</span></div>
    <div className="login-content">
      <div className="login-intro"><span className="login-kicker">SECURE ACCESS / NETPULSE</span><h1>Welcome back.</h1><p>Sign in to your network operations workspace.</p></div>
      <form className="login-form" onSubmit={submit}>
        <div className="login-form-heading"><h2>Sign in</h2><span>Account access</span></div>
        <label htmlFor="username">Username</label><input id="username" autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} required maxLength={150} />
        <label htmlFor="password">Password</label><div className="password-field"><input id="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" value={password} onChange={(event) => setPassword(event.target.value)} required maxLength={1024} /><button type="button" title={showPassword ? 'Hide password' : 'Show password'} aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={18} /> : <Eye size={18} />}</button></div>
        {error && <p className="login-error" role="alert">{error}</p>}
        <button className="login-submit" disabled={loading} type="submit">{loading ? 'Signing in...' : 'Sign in'} <ArrowRight size={17} /></button>
      </form>
    </div>
    <div className="login-footer">NETPULSE <span> / </span> OPERATIONS CONSOLE</div>
  </main>
}