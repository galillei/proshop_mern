import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { useSelector } from 'react-redux'
import axios from 'axios'
import './FeatureListScreen.css'

const TABS = ['All', 'Enabled', 'Testing', 'Disabled']

const badgeClass = (status) => {
  if (status === 'Enabled') return 'enabled'
  if (status === 'Testing') return 'testing'
  return 'disabled'
}

const SearchIcon = () => (
  <svg width='16' height='16' viewBox='0 0 24 24' fill='none' aria-hidden='true'>
    <circle cx='11' cy='11' r='7' stroke='currentColor' strokeWidth='2' />
    <path
      d='m20 20-3-3'
      stroke='currentColor'
      strokeWidth='2'
      strokeLinecap='round'
    />
  </svg>
)

const StatusBadge = ({ status }) => (
  <span className={`ff-badge ${badgeClass(status)}`}>
    <span className='ff-dot' />
    {status}
  </span>
)

const Toggle = ({ on, label, onToggle }) => (
  <button
    type='button'
    role='switch'
    aria-checked={on}
    aria-label={label}
    className={`ff-toggle ${on ? 'on' : 'off'}`}
    onClick={onToggle}
  >
    <span className='ff-knob' />
  </button>
)

const FeatureListScreen = ({ history }) => {
  const userLogin = useSelector((state) => state.userLogin)
  const { userInfo } = userLogin

  const [features, setFeatures] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState('All')
  // UI-level overrides: { [id]: { enabled?, traffic? } }
  const [overrides, setOverrides] = useState({})

  const load = useCallback(() => {
    let cancelled = false
    setLoading(true)
    setError(null)

    axios
      .get('/api/feature-flags')
      .then((res) => {
        if (cancelled) return
        setFeatures(res.data)
        setLoading(false)
      })
      .catch((err) => {
        if (cancelled) return
        setError(
          err.response && err.response.data && err.response.data.message
            ? err.response.data.message
            : err.message
        )
        setLoading(false)
      })

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (!userInfo || !userInfo.isAdmin) {
      history.push('/login')
      return undefined
    }
    return load()
  }, [history, userInfo, load])

  const allRows = useMemo(
    () =>
      Object.keys(features)
        .sort()
        .map((id) => {
          const f = features[id]
          const ov = overrides[id] || {}
          const enabled =
            ov.enabled !== undefined ? ov.enabled : f.status !== 'Disabled'
          const traffic =
            ov.traffic !== undefined ? ov.traffic : f.traffic_percentage
          const displayStatus = !enabled
            ? 'Disabled'
            : f.status === 'Disabled'
            ? 'Enabled'
            : f.status
          return { id, ...f, enabled, traffic, displayStatus }
        }),
    [features, overrides]
  )

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase()
    return allRows.filter((r) => {
      const matchesQuery =
        !q ||
        (r.name || '').toLowerCase().includes(q) ||
        r.id.toLowerCase().includes(q)
      const matchesFilter = filter === 'All' || r.displayStatus === filter
      return matchesQuery && matchesFilter
    })
  }, [allRows, query, filter])

  const toggle = (id, next) =>
    setOverrides((prev) => ({
      ...prev,
      [id]: { ...prev[id], enabled: next },
    }))

  const setTraffic = (id, value) =>
    setOverrides((prev) => ({
      ...prev,
      [id]: { ...prev[id], traffic: value },
    }))

  const clearFilters = () => {
    setQuery('')
    setFilter('All')
  }

  const header = (
    <>
      <div className='ff-header'>
        <h1 className='ff-title'>Feature Flags</h1>
        <p className='ff-subtitle'>
          Control and roll out features across your application.
        </p>
      </div>

      <div className='ff-toolbar'>
        <label className='ff-search'>
          <SearchIcon />
          <input
            type='search'
            aria-label='Search feature flags by name'
            placeholder='Search flags by name'
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
        <div className='ff-tabs' role='tablist' aria-label='Filter by status'>
          {TABS.map((t) => (
            <button
              key={t}
              type='button'
              role='tab'
              aria-selected={filter === t}
              className='ff-tab'
              onClick={() => setFilter(t)}
            >
              {t}
            </button>
          ))}
        </div>
      </div>
    </>
  )

  const tableHead = (
    <div className='ff-row ff-thead' role='row'>
      <div className='ff-th'>FEATURE</div>
      <div className='ff-th'>STATUS</div>
      <div className='ff-th'>TRAFFIC</div>
      <div className='ff-th'>LAST MODIFIED</div>
      <div className='ff-th ff-state'>STATE</div>
    </div>
  )

  const renderBody = () => {
    if (loading) {
      return Array.from({ length: 6 }).map((_, i) => (
        <div className='ff-row' key={`skel-${i}`} aria-hidden='true'>
          <div>
            <div className='ff-skel' style={{ width: '55%' }} />
            <div className='ff-skel' style={{ width: '35%', marginTop: 8 }} />
          </div>
          <div className='ff-skel pill' />
          <div className='ff-skel' style={{ width: '90%' }} />
          <div className='ff-skel' style={{ width: '70%' }} />
          <div className='ff-skel knob' />
        </div>
      ))
    }

    if (error) {
      return (
        <div className='ff-state-block' role='alert'>
          <div className='ff-state-icon error' aria-hidden='true'>
            <svg width='28' height='28' viewBox='0 0 24 24' fill='none'>
              <path
                d='M12 8v5M12 16.5v.5'
                stroke='currentColor'
                strokeWidth='2'
                strokeLinecap='round'
              />
              <circle cx='12' cy='12' r='9' stroke='currentColor' strokeWidth='2' />
            </svg>
          </div>
          <h2 className='ff-state-title'>Couldn't load feature flags</h2>
          <p className='ff-state-text'>{error}</p>
          <button type='button' className='ff-btn primary' onClick={load}>
            Try again
          </button>
        </div>
      )
    }

    if (rows.length === 0) {
      const filtered = query.trim() !== '' || filter !== 'All'
      return (
        <div className='ff-state-block'>
          <div className='ff-state-icon' aria-hidden='true'>
            <svg width='28' height='28' viewBox='0 0 24 24' fill='none'>
              <circle cx='11' cy='11' r='7' stroke='currentColor' strokeWidth='2' />
              <path
                d='m20 20-3-3'
                stroke='currentColor'
                strokeWidth='2'
                strokeLinecap='round'
              />
            </svg>
          </div>
          <h2 className='ff-state-title'>
            {filtered ? 'No flags match your filters' : 'No feature flags found'}
          </h2>
          <p className='ff-state-text'>
            {filtered
              ? 'Try a different search term or change the status filter.'
              : 'There are no feature flags to display yet.'}
          </p>
          {filtered && (
            <button type='button' className='ff-btn' onClick={clearFilters}>
              Clear filters
            </button>
          )}
        </div>
      )
    }

    return rows.map((r) => (
      <div className='ff-row ff-body-row' key={r.id} role='row'>
        <div>
          <div className='ff-name'>{r.name || r.id}</div>
          <div className='ff-key ff-mono'>{r.id}</div>
          {r.dependencies && r.dependencies.length > 0 && (
            <div className='ff-deps'>depends on {r.dependencies.join(', ')}</div>
          )}
        </div>
        <div>
          <StatusBadge status={r.displayStatus} />
        </div>
        <div className='ff-traffic'>
          <input
            type='range'
            min='0'
            max='100'
            value={r.traffic}
            className={`ff-range ${r.enabled ? '' : 'off'}`}
            aria-label={`Traffic for ${r.name || r.id}`}
            onChange={(e) => setTraffic(r.id, Number(e.target.value))}
          />
          <span className='ff-pct ff-mono'>{r.traffic}%</span>
        </div>
        <div className='ff-mono' style={{ fontSize: 13, color: 'var(--ff-text-secondary)' }}>
          {r.last_modified}
        </div>
        <div className='ff-state'>
          <Toggle
            on={r.enabled}
            label={`Enable ${r.name || r.id}`}
            onToggle={() => toggle(r.id, !r.enabled)}
          />
        </div>
      </div>
    ))
  }

  return (
    <div className='ff-dash'>
      {header}
      <div className='ff-card'>
        {tableHead}
        {renderBody()}
      </div>
    </div>
  )
}

export default FeatureListScreen
