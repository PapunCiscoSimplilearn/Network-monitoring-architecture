import type { DeviceAnalytics, LoadState } from '../types'

interface DeviceAnalyticsPanelProps {
  analytics: DeviceAnalytics | null
  state: LoadState
  error: string
  onRetry: () => void
}

export function DeviceAnalyticsPanel({
  analytics,
  state,
  error,
  onRetry,
}: DeviceAnalyticsPanelProps) {
  const numberFormat = new Intl.NumberFormat()

  return (
    <section className="analytics-panel" aria-labelledby="device-analytics-title">
      <div className="analytics-heading">
        <div>
          <p className="eyebrow">INVENTORY HEALTH</p>
          <h2 id="device-analytics-title">Device analytics</h2>
        </div>
        <span className="analytics-source">SQL aggregates</span>
      </div>
      {state === 'loading' && !analytics ? (
        <div className="analytics-state" role="status">Loading device analytics…</div>
      ) : state === 'error' ? (
        <div className="analytics-state analytics-state--error" role="alert">
          <span>{error}</span>
          <button className="retry-button" type="button" onClick={onRetry}>Retry</button>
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
  )
}