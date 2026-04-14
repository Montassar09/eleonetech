// ============================================================
// CONFIGURATION AXIOS
// Toutes les requetes API passent par cette instance
// ============================================================
import axios from 'axios';

const api = axios.create({ 
  baseURL: window.location.hostname === 'localhost' 
    ? '/api' 
    : 'https://determining-jewellery-prefix-ambient.trycloudflare.com/api'
});

// Ajouter le token JWT automatiquement dans chaque requete
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Si token expire (401) -> rediriger vers login
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.clear();
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

// Auth endpoints
export const authAPI = {
  login:        (data)          => api.post('/auth/login', data),
  logout:       ()              => api.post('/auth/logout'),
  resetDemande: (email)         => api.post('/auth/reset-demande', { email }),
  resetConfirm: (token, mdp)    => api.post(`/auth/reset/${token}`, { nouveau_mot_de_passe: mdp }),
};

// Users endpoints
export const usersAPI = {
  getAll:       ()              => api.get('/users'),
  getById:      (id)            => api.get(`/users/${id}`),
  create:       (data)          => api.post('/users', data),
  update:       (id, data)      => api.put(`/users/${id}`, data),
  delete:       (id)            => api.delete(`/users/${id}`),
  getAudit:     ()              => api.get('/users/audit'),
};

// Equipements endpoints
export const equipementsAPI = {
  getAll:       ()              => api.get('/equipements'),
  getById:      (id)            => api.get(`/equipements/${id}`),
  create:       (data)          => api.post('/equipements', data),
  update:       (id, data)      => api.put(`/equipements/${id}`, data),
  delete:       (id)            => api.delete(`/equipements/${id}`),
};

// Monitoring endpoints
export const monitoringAPI = {
  // Water consumption
  getWaterConsumption:     ()              => api.get('/monitoring/eau'),
  getWaterStats:            ()              => api.get('/monitoring/eau/stats'),
  addWaterConsumption:      (data)          => api.post('/monitoring/eau', data),
  updateWaterConsumption:   (id, data)      => api.put(`/monitoring/eau/${id}`, data),
  deleteWaterConsumption:   (id)            => api.delete(`/monitoring/eau/${id}`),
  
  // Electricity consumption
  getElectricityConsumption: ()              => api.get('/monitoring/electricite'),
  getElectricityStats:      ()              => api.get('/monitoring/electricite/stats'),
  addElectricityConsumption: (data)          => api.post('/monitoring/electricite', data),
  updateElectricityConsumption: (id, data)  => api.put(`/monitoring/electricite/${id}`, data),
  deleteElectricityConsumption: (id)        => api.delete(`/monitoring/electricite/${id}`),
  
  // Photovoltaic production
  getPhotovoltaicProduction: ()             => api.get('/monitoring/photovoltaique'),
  getPhotovoltaicStats:     ()              => api.get('/monitoring/photovoltaique/stats'),
  addPhotovoltaicProduction: (data)         => api.post('/monitoring/photovoltaique', data),
  updatePhotovoltaicProduction: (id, data)   => api.put(`/monitoring/photovoltaique/${id}`, data),
  deletePhotovoltaicProduction: (id)         => api.delete(`/monitoring/photovoltaique/${id}`),
  
  // Interventions
  getInterventions:          ()              => api.get('/monitoring/interventions'),
  getInterventionsStats:     ()              => api.get('/monitoring/interventions/stats'),
  addIntervention:           (data)          => api.post('/monitoring/interventions', data),
  updateIntervention:        (id, data)      => api.put(`/monitoring/interventions/${id}`, data),
  deleteIntervention:        (id)            => api.delete(`/monitoring/interventions/${id}`),

  // Seuils et alertes
  getSeuils:               ()              => api.get('/seuils'),
  updateSeuils:            (data)          => api.put('/seuils', data),
  checkAlertes:            ()              => api.get('/seuils/alertes'),
  getAlertHistory:         ()              => api.get('/seuils/history'),
  sendAlertEmail:          (alertData)     => api.post('/seuils/alert-email', alertData),
};

export default api;
