import { useEffect, useState } from 'react'
import {
  Activity,
  AlertCircle,
  Network,
  RefreshCw,
  Wifi,
  WifiOff,
} from 'lucide-react'
import './App.css'

type DeviceType = 'router' | 'switch' | 'server'
type DeviceStatus = 'online' | 'offline'

interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

type LoadState = 'loading' | 'ready' | 'error'

function parseDevices(value: unknown): Device[] {
  if (!Array.isArray(value)) {
    throw new Error('The device API returned an invalid response.')
  }

  return value.map((item: unknown) => {
    if (typeof item !== 'object' || item === null) {
      throw new Error('The device API returned an invalid record.')
    }

    const record = item as Record<string, unknown>
    const validType = ['router', 'switch', 'server'].includes(String(record.device_type))
    const validStatus = ['online', 'offline'].includes(String(record.status))
    if (
      typeof record.device_id !== 'string' ||
      typeof record.name !== 'string' ||
      typeof record.ip_address !== 'string' ||
      !validType ||
      !validStatus
    ) {
      throw new Error('The device API returned an invalid record.')
    }

    return {
      device_id: record.device_id,
      name: record.name,
      device_type: record.device_type as DeviceType,
      ip_address: record.ip_address,
      status: record.status as DeviceStatus,
    }
  })
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [errorMessage, setErrorMessage] = useState('')
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setLoadState('loading')
      setErrorMessage('')
      try {
        const response = await fetch('/devices', { signal: controller.signal })
        if (!response.ok) {
          throw new Error(`Device request failed with HTTP ${response.status}.`)
        }
        const data = parseDevices(await response.json())
        setDevices(data)
        setLastUpdated(new Date())
        setLoadState('ready')
      } catch (error) {
        if (controller.signal.aborted) return
        setErrorMessage(
          error instanceof Error ? error.message : 'Unable to load devices.',
        )
        setLoadState('error')
      }
    }

    void loadDevices()
    return () => controller.abort()
  }, [refreshKey])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length
  const numberFormat = new Intl.NumberFormat()
  const updatedLabel = lastUpdated
    ? new Intl.DateTimeFormat(undefined, {
        hour: 'numeric',
        minute: '2-digit',
      }).format(lastUpdated)
    : null

  return (
    <div className="dashboard-shell">
      <header className="topbar">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true">
            <Network size={21} strokeWidth={2.2} />
          </div>
          <span className="brand-name">NetPulse</span>
          <span className="brand-divider" aria-hidden="true" />
          <span className="brand-section">Operations</span>
        </div>
        <div className={`topbar-status topbar-status--${loadState}`} role="status" aria-live="polite">
          <span className="service-dot" aria-hidden="true" />
          <span>
            {loadState === 'ready'
              ? 'API connected'
              : loadState === 'error'
                ? 'API unavailable'
                : 'Connecting to API'}
          </span>
        </div>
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
              onClick={() => setRefreshKey((key) => key + 1)}
            >
              <RefreshCw size={17} aria-hidden="true" />
            </button>
          </div>
        </section>

        <section className="summary-grid" aria-label="Device summary">
          <article className="summary-card summary-card--total">
            <div className="summary-card__topline">
              <span className="summary-label">Total devices</span>
              <span className="summary-icon"><Activity size={18} aria-hidden="true" /></span>
            </div>
            <strong className="summary-value">
              {loadState === 'loading' && devices.length === 0 ? '—' : numberFormat.format(devices.length)}
            </strong>
            <span className="summary-caption">Registered in NetPulse</span>
          </article>
          <article className="summary-card summary-card--online">
            <div className="summary-card__topline">
              <span className="summary-label">Online devices</span>
              <span className="summary-icon"><Wifi size={18} aria-hidden="true" /></span>
            </div>
            <strong className="summary-value">
              {loadState === 'loading' && devices.length === 0 ? '—' : numberFormat.format(onlineCount)}
            </strong>
            <span className="summary-caption">Reported online</span>
          </article>
          <article className="summary-card summary-card--offline">
            <div className="summary-card__topline">
              <span className="summary-label">Offline devices</span>
              <span className="summary-icon"><WifiOff size={18} aria-hidden="true" /></span>
            </div>
            <strong className="summary-value">
              {loadState === 'loading' && devices.length === 0 ? '—' : numberFormat.format(offlineCount)}
            </strong>
            <span className="summary-caption">Reported offline</span>
          </article>
        </section>

        <section className="inventory-section" aria-labelledby="inventory-title">
          <div className="section-heading">
            <div>
              <h2 id="inventory-title">All devices</h2>
              <p>{loadState === 'ready' ? `${numberFormat.format(devices.length)} records` : 'Device records'}</p>
            </div>
            <span className="source-label"><span className="source-dot" />Live inventory</span>
          </div>

          {loadState === 'error' ? (
            <div className="state-panel state-panel--error" role="alert">
              <span className="state-icon state-icon--error"><AlertCircle size={21} aria-hidden="true" /></span>
              <div>
                <h3>Inventory unavailable</h3>
                <p>{errorMessage}</p>
              </div>
              <button className="retry-button" type="button" onClick={() => setRefreshKey((key) => key + 1)}>
                Try again
              </button>
            </div>
          ) : loadState === 'loading' && devices.length === 0 ? (
            <div className="state-panel" role="status" aria-live="polite">
              <span className="loading-spinner" aria-hidden="true" />
              <div>
                <h3>Loading inventory</h3>
                <p>Connecting to the device service…</p>
              </div>
            </div>
          ) : devices.length === 0 ? (
            <div className="state-panel" role="status">
              <span className="state-icon"><Network size={21} aria-hidden="true" /></span>
              <div>
                <h3>No devices registered</h3>
                <p>The inventory is empty.</p>
              </div>
            </div>
          ) : (
            <div className="table-scroll">
              <table className="device-table">
                <caption className="visually-hidden">NetPulse device inventory</caption>
                <thead>
                  <tr>
                    <th scope="col">Device ID</th>
                    <th scope="col">Name</th>
                    <th scope="col">Type</th>
                    <th scope="col">IP address</th>
                    <th scope="col">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {devices.map((device) => (
                    <tr key={device.device_id}>
                      <td className="device-id">{device.device_id}</td>
                      <td className="device-name">{device.name}</td>
                      <td><span className={`type-label type-label--${device.device_type}`}>{device.device_type}</span></td>
                      <td className="device-ip">{device.ip_address}</td>
                      <td>
                        <span className={`status-pill status-pill--${device.status}`}>
                          <span className="status-pill__dot" aria-hidden="true" />
                          {device.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <div className="table-footer">
            <span>Source: FastAPI device service</span>
            <code>GET /devices</code>
          </div>
        </section>
      </main>
      <footer className="page-footer">
        <span>NETPULSE OPERATIONS</span>
        <span>Device status reflects the latest reported state.</span>
      </footer>
    </div>
  )
}

export default App
