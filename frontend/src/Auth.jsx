
import { useState } from 'react'
import { api } from './api'
import './Auth.css'

function Auth({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSuccess('')

    const normalizedEmail = email.trim().toLowerCase()

    if (!normalizedEmail || !password) {
      setError('Please enter your email and password.')
      return
    }

    if (mode === 'register' && password.length < 12) {
      setError('Registration password must contain at least 12 characters.')
      return
    }

    setLoading(true)

    try {
      if (mode === 'register') {
        await api.register(normalizedEmail, password)

        setMode('login')
        setPassword('')
        setSuccess('Account created. Please log in.')
      } else {
        const result = await api.login(normalizedEmail, password)

        sessionStorage.setItem(
          'nexora_access_token',
          result.access_token,
        )

        await onLogin()
      }
    } catch (err) {
      sessionStorage.removeItem('nexora_access_token')
      setError(err.message || 'Authentication failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-card">
        <div className="auth-brand">
          <div className="brand-mark">N</div>
          <div>
            <span className="brand-name">nexora<span>ai</span></span>
            <span className="brand-caption">INTELLIGENCE WORKSPACE</span>
          </div>
        </div>

        <div className="auth-heading">
          <span className="eyebrow">YOUR AI KNOWLEDGE HUB</span>
          <h1>{mode === 'login' ? 'Welcome back.' : 'Create your account.'}</h1>
          <p>
            {mode === 'login'
              ? 'Sign in to continue to your Nexora workspace.'
              : 'Start turning your documents into knowledge.'}
          </p>
        </div>

        <form className="auth-form" onSubmit={handleSubmit}>
          <label htmlFor="auth-email">Email address</label>
          <input
            id="auth-email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            maxLength={320}
            required
          />

          <label htmlFor="auth-password">Password</label>
          <input
            id="auth-password"
            type="password"
            autoComplete={
              mode === 'login' ? 'current-password' : 'new-password'
            }
            placeholder={
              mode === 'register'
                ? 'At least 12 characters'
                : 'Enter your password'
            }
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            minLength={mode === 'register' ? 12 : 1}
            maxLength={128}
            required
          />

          {error && <div className="auth-error" role="alert">{error}</div>}
          {success && <div className="auth-success" role="status">{success}</div>}

          <button className="primary-button auth-submit" disabled={loading}>
            {loading
              ? 'Please wait...'
              : mode === 'login'
                ? 'Sign in'
                : 'Create account'}
          </button>
        </form>

        <div className="auth-switch">
          {mode === 'login' ? "Don't have an account?" : 'Already registered?'}
          <button
            type="button"
            onClick={() => {
              setMode(mode === 'login' ? 'register' : 'login')
              setError('')
              setSuccess('')
              setPassword('')
            }}
          >
            {mode === 'login' ? 'Create account' : 'Sign in'}
          </button>
        </div>

        <div className="auth-footer">
          Secure authentication powered by Nexora AI
        </div>
      </section>
    </main>
  )
}

export default Auth
