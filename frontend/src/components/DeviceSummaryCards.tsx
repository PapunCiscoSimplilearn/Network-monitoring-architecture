import { Activity, Wifi, WifiOff } from 'lucide-react'
import type { DeviceSummary } from '../types'

interface DeviceSummaryCardsProps {
  summary: DeviceSummary | null
}

export function DeviceSummaryCards({ summary }: DeviceSummaryCardsProps) {
  const numberFormat = new Intl.NumberFormat()

  return (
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
  )
}