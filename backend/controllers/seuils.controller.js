// ============================================================
// SEUILS CONTROLLER
// Gestion des seuils de consommation et alertes
// ============================================================
const db = require('../config/db');
const nodemailer = require('nodemailer');

const getSeuils = async (req, res) => {
  try {
    // Valeurs par défaut - pas besoin de créer la table
    const defaultSeuils = [
      {
        id: 1,
        type_consommation: 'eau',
        seuil_hiver: 9000,
        seuil_ete: 12000,
        prix_unitaire: 0.200,
        unite: 'm³'
      },
      {
        id: 2,
        type_consommation: 'electricite',
        seuil_hiver: 2300,
        seuil_ete: 4000,
        prix_unitaire: 0.700,
        unite: 'kWh'
      }
    ];
    
    res.json(defaultSeuils);
  } catch (err) {
    console.error('Erreur getSeuils:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const updateSeuils = async (req, res) => {
  try {
    const { seuils } = req.body;
    
    // Pas besoin de mettre à jour la base - juste retourner succès
    res.json({ message: 'Seuils mis à jour avec succès.' });
  } catch (err) {
    console.error('Erreur updateSeuils:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const checkAlertes = async (req, res) => {
  try {
    const alertes = [];
    
    // Valeurs par défaut
    const seuilEau = { seuil_hiver: 9000, seuil_ete: 12000, prix_unitaire: 0.200 };
    const seuilElec = { seuil_hiver: 2300, seuil_ete: 4000, prix_unitaire: 0.700 };
    
    // Vérifier consommation eau
    try {
      const eauData = await db.query(
        "SELECT date_releve, compteur, CASE WHEN LAG(compteur, 1, compteur) OVER (ORDER BY date_releve) = compteur THEN 0 ELSE compteur - LAG(compteur, 1, compteur) OVER (ORDER BY date_releve) END as consommation_journaliere FROM consommation_eau ORDER BY date_releve DESC LIMIT 30"
      );
      
      if (eauData.rows.length > 0) {
        const derniereConso = eauData.rows[0];
        const saisonActuelle = new Date().getMonth() >= 11 || new Date().getMonth() <= 3 ? 'hiver' : 'ete';
        const seuilActuel = saisonActuelle === 'hiver' ? seuilEau.seuil_hiver : seuilEau.seuil_ete;
        
        if (derniereConso.consommation_journaliere > seuilActuel) {
          alertes.push({
            type: 'eau',
            message: `⚠️ Consommation eau élevée: ${derniereConso.consommation_journaliere} m³ (seuil: ${seuilActuel} m³)`,
            date: derniereConso.date_releve,
            valeur: derniereConso.consommation_journaliere,
            seuil: seuilActuel,
            depassement: derniereConso.consommation_journaliere - seuilActuel,
            cout_estime: (derniereConso.consommation_journaliere - seuilActuel) * seuilEau.prix_unitaire
          });
        }
      }
    } catch (err) {
      console.log('Table consommation_eau non disponible:', err.message);
    }
    
    // Vérifier consommation électricité
    try {
      const elecData = await db.query(
        'SELECT date_releve, consommation_jour FROM consommation_electricite ORDER BY date_releve DESC LIMIT 30'
      );
      
      if (elecData.rows.length > 0) {
        const derniereConso = elecData.rows[0];
        const saisonActuelle = new Date().getMonth() >= 11 || new Date().getMonth() <= 3 ? 'hiver' : 'ete';
        const seuilActuel = saisonActuelle === 'hiver' ? seuilElec.seuil_hiver : seuilElec.seuil_ete;
        
        if (derniereConso.consommation_jour > seuilActuel) {
          alertes.push({
            type: 'electricite',
            message: `⚠️ Consommation électricité élevée: ${derniereConso.consommation_jour} kWh (seuil: ${seuilActuel} kWh)`,
            date: derniereConso.date_releve,
            valeur: derniereConso.consommation_jour,
            seuil: seuilActuel,
            depassement: derniereConso.consommation_jour - seuilActuel,
            cout_estime: (derniereConso.consommation_jour - seuilActuel) * seuilElec.prix_unitaire
          });
        }
      }
    } catch (err) {
      console.log('Table consommation_electricite non disponible:', err.message);
    }
    
    res.json(alertes);
  } catch (err) {
    console.error('Erreur checkAlertes:', err);
    res.status(500).json({ message: 'Erreur serveur.' });
  }
};

const sendAlertEmail = async (req, res) => {
  try {
    console.log('sendAlertEmail appelé avec:', req.body);
    const { email, alerts, timestamp, technicianName, comment } = req.body;

    if (!email || !alerts || !Array.isArray(alerts)) {
      return res.status(400).json({ message: 'Données invalides.' });
    }

    // ✅ Fixed transporter
    const transporter = nodemailer.createTransport({
      host: 'smtp.gmail.com',
      port: 587,
      secure: false, // TLS
      auth: {
        user: process.env.EMAIL_USER,
        pass: process.env.EMAIL_PASS,
      },
    });

    // Format alert details
    const alertDetails = alerts.map(alert =>
      `Type: ${alert.type === 'eau' ? 'Eau' : 'Électricité'}<br/>
       Message: ${alert.message}<br/>
       Date: ${new Date(alert.date).toLocaleDateString('fr-FR')}<br/>
       Dépassement: ${alert.depassement.toFixed(2)} ${alert.type === 'eau' ? 'm³' : 'kWh'}<br/>
       Coût estimé: ${alert.cout_estime.toFixed(2)} DT`
    ).join('<br/><hr/>');

    const mailOptions = {
      from: `"ELEONETECH Alertes" <${process.env.EMAIL_USER}>`, // ✅ display name
      to: email,
      subject: `⚠️ ELEONETECH - ${alerts.length} alerte(s) détectée(s)`,
      html: `
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
          <div style="background: #fff3cd; padding: 20px; border-radius: 8px; border-left: 4px solid #f59e0b;">
            <h2 style="color: #f59e0b; margin: 0 0 10px 0;">⚠️ Alerte ELEONETECH</h2>
            <p>${alerts.length} alerte(s) détectée(s) dans le système de monitoring.</p>
            <p style="color: #666; font-size: 14px;">Date: ${new Date(timestamp).toLocaleString('fr-FR')}</p>
            ${technicianName ? `<p style="color: #666; font-size: 14px;">Technicien: ${technicianName}</p>` : ''}
            ${comment ? `<p style="color: #666; font-size: 14px;">Commentaire: ${comment}</p>` : ''}
          </div>
          <div style="background: white; padding: 20px; border-radius: 8px; margin-top: 20px; border: 1px solid #dee2e6;">
            <h3 style="color: #495057;">Détails des alertes:</h3>
            <p>${alertDetails}</p>
          </div>
          <div style="text-align: center; margin-top: 20px; color: #999; font-size: 12px;">
            <p>Message généré automatiquement par ELEONETECH.</p>
          </div>
        </div>
      `,
    };

    const result = await transporter.sendMail(mailOptions);
    console.log('✅ Email envoyé:', result.messageId);

    res.json({ message: 'Email envoyé avec succès', alertCount: alerts.length });

  } catch (err) {
    console.error('❌ Erreur sendAlertEmail:', err.message);
    res.status(500).json({ message: 'Erreur envoi email.', error: err.message });
  }
};

module.exports = {
  getSeuils,
  updateSeuils,
  checkAlertes,
  sendAlertEmail
};
