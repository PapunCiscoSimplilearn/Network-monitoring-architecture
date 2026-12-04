import { createPortal } from 'react-dom'
import { type FormEvent } from 'react'
import { X } from 'lucide-react'
import type { DeviceFormValues, DeviceType, DeviceStatus } from '../types'

interface AddDeviceDialogProps {
  open: boolean
  values: DeviceFormValues
  isSubmitting: boolean
  error: string
  onChange: (values: DeviceFormValues) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  onClose: () => void
}

export function AddDeviceDialog({
  open,
  values,
  isSubmitting,
  error,
  onChange,
  onSubmit,
  onClose,
}: AddDeviceDialogProps) {
  if (!open) return null

  return createPortal(
    <div
      className="dialog-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !isSubmitting) onClose()
      }}
      onKeyDown={(event) => {
        if (event.key === 'Escape' && !isSubmitting) onClose()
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
            onClick={onClose}
          >
            <X size={18} aria-hidden="true" />
          </button>
        </div>
        <form className="device-form" onSubmit={onSubmit}>
          <label>
            Device name
            <input
              autoFocus
              required
              maxLength={120}
              value={values.name}
              onChange={(event) => onChange({ ...values, name: event.target.value })}
              placeholder="Chennai-Edge-Router"
            />
          </label>
          <label>
            Device ID <span className="optional-label">Optional</span>
            <input
              value={values.device_id}
              onChange={(event) => onChange({ ...values, device_id: event.target.value })}
              placeholder="Leave blank to generate a UUID"
            />
          </label>
          <div className="form-row">
            <label>
              Device type
              <select
                value={values.device_type}
                onChange={(event) => onChange({ ...values, device_type: event.target.value as DeviceType })}
              >
                <option value="router">Router</option>
                <option value="switch">Switch</option>
                <option value="server">Server</option>
              </select>
            </label>
            <label>
              Initial status
              <select
                value={values.status}
                onChange={(event) => onChange({ ...values, status: event.target.value as DeviceStatus })}
              >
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
              value={values.ip_address}
              onChange={(event) => onChange({ ...values, ip_address: event.target.value })}
              placeholder="192.168.80.10"
            />
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="form-actions">
            <button className="secondary-button" type="button" disabled={isSubmitting} onClick={onClose}>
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
  )
}