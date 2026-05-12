import axios from 'axios'

const API_BASE = import.meta.env.DEV ? '/api' : 'http://127.0.0.1:8000/api'

const client = axios.create({
  baseURL: API_BASE,
  timeout: 30000,
})

export { API_BASE }
export default client
