import pg from 'pg'

const { Pool } = pg

const pool = new Pool({
  host: process.env.PGVECTOR_HOST || 'localhost',
  port: process.env.PGVECTOR_PORT || 5432,
  database: process.env.PGVECTOR_DB || 'proshop_vectors',
  user: process.env.PGVECTOR_USER || 'proshop',
  password: process.env.PGVECTOR_PASSWORD || 'proshop_secret',
})

export default pool
