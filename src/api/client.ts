import axios from 'axios'

const API_BASE = import.meta.env.DEV ? '/api' : 'http://127.0.0.1:8000/api'

const client = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

client.interceptors.request.use((config) => {
  console.log(`[axios] ${config.method?.toUpperCase()} ${config.baseURL}${config.url}`, config.data instanceof FormData ? '(FormData)' : '')
  return config
})

client.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('[axios] error:', error.message, error.config?.url, error.response?.status)
    return Promise.reject(error)
  }
)

export { API_BASE }
export default client
