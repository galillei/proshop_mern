import path from 'path'
import fs from 'fs'
import express from 'express'
import dotenv from 'dotenv'
import colors from 'colors'
import morgan from 'morgan'
import { notFound, errorHandler } from './middleware/errorMiddleware.js'
import connectDB from './config/db.js'

import productRoutes from './routes/productRoutes.js'
import userRoutes from './routes/userRoutes.js'
import orderRoutes from './routes/orderRoutes.js'
import uploadRoutes from './routes/uploadRoutes.js'
import featureFlagsRoutes from './routes/featureFlagsRoutes.js'
import searchRoutes from './routes/searchRoutes.js'

dotenv.config()

connectDB()

const featuresPath = path.resolve('backend', 'features.json')
try {
  const initialFeatures = JSON.parse(fs.readFileSync(featuresPath, 'utf-8'))
  console.log(
    `Loaded ${Object.keys(initialFeatures).length} feature flags from ${featuresPath}`
      .cyan.bold
  )
} catch (err) {
  console.error(`Failed to read ${featuresPath}: ${err.message}`.red.bold)
}

const app = express()

if (process.env.NODE_ENV === 'development') {
  app.use(morgan('dev'))
}

app.use(express.json())

app.use('/api/products', productRoutes)
app.use('/api/users', userRoutes)
app.use('/api/orders', orderRoutes)
app.use('/api/upload', uploadRoutes)
app.use('/api/feature-flags', featureFlagsRoutes)
app.use('/api/search', searchRoutes)

app.get('/api/config/paypal', (req, res) =>
  res.send(process.env.PAYPAL_CLIENT_ID)
)

const __dirname = path.resolve()
app.use('/uploads', express.static(path.join(__dirname, '/uploads')))

if (process.env.NODE_ENV === 'production') {
  app.use(express.static(path.join(__dirname, '/frontend/build')))

  app.get('*', (req, res) =>
    res.sendFile(path.resolve(__dirname, 'frontend', 'build', 'index.html'))
  )
} else {
  app.get('/', (req, res) => {
    res.send('API is running....')
  })
}

app.use(notFound)
app.use(errorHandler)

const PORT = process.env.PORT || 5001

app.listen(
  PORT,
  console.log(
    `Server running in ${process.env.NODE_ENV} mode on port ${PORT}`.yellow.bold
  )
)
