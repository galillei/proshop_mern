import asyncHandler from 'express-async-handler'
import pool from '../config/pgvector.js'

const OLLAMA_HOST = process.env.OLLAMA_HOST || 'http://localhost:11434'
const EMBED_MODEL = process.env.EMBED_MODEL || 'bge-m3'

const embedQuery = async (text) => {
  const res = await fetch(`${OLLAMA_HOST}/api/embed`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: EMBED_MODEL, input: [text] }),
  })
  if (!res.ok) throw new Error(`Ollama embed failed: ${res.status}`)
  const data = await res.json()
  return data.embeddings[0]
}

// @desc    Semantic search over project-data chunks
// @route   GET /api/search?q=...&top=5&lang=en
// @access  Public
const searchChunks = asyncHandler(async (req, res) => {
  const query = req.query.q?.trim()
  if (!query) {
    res.status(400)
    throw new Error('Query parameter "q" is required')
  }

  const topK = Math.min(Math.max(parseInt(req.query.top) || 5, 1), 20)
  const lang = ['en', 'ru'].includes(req.query.lang) ? req.query.lang : null

  const embedding = await embedQuery(query)
  const vecStr = `[${embedding.join(',')}]`

  const langClause = lang ? 'AND language = $3' : ''
  const params = lang ? [vecStr, topK, lang] : [vecStr, topK]

  const sql = `
    SELECT
      chunk_id,
      source_file,
      title,
      parent_headings,
      summary,
      language,
      text,
      ROUND((1 - (embedding <=> $1::vector))::numeric, 4) AS score
    FROM chunks
    WHERE 1=1 ${langClause}
    ORDER BY embedding <=> $1::vector
    LIMIT $2
  `

  const { rows } = await pool.query(sql, params)

  res.json({
    query,
    top: topK,
    lang: lang || 'all',
    results: rows,
  })
})

export { searchChunks }
