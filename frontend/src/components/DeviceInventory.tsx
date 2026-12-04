import { AlertCircle, Network, Search } from 'lucide-react'
import type { Device, DeviceStatus, DeviceType, LoadState } from '../types'

interface DeviceInventoryProps {
  devices: Device[]
  loadState: LoadState
  errorMessage: string
  summaryError: string
  search: string
  statusFilter: DeviceStatus | 'all'
  typeFilter: DeviceType | 'all'
  onSearchChange: (value: string) => void
  onStatusChange: (value: DeviceStatus | 'all') => void
  onTypeChange: (value: DeviceType | 'all') => void
  onClearFilters: () => void
  onRetry: () => void
  canEdit: boolean
  updatingId: string | null
  updateError: string
  onUpdateStatus: (device: Device, status: DeviceStatus) => void
}

export function DeviceInventory({
  devices,
  loadState,
  errorMessage,
  summaryError,
  search,
  statusFilter,
  typeFilter,
  onSearchChange,
  onStatusChange,
  onTypeChange,
  onClearFilters,
  onRetry,
  canEdit,
  updatingId,
  updateError,
  onUpdateStatus,
}: DeviceInventoryProps) {
  const hasActiveFilters = Boolean(search.trim()) || statusFilter !== 'all' || typeFilter !== 'all'
  const numberFormat = new Intl.NumberFormat()

  return (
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
            onChange={(event) => onSearchChange(event.target.value)}
            placeholder="Search name, IP, or device ID"
          />
        </label>
        <label className="filter-control">
          <span>Status</span>
          <select
            value={statusFilter}
            onChange={(event) => onStatusChange(event.target.value as DeviceStatus | 'all')}
          >
            <option value="all">All statuses</option>
            <option value="online">Online</option>
            <option value="offline">Offline</option>
          </select>
        </label>
        <label className="filter-control">
          <span>Device type</span>
          <select
            value={typeFilter}
            onChange={(event) => onTypeChange(event.target.value as DeviceType | 'all')}
          >
            <option value="all">All types</option>
            <option value="router">Router</option>
            <option value="switch">Switch</option>
            <option value="server">Server</option>
          </select>
        </label>
        {hasActiveFilters && (
          <button className="clear-filters-button" type="button" onClick={onClearFilters}>
            Clear filters
          </button>
        )}
      </div>

      {summaryError && <p className="summary-error" role="status">Device totals could not be refreshed.</p>}
      {updateError && <p className="summary-error" role="alert">{updateError}</p>}

      {loadState === 'error' ? (
        <div className="state-panel state-panel--error" role="alert">
          <span className="state-icon state-icon--error"><AlertCircle size={21} aria-hidden="true" /></span>
          <div>
            <h3>Inventory unavailable</h3>
            <p>{errorMessage}</p>
          </div>
          <button className="retry-button" type="button" onClick={onRetry}>Try again</button>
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
            <button className="retry-button" type="button" onClick={onClearFilters}>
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
                    {canEdit && <select className="status-editor" aria-label={`Change status for ${device.name}`} value={device.status} disabled={updatingId !== null} onChange={(event) => onUpdateStatus(device, event.target.value as DeviceStatus)}><option value="online">Online</option><option value="offline">Offline</option></select>}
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
  )
}