export type DeviceType = 'router' | 'switch' | 'server'
export type DeviceStatus = 'online' | 'offline'
export type LoadState = 'loading' | 'ready' | 'error'

export interface Device {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export interface DeviceSummary {
  total_devices: number
  online_count: number
  offline_count: number
}

export interface DeviceTypeAnalytics {
  device_type: DeviceType
  online_count: number
  offline_count: number
}

export interface DeviceAlertAnalytics {
  device_id: string
  device_name: string
  alert_count: number
}

export interface LatestAlertAnalytics {
  alert_id: number
  device_id: string
  device_name: string | null
  message: string
  timestamp: string
}

export interface DeviceAnalytics {
  total_devices: number
  online_count: number
  offline_count: number
  device_type_counts: DeviceTypeAnalytics[]
  total_alerts: number
  alert_counts_per_device: DeviceAlertAnalytics[]
  repeated_alert_devices: DeviceAlertAnalytics[]
  latest_alerts: LatestAlertAnalytics[]
}

export interface DeviceFormValues {
  device_id: string
  name: string
  device_type: DeviceType
  ip_address: string
  status: DeviceStatus
}

export const EMPTY_DEVICE_FORM: DeviceFormValues = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}