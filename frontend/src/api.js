
const API_BASE_URL = '/api'

async function request(endpoint, options = {}) {
  const token = sessionStorage.getItem('nexora_access_token')

  const headers = {
    ...options.headers,
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  })

  if (response.status === 204) {
    return null
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    const message =
      data?.detail || `Request failed with status ${response.status}`

    throw new Error(
      typeof message === 'string' ? message : JSON.stringify(message),
    )
  }

  return data
}

export const api = {
  register: (email, password) =>
    request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  login: (email, password) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  me: () => request('/auth/me'),

  listProjects: () => request('/projects'),

  createProject: (name, description = null) =>
    request('/projects', {
      method: 'POST',
      body: JSON.stringify({ name, description }),
    }),

  deleteProject: (projectId) =>
    request(`/projects/${encodeURIComponent(projectId)}`, {
      method: 'DELETE',
    }),

  listDocuments: (skip = 0, limit = 100) =>
    request(`/documents?skip=${skip}&limit=${limit}`),

  uploadDocument: (file, projectId = null) => {
    const formData = new FormData()
    formData.append('file', file)

    if (projectId) {
      formData.append('project_id', projectId)
    }

    return request('/documents/upload', {
      method: 'POST',
      body: formData,
    })
  },

  deleteDocument: (documentId) =>
    request(`/documents/${encodeURIComponent(documentId)}`, {
      method: 'DELETE',
    }),

  ask: (query, projectId = null, documentId = null, limit = 3) =>
    request('/ask', {
      method: 'POST',
      body: JSON.stringify({
        query,
        project_id: projectId,
        document_id: documentId,
        limit,
      }),
    }),
}
