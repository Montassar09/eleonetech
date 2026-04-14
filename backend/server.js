// ============================================================
// SERVEUR PRINCIPAL - ELEONETECH
// Node.js + Express + PostgreSQL
// ============================================================
require('dotenv').config({ path: __dirname + '/.env' });

const express = require('express');
const cors    = require('cors');
const db      = require('./config/db');

// Verify env loaded
console.log('EMAIL_USER loaded:', process.env.EMAIL_USER ? '✅' : '❌ MISSING');
console.log('EMAIL_PASS loaded:', process.env.EMAIL_PASS ? '✅' : '❌ MISSING');

// Fallback JWT_SECRET if .env is not loaded
if (!process.env.JWT_SECRET) {
  process.env.JWT_SECRET = 'eleonetech_jwt_secret_key_2026';
  console.log('⚠️  JWT_SECRET set to fallback value');
}

const authRoutes       = require('./routes/auth.routes');
const usersRoutes      = require('./routes/users.routes');
const equipementRoutes = require('./routes/equipement.routes');
const monitoringRoutes = require('./routes/monitoring.routes');
const seuilsRoutes     = require('./routes/seuils.routes');

const app  = express();
const PORT = process.env.PORT || 5000;

// ── Middlewares ───────────────────────────────────────────
app.use(cors({
  origin: '*',
  methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization', 'cf-connecting-ip'],
}));

app.use((req, res, next) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Headers', '*');
  next();
});

app.use(express.json());

// ── Routes API ────────────────────────────────────────────
app.use('/api/auth',        authRoutes);
app.use('/api/users',       usersRoutes);
app.use('/api/equipements', equipementRoutes);
app.use('/api/monitoring',  monitoringRoutes);
app.use('/api/seuils',      seuilsRoutes);

// ── Health check ──────────────────────────────────────────
app.get('/api/health', (req, res) => {
  res.json({ status: 'OK', app: 'ELEONETECH API', time: new Date().toISOString() });
});

// ── 404 ───────────────────────────────────────────────────
app.use((req, res) => {
  res.status(404).json({ message: 'Route non trouvee.' });
});

// ── Demarrage ─────────────────────────────────────────────
app.listen(PORT, async () => {
  console.log(`🚀 Serveur demarre sur http://localhost:${PORT}`);
  
  try {
    await db.query('SELECT 1');
    console.log('✅ PostgreSQL connecte - Base: eleonetech_db');
    
    // Check if required tables exist
    const requiredTables = ['consommation_eau', 'consommation_electricite', 'production_photovoltaique', 'interventions'];
    console.log('👤 Verification des tables requises...');
    
    for (const table of requiredTables) {
      try {
        const result = await db.query(`SELECT COUNT(*) as count FROM ${table}`);
        console.log(`   ✓ ${table}: ${result.rows[0].count} enregistrements`);
      } catch (err) {
        console.log(`   ✗ ${table}: Manquante - ${err.message}`);
      }
    }
    
    console.log('');
    console.log('👤 Comptes disponibles:');
    console.log('   admin@eleonetech.com        / Admin@2025  → Administrateur');
    console.log('   responsable@eleonetech.com  / Admin@2025  → Responsable');
    console.log('   technicien1@eleonetech.com  / Admin@2025  → Technicien');
    console.log('');
  } catch (err) {
    console.error('❌ Erreur PostgreSQL:', err.message);
    console.error('   → Verifier que PostgreSQL est demarre');
    console.error('   → Verifier que la base eleonetech_db existe');
  }
});