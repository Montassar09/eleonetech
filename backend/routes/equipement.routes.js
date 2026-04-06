// ============================================================
// ROUTES EQUIPEMENTS
// ============================================================
const express = require('express');
const router  = express.Router();
const { verifierToken } = require('../middleware/auth.middleware');
const {
  getAll,
  getById,
  creer,
  modifier,
  supprimer
} = require('../controllers/equipement.controller');

// ── Routes publiques (lecture seule) ─────────────────────
// GET /api/equipements              - Lister tous les équipements
router.get('/', verifierToken, getAll);

// GET /api/equipements/:id          - Détails d'un équipement
router.get('/:id', verifierToken, getById);

// ── Routes protégées (écriture) ───────────────────────────
// POST /api/equipements             - Créer un équipement (Admin/Responsable)
router.post('/', verifierToken, creer);

// PUT /api/equipements/:id          - Modifier un équipement (Admin/Responsable)
router.put('/:id', verifierToken, modifier);

// DELETE /api/equipements/:id       - Supprimer un équipement (Admin uniquement)
router.delete('/:id', verifierToken, supprimer);

module.exports = router;
