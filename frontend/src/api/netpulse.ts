import type {
  Device,
  DeviceAnalytics,
  DeviceFormValues,
  DeviceStatus,
  DeviceSummary,
  DeviceType,
} from '../types'

const DEVICE_TYPES: DeviceType[] = ['router', 'switch', 'server']
const DEVICE_STATUSES: DeviceStatus[] = ['online', 'offline']

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

function parseDevices(value: unknown): Device[] {
  if (!Array.isArray(value)) {
    throw new Error('The device API returned an invalid response.')
  }

  return value.map((item: unknown) => {
    if (!isRecord(item)) {
      throw new Error('The device API returned an invalid record.')
    }

    if (
      typeof item.device_id !== 'string' ||
      typeof item.name !== 'string' ||
      typeof item.ip_address !== 'string' ||
      !DEVICE_TYPES.includes(item.device_type as DeviceType) ||
      !DEVICE_STATUSES.includes(item.status as DeviceStatus)
    ) {
      throw new Error('The device API returned an invalid record.')
    }

    return {
      device_id: item.device_id,
      name: item.name,
      device_type: item.device_type as DeviceType,
      ip_address: item.ip_address,
      status: item.status as DeviceStatus,
    }
  })
}

function parseDeviceSummary(value: unknown): DeviceSummary {
  if (
    !isRecord(value) ||
    !isFiniteNumber(value.total_devices) ||
    !isFiniteNumber(value.online_count) ||
    !isFiniteNumber(value.offline_count)
  ) {
    throw new Error('The summary API returned an invalid response.')
  }

  return {
    total_devices: value.total_devices,
    online_count: value.online_count,
    offline_count: value.offline_count,
  }
}

function parseDeviceAnalytics(value: unknown): DeviceAnalytics {
  if (!isRecord(value)) {
    throw new Error('The analytics API returned an invalid response.')
  }

  const isTypeCount = (item: unknown) =>
    isRecord(item) &&
    DEVICE_TYPES.includes(item.device_type as DeviceType) &&
    isFiniteNumber(item.online_count) &&
    isFiniteNumber(item.offline_count)
  const isAlertCount = (item: unknown) =>
    isRecord(item) &&
    typeof item.device_id === 'string' &&
    typeof item.device_name === 'string' &&
    isFiniteNumber(item.alert_count)
  const isLatestAlert = (item: unknown) =>
    isRecord(item) &&
    isFiniteNumber(item.alert_id) &&
    typeof item.device_id === 'string' &&
    (typeof item.device_name === 'string' || item.device_name === null) &&
    typeof item.message === 'string' &&
    typeof item.timestamp === 'string'

  if (
    !isFiniteNumber(value.total_devices) ||
    !isFiniteNumber(value.online_count) ||
    !isFiniteNumber(value.offline_count) ||
    !isFiniteNumber(value.total_alerts) ||
    !Array.isArray(value.device_type_counts) ||
    !value.device_type_counts.every(isTypeCount) ||
    !Array.isArray(value.alert_counts_per_device) ||
    !value.alert_counts_per_device.every(isAlertCount) ||
    !Array.isArray(value.repeated_alert_devices) ||
    !value.repeated_alert_devices.every(isAlertCount) ||
    !Array.isArray(value.latest_alerts) ||
    !value.latest_alerts.every(isLatestAlert)
  ) {
    throw new Error('The analytics API returned an invalid response.')
  }

  return value as unknown as DeviceAnalytics
}

async function responseError(response: Response): Promise<string> {
  const body: unknown = await response.json().catch(() => null)
  if (!isRecord(body) || !('detail' in body)) {
    return `Request failed with HTTP ${response.status}.`
  }

  if (typeof body.detail === 'string') return body.detail
  if (Array.isArray(body.detail)) {
    return body.detail
      .map((item: unknown) => isRecord(item) && 'msg' in item ? String(item.msg) : '')
      .filter(Boolean)
      .join(' ')
  }
  return `Request failed with HTTP ${response.status}.`
}

async function jsonResponse(response: Response): Promise<unknown> {
  if (!response.ok) throw new Error(await responseError(response))
  return response.json()
}

export async function getDevices(
  filters: { search: string; status: DeviceStatus | 'all'; type: DeviceType | 'all' },
  signal: AbortSignal,
): Promise<Device[]> {
  const query = new URLSearchParams()
  if (filters.search.trim()) query.set('search', filters.search.trim())
  if (filters.status !== 'all') query.set('status', filters.status)
  if (filters.type !== 'all') query.set('device_type', filters.type)

  const queryString = query.toString()
  const response = await fetch(`/devices${queryString ? `?${queryString}` : ''}`, { signal })
  return parseDevices(await jsonResponse(response))
}

export async function getDeviceSummary(signal: AbortSignal): Promise<DeviceSummary> {
  const response = await fetch('/devices/summary', { signal })
  return parseDeviceSummary(await jsonResponse(response))
}

export async function getDeviceAnalytics(signal: AbortSignal): Promise<DeviceAnalytics> {
  const response = await fetch('/analytics/devices', { signal })
  return parseDeviceAnalytics(await jsonResponse(response))
}

export async function createDevice(values: DeviceFormValues): Promise<void> {
  const payload = {
    ...(values.device_id.trim() ? { device_id: values.device_id.trim() } : {}),
    name: values.name.trim(),
    device_type: values.device_type,
    ip_address: values.ip_address.trim(),
    status: values.status,
  }
  const response = await fetch('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })

  if (response.status === 409) {
    throw new Error('That device ID already exists. Use a unique UUID or leave the ID blank.')
  }
  if (!response.ok) throw new Error(await responseError(response))
}