import path from 'path'
import fs from 'fs'
import asyncHandler from 'express-async-handler'

const featuresFilePath = path.resolve('backend', 'features.json')
const descriptionsFilePath = path.resolve('backend', 'feature-descriptions.json')

const readFeaturesFile = () => {
  const raw = fs.readFileSync(featuresFilePath, 'utf-8')
  return JSON.parse(raw)
}

const readDescriptionsFile = () => {
  const raw = fs.readFileSync(descriptionsFilePath, 'utf-8')
  return JSON.parse(raw)
}

// @desc    Get all feature flags
// @route   GET /api/feature-flags
// @access  Public
const getFeatureFlags = asyncHandler(async (req, res) => {
  const features = readFeaturesFile()
  res.json(features)
})

// @desc    Get supplementary descriptions (from features-analysis-ru.md)
// @route   GET /api/feature-flags/descriptions
// @access  Public
const getFeatureDescriptions = asyncHandler(async (req, res) => {
  const descriptions = readDescriptionsFile()
  res.json(descriptions)
})

// @desc    Get a single feature flag by name
// @route   GET /api/feature-flags/:name
// @access  Public
const getFeatureFlagByName = asyncHandler(async (req, res) => {
  const features = readFeaturesFile()
  const feature = features[req.params.name]

  if (!feature) {
    res.status(404)
    throw new Error(`Feature flag "${req.params.name}" not found`)
  }

  res.json(feature)
})

export { getFeatureFlags, getFeatureFlagByName, getFeatureDescriptions }
