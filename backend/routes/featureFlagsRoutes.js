import express from 'express'
const router = express.Router()
import {
  getFeatureFlags,
  getFeatureFlagByName,
  getFeatureDescriptions,
} from '../controllers/featureFlagsController.js'

router.route('/').get(getFeatureFlags)
router.route('/descriptions').get(getFeatureDescriptions)
router.route('/:name').get(getFeatureFlagByName)

export default router
