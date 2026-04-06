// ============================================================
// EQUIPEMENT CONTROLLER
// CRUD operations for equipment management
// ============================================================
const db = require('../config/db');

// ── Helper : enregistrer dans audit_log ──────────────────
const logAction = async (idUser, action, tableCible = null, ip = null) => {
  try {
    await db.query(
      'INSERT INTO audit_log (id_user, action, table_cible, ip_address) VALUES ($1, $2, $3, $4)',
      [idUser, action, tableCible, ip]
    );
  } catch (err) {
    console.error('Erreur audit_log:', err.message);
  }
};

// ── GET /api/equipements ─────────────────────────────────
const getAll = async (req, res) => {
  try {
    const equipements = await db.query(`
      SELECT id, nom 
      FROM equipements 
      ORDER BY nom ASC
    `);
    res.json(equipements.rows);
  } catch (err) {
    console.error('Erreur getAll equipements:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── GET /api/equipements/:id ───────────────────────────────
const getById = async (req, res) => {
  const { id } = req.params;
  
  try {
    const equipements = await db.query(
      'SELECT id, nom FROM equipements WHERE id = $1',
      [id]
    );
    
    if (equipements.rows.length === 0) {
      return res.status(404).json({ message: 'Équipement non trouvé.' });
    }
    
    res.json(equipements.rows[0]);
  } catch (err) {
    console.error('Erreur getById equipement:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── POST /api/equipements ──────────────────────────────────
const creer = async (req, res) => {
  const { nom } = req.body;
  const ip = req.ip;
  
  if (!nom || nom.trim() === '') {
    return res.status(400).json({ message: 'Le nom de l\'équipement est requis.' });
  }
  
  try {
    // Vérifier si l'équipement existe déjà
    const existing = await db.query(
      'SELECT id FROM equipements WHERE nom = $1',
      [nom.trim()]
    );
    
    if (existing.rows.length > 0) {
      return res.status(409).json({ message: 'Un équipement avec ce nom existe déjà.' });
    }
    
    // Insérer le nouvel équipement
    const result = await db.query(
      'INSERT INTO equipements (nom) VALUES ($1) RETURNING id',
      [nom.trim()]
    );
    
    await logAction(req.user.id, 'CREATE_EQUIPEMENT', 'equipements', ip);
    
    res.status(201).json({
      message: 'Équipement créé avec succès.',
      equipement: {
        id: result.rows[0].id,
        nom: nom.trim()
      }
    });
  } catch (err) {
    console.error('Erreur creer equipement:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── PUT /api/equipements/:id ───────────────────────────────
const modifier = async (req, res) => {
  const { id } = req.params;
  const { nom } = req.body;
  const ip = req.ip;
  
  if (!nom || nom.trim() === '') {
    return res.status(400).json({ message: 'Le nom de l\'équipement est requis.' });
  }
  
  try {
    // Vérifier si l'équipement existe
    const existing = await db.query(
      'SELECT id FROM equipements WHERE id = $1',
      [id]
    );
    
    if (existing.rows.length === 0) {
      return res.status(404).json({ message: 'Équipement non trouvé.' });
    }
    
    // Vérifier si le nouveau nom est déjà utilisé par un autre équipement
    const duplicate = await db.query(
      'SELECT id FROM equipements WHERE nom = $1 AND id != $2',
      [nom.trim(), id]
    );
    
    if (duplicate.rows.length > 0) {
      return res.status(409).json({ message: 'Un équipement avec ce nom existe déjà.' });
    }
    
    // Mettre à jour l'équipement
    await db.query(
      'UPDATE equipements SET nom = $1 WHERE id = $2',
      [nom.trim(), id]
    );
    
    await logAction(req.user.id, 'UPDATE_EQUIPEMENT', 'equipements', ip);
    
    res.json({
      message: 'Équipement mis à jour avec succès.',
      equipement: {
        id: parseInt(id),
        nom: nom.trim()
      }
    });
  } catch (err) {
    console.error('Erreur modifier equipement:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── DELETE /api/equipements/:id ─────────────────────────────
const supprimer = async (req, res) => {
  const { id } = req.params;
  const ip = req.ip;
  
  try {
    // Vérifier si l'équipement existe
    const existing = await db.query(
      'SELECT id FROM equipements WHERE id = $1',
      [id]
    );
    
    if (existing.rows.length === 0) {
      return res.status(404).json({ message: 'Équipement non trouvé.' });
    }
    
    // Since interventions table doesn't have equipement_id column, 
    // we can proceed with deletion
    // Note: If you need to track equipment-intervention relationships,
    // you would need to add an equipement_id column to interventions table
    
    // Supprimer l'équipement
    await db.query('DELETE FROM equipements WHERE id = $1', [id]);
    
    await logAction(req.user.id, 'DELETE_EQUIPEMENT', 'equipements', ip);
    
    res.json({ message: 'Équipement supprimé avec succès.' });
  } catch (err) {
    console.error('Erreur supprimer equipement:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

module.exports = {
  getAll,
  getById,
  creer,
  modifier,
  supprimer
};
