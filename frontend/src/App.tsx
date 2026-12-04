import { type FormEvent, useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import {
  Activity,
  AlertCircle,
  Network,
  Plus,
  RefreshCw,
  Search,
  Wifi,
  WifiOff,
  X,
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

interface DeviceSummary {
  total_devices: number
  online_count: number
  offline_count: number
}

interface DeviceTypeAnalytics {
  device_type: DeviceType
  online_count: number
  offline_count: number
}

interface DeviceAlertAnalytics {
  device_id: string
  device_name: string
  alert_count: number
}

interface LatestAlertAnalytics {
  alert_id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}

interface DeviceAnalytics {
  total_devices: number
  online_count: number
  offline_count: number
  device_type_counts: DeviceTypeAnalytics[]
  total_alerts: number
  alert_counts_per_device: DeviceAlertAnalytics[]
  repeated_alert_devices: DeviceAlertAnalytics[]
  latest_alerts: LatestAlertAnalytics[]
}

interface DeviceFormValues {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

const emptyDeviceForm: DeviceFormValues = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}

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

function parseDeviceSummary(value: unknown): DeviceSummary {
  if (
    typeof value !== 'object' ||
    value === null ||
    typeof (value as Record<string, unknown>).total_devices !== 'number' ||
    typeof (value as Record<string, unknown>).online_count !== 'number' ||
    typeof (value as Record<string, unknown>).offline_count !== 'number'
  ) {
    throw new Error('The summary API returned an invalid response.')
  }

  const record = value as Record<string, number>
  return {
    total_devices: record.total_devices,
    online_count: record.online_count,
    offline_count: record.offline_count,
  }
}

function parseDeviceAnalytics(value: unknown): DeviceAnalytics {
  if (typeof value !== 'object' || value === null) {
    throw new Error('The analytics API returned an invalid response.')
  }

  const record = value as Record<string, unknown>
  const validNumber = (field: unknown) => typeof field === 'number' && Number.isFinite(field)
  const validDeviceTypeAnalytics = (item: unknown): item is DeviceTypeAnalytics => {
    if (typeof item !== 'object' || item === null) return false
    const row = item as Record<string, unknown>
    return ['router', 'switch', 'server'].includes(String(row.device_type)) &&
      validNumber(row.online_count) && validNumber(row.offline_count)
  }
  const validDeviceAlert = (item: unknown): item is DeviceAlertAnalytics => {
    if (typeof item !== 'object' || item === null) return false
    const row = item as Record<string, unknown>
    return typeof row.device_id === 'string' && typeof row.device_name === 'string' &&
      validNumber(row.alert_count)
  }
  const validLatestAlert = (item: unknown): item is LatestAlertAnalytics => {
    if (typeof item !== 'object' || item === null) return false
    const row = item as Record<string, unknown>
    return validNumber(row.alert_id) && typeof row.device_id === 'string' &&
      (typeof row.device_name === 'string' || row.device_name === null) &&
      typeof row.message === 'string' && typeof row.timestamp === 'string'
  }

  if (
    !validNumber(record.total_devices) ||
    !validNumber(record.online_count) ||
    !validNumber(record.offline_count) ||
    !validNumber(record.total_alerts) ||
    !Array.isArray(record.device_type_counts) ||
    !record.device_type_counts.every(validDeviceTypeAnalytics) ||
    !Array.isArray(record.alert_counts_per_device) ||
    !record.alert_counts_per_device.every(validDeviceAlert) ||
    !Array.isArray(record.repeated_alert_devices) ||
    !record.repeated_alert_devices.every(validDeviceAlert) ||
    !Array.isArray(record.latest_alerts) ||
    !record.latest_alerts.every(validLatestAlert)
  ) {
    throw new Error('The analytics API returned an invalid response.')
  }

  return value as DeviceAnalytics
}

async function responseError(response: Response): Promise<string> {
  const body: unknown = await response.json().catch(() => null)
  if (typeof body !== 'object' || body === null || !('detail' in body)) {
    return `Request failed with HTTP ${response.status}.`
  }

  const detail = body.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((item: unknown) => {
        if (typeof item !== 'object' || item === null || !('msg' in item)) return ''
        return String(item.msg)
      })
      .filter(Boolean)
      .join(' ')
  }
  return `Request failed with HTTP ${response.status}.`
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [summary, setSummary] = useState<DeviceSummary | null>(null)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsState, setAnalyticsState] = useState<LoadState>('loading')
  const [analyticsError, setAnalyticsError] = useState('')
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [errorMessage, setErrorMessage] = useState('')
  const [summaryError, setSummaryError] = useState('')
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<DeviceStatus | 'all'>('all')
  const [typeFilter, setTypeFilter] = useState<DeviceType | 'all'>('all')
  const [isAddFormOpen, setIsAddFormOpen] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [formValues, setFormValues] = useState<DeviceFormValues>(emptyDeviceForm)

  useEffect(() => {
    const controller = new AbortController()
    const query = new URLSearchParams()
    if (search.trim()) query.set('search', search.trim())
    if (statusFilter !== 'all') query.set('status', statusFilter)
    if (typeFilter !== 'all') query.set('device_type', typeFilter)
    const queryString = query.toString()

    async function loadDevices() {
      setLoadState('loading')
      setErrorMessage('')
      try {
        const response = await fetch(`/devices${queryString ? `?${queryString}` : ''}`, {
          signal: controller.signal,
        })
        if (!response.ok) {
          throw new Error(await responseError(response))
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
  }, [refreshKey, search, statusFilter, typeFilter])

  useEffect(() => {
    const controller = new AbortController()

    async function loadSummary() {
      setSummaryError('')
      try {
        const response = await fetch('/devices/summary', { signal: controller.signal })
        if (!response.ok) throw new Error(`Summary request failed with HTTP ${response.status}.`)
        setSummary(parseDeviceSummary(await response.json()))
      } catch (error) {
        if (controller.signal.aborted) return
        setSummaryError(error instanceof Error ? error.message : 'Unable to load device summary.')
      }
    }

    void loadSummary()
    return () => controller.abort()
  }, [refreshKey])

  useEffect(() => {
    const controller = new AbortController()

    async function loadAnalytics() {
      setAnalyticsState('loading')
      setAnalyticsError('')
      try {
        const response = await fetch('/analytics/devices', { signal: controller.signal })
        if (!response.ok) throw new Error(await responseError(response))
        setAnalytics(parseDeviceAnalytics(await response.json()))
        setAnalyticsState('ready')
      } catch (error) {
        if (controller.signal.aborted) return
        setAnalyticsError(error instanceof Error ? error.message : 'Unable to load device analytics.')
        setAnalyticsState('error')
      }
    }

    void loadAnalytics()
    return () => controller.abort()
  }, [refreshKey])

  async function handleAddDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setIsSubmitting(true)
    setFormError('')
    setSuccessMessage('')

    const payload = {
      ...(formValues.device_id.trim() ? { device_id: formValues.device_id.trim() } : {}),
      name: formValues.name.trim(),
      device_type: formValues.device_type,
      ip_address: formValues.ip_address.trim(),
      status: formValues.status,
    }

    try {
      const response = await fetch('/devices', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!response.ok) {
        const detail = await responseError(response)
        throw new Error(response.status === 409
          ? 'That device ID already exists. Use a unique UUID or leave the ID blank.'
          : detail)
      }

      setFormValues(emptyDeviceForm)
      setIsAddFormOpen(false)
      setSuccessMessage(`${formValues.name.trim()} was added to the inventory.`)
      setRefreshKey((key) => key + 1)
    } catch (error) {
      setFormError(error instanceof TypeError
        ? 'Could not reach the API. Confirm the FastAPI server is running.'
        : error instanceof Error
          ? error.message
          : 'Unable to add this device.')
    } finally {
      setIsSubmitting(false)
    }
  }

  const hasActiveFilters = Boolean(search.trim()) || statusFilter !== 'all' || typeFilter !== 'all'
  const apiUnavailable = loadState === 'error' || Boolean(summaryError)
  const apiState = loadState === 'loading' && devices.length === 0
    ? 'loading'
    : apiUnavailable
      ? 'error'
      : 'ready'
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
        <div className={`topbar-status topbar-status--${apiState}`} role="status" aria-live="polite">
          <span className="service-dot" aria-hidden="true" />
          <span>
            {apiState === 'ready'
              ? 'API connected'
              : apiState === 'error'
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
                onClick={() => setRefreshKey((key) => key + 1)}
              >
                <RefreshCw size={17} aria-hidden="true" />
              </button>
            </div>
            <button
              className="primary-button"
              type="button"
              onClick={() => {
                setFormError('')
                setSuccessMessage('')
                setIsAddFormOpen(true)
              }}
            >
              <Plus size={17} aria-hidden="true" />
              Add Device
            </button>
          </div>
        </section>

        {successMessage && (
          <div className="success-banner" role="status" aria-live="polite">
            {successMessage}
            <button type="button" className="banner-close" aria-label="Dismiss message" onClick={() => setSuccessMessage('')}>
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        )}

        <section className="summary-grid" aria-label="Device summary">
          <article className="summary-card summary-card--total">
            <div className="summary-card__topline">
              <span className="summary-label">Total devices</span>
              <span className="summary-icon"><Activity size={18} aria-hidden="true" /></span>
            </div>
            <strong className="summary-value">
              {!summary ? '—' : numberFormat.format(summary.total_devices)}
            </strong>
            <span className="summary-caption">Registered in NetPulse</span>
          </article>
          <article className="summary-card summary-card--online">
            <div className="summary-card__topline">
              <span className="summary-label">Online devices</span>
              <span className="summary-icon"><Wifi size={18} aria-hidden="true" /></span>
            </div>
            <strong className="summary-value">
              {!summary ? '—' : numberFormat.format(summary.online_count)}
            </strong>
            <span className="summary-caption">Reported online</span>
          </article>
          <article className="summary-card summary-card--offline">
            <div className="summary-card__topline">
              <span className="summary-label">Offline devices</span>
              <span className="summary-icon"><WifiOff size={18} aria-hidden="true" /></span>
            </div>
            <strong className="summary-value">
              {!summary ? '—' : numberFormat.format(summary.offline_count)}
            </strong>
            <span className="summary-caption">Reported offline</span>
          </article>
        </section>

        <section className="analytics-grid" aria-label="Device and alert analytics">
          <section className="analytics-panel" aria-labelledby="device-analytics-title">
            <div className="analytics-heading">
              <div>
                <p className="eyebrow">INVENTORY HEALTH</p>
                <h2 id="device-analytics-title">Device analytics</h2>
              </div>
              <span className="analytics-source">SQL aggregates</span>
            </div>
            {analyticsState === 'loading' && !analytics ? (
              <div className="analytics-state" role="status">Loading device analytics…</div>
            ) : analyticsState === 'error' ? (
              <div className="analytics-state analytics-state--error" role="alert">
                <span>{analyticsError}</span>
                <button className="retry-button" type="button" onClick={() => setRefreshKey((key) => key + 1)}>
                  Retry
                </button>
              </div>
            ) : analytics ? (
              <div className="device-chart">
                <div className="chart-legend" aria-label="Chart legend">
                  <span><i className="legend-dot legend-dot--online" />Online</span>
                  <span><i className="legend-dot legend-dot--offline" />Offline</span>
                </div>
                {analytics.device_type_counts.map((item) => {
                  const total = item.online_count + item.offline_count
                  const onlineWidth = total ? (item.online_count / total) * 100 : 0
                  const offlineWidth = total ? (item.offline_count / total) * 100 : 0
                  return (
                    <div className="device-chart-row" key={item.device_type}>
                      <div className="device-chart-label">
                        <strong>{item.device_type}</strong>
                        <span>{numberFormat.format(total)} devices</span>
                      </div>
                      <div
                        className="stacked-bar"
                        role="img"
                        aria-label={`${item.device_type}: ${item.online_count} online, ${item.offline_count} offline`}
                      >
                        <span className="stacked-bar__online" style={{ width: `${onlineWidth}%` }} />
                        <span className="stacked-bar__offline" style={{ width: `${offlineWidth}%` }} />
                      </div>
                      <div className="device-chart-counts">
                        <span>{item.online_count} online</span>
                        <span>{item.offline_count} offline</span>
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="analytics-state">No device analytics available.</div>
            )}
          </section>

          <section className="analytics-panel" aria-labelledby="alert-analytics-title">
            <div className="analytics-heading">
              <div>
                <p className="eyebrow">EVENT REVIEW</p>
                <h2 id="alert-analytics-title">Alert analytics</h2>
              </div>
              <span className="analytics-source">Recent signals</span>
            </div>
            {analyticsState === 'loading' && !analytics ? (
              <div className="analytics-state" role="status">Loading alert analytics…</div>
            ) : analyticsState === 'error' ? (
              <div className="analytics-state analytics-state--error" role="alert">
                <span>{analyticsError}</span>
                <button className="retry-button" type="button" onClick={() => setRefreshKey((key) => key + 1)}>
                  Retry
                </button>
              </div>
            ) : analytics ? (
              <div className="alert-analytics-body">
                <div className="alert-metrics">
                  <div>
                    <span>Total alerts</span>
                    <strong>{numberFormat.format(analytics.total_alerts)}</strong>
                  </div>
                  <div>
                    <span>Repeated-alert devices</span>
                    <strong>{numberFormat.format(analytics.repeated_alert_devices.length)}</strong>
                  </div>
                </div>
                <div className="alert-detail-grid">
                  <section aria-labelledby="repeated-alerts-title">
                    <div className="mini-section-heading">
                      <h3 id="repeated-alerts-title">Repeated alerts</h3>
                      <span>More than one event</span>
                    </div>
                    {analytics.repeated_alert_devices.length ? (
                      <div className="repeated-alert-list">
                        {analytics.repeated_alert_devices.map((item) => (
                          <div className="repeated-alert-row" key={item.device_id}>
                            <div>
                              <strong>{item.device_name}</strong>
                              <span>{item.device_id}</span>
                            </div>
                            <b>{item.alert_count}</b>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="analytics-empty">No repeated-alert devices.</p>
                    )}
                  </section>
                  <section aria-labelledby="latest-alerts-title">
                    <div className="mini-section-heading">
                      <h3 id="latest-alerts-title">Latest alerts</h3>
                      <span>Newest per device</span>
                    </div>
                    {analytics.latest_alerts.length ? (
                      <ol className="latest-alert-list">
                        {analytics.latest_alerts.map((item) => (
                          <li key={item.alert_id}>
                            <div className="latest-alert-topline">
                              <strong>{item.device_name ?? 'Unknown device'}</strong>
                              <time dateTime={item.timestamp}>
                                {new Intl.DateTimeFormat(undefined, {
                                  dateStyle: 'medium',
                                  timeStyle: 'short',
                                }).format(new Date(item.timestamp))}
                              </time>
                            </div>
                            <p>{item.message}</p>
                          </li>
                        ))}
                      </ol>
                    ) : (
                      <p className="analytics-empty">No alert records yet.</p>
                    )}
                  </section>
                </div>
              </div>
            ) : (
              <div className="analytics-state">No alert analytics available.</div>
            )}
          </section>
        </section>

        <section className="inventory-section" aria-labelledby="inventory-title">
          <div className="section-heading">
            <div>
              <h2 id="inventory-title">All devices</h2>
              <p>{loadState === 'ready'
                ? `${numberFormat.format(devices.length)} ${hasActiveFilters ? 'matching ' : ''}records`
                : 'Device records'}</p>
            </div>
            <span className="source-label"><span className="source-dot" />Live inventory</span>
          </div>

          <div className="filter-toolbar">
            <label className="search-control">
              <Search size={17} aria-hidden="true" />
              <span className="visually-hidden">Search devices</span>
              <input
                type="search"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search name, IP, or device ID"
              />
            </label>
            <label className="filter-control">
              <span>Status</span>
              <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value as DeviceStatus | 'all')}>
                <option value="all">All statuses</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label className="filter-control">
              <span>Device type</span>
              <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value as DeviceType | 'all')}>
                <option value="all">All types</option>
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            {hasActiveFilters && (
              <button
                className="clear-filters-button"
                type="button"
                onClick={() => {
                  setSearch('')
                  setStatusFilter('all')
                  setTypeFilter('all')
                }}
              >
                Clear filters
              </button>
            )}
          </div>

          {summaryError && <p className="summary-error" role="status">Device totals could not be refreshed.</p>}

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
          ) : loadState === 'ready' && devices.length === 0 ? (
            <div className="state-panel" role="status">
              <span className="state-icon"><Network size={21} aria-hidden="true" /></span>
              <div>
                <h3>{hasActiveFilters ? 'No matching devices' : 'No devices registered'}</h3>
                <p>{hasActiveFilters ? 'Try another search or clear the selected filters.' : 'The inventory is empty.'}</p>
              </div>
              {hasActiveFilters && (
                <button className="retry-button" type="button" onClick={() => {
                  setSearch('')
                  setStatusFilter('all')
                  setTypeFilter('all')
                }}>
                  Clear filters
                </button>
              )}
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
            <code>GET /devices{hasActiveFilters ? '?filters' : ''}</code>
          </div>
        </section>
      </main>
      <footer className="page-footer">
        <span>NETPULSE OPERATIONS</span>
        <span>Device status reflects the latest reported state.</span>
      </footer>

      {isAddFormOpen && createPortal(
        <div
          className="dialog-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget && !isSubmitting) setIsAddFormOpen(false)
          }}
          onKeyDown={(event) => {
            if (event.key === 'Escape' && !isSubmitting) setIsAddFormOpen(false)
          }}
        >
          <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="add-device-title">
            <div className="dialog-heading">
              <div>
                <p className="eyebrow">DEVICE REGISTRATION</p>
                <h2 id="add-device-title">Add a device</h2>
              </div>
              <button
                className="icon-button"
                type="button"
                aria-label="Close form"
                disabled={isSubmitting}
                onClick={() => setIsAddFormOpen(false)}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <form className="device-form" onSubmit={handleAddDevice}>
              <label>
                Device name
                <input
                  autoFocus
                  required
                  maxLength={120}
                  value={formValues.name}
                  onChange={(event) => setFormValues({ ...formValues, name: event.target.value })}
                  placeholder="Chennai-Edge-Router"
                />
              </label>
              <label>
                Device ID <span className="optional-label">Optional</span>
                <input
                  value={formValues.device_id}
                  onChange={(event) => setFormValues({ ...formValues, device_id: event.target.value })}
                  placeholder="Leave blank to generate a UUID"
                />
              </label>
              <div className="form-row">
                <label>
                  Device type
                  <select value={formValues.device_type} onChange={(event) => setFormValues({ ...formValues, device_type: event.target.value as DeviceType })}>
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="server">Server</option>
                  </select>
                </label>
                <label>
                  Initial status
                  <select value={formValues.status} onChange={(event) => setFormValues({ ...formValues, status: event.target.value as DeviceStatus })}>
                    <option value="online">Online</option>
                    <option value="offline">Offline</option>
                  </select>
                </label>
              </div>
              <label>
                IPv4 address
                <input
                  required
                  inputMode="decimal"
                  pattern="^(?:(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])\.){3}(?:25[0-5]|2[0-4][0-9]|1?[0-9]?[0-9])$"
                  title="Enter a valid IPv4 address"
                  value={formValues.ip_address}
                  onChange={(event) => setFormValues({ ...formValues, ip_address: event.target.value })}
                  placeholder="192.168.80.10"
                />
              </label>
              {formError && <p className="form-error" role="alert">{formError}</p>}
              <div className="form-actions">
                <button className="secondary-button" type="button" disabled={isSubmitting} onClick={() => setIsAddFormOpen(false)}>
                  Cancel
                </button>
                <button className="primary-button" type="submit" disabled={isSubmitting}>
                  {isSubmitting ? 'Adding device…' : 'Add device'}
                </button>
              </div>
            </form>
          </section>
        </div>,
        document.body,
      )}
    </div>
  )
}

export default App
