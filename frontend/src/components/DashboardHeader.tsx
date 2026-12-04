import {
  Network,
  Plus,
  RefreshCw,
  X,
  LogOut,
} from 'lucide-react'
import { useAuth } from '../AuthContext'
import type { LoadState } from '../types'
import type { ReactNode } from 'react'

interface DashboardHeaderProps {
  children: ReactNode
  apiState: LoadState
  loadState: LoadState
  lastUpdated: Date | null
  successMessage: string
  onRefresh: () => void
  onAddDevice: () => void
  onDismissSuccess: () => void
}

export function DashboardHeader({
  children,
  apiState,
  loadState,
  lastUpdated,
  successMessage,
  onRefresh,
  onAddDevice,
  onDismissSuccess,
}: DashboardHeaderProps) {
  const { user, logout } = useAuth()
  const updatedLabel = lastUpdated
    ? new Intl.DateTimeFormat(undefined, {
        hour: 'numeric',
        minute: '2-digit',
      }).format(lastUpdated)
    : null

  return (
    <>
      <header className="topbar">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">
            <Network size={21} strokeWidth={2.2} />
          </div>
          <span className="brand-name">NetPulse</span>
          <span className="brand-divider" aria-hidden="true" />
          <span className="brand-section">Operations</span>
        </div>
        <div className="account-controls"><div className={`topbar-status topbar-status--${apiState}`} role="status" aria-live="polite">
          <span className="service-dot" aria-hidden="true" />
          <span>
            {apiState === 'ready'
              ? 'API connected'
              : apiState === 'error'
                ? 'API unavailable'
                : 'Connecting to API'}
          </span>
        </div><span className="account-name">{user?.username} <span>{user?.role}</span></span><button className="logout-button" type="button" onClick={logout}><LogOut size={15} /> Logout</button></div>
      </header>

      <main className="main-content">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">NETWORK OPERATIONS / INVENTORY</p>
            <h1 id="page-title">Device inventory</h1>
            <p className="page-description">
              Network assets and their current reported status.
            </p>
          </div>
          <div className="heading-actions">
            <div className="sync-controls">
              <div className="sync-state" aria-live="polite">
                {loadState === 'loading' ? (
                  <><span className="sync-pulse" />Refreshing inventory</>
                ) : updatedLabel ? (
                  <>Updated at <time>{updatedLabel}</time></>
                ) : (
                  'Awaiting data'
                )}
              </div>
              <button
                className="icon-button"
                type="button"
                title="Refresh inventory"
                aria-label="Refresh inventory"
                disabled={loadState === 'loading'}
                onClick={onRefresh}
              >
                <RefreshCw size={17} aria-hidden="true" />
              </button>
            </div>
            {user?.role === 'admin' && <button className="primary-button" type="button" onClick={onAddDevice}>
              <Plus size={17} aria-hidden="true" />
              Add Device
            </button>}
          </div>
        </section>

        {successMessage && (
          <div className="success-banner" role="status" aria-live="polite">
            {successMessage}
            <button
              type="button"
              className="banner-close"
              aria-label="Dismiss message"
              onClick={onDismissSuccess}
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        )}
        {children}
      </main>
    </>
  )
}