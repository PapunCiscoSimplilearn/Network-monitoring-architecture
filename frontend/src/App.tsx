import { type FormEvent, useEffect, useState } from 'react'
import { createDevice, getDeviceAnalytics, getDeviceSummary, getDevices, updateDeviceStatus } from './api/netpulse'
import { useAuth } from './AuthContext'
import { LoginPage } from './components/LoginPage'
import { AddDeviceDialog } from './components/AddDeviceDialog'
import { AlertAnalyticsPanel } from './components/AlertAnalyticsPanel'
import { DashboardHeader } from './components/DashboardHeader'
import { DeviceAnalyticsPanel } from './components/DeviceAnalyticsPanel'
import { DeviceInventory } from './components/DeviceInventory'
import { DeviceSummaryCards } from './components/DeviceSummaryCards'
import { EMPTY_DEVICE_FORM } from './types'
import type { Device, DeviceAnalytics, DeviceFormValues, DeviceStatus, DeviceSummary, DeviceType, LoadState } from './types'
import './App.css'

function App() {
  const { user } = useAuth()
  return user ? <Dashboard /> : <LoginPage />
}

function Dashboard() {
  const { user } = useAuth()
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
  const [formValues, setFormValues] = useState<DeviceFormValues>(EMPTY_DEVICE_FORM)
  const [updatingId, setUpdatingId] = useState<string | null>(null)
  const [updateError, setUpdateError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadDevices() {
      setLoadState('loading')
      setErrorMessage('')
      try {
        const data = await getDevices({ search, status: statusFilter, type: typeFilter }, controller.signal)
        setDevices(data)
        setLastUpdated(new Date())
        setLoadState('ready')
      } catch (error) {
        if (controller.signal.aborted) return
        setErrorMessage(error instanceof Error ? error.message : 'Unable to load devices.')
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
        setSummary(await getDeviceSummary(controller.signal))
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
        setAnalytics(await getDeviceAnalytics(controller.signal))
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

    try {
      await createDevice(formValues)
      setFormValues(EMPTY_DEVICE_FORM)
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

  function refresh() {
    setRefreshKey((key) => key + 1)
  }

  async function handleStatusChange(device: Device, status: DeviceStatus) {
    setUpdatingId(device.device_id)
    setUpdateError('')
    try {
      await updateDeviceStatus(device.device_id, status)
      setRefreshKey((key) => key + 1)
    } catch (error) {
      setUpdateError(error instanceof Error ? error.message : 'Unable to update device status.')
    } finally {
      setUpdatingId(null)
    }
  }

  function clearFilters() {
    setSearch('')
    setStatusFilter('all')
    setTypeFilter('all')
  }

  const apiUnavailable = loadState === 'error' || Boolean(summaryError)
  const apiState = loadState === 'loading' && devices.length === 0
    ? 'loading'
    : apiUnavailable
      ? 'error'
      : 'ready'

  return (
    <div className="dashboard-shell">
      <DashboardHeader
        apiState={apiState}
        loadState={loadState}
        lastUpdated={lastUpdated}
        successMessage={successMessage}
        onRefresh={refresh}
        onAddDevice={() => {
          setFormError('')
          setSuccessMessage('')
          setIsAddFormOpen(true)
        }}
        onDismissSuccess={() => setSuccessMessage('')}
      >
        <DeviceSummaryCards summary={summary} />
        <section className="analytics-grid" aria-label="Device and alert analytics">
          <DeviceAnalyticsPanel analytics={analytics} state={analyticsState} error={analyticsError} onRetry={refresh} />
          <AlertAnalyticsPanel analytics={analytics} state={analyticsState} error={analyticsError} onRetry={refresh} />
        </section>
        <DeviceInventory
          devices={devices}
          loadState={loadState}
          errorMessage={errorMessage}
          summaryError={summaryError}
          search={search}
          statusFilter={statusFilter}
          typeFilter={typeFilter}
          onSearchChange={setSearch}
          onStatusChange={setStatusFilter}
          onTypeChange={setTypeFilter}
          onClearFilters={clearFilters}
          onRetry={refresh}
          canEdit={user?.role === 'admin'}
          updatingId={updatingId}
          updateError={updateError}
          onUpdateStatus={handleStatusChange}
        />
      </DashboardHeader>
      <footer className="page-footer">
        <span>NETPULSE OPERATIONS</span>
        <span>Device status reflects the latest reported state.</span>
      </footer>
      <AddDeviceDialog
        open={isAddFormOpen}
        values={formValues}
        isSubmitting={isSubmitting}
        error={formError}
        onChange={setFormValues}
        onSubmit={handleAddDevice}
        onClose={() => setIsAddFormOpen(false)}
      />
    </div>
  )
}

export default App