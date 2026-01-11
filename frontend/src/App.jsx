import { useState, useEffect, useCallback } from 'react'
import axios from 'axios'
import './App.css'

const API_BASE = '/api'

// Port configuration - matches .env in project root
// To change ports, update the .env file
const PORTS = {
  backend: import.meta.env.VITE_PORT_BACKEND || 5221,
  ollama: import.meta.env.VITE_PORT_OLLAMA || 5222,
  sd_webui: import.meta.env.VITE_PORT_SD_WEBUI || 5223,
  frontend: import.meta.env.VITE_PORT_FRONTEND || 5224,
}

// Required models for ContentOS
const REQUIRED_MODELS = {
  text: [
    { name: 'mistral:7b', label: 'Mistral 7B', description: 'Default model (professional/casual)' },
    { name: 'llama3:8b', label: 'Llama 3 8B', description: 'Creative mode' },
    { name: 'qwen2.5:7b', label: 'Qwen 2.5 7B', description: 'Analytical mode (reasoning/analysis)' }
  ]
}

function App() {
  const [status, setStatus] = useState(null)
  const [models, setModels] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [actionLoading, setActionLoading] = useState({})
  const [autoRefresh, setAutoRefresh] = useState(false)
  const [refreshInterval, setRefreshInterval] = useState(30)
  const [isFetching, setIsFetching] = useState(false)
  const [modelStatuses, setModelStatuses] = useState({})
  const [toast, setToast] = useState(null)

  const fetchStatus = useCallback(async () => {
    try {
      const res = await axios.get(`${API_BASE}/management/status`, { timeout: 5000 })
      setStatus(res.data)
      setError(null)
      return true
    } catch (err) {
      console.warn('Status fetch failed:', err.message)
      if (err.code === 'ECONNREFUSED' || err.response?.status === 404) {
        setError(`Backend not reachable - Make sure ContentOS backend is running on port ${PORTS.backend}`)
      } else if (err.response?.status === 503) {
        setError('Backend service unavailable')
      } else {
        setError(`Backend error: ${err.message}`)
      }
      return false
    }
  }, [])

  const fetchModels = useCallback(async () => {
    try {
      const res = await axios.get(`${API_BASE}/management/models`, { timeout: 5000 })
      setModels(res.data)

      const statusPromises = REQUIRED_MODELS.text.map(async (model) => {
        try {
          const statusRes = await axios.get(`${API_BASE}/management/models/${encodeURIComponent(model.name)}/status`, { timeout: 3000 })
          return { name: model.name, loaded: statusRes.data.loaded || false }
        } catch {
          return { name: model.name, loaded: false }
        }
      })
      const statuses = await Promise.all(statusPromises)
      const statusMap = {}
      statuses.forEach(s => { statusMap[s.name] = s.loaded })
      setModelStatuses(statusMap)
    } catch (err) {
      console.warn('Models fetch failed:', err.message)
    }
  }, [])

  const fetchAll = useCallback(async () => {
    if (isFetching) return
    setIsFetching(true)
    setLoading(true)
    try {
      const success = await fetchStatus()
      if (success) {
        await fetchModels()
      }
    } finally {
      setLoading(false)
      setIsFetching(false)
    }
  }, [fetchStatus, fetchModels, isFetching])

  useEffect(() => {
    fetchAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (!autoRefresh) return
    const interval = setInterval(() => {
      if (!isFetching) {
        fetchAll()
      }
    }, refreshInterval * 1000)
    return () => clearInterval(interval)
  }, [autoRefresh, refreshInterval, fetchAll, isFetching])

  const getServiceLabel = (service) => {
    const labels = { ollama: 'Ollama', sd: 'SD WebUI', backend: 'Backend' }
    return labels[service] || service
  }

  const handleAction = async (service, action) => {
    const key = `${service}_${action}`
    const serviceLabel = getServiceLabel(service)
    const actionVerb = action === 'start' ? 'Starting' : 'Stopping'
    const actionPast = action === 'start' ? 'started' : 'stopped'

    if (actionLoading[key]) return

    setActionLoading(prev => ({ ...prev, [key]: true }))
    showToast(`${actionVerb} ${serviceLabel}...`, 'info')

    try {
      const res = await axios.post(`${API_BASE}/management/${service}/${action}`, {}, { timeout: 30000 })

      if (res.data.status === 'error') {
        showToast(res.data.message || `Failed to ${action} ${serviceLabel}`, 'error')
        setActionLoading(prev => ({ ...prev, [key]: false }))
        return
      }

      setTimeout(async () => {
        await fetchAll()
        setActionLoading(prev => ({ ...prev, [key]: false }))
        showToast(`${serviceLabel} ${actionPast} successfully`, 'success')
      }, 5000)

    } catch (err) {
      showToast(err.response?.data?.detail || `Failed to ${action} ${serviceLabel}`, 'error')
      setActionLoading(prev => ({ ...prev, [key]: false }))
    }
  }

  const handleKillAll = async () => {
    if (!confirm('This will stop ALL ContentOS services. Are you sure?')) {
      return
    }
    setActionLoading(prev => ({ ...prev, kill_all: true }))
    try {
      const res = await axios.post(`${API_BASE}/management/kill-all`, {}, { timeout: 10000 })
      showToast(res.data.message, 'success')
      setError('Backend stopped. Refresh page after restarting.')
    } catch (err) {
      showToast('ContentOS stopped. Restart backend to continue.', 'success')
      setError('Backend stopped')
    }
    setActionLoading(prev => ({ ...prev, kill_all: false }))
  }

  const handleStopAllModels = async () => {
    setActionLoading(prev => ({ ...prev, stop_models: true }))
    showToast('Stopping all AI models...', 'info')

    try {
      await axios.post(`${API_BASE}/management/stop-all-models`, {}, { timeout: 30000 })

      setTimeout(async () => {
        await fetchAll()
        setActionLoading(prev => ({ ...prev, stop_models: false }))
        showToast('All AI models stopped successfully', 'success')
      }, 5000)

    } catch (err) {
      showToast(err.response?.data?.detail || 'Failed to stop models', 'error')
      setActionLoading(prev => ({ ...prev, stop_models: false }))
    }
  }

  const handleModelAction = async (modelName, action) => {
    const key = `model_${modelName}_${action}`
    const actionVerb = action === 'start' ? 'Loading' : 'Unloading'
    const actionPast = action === 'start' ? 'loaded' : 'unloaded'

    if (actionLoading[key]) return

    setActionLoading(prev => ({ ...prev, [key]: true }))
    showToast(`${actionVerb} ${modelName}...`, 'info')

    const newStatus = action === 'start'
    setModelStatuses(prev => ({ ...prev, [modelName]: newStatus }))

    try {
      await axios.post(`${API_BASE}/management/models/${encodeURIComponent(modelName)}/${action}`, {}, { timeout: 30000 })

      setTimeout(async () => {
        try {
          const statusRes = await axios.get(`${API_BASE}/management/models/${encodeURIComponent(modelName)}/status`, { timeout: 3000 })
          setModelStatuses(prev => ({ ...prev, [modelName]: statusRes.data.loaded || false }))
          showToast(`${modelName} ${actionPast} successfully`, 'success')
        } catch {
          await fetchAll()
          showToast(`${modelName} ${actionPast}`, 'success')
        }
        setActionLoading(prev => ({ ...prev, [key]: false }))
      }, 5000)

    } catch (err) {
      setModelStatuses(prev => ({ ...prev, [modelName]: !newStatus }))
      showToast(err.response?.data?.detail || `Failed to ${action} ${modelName}`, 'error')
      setActionLoading(prev => ({ ...prev, [key]: false }))
    }
  }

  const showToast = (message, type = 'info') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const isModelAvailable = (modelName) => {
    if (!models?.llm?.available || !Array.isArray(models.llm.available)) return false
    const normalize = (name) => name.toLowerCase().trim()
    const targetNormalized = normalize(modelName)
    const targetBase = targetNormalized.split(':')[0]

    return models.llm.available.some(m => {
      if (!m || typeof m !== 'string') return false
      const availableNormalized = normalize(m)
      const availableBase = availableNormalized.split(':')[0]

      if (availableNormalized === targetNormalized) return true
      if (availableBase === targetBase) return true
      if (availableNormalized.includes(targetBase) || targetNormalized.includes(availableBase)) return true

      return false
    })
  }

  if (loading) {
    return (
      <div className="app">
        <div className="loading">Loading...</div>
      </div>
    )
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1>ContentOS</h1>
          <span className="subtitle">Management Dashboard</span>
        </div>
        <div className="header-controls">
          <div className="auto-refresh-control">
            <label className="toggle-label">
              <input
                type="checkbox"
                checked={autoRefresh}
                onChange={(e) => setAutoRefresh(e.target.checked)}
              />
              Auto-refresh
            </label>
            {autoRefresh && (
              <select
                value={refreshInterval}
                onChange={(e) => setRefreshInterval(Number(e.target.value))}
                className="interval-select"
              >
                <option value={10}>10s</option>
                <option value={30}>30s</option>
                <option value={60}>1m</option>
                <option value={300}>5m</option>
              </select>
            )}
          </div>
          <button onClick={fetchAll} className="btn btn-refresh" disabled={loading}>
            Refresh
          </button>
        </div>
      </header>

      {error && (
        <div className="error-banner">
          {error} - <button onClick={fetchAll} className="link-btn">Retry</button>
        </div>
      )}

      {toast && (
        <div className={`toast toast-${toast.type}`} onClick={() => setToast(null)}>
          <span className="toast-message">{toast.message}</span>
        </div>
      )}

      <div className="container">
        {/* Quick Actions */}
        <div className="card quick-actions">
          <h2>Quick Actions</h2>
          <div className="action-buttons">
            <button
              onClick={handleStopAllModels}
              disabled={actionLoading.stop_models}
              className="btn btn-warning"
            >
              {actionLoading.stop_models ? 'Stopping...' : 'Stop All Models'}
            </button>
            <button
              onClick={handleKillAll}
              disabled={actionLoading.kill_all}
              className="btn btn-danger"
            >
              {actionLoading.kill_all ? 'Stopping...' : 'Kill ContentOS'}
            </button>
          </div>
        </div>

        {/* Services Grid */}
        <div className="services-grid services-grid-3">
          <ServiceCard
            title="Backend API"
            status={status?.backend}
            url={`http://localhost:${PORTS.backend}`}
            docsUrl={`http://localhost:${PORTS.backend}/docs`}
            onStart={null}
            onStop={null}
            actionLoading={actionLoading}
            actionKey="backend"
            startDisabled={true}
            startDisabledMessage="Start manually: ./scripts/launch.sh"
            stopDisabled={true}
            stopDisabledMessage="Use 'Kill ContentOS' to stop"
          />

          <ServiceCard
            title="Ollama (Text)"
            status={status?.ollama}
            url={`http://localhost:${PORTS.ollama}`}
            onStart={() => handleAction('ollama', 'start')}
            onStop={() => handleAction('ollama', 'stop')}
            actionLoading={actionLoading}
            actionKey="ollama"
          />

          <ServiceCard
            title="SD WebUI (Image)"
            status={status?.stable_diffusion}
            url={`http://localhost:${PORTS.sd_webui}`}
            onStart={() => handleAction('sd', 'start')}
            onStop={() => handleAction('sd', 'stop')}
            actionLoading={actionLoading}
            actionKey="sd"
            description="Managed by AUTOMATIC1111"
          />
        </div>

        {/* LLM Models Grid */}
        <div className="card models-card">
          <h2>LLM Models</h2>
          <p className="card-subtitle">
            Text generation models
            <span style={{ fontSize: '12px', color: '#888', display: 'block', marginTop: '4px' }}>
              Models auto-load when used. "Load Model" preloads for faster first response.
            </span>
          </p>

          <div className="models-grid">
            {REQUIRED_MODELS.text.map(model => {
              const available = isModelAvailable(model.name)
              const isLoaded = modelStatuses[model.name] || false
              const modelKey = model.name

              return (
                <div key={model.name} className={`model-card ${available ? 'available' : 'missing'}`}>
                  <div className="model-header">
                    <span className="model-status">
                      {available ? (isLoaded ? '●' : '○') : '✕'}
                    </span>
                    <div className="model-info">
                      <span className="model-name">{model.label}</span>
                      <code className="model-code">{model.name}</code>
                    </div>
                  </div>
                  <p className="model-description">{model.description}</p>
                  <div className="model-badge">
                    {available ? (isLoaded ? 'Loaded' : 'Available') : 'Not Available'}
                  </div>
                  {available && status?.ollama?.running && (
                    <div className="model-actions" style={{ marginTop: '10px', display: 'flex', gap: '8px' }}>
                      {!isLoaded ? (
                        <button
                          onClick={() => handleModelAction(modelKey, 'start')}
                          disabled={actionLoading[`model_${modelKey}_start`]}
                          className="btn btn-start"
                          style={{ fontSize: '12px', padding: '6px 12px' }}
                        >
                          {actionLoading[`model_${modelKey}_start`] ? 'Loading...' : 'Load Model'}
                        </button>
                      ) : (
                        <button
                          onClick={() => handleModelAction(modelKey, 'stop')}
                          disabled={actionLoading[`model_${modelKey}_stop`]}
                          className="btn btn-stop"
                          style={{ fontSize: '12px', padding: '6px 12px' }}
                        >
                          {actionLoading[`model_${modelKey}_stop`] ? 'Unloading...' : 'Unload Model'}
                        </button>
                      )}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

          {models?.llm?.available?.length > 0 && (
            <div className="other-models">
              <h4>Other Available Models:</h4>
              <div className="model-tags">
                {models.llm.available
                  .filter(m => !REQUIRED_MODELS.text.some(r => m.startsWith(r.name.split(':')[0])))
                  .map(m => (
                    <span key={m} className="model-tag">{m}</span>
                  ))
                }
              </div>
            </div>
          )}
        </div>

        {/* SD WebUI Status */}
        <div className="card models-card">
          <h2>Stable Diffusion WebUI</h2>
          <p className="card-subtitle">
            Image generation service
            <span style={{ fontSize: '12px', color: '#888', display: 'block', marginTop: '4px' }}>
              Model management handled by AUTOMATIC1111 WebUI.
            </span>
          </p>

          <div className="sd-status-container" style={{ padding: '1.5rem' }}>
            {status?.stable_diffusion?.running ? (
              <div className="sd-status-card" style={{
                background: 'var(--bg-secondary)',
                borderRadius: 'var(--radius-sm)',
                padding: '1.5rem',
                borderLeft: '3px solid var(--accent-green)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                  <span style={{ fontSize: '1.5rem', color: 'var(--accent-green)' }}>●</span>
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.1rem' }}>Running</h3>
                    <p style={{ margin: '4px 0 0 0', color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                      Ready for image generation
                    </p>
                  </div>
                </div>
                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap' }}>
                  <a
                    href={`http://localhost:${PORTS.sd_webui}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-primary"
                    style={{ textDecoration: 'none' }}
                  >
                    Open WebUI
                  </a>
                  <a
                    href={`http://localhost:${PORTS.sd_webui}/docs`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-refresh"
                    style={{ textDecoration: 'none' }}
                  >
                    API Docs
                  </a>
                </div>
              </div>
            ) : (
              <div className="sd-status-card" style={{
                background: 'var(--bg-secondary)',
                borderRadius: 'var(--radius-sm)',
                padding: '1.5rem',
                borderLeft: '3px solid var(--accent-red)'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                  <span style={{ fontSize: '1.5rem', color: 'var(--accent-red)' }}>○</span>
                  <div>
                    <h3 style={{ margin: 0, fontSize: '1.1rem' }}>Not Running</h3>
                    <p style={{ margin: '4px 0 0 0', color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                      Start the service to enable image generation
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => handleAction('sd', 'start')}
                  disabled={actionLoading.sd_start}
                  className="btn btn-start"
                >
                  {actionLoading.sd_start ? 'Starting...' : 'Start SD WebUI'}
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      <footer className="footer">
        <p>ContentOS v1.0 - Local AI Content Generation</p>
        <p style={{ fontSize: '0.75rem', marginTop: '0.5rem' }}>
          <a href="https://github.com/yourusername/ContentOS" target="_blank" rel="noopener noreferrer" style={{ color: 'var(--accent-blue)' }}>
            GitHub
          </a>
          {' | '}
          <a href={`http://localhost:${PORTS.backend}/docs`} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--accent-blue)' }}>
            API Docs
          </a>
        </p>
      </footer>
    </div>
  )
}

function ServiceCard({ title, status, url, docsUrl, onStart, onStop, actionLoading = {}, actionKey, startDisabled = false, startDisabledMessage = '', stopDisabled = false, stopDisabledMessage = '', description = '' }) {
  const isRunning = status?.running
  const isHealthy = status?.health
  const process = status?.process

  return (
    <div className={`card service-card ${isRunning ? 'running' : 'stopped'}`}>
      <div className="card-header">
        <h3>{title}</h3>
        <StatusBadge running={isRunning} healthy={isHealthy} />
      </div>

      <div className="card-body">
        {description && (
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
            {description}
          </p>
        )}

        <div className="info-grid">
          <div className="info-item">
            <span className="label">Status</span>
            <span className="value">{isRunning ? 'Running' : 'Stopped'}</span>
          </div>

          {process && (
            <>
              <div className="info-item">
                <span className="label">PID</span>
                <span className="value">{process.pid}</span>
              </div>
              <div className="info-item">
                <span className="label">Memory</span>
                <span className="value">{process.memory_mb?.toFixed(0) || 0} MB</span>
              </div>
              <div className="info-item">
                <span className="label">CPU</span>
                <span className="value">{process.cpu_percent?.toFixed(1) || 0}%</span>
              </div>
            </>
          )}
        </div>

        <div className="card-links">
          <a href={url} target="_blank" rel="noopener noreferrer" className="link">
            {url}
          </a>
          {docsUrl && (
            <a href={docsUrl} target="_blank" rel="noopener noreferrer" className="link">
              API Docs
            </a>
          )}
        </div>

        <div className="card-actions">
          {!isRunning && onStart && !startDisabled && (
            <button
              onClick={onStart}
              disabled={actionLoading[`${actionKey}_start`]}
              className="btn btn-start"
            >
              {actionLoading[`${actionKey}_start`] ? 'Starting...' : 'Start'}
            </button>
          )}
          {!isRunning && startDisabled && (
            <div className="start-disabled-message">
              <p className="disabled-text">{startDisabledMessage}</p>
            </div>
          )}
          {isRunning && onStop && !stopDisabled && (
            <button
              onClick={onStop}
              disabled={actionLoading[`${actionKey}_stop`]}
              className="btn btn-stop"
            >
              {actionLoading[`${actionKey}_stop`] ? 'Stopping...' : 'Stop'}
            </button>
          )}
          {isRunning && stopDisabled && (
            <div className="start-disabled-message">
              <p className="disabled-text">{stopDisabledMessage}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function StatusBadge({ running, healthy }) {
  if (!running) return <span className="badge badge-stopped">Stopped</span>
  if (healthy) return <span className="badge badge-healthy">Healthy</span>
  return <span className="badge badge-unhealthy">Unhealthy</span>
}

export default App
