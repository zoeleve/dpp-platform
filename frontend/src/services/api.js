import axios from 'axios';

// Determine the API URL based on environment variables
const BASE_URL = import.meta.env.VITE_API_URL || '';

/**
 * Axios instance for interacting with the DPP Backend
 */
const api = axios.create({
  baseURL: BASE_URL,
});

// Request interceptor (useful for adding auth tokens later)
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor (useful for global error handling)
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response || error.message);
    if (error.response && error.response.status === 401) {
        // Redirect to login if unauthorized
        localStorage.removeItem('token');
        window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// --- API Helper Functions ---

// Helper to get current user info from token
export const getCurrentUser = () => {
    const token = localStorage.getItem('token');
    if (!token) return null;
    try {
        const base64Url = token.split('.')[1];
        const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
        const jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function(c) {
            return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
        }).join(''));

        return JSON.parse(jsonPayload);
    } catch (e) {
        return null;
    }
};

// Helper to fetch full user details (including subrole) from backend
export const getMe = () => api.get('/auth/me'); 

// Helper to fetch user by ID
export const getUserById = (userId) => api.get(`/users/${userId}`);

// Fetch global stats
export const getDPPStats = () => api.get('/dpp/json/stats');

// Search endpoint - now supports simple and advanced modes
export const getDPPs = (searchParams) => {
    const { mode, keywords, advanced_criteria, page = 1, limit = 10 } = searchParams;

    // 1. Advanced Search
    if (mode === 'advanced' && advanced_criteria && advanced_criteria.length > 0) {
        const payload = {
            search_mode: "advanced",
            advanced_criteria: advanced_criteria,
            limit: limit,
            offset: (page - 1) * limit,
        };
        return api.post('/dpp/json/search', payload);
    } 
    
    // 2. Simple Search (only if keywords are provided)
    if (keywords && keywords.trim() !== "") {
        const payload = {
            search_mode: "simple",
            keywords: keywords,
            limit: limit,
            offset: (page - 1) * limit,
        };
        return api.post('/dpp/json/search', payload);
    }
    
    // 3. List All (Fallback)
    const payload = {
        search_mode: "simple",
        keywords: "", 
        limit: limit,
        offset: (page - 1) * limit,
    };
    return api.post('/dpp/json/search', payload);
};

export const createDPP = (dppData) => api.post('/dpp/json/', dppData);
export const getDPP = (dpp_id) => api.get(`/dpp/json/${dpp_id}`);
export const deleteDPP = (dpp_id) => api.delete(`/dpp/json/${dpp_id}`); 
export const updateDPP = (dpp_id, dppData) => api.put(`/dpp/json/${dpp_id}`, dppData); 
export const publishDPP = (dpp_id) => api.put(`/dpp/json/${dpp_id}/publish`); 
export const unpublishDPP = (dpp_id) => api.put(`/dpp/json/${dpp_id}/unpublish`);

export const exportDPP = (dpp_id) => api.get(`/dpp/export/${dpp_id}`, { responseType: 'blob' });
export const exportDPPPdf = (dpp_id) => api.get(`/dpp/export/${dpp_id}/pdf`, { responseType: 'blob' });

// History and lifecycle events
export const getDPPHistory = (dpp_id) => api.get(`/dpp/json/${dpp_id}/events`);
export const addDPPEvent = (dpp_id, event) => api.post(`/dpp/json/${dpp_id}/events`, event);

// Parts of a product that have passports of their own
export const getDPPComponents = (dpp_id) => api.get(`/dpp/json/${dpp_id}/components`);
export const addDPPComponent = (dpp_id, component) => api.post(`/dpp/json/${dpp_id}/components`, component);
export const removeDPPComponent = (dpp_id, link_id) => api.delete(`/dpp/json/${dpp_id}/components/${link_id}`);

// Public link and QR code
export const getPublicLink = (dpp_id) => api.get(`/dpp/json/${dpp_id}/public-link`);
export const createPublicLink = (dpp_id) => api.post(`/dpp/json/${dpp_id}/public-link`);
export const deletePublicLink = (dpp_id) => api.delete(`/dpp/json/${dpp_id}/public-link`);
export const getPublicDPP = (token) => api.get(`/dpp/public/${token}`);
export const publicDocumentUrl = (token, id) => `${BASE_URL}/dpp/public/${token}/documents/${id}`;

// --- Documents ---
export const getDPPDocuments = (dpp_id) => api.get(`/dpp/json/${dpp_id}/documents`);
export const addDPPDocument = (dpp_id, form) => api.post(`/dpp/json/${dpp_id}/documents`, form);
export const removeDPPDocument = (dpp_id, id) => api.delete(`/dpp/json/${dpp_id}/documents/${id}`);
export const getDPPDocumentFile = (dpp_id, id) => api.get(`/dpp/json/${dpp_id}/documents/${id}/file`, { responseType: 'blob' });

// Imported files need the token, so a plain <img src> or link cannot load them
export const getDPPFile = (path) => api.get(path, { responseType: 'blob' });

// Fetch RDF Graph Data
export const getDPPGraph = (dpp_id) => api.get(`/dpp/sparql/graph/${dpp_id}`);

// Upload AASX endpoint
export const uploadAASX = (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return api.post('/dpp/files/upload', formData, {
        headers: {
            'Content-Type': 'multipart/form-data',
        }
    });
};

// SPARQL endpoint
export const executeSPARQL = (query, limit = 100, offset = 0) => {
    return api.post('/dpp/sparql/query', {
        query: query,
        limit: limit,
        offset: offset
    });
};

// User management
export const getUsers = () => api.get('/users/all'); 

// Public Registration
export const createUser = (userData) => {
    const formData = new FormData();
    Object.keys(userData).forEach(key => {
        if (userData[key] !== null && userData[key] !== undefined) {
            let value = userData[key];
            if (key === 'subrole' && value === '') return;
            if (key === 'role' || key === 'subrole') {
                if (typeof value === 'string') value = value.toLowerCase();
            }
            formData.append(key, value);
        }
    });
    return api.post('/users/create', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    });
};

// Admin User Creation
export const createAdminUser = (userData) => {
    const formData = new FormData();
    Object.keys(userData).forEach(key => {
        if (userData[key] !== null && userData[key] !== undefined) {
            let value = userData[key];
            if (key === 'subrole' && value === '') return;
            if (key === 'role' || key === 'subrole') {
                if (typeof value === 'string') value = value.toLowerCase();
            }
            formData.append(key, value);
        }
    });
    return api.post('/users/admin/create', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
    });
};

export const deleteUser = (userId) => api.delete(`/users/${userId}`);
export const updateUser = (userId, userData) => api.put(`/users/${userId}`, userData); 
export const updateUserStatus = (userId, isActive) => api.patch(`/users/${userId}/status`, null, { params: { is_active: isActive } }); // New function
export const updatePassword = (userId, newPassword) => api.put(`/users/${userId}/password`, { new_password: newPassword });

export default api;