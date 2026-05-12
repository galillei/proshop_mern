import React, { useEffect, useState } from 'react'
import { useSelector } from 'react-redux'
import { Table, OverlayTrigger, Tooltip, Badge } from 'react-bootstrap'
import axios from 'axios'
import Loader from '../components/Loader'
import Message from '../components/Message'

const statusVariant = (status) => {
  if (status === 'Enabled') return 'success'
  if (status === 'Testing') return 'warning'
  if (status === 'Disabled') return 'secondary'
  return 'light'
}

const FeatureListScreen = ({ history }) => {
  const userLogin = useSelector((state) => state.userLogin)
  const { userInfo } = userLogin

  const [features, setFeatures] = useState({})
  const [descriptions, setDescriptions] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!userInfo || !userInfo.isAdmin) {
      history.push('/login')
      return
    }

    let cancelled = false
    setLoading(true)
    setError(null)

    Promise.all([
      axios.get('/api/feature-flags'),
      axios.get('/api/feature-flags/descriptions').catch(() => ({ data: {} })),
    ])
      .then(([flagsRes, descRes]) => {
        if (cancelled) return
        setFeatures(flagsRes.data)
        setDescriptions(descRes.data)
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
  }, [history, userInfo])

  const rows = Object.keys(features)
    .sort()
    .map((id) => ({ id, ...features[id] }))

  return (
    <>
      <h1>Dashboard Features</h1>
      <p className='text-muted'>
        Live state from <code>GET /api/feature-flags</code>. Refresh the page to
        re-fetch.
      </p>
      {loading ? (
        <Loader />
      ) : error ? (
        <Message variant='danger'>{error}</Message>
      ) : rows.length === 0 ? (
        <Message>No feature flags found.</Message>
      ) : (
        <Table striped bordered hover responsive className='table-sm'>
          <thead>
            <tr>
              <th>NAME</th>
              <th>STATUS</th>
              <th>TRAFFIC %</th>
              <th>LAST MODIFIED</th>
              <th>DEPENDS ON</th>
              <th>DESCRIPTION</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((f) => {
              const desc = descriptions[f.id]
              const nameCell = (
                <div>
                  <strong>{f.name || f.id}</strong>
                  <div className='text-muted small'>
                    <code>{f.id}</code>
                  </div>
                </div>
              )
              return (
                <tr key={f.id}>
                  <td>{nameCell}</td>
                  <td>
                    <Badge variant={statusVariant(f.status)}>{f.status}</Badge>
                  </td>
                  <td>{f.traffic_percentage}%</td>
                  <td>{f.last_modified}</td>
                  <td>
                    {f.dependencies && f.dependencies.length > 0
                      ? f.dependencies.join(', ')
                      : '—'}
                  </td>
                  <td>
                    {desc ? (
                      <OverlayTrigger
                        placement='left'
                        overlay={
                          <Tooltip id={`tt-${f.id}`}>
                            <div>
                              <strong>Приоритет:</strong> {desc.priority}
                            </div>
                            <div>
                              <strong>Сложность:</strong> {desc.complexity}/10
                            </div>
                            <div>
                              <strong>Стратегия:</strong> {desc.strategy_ru}
                            </div>
                            <div>
                              <strong>Сегменты:</strong> {desc.segments}
                            </div>
                            <div>
                              <strong>M4 Figma:</strong> {desc.m4_figma}
                            </div>
                          </Tooltip>
                        }
                      >
                        <span style={{ cursor: 'help' }}>
                          {desc.code_status}
                        </span>
                      </OverlayTrigger>
                    ) : (
                      <span className='text-muted'>—</span>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </Table>
      )}
    </>
  )
}

export default FeatureListScreen
