import express from 'express'
const router = express.Router()
import {
  getFeatureFlags,
  getFeatureFlagByName,
} from '../controllers/featureFlagsController.js'

router.route('/').get(getFeatureFlags)
router.route('/:name').get(getFeatureFlagByName)

export default router
