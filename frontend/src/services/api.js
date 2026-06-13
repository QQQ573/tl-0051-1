import axios from 'axios'

const API_BASE_URL = process.env.REACT_APP_API_URL || '/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Token ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  login: (data) => api.post('/accounts/login/', data),
  getCurrentUser: () => api.get('/accounts/me/'),
}

export const allocationAPI = {
  list: (params) => api.get('/allocations/orders/', { params }),
  get: (id) => api.get(`/allocations/orders/${id}/`),
  create: (data) => api.post('/allocations/orders/', data),
  update: (id, data) => api.put(`/allocations/orders/${id}/`, data),
  delete: (id) => api.delete(`/allocations/orders/${id}/`),
  submit: (id, data) => api.post(`/allocations/orders/${id}/submit/`, data),
  brandApprove: (id, data) => api.post(`/allocations/orders/${id}/brand_approve/`, data),
  reject: (id, data) => api.post(`/allocations/orders/${id}/reject/`, data),
  outbound: (id, data) => api.post(`/allocations/orders/${id}/outbound/`, data),
  deliver: (id, data) => api.post(`/allocations/orders/${id}/deliver/`, data),
}

export const masterDataAPI = {
  getWarehouses: () => api.get('/allocations/warehouses/'),
  getBrands: () => api.get('/accounts/brands/'),
  getSkus: () => api.get('/allocations/skus/'),
  getSkuBatches: (params) => api.get('/allocations/sku-batches/', { params }),
}

export const gpsAPI = {
  getPoints: (allocationId) => api.get(`/gps-tracking/points/?allocation=${allocationId}`),
  addPoint: (data) => api.post('/gps-tracking/points/add_point/', data),
  mockRoute: (data) => api.post('/gps-tracking/points/mock_route/', data),
  getLatest: (allocationId) => api.get(`/gps-tracking/points/latest/?allocation=${allocationId}`),
}

export const attachmentAPI = {
  getByAllocation: (allocationId) => api.get(`/attachments/?allocation=${allocationId}`),
  upload: (formData) => api.post('/attachments/upload/', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  }),
  getDownloadUrl: (id) => api.get(`/attachments/${id}/download/`),
}

export default api
