// ============================================================
// USERS CONTROLLER
// CRUD utilisateurs + Audit Log (Administrateur seulement)
// ============================================================
const bcrypt = require('bcryptjs');
const db     = require('../config/db');

const ROLES_VALIDES = ['Administrateur', 'Responsable', 'Technicien', 'Lecteur'];

// ── Helper audit ─────────────────────────────────────────
const logAction = async (idUser, action, tableCible = null, ip = null) => {
  try {
    await db.query(
      'INSERT INTO audit_log (id_user, action, table_cible, ip_address) VALUES ($1, $2, $3, $4)',
      [idUser, action, tableCible, ip]
    );
  } catch (err) {
    console.error('Erreur audit:', err.message);
  }
};

// ── GET /api/users - Liste tous les utilisateurs ─────────
const getUtilisateurs = async (req, res) => {
  try {
    const rows = await db.query(
      'SELECT id, nom, prenom, email, role, est_actif, date_creation FROM utilisateurs ORDER BY date_creation DESC'
    );
    res.json(rows.rows);
  } catch (err) {
    console.error('Erreur getUtilisateurs:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── GET /api/users/:id ───────────────────────────────────
const getUtilisateurById = async (req, res) => {
  try {
    const rows = await db.query(
      'SELECT id, nom, prenom, email, role, est_actif, date_creation FROM utilisateurs WHERE id = $1',
      [req.params.id]
    );
    if (rows.rows.length === 0) {
      return res.status(404).json({ message: 'Utilisateur non trouve.' });
    }
    res.json(rows.rows[0]);
  } catch (err) {
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── POST /api/users - Creer un utilisateur ───────────────
const creerUtilisateur = async (req, res) => {
  const { nom, prenom, email, mot_de_passe, role } = req.body;

  if (!nom || !prenom || !email || !mot_de_passe || !role) {
    return res.status(400).json({ message: 'Tous les champs sont requis.' });
  }

  if (!ROLES_VALIDES.includes(role)) {
    return res.status(400).json({ message: `Role invalide. Valeurs: ${ROLES_VALIDES.join(', ')}` });
  }

  if (mot_de_passe.length < 8) {
    return res.status(400).json({ message: 'Mot de passe minimum 8 caracteres.' });
  }

  try {
    // Verifier email unique
    const existe = await db.query(
      'SELECT id FROM utilisateurs WHERE email = $1', [email.toLowerCase()]
    );
    if (existe.rows.length > 0) {
      return res.status(409).json({ message: 'Cet email est deja utilise.' });
    }

    const hash = await bcrypt.hash(mot_de_passe, 12);

    const result = await db.query(
      'INSERT INTO utilisateurs (prenom, nom, email, mot_de_passe, role, date_creation) VALUES ($1, $2, $3, $4, $5, CURRENT_TIMESTAMP) RETURNING id',
      [prenom.trim(), nom.trim(), email.toLowerCase().trim(), hash, role]
    );

    await logAction(req.user.id, 'CREATE_USER', 'utilisateurs', req.ip);

    res.status(201).json({
      message: 'Utilisateur cree avec succes.',
      user: {
        id:       result.rows[0].id,
        nom:      nom.trim(),
        prenom:   prenom.trim(),
        email:    email.toLowerCase().trim(),
        role,
        est_actif: true,
      }
    });

  } catch (err) {
    console.error('Erreur creer utilisateur:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── PUT /api/users/:id - Modifier un utilisateur ─────────
const modifierUtilisateur = async (req, res) => {
  const { nom, prenom, email, role, est_actif, mot_de_passe } = req.body;
  const { id } = req.params;

  try {
    const existe = await db.query('SELECT id FROM utilisateurs WHERE id = $1', [id]);
    if (existe.rows.length === 0) {
      return res.status(404).json({ message: 'Utilisateur non trouve.' });
    }

    if (role && !ROLES_VALIDES.includes(role)) {
      return res.status(400).json({ message: 'Role invalide.' });
    }

    // Construire la requete dynamiquement
    const champs  = [];
    const valeurs = [];
    let paramIndex = 1;

    if (nom)       { champs.push(`nom = $${paramIndex++}`);       valeurs.push(nom.trim()); }
    if (prenom)    { champs.push(`prenom = $${paramIndex++}`);     valeurs.push(prenom.trim()); }
    if (email)     { champs.push(`email = $${paramIndex++}`);      valeurs.push(email.toLowerCase().trim()); }
    if (role)      { champs.push(`role = $${paramIndex++}`);       valeurs.push(role); }
    if (est_actif !== undefined) {
      champs.push(`est_actif = $${paramIndex++}`);
      valeurs.push(est_actif);
    }
    if (mot_de_passe) {
      if (mot_de_passe.length < 8) {
        return res.status(400).json({ message: 'Mot de passe minimum 8 caracteres.' });
      }
      const hash = await bcrypt.hash(mot_de_passe, 12);
      champs.push(`mot_de_passe = $${paramIndex++}`);
      valeurs.push(hash);
    }

    if (champs.length === 0) {
      return res.status(400).json({ message: 'Aucun champ a modifier.' });
    }

    valeurs.push(id);
    await db.query(`UPDATE utilisateurs SET ${champs.join(', ')} WHERE id = $${paramIndex}`, valeurs);

    const updated = await db.query(
      'SELECT id, nom, prenom, email, role, est_actif FROM utilisateurs WHERE id = $1', [id]
    );

    await logAction(req.user.id, 'UPDATE_USER', 'utilisateurs', req.ip);
    res.json({ message: 'Utilisateur modifie.', user: updated.rows[0] });

  } catch (err) {
    console.error('Erreur modifier utilisateur:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── PATCH /api/users/:id/desactiver ──────────────────────
const desactiverUtilisateur = async (req, res) => {
  try {
    if (req.params.id == req.user.id) {
      return res.status(400).json({ message: 'Vous ne pouvez pas desactiver votre propre compte.' });
    }

    await db.query('UPDATE utilisateurs SET est_actif = false WHERE id = $1', [req.params.id]);
    await logAction(req.user.id, 'DEACTIVATE_USER', 'utilisateurs', req.ip);
    res.json({ message: 'Utilisateur desactive.' });
  } catch (err) {
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── GET /api/users/audit - Journal d'audit ───────────────
const getAuditLog = async (req, res) => {
  try {
    const rows = await db.query(
      `SELECT al.*, u.nom, u.prenom, u.email AS user_email
       FROM audit_log al
       LEFT JOIN utilisateurs u ON u.id = al.id_user
       ORDER BY al.timestamp DESC
       LIMIT 100`
    );
    res.json(rows.rows);
  } catch (err) {
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── POST /api/users/:id/forcer-deconnexion ───────────────
const forcerDeconnexion = async (req, res) => {
  try {
    await db.query(
      'UPDATE utilisateurs SET verrouille_jusqu = NOW() + INTERVAL \'5 minutes\' WHERE id = $1',
      [req.params.id]
    );
    await logAction(req.user.id, 'FORCE_LOGOUT', 'utilisateurs', req.ip);
    res.json({ message: 'Utilisateur deconnecte de force.' });
  } catch (err) {
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

module.exports = {
  getUtilisateurs,
  getUtilisateurById,
  creerUtilisateur,
  modifierUtilisateur,
  desactiverUtilisateur,
  getAuditLog,
  forcerDeconnexion,
};
