import axios from 'axios'

// Direct connection to FastAPI backend
const API_BASE_URL = 'http://localhost:8080/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Add request interceptor for debugging
api.interceptors.request.use(
  (config) => {
    console.log(`API Request: ${config.method?.toUpperCase()} ${config.baseURL}${config.url}`)
    return config
  },
  (error) => {
    console.error('API Request Error:', error)
    return Promise.reject(error)
  }
)

// Add response interceptor for debugging
api.interceptors.response.use(
  (response) => {
    console.log(`API Response: ${response.status} ${response.config.url}`)
    return response
  },
  (error) => {
    console.error('API Response Error:', error.message)
    if (error.response) {
      console.error('Response data:', error.response.data)
      console.error('Response status:', error.response.status)
    } else if (error.request) {
      console.error('No response received. Is the API server running on http://localhost:8080?')
    }
    return Promise.reject(error)
  }
)

/**
 * Fetch folder processing status summary
 * @returns {Promise} Summary data with counts by status
 */
export const fetchSummary = async () => {
  try {
    const response = await api.get('/folders/summary')
    return response.data
  } catch (error) {
    console.error('Error fetching summary:', error)
    throw new Error('Failed to fetch summary data')
  }
}

/**
 * Fetch folders with optional status filter
 * @param {string} status - Optional status filter (processing, completed, failed)
 * @returns {Promise} List of folders matching the filter
 */
export const fetchFolders = async (status = null) => {
  try {
    const params = {}
    if (status) {
      params.status = status
    }
    const response = await api.get('/folders', { params })
    return response.data
  } catch (error) {
    console.error('Error fetching folders:', error)
    throw new Error('Failed to fetch folders')
  }
}

/**
 * Fetch a specific folder by name
 * @param {string} folderName - Name of the folder
 * @returns {Promise} Folder data
 */
export const fetchFolder = async (folderName) => {
  try {
    const response = await api.get(`/folders/${folderName}`)
    return response.data
  } catch (error) {
    console.error('Error fetching folder:', error)
    throw new Error(`Failed to fetch folder: ${folderName}`)
  }
}

export default api
