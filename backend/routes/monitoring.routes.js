// ============================================================
// MONITORING ROUTES
// Water, Electricity, Photovoltaic, and Interventions monitoring
// ============================================================
const express = require('express');
const router = express.Router();
const { verifierToken } = require('../middleware/auth.middleware');
const {
  getWaterConsumption,
  getWaterConsumptionStats,
  addWaterConsumption,
  updateWaterConsumption,
  deleteWaterConsumption,
  getElectricityConsumption,
  getElectricityConsumptionStats,
  addElectricityConsumption,
  updateElectricityConsumption,
  deleteElectricityConsumption,
  getPhotovoltaicProduction,
  getPhotovoltaicProductionStats,
  addPhotovoltaicProduction,
  updatePhotovoltaicProduction,
  deletePhotovoltaicProduction,
  getInterventions,
  getInterventionsStats,
  addIntervention,
  updateIntervention,
  deleteIntervention
} = require('../controllers/monitoring.controller');

// ── Water Consumption ─────────────────────────────────────
router.get('/eau', verifierToken, getWaterConsumption);
router.get('/eau/stats', verifierToken, getWaterConsumptionStats);
router.post('/eau', verifierToken, addWaterConsumption);
router.put('/eau/:id', verifierToken, updateWaterConsumption);
router.delete('/eau/:id', verifierToken, deleteWaterConsumption);

// ── Electricity Consumption ───────────────────────────────
router.get('/electricite', verifierToken, getElectricityConsumption);
router.get('/electricite/stats', verifierToken, getElectricityConsumptionStats);
router.post('/electricite', verifierToken, addElectricityConsumption);
router.put('/electricite/:id', verifierToken, updateElectricityConsumption);
router.delete('/electricite/:id', verifierToken, deleteElectricityConsumption);

// ── Photovoltaic Production ───────────────────────────────
router.get('/photovoltaique', verifierToken, getPhotovoltaicProduction);
router.get('/photovoltaique/stats', verifierToken, getPhotovoltaicProductionStats);
router.post('/photovoltaique', verifierToken, addPhotovoltaicProduction);
router.put('/photovoltaique/:id', verifierToken, updatePhotovoltaicProduction);
router.delete('/photovoltaique/:id', verifierToken, deletePhotovoltaicProduction);

// ── Interventions ─────────────────────────────────────────
router.get('/interventions', verifierToken, getInterventions);
router.get('/interventions/stats', verifierToken, getInterventionsStats);
router.post('/interventions', verifierToken, addIntervention);
router.put('/interventions/:id', verifierToken, updateIntervention);
router.delete('/interventions/:id', verifierToken, deleteIntervention);

module.exports = router;
