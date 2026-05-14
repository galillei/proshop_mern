import express from 'express'
const router = express.Router()
import { searchChunks } from '../controllers/searchController.js'

// @route   GET /api/search?q=...&top=5&lang=en
router.get('/', searchChunks)

export default router
