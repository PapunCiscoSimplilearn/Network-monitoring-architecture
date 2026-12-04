import type { DeviceAnalytics, LoadState } from '../types'

interface AlertAnalyticsPanelProps {
  analytics: DeviceAnalytics | null
  state: LoadState
  error: string
  onRetry: () => void
}

export function AlertAnalyticsPanel({
  analytics,
  state,
  error,
  onRetry,
}: AlertAnalyticsPanelProps) {
  const numberFormat = new Intl.NumberFormat()

  return (
    <section className="analytics-panel" aria-labelledby="alert-analytics-title">
      <div className="analytics-heading">
        <div>
          <p className="eyebrow">EVENT REVIEW</p>
          <h2 id="alert-analytics-title">Alert analytics</h2>
        </div>
        <span className="analytics-source">Recent signals</span>
      </div>
      {state === 'loading' && !analytics ? (
        <div className="analytics-state" role="status">Loading alert analytics…</div>
      ) : state === 'error' ? (
        <div className="analytics-state analytics-state--error" role="alert">
          <span>{error}</span>
          <button className="retry-button" type="button" onClick={onRetry}>Retry</button>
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
  )
}