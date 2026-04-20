// ============================================================
// MONITORING CONTROLLER
// Water, Electricity, Photovoltaic, and Interventions monitoring
// ============================================================
const db = require('../config/db');

// ── Helper : enregistrer dans audit_log ──────────────────
const logAction = async (idUser, action, tableCible = null, ip = null) => {
  try {
    await db.query(
      'INSERT INTO audit_log (id_user, action, table_cible, ip_address) VALUES (?, ?, ?, ?)',
      [idUser, action, tableCible, ip]
    );
  } catch (err) {
    console.error('Erreur audit_log:', err.message);
  }
};

// ── Water Consumption ─────────────────────────────────────
const getWaterConsumption = async (req, res) => {
  try {
    const data = await db.query(`
      SELECT 
        id, 
        date_releve, 
        compteur,
        consommation_jour,
        cout_total,
        CASE 
          WHEN LAG(compteur, 1, compteur) OVER (ORDER BY date_releve) = compteur THEN 0
          ELSE compteur - LAG(compteur, 1, compteur) OVER (ORDER BY date_releve)
        END as consommation_journaliere
      FROM consommation_eau 
      ORDER BY date_releve DESC
    `);
    console.log('Water consumption data loaded:', data.rows.length, 'records');
    res.json(data.rows);
  } catch (err) {
    console.error('Erreur getWaterConsumption:', err);
    
    // Check if table doesn't exist
    if (err.message.includes('does not exist') || err.message.includes('relation') || err.code === '42P01') {
      console.log('consommation_eau table does not exist');
      return res.json([]);
    }
    
    res.status(500).json({ message: 'Erreur serveur: ' + err.message });
  }
};

const getWaterConsumptionStats = async (req, res) => {
  try {
    const stats = await db.query(`
      SELECT 
        COUNT(*) as total_readings,
        MIN(date_releve) as first_reading,
        MAX(date_releve) as last_reading,
        COALESCE(MAX(compteur) - MIN(compteur), 0) as total_consumption
      FROM consommation_eau
    `);
    const result = stats.rows[0];
    // Convert string values to numbers
    res.json({
      total_readings: parseInt(result.total_readings),
      first_reading: result.first_reading,
      last_reading: result.last_reading,
      total_consumption: parseFloat(result.total_consumption)
    });
  } catch (err) {
    console.error('Erreur getWaterConsumptionStats:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── Electricity Consumption ───────────────────────────────
const getElectricityConsumption = async (req, res) => {
  try {
    const data = await db.query(`
      SELECT id, date_releve, phase1, phase2, phase3,
      consommation_jour, cout_total
      FROM consommation_electricite 
      ORDER BY date_releve DESC
    `);
    console.log('Electricity consumption data loaded:', data.rows.length, 'records');
    res.json(data.rows);
  } catch (err) {
    console.error('Erreur getElectricityConsumption:', err);
    
    // Check if table doesn't exist
    if (err.message.includes('does not exist') || err.message.includes('relation') || err.code === '42P01') {
      console.log('consommation_electricite table does not exist');
      return res.json([]);
    }
    
    res.status(500).json({ message: 'Erreur serveur: ' + err.message });
  }
};

const getElectricityConsumptionStats = async (req, res) => {
  try {
    const stats = await db.query(`
      SELECT 
        COUNT(*) as total_readings,
        MIN(date_releve) as first_reading,
        MAX(date_releve) as last_reading
      FROM consommation_electricite
    `);
    
    // Calculate average consumption separately
    const consumptionData = await db.query(`
      SELECT 
        consommation_jour - LAG(consommation_jour, 1, consommation_jour) OVER (ORDER BY date_releve) as daily_consumption
      FROM consommation_electricite
      ORDER BY date_releve
    `);
    
    const validConsumptions = consumptionData.rows.filter(row => row.daily_consumption !== null);
    const avgConsumption = validConsumptions.length > 0 
      ? validConsumptions.reduce((sum, row) => sum + parseFloat(row.daily_consumption), 0) / validConsumptions.length
      : 0;
    
    const result = stats.rows[0];
    res.json({
      total_readings: parseInt(result.total_readings),
      first_reading: result.first_reading,
      last_reading: result.last_reading,
      avg_consumption: avgConsumption
    });
  } catch (err) {
    console.error('Erreur getElectricityConsumptionStats:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── Photovoltaic Production ───────────────────────────────
const getPhotovoltaicProduction = async (req, res) => {
  try {
    // Check multiple possible table names based on your database structure
    const possibleTables = ['production_photovoltaique', 'production_photovoltaic', 'photovoltaic_production'];
    let data = null;
    let usedTable = null;
    
    for (const tableName of possibleTables) {
      try {
        const tableCheck = await db.query(`
          SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = '${tableName}'
          );
        `);
        
        if (tableCheck.rows[0].exists) {
          console.log(`Found table: ${tableName}`);
          usedTable = tableName;
          
          // Get all fields to see what's available
          const columnInfo = await db.query(`
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = '${tableName}' AND table_schema = 'public'
          `);
          
          console.log(`Available columns in ${tableName}:`, columnInfo.rows.map(r => r.column_name));
          
          // Fetch all records ordered by date descending
          data = await db.query(`
            SELECT 
              id,
              date,
              mois,
              puissance_installee_kwp,
              production_journaliere_kwh,
              production_cumulee_kwh,
              heures_equivalentes_h
            FROM ${tableName} 
            ORDER BY date DESC
          `);
          
          if (data.rows.length > 0) {
            console.log(`Found ${data.rows.length} records in ${tableName}`);
            break;
          }
        }
      } catch (err) {
        console.log(`Error checking table ${tableName}:`, err.message);
        continue;
      }
    }
    
    if (!data || data.rows.length === 0) {
      console.log('No photovoltaic data found in any table');
      return res.json([]);
    }
    
    // Map the data with clean, consistent field names
    const mappedData = data.rows.map(row => ({
      id: row.id,
      date: row.date,
      mois: row.mois,
      puissance_installee_kwp: row.puissance_installee_kwp !== null ? parseFloat(row.puissance_installee_kwp) : null,
      production_journaliere_kwh: row.production_journaliere_kwh !== null ? parseFloat(row.production_journaliere_kwh) : null,
      production_cumulee_kwh: row.production_cumulee_kwh !== null ? parseFloat(row.production_cumulee_kwh) : null,
      heures_equivalentes_h: row.heures_equivalentes_h !== null ? parseFloat(row.heures_equivalentes_h) : null,
    }));
    
    console.log(`Returning ${mappedData.length} photovoltaic records from table: ${usedTable}`);
    res.json(mappedData);
  } catch (err) {
    console.error('Erreur getPhotovoltaicProduction:', err);
    console.log('Returning empty data due to database error');
    return res.json([]);
  }
};

const getPhotovoltaicProductionStats = async (req, res) => {
  try {
    // Check multiple possible table names based on your database structure
    const possibleTables = ['production_photovoltaique', 'production_photovoltaic', 'photovoltaic_production'];
    let stats = null;
    let usedTable = null;
    
    for (const tableName of possibleTables) {
      try {
        const tableCheck = await db.query(`
          SELECT EXISTS (
            SELECT FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = '${tableName}'
          );
        `);
        
        if (tableCheck.rows[0].exists) {
          console.log(`Found stats table: ${tableName}`);
          usedTable = tableName;
          
          // Try to get stats from this table
          stats = await db.query(`
            SELECT 
              COUNT(*) as total_records,
              COUNT(*) as records_with_data,
              0 as records_without_data,
              AVG(puissance_installee_kwp) as installed_power,
              SUM(production_journaliere_kwh) as total_production,
              AVG(production_journaliere_kwh) as avg_production,
              MAX(production_journaliere_kwh) as max_production,
              MIN(production_journaliere_kwh) as min_production
            FROM ${tableName}
          `);
          
          if (stats.rows[0].total_records > 0) {
            console.log(`Found stats for ${stats.rows[0].total_records} records in ${tableName}`);
            break;
          }
        }
      } catch (err) {
        console.log(`Error checking stats table ${tableName}:`, err.message);
        continue;
      }
    }
    
    if (!stats || stats.rows[0].total_records === 0) {
      console.log('No photovoltaic stats found in any table');
      return res.json({
        total_records: 0,
        records_with_data: 0,
        records_without_data: 0,
        installed_power: '0.0',
        total_production: '0.0',
        avg_production: '0.0',
        max_production: '0.0',
        min_production: '0.0',
        efficiency: '0.00'
      });
    }
    
    const result = stats.rows[0];
    
    // Calculate efficiency only if we have valid data
    const totalProduction = parseFloat(result.total_production) || 0;
    const installedPower = parseFloat(result.installed_power) || 0;
    const efficiency = (installedPower > 0 && totalProduction > 0) 
      ? (totalProduction / (installedPower * 365 * 5)) * 100 
      : 0;
    
    console.log(`Calculated photovoltaic stats from table: ${usedTable}`, {
      totalRecords: result.total_records,
      totalProduction: totalProduction.toFixed(1),
      efficiency: efficiency.toFixed(2)
    });
    
    res.json({
      total_records: parseInt(result.total_records) || 0,
      records_with_data: parseInt(result.records_with_data) || 0,
      records_without_data: parseInt(result.records_without_data) || 0,
      installed_power: installedPower.toFixed(1),
      total_production: totalProduction.toFixed(1),
      avg_production: parseFloat(result.avg_production).toFixed(1) || '0.0',
      max_production: parseFloat(result.max_production).toFixed(1) || '0.0',
      min_production: parseFloat(result.min_production).toFixed(1) || '0.0',
      efficiency: efficiency.toFixed(2)
    });
  } catch (err) {
    console.error('Erreur getPhotovoltaicProductionStats:', err);
    console.log('Returning default stats due to database error');
    return res.json({
      total_records: 0,
      records_with_data: 0,
      records_without_data: 0,
      installed_power: '0.0',
      total_production: '0.0',
      avg_production: '0.0',
      max_production: '0.0',
      min_production: '0.0',
      efficiency: '0.00'
    });
  }
};

// ── Interventions ─────────────────────────────────────────
const getInterventions = async (req, res) => {
  try {
    const data = await db.query(`
      SELECT id, date_intervention, type_intervention, description, 
      technicien, statut, cout
      FROM interventions 
      ORDER BY date_intervention DESC
    `);
    console.log('Interventions data loaded:', data.rows.length, 'records');
    res.json(data.rows);
  } catch (err) {
    console.error('Erreur getInterventions:', err);
    
    // Check if table doesn't exist
    if (err.message.includes('does not exist') || err.message.includes('relation') || err.code === '42P01') {
      console.log('interventions table does not exist');
      return res.json([]);
    }
    
    res.status(500).json({ message: 'Erreur serveur: ' + err.message });
  }
};

const getInterventionsStats = async (req, res) => {
  try {
    const stats = await db.query(`
      SELECT 
        COUNT(*) as total_interventions,
        COUNT(DISTINCT type_intervention) as unique_pannes,
        COALESCE(SUM(cout), 0) as total_quantity
      FROM interventions
    `);
    const result = stats.rows[0];
    res.json({
      total_interventions: parseInt(result.total_interventions),
      unique_pannes: parseInt(result.unique_pannes),
      total_quantity: parseFloat(result.total_quantity)
    });
  } catch (err) {
    console.error('Erreur getInterventionsStats:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── CRUD Operations for Water Consumption ─────────────────────
const addWaterConsumption = async (req, res) => {
  try {
    const { date_releve, compteur } = req.body;
    
    if (!date_releve || !compteur) {
      return res.status(400).json({ message: 'Date et compteur sont requis.' });
    }
    
    const result = await db.query(
      'INSERT INTO consommation_eau (date_releve, compteur) VALUES ($1, $2) RETURNING *',
      [date_releve, parseFloat(compteur)]
    );
    
    res.status(201).json(result.rows[0]);
  } catch (err) {
    console.error('Erreur addWaterConsumption:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const updateWaterConsumption = async (req, res) => {
  try {
    const { id } = req.params;
    const { date_releve, compteur } = req.body;
    
    const result = await db.query(
      'UPDATE consommation_eau SET date_releve = $1, compteur = $2 WHERE id = $3 RETURNING *',
      [date_releve, parseFloat(compteur), id]
    );
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json(result.rows[0]);
  } catch (err) {
    console.error('Erreur updateWaterConsumption:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const deleteWaterConsumption = async (req, res) => {
  try {
    const { id } = req.params;
    
    const result = await db.query('DELETE FROM consommation_eau WHERE id = $1 RETURNING *', [id]);
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json({ message: 'Enregistrement supprimé avec succès.' });
  } catch (err) {
    console.error('Erreur deleteWaterConsumption:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── CRUD Operations for Electricity Consumption ───────────────────
const addElectricityConsumption = async (req, res) => {
  try {
    const { date_releve, phase1, phase2, phase3 } = req.body;
    
    if (!date_releve || phase1 === undefined || phase2 === undefined || phase3 === undefined) {
      return res.status(400).json({ message: 'Date et toutes les phases sont requises.' });
    }
    
    const result = await db.query(
      'INSERT INTO consommation_electricite (date_releve, phase1, phase2, phase3) VALUES ($1, $2, $3, $4) RETURNING *',
      [date_releve, parseFloat(phase1), parseFloat(phase2), parseFloat(phase3)]
    );
    
    res.status(201).json(result.rows[0]);
  } catch (err) {
    console.error('Erreur addElectricityConsumption:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const updateElectricityConsumption = async (req, res) => {
  try {
    const { id } = req.params;
    const { date_releve, phase1, phase2, phase3 } = req.body;
    
    const result = await db.query(
      'UPDATE consommation_electricite SET date_releve = $1, phase1 = $2, phase2 = $3, phase3 = $4 WHERE id = $5 RETURNING *',
      [date_releve, parseFloat(phase1), parseFloat(phase2), parseFloat(phase3), id]
    );
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json(result.rows[0]);
  } catch (err) {
    console.error('Erreur updateElectricityConsumption:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const deleteElectricityConsumption = async (req, res) => {
  try {
    const { id } = req.params;
    
    const result = await db.query('DELETE FROM consommation_electricite WHERE id = $1 RETURNING *', [id]);
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json({ message: 'Enregistrement supprimé avec succès.' });
  } catch (err) {
    console.error('Erreur deleteElectricityConsumption:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── CRUD Operations for Photovoltaic Production ────────────────────
const addPhotovoltaicProduction = async (req, res) => {
  try {
    const { date, production_journaliere_kwh, puissance_installee_kwp } = req.body;
    
    if (!date || production_journaliere_kwh === undefined || puissance_installee_kwp === undefined) {
      return res.status(400).json({ message: 'Date, production et puissance installée sont requises.' });
    }
    
    // Extract month from date
    const dateObj = new Date(date);
    const mois = (dateObj.getMonth() + 1).toString();
    
    const result = await db.query(
      'INSERT INTO production_photovoltaique (date, mois, production_journaliere_kwh, puissance_installee_kwp) VALUES ($1, $2, $3, $4) RETURNING *',
      [date, mois, parseFloat(production_journaliere_kwh), parseFloat(puissance_installee_kwp)]
    );
    
    res.status(201).json(result.rows[0]);
  } catch (err) {
    console.error('Erreur addPhotovoltaicProduction:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const updatePhotovoltaicProduction = async (req, res) => {
  try {
    const { id } = req.params;
    const { date, production_journaliere_kwh, puissance_installee_kwp } = req.body;
    
    const result = await db.query(
      'UPDATE production_photovoltaique SET date = $1, production_journaliere_kwh = $2, puissance_installee_kwp = $3 WHERE id = $4 RETURNING *',
      [date, parseFloat(production_journaliere_kwh), parseFloat(puissance_installee_kwp), id]
    );
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json(result.rows[0]);
  } catch (err) {
    console.error('Erreur updatePhotovoltaicProduction:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const deletePhotovoltaicProduction = async (req, res) => {
  try {
    const { id } = req.params;
    
    const result = await db.query('DELETE FROM production_photovoltaique WHERE id = $1 RETURNING *', [id]);
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json({ message: 'Enregistrement supprimé avec succès.' });
  } catch (err) {
    console.error('Erreur deletePhotovoltaicProduction:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

// ── CRUD Operations for Interventions ─────────────────────────────
const addIntervention = async (req, res) => {
  try {
    const { date_intervention, type_intervention, description, technicien, statut, cout } = req.body;
    
    if (!date_intervention || !type_intervention || !technicien || !statut) {
      return res.status(400).json({ message: 'Date, type, technicien et statut sont requis.' });
    }
    
    const result = await db.query(
      'INSERT INTO interventions (date_intervention, type_intervention, description, technicien, statut, cout) VALUES ($1, $2, $3, $4, $5, $6) RETURNING *',
      [date_intervention, type_intervention, description, technicien, statut, parseFloat(cout || 0)]
    );
    
    res.status(201).json(result.rows[0]);
  } catch (err) {
    console.error('Erreur addIntervention:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const updateIntervention = async (req, res) => {
  try {
    const { id } = req.params;
    const { date_intervention, type_intervention, description, technicien, statut, cout } = req.body;
    
    const result = await db.query(
      'UPDATE interventions SET date_intervention = $1, type_intervention = $2, description = $3, technicien = $4, statut = $5, cout = $6 WHERE id = $7 RETURNING *',
      [date_intervention, type_intervention, description, technicien, statut, parseFloat(cout || 0), id]
    );
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json(result.rows[0]);
  } catch (err) {
    console.error('Erreur updateIntervention:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const deleteIntervention = async (req, res) => {
  try {
    const { id } = req.params;
    
    const result = await db.query('DELETE FROM interventions WHERE id = $1 RETURNING *', [id]);
    
    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'Enregistrement non trouvé.' });
    }
    
    res.json({ message: 'Enregistrement supprimé avec succès.' });
  } catch (err) {
    console.error('Erreur deleteIntervention:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

module.exports = {
  // Water
  getWaterConsumption,
  getWaterConsumptionStats,
  addWaterConsumption,
  updateWaterConsumption,
  deleteWaterConsumption,
  
  // Electricity
  getElectricityConsumption,
  getElectricityConsumptionStats,
  addElectricityConsumption,
  updateElectricityConsumption,
  deleteElectricityConsumption,
  
  // Photovoltaic
  getPhotovoltaicProduction,
  getPhotovoltaicProductionStats,
  addPhotovoltaicProduction,
  updatePhotovoltaicProduction,
  deletePhotovoltaicProduction,
  
  // Interventions
  getInterventions,
  getInterventionsStats,
  addIntervention,
  updateIntervention,
  deleteIntervention
};
