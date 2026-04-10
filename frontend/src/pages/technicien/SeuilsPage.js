// ============================================================
// SEUILS PAGE - TECHNICIEN
// Gestion des seuils de consommation et alertes
// ============================================================
import React, { useState, useEffect } from 'react';
import { monitoringAPI } from '../../api';

const SeuilsPage = () => {
  const [seuils, setSeuils] = useState([]);
  const [alertes, setAlertes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [formData, setFormData] = useState({});

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const [seuilsRes, alertesRes] = await Promise.all([
        monitoringAPI.getSeuils(),
        monitoringAPI.checkAlertes()
      ]);
      
      setSeuils(seuilsRes.data);
      setAlertes(alertesRes.data);
      
      // Send email alerts if there are active alerts
      if (alertesRes.data && alertesRes.data.length > 0) {
        console.log('Alertes détectées:', alertesRes.data.length, 'alertes');
        console.log('Envoi email à montassarbenhassine44@gmail.com');
        try {
          await monitoringAPI.sendAlertEmail({
            email: 'montassarbenhassine44@gmail.com',
            alerts: alertesRes.data,
            timestamp: new Date().toISOString(),
            technicianName: 'Technicien Connecté',
            comment: 'Alerte générée automatiquement par le système'
          });
          console.log('Email alerte envoyé avec succès');
        } catch (emailErr) {
          console.error('Erreur envoi email alerte:', emailErr);
          // Don't show error to user, just log it
        }
      } else {
        console.log('Aucune alerte active - pas envoi email');
      }
      
      setLoading(false);
    } catch (err) {
      console.error('Erreur loadData:', err);
      setError('Erreur lors du chargement des données.');
      setLoading(false);
    }
  };

  const handleUpdateSeuils = async () => {
    try {
      await monitoringAPI.updateSeuils(seuils);
      alert('Seuils mis à jour avec succès!');
      setShowModal(false);
    } catch (err) {
      console.error('Erreur updateSeuils:', err);
      setError('Erreur lors de la mise à jour des seuils.');
    }
  };

  const handleChange = (type, field, value) => {
    setSeuils(prev => prev.map(seuil => 
      seuil.type_consommation === type 
        ? { ...seuil, [field]: parseFloat(value) || 0 }
        : seuil
    ));
  };

  const getAlerteColor = (alerte) => {
    if (alerte.depassement > 0) return 'bg-red-50 border-red-200 text-red-700';
    if (alerte.depassement > -50) return 'bg-yellow-50 border-yellow-200 text-yellow-700';
    return 'bg-green-50 border-green-200 text-green-700';
  };

  const getAlerteIcon = (alerte) => {
    if (alerte.depassement > 0) return '⚠️';
    if (alerte.depassement > -50) return '⚡';
    return '✅';
  };

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Seuils et Alertes</h1>
        <p className="text-gray-600 mt-1">Gérez les seuils de consommation et consultez les alertes</p>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          {error}
        </div>
      )}

      {/* Seuils Actuels */}
      <div className="bg-white rounded-lg shadow-md p-6 mb-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg font-semibold text-gray-800">Seuils de Consommation</h2>
          <button
            onClick={() => setShowModal(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 transition-colors"
          >
            Modifier les seuils
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {seuils.map((seuil) => (
            <div key={seuil.type_consommation} className="border border-gray-200 rounded-lg p-4">
              <h3 className="font-semibold text-lg mb-3 capitalize text-gray-800">
                {seuil.type_consommation === 'eau' ? '💧 Eau' : '⚡ Électricité'}
              </h3>
              
              <div className="space-y-2">
                <div className="flex justify-between">
                  <span className="text-gray-600">Seuil Hiver:</span>
                  <span className="font-medium">{seuil.seuil_hiver} {seuil.unite}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Seuil Été:</span>
                  <span className="font-medium">{seuil.seuil_ete} {seuil.unite}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Prix Unitaire:</span>
                  <span className="font-medium">{seuil.prix_unitaire} DT/{seuil.unite}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Alertes Actives */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-4">
          Alertes de Consommation {alertes.length > 0 && `(${alertes.length})`}
        </h2>

        {alertes.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            <div className="text-4xl mb-2">✅</div>
            <p>Aucune alerte active</p>
            <p className="text-sm">Toutes les consommations sont dans les limites normales</p>
          </div>
        ) : (
          <div className="space-y-3">
            {alertes.map((alerte, index) => (
              <div key={index} className={`border rounded-lg p-4 ${getAlerteColor(alerte)}`}>
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center mb-2">
                      <span className="text-xl mr-2">{getAlerteIcon(alerte)}</span>
                      <span className="font-semibold capitalize">
                        {alerte.type === 'eau' ? 'Eau' : 'Électricité'}
                      </span>
                    </div>
                    <p className="text-sm">{alerte.message}</p>
                    <div className="mt-2 text-xs text-gray-600">
                      <div>Date: {new Date(alerte.date).toLocaleDateString('fr-FR')}</div>
                      <div>Dépassement: {alerte.depassement.toFixed(2)} {alerte.type === 'eau' ? 'm³' : 'kWh'}</div>
                      <div>Coût estimé: {alerte.cout_estime.toFixed(2)} DT</div>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Modal de modification des seuils */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h3 className="text-lg font-semibold mb-4">Modifier les Seuils</h3>
            
            {seuils.map((seuil) => (
              <div key={seuil.type_consommation} className="mb-4">
                <h4 className="font-medium mb-2 capitalize">
                  {seuil.type_consommation === 'eau' ? 'Eau' : 'Électricité'}
                </h4>
                <div className="space-y-3">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Seuil Hiver ({seuil.unite})
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      value={seuil.seuil_hiver}
                      onChange={(e) => handleChange(seuil.type_consommation, 'seuil_hiver', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Seuil Été ({seuil.unite})
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      value={seuil.seuil_ete}
                      onChange={(e) => handleChange(seuil.type_consommation, 'seuil_ete', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Prix Unitaire (DT/{seuil.unite})
                    </label>
                    <input
                      type="number"
                      step="0.01"
                      value={seuil.prix_unitaire}
                      onChange={(e) => handleChange(seuil.type_consommation, 'prix_unitaire', e.target.value)}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                    />
                  </div>
                </div>
              </div>
            ))}

            <div className="flex justify-end space-x-3 mt-6">
              <button
                onClick={() => setShowModal(false)}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Annuler
              </button>
              <button
                onClick={handleUpdateSeuils}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
              >
                Enregistrer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default SeuilsPage;
