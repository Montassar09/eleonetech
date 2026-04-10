// ============================================================
// PAGE MES ÉQUIPEMENTS (TECHNICIEN)
// Simple view for techniciens
// ============================================================
import React, { useState, useEffect } from 'react';
import { equipementsAPI } from '../../api';

const MesEquipementsPage = () => {
  const [equipements, setEquipements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [erreur, setErreur] = useState('');
  const [selectedEquipement, setSelectedEquipement] = useState(null);

  // Charger les équipements
  const chargerEquipements = async () => {
    try {
      setLoading(true);
      const response = await equipementsAPI.getAll();
      setEquipements(response.data);
      setErreur('');
    } catch (err) {
      setErreur('Erreur lors du chargement des équipements.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    chargerEquipements();
  }, []);

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Mes Équipements</h1>
        <p className="text-gray-600 mt-1">Consultez la liste des équipements disponibles</p>
      </div>

      {erreur && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700">
          {erreur}
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-900"></div>
        </div>
      ) : (
        <>
          {/* Vue en grille */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-8">
            {equipements.map((equipement) => (
              <div
                key={equipement.id}
                className="bg-white p-6 rounded-lg shadow hover:shadow-md transition-shadow cursor-pointer border border-gray-200"
                onClick={() => setSelectedEquipement(equipement)}
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="p-3 bg-blue-100 rounded-lg">
                    <span className="text-2xl">⚙️</span>
                  </div>
                  <span className="text-xs text-gray-500">#{equipement.id}</span>
                </div>
                
                <h3 className="font-semibold text-gray-800 mb-2">{equipement.nom}</h3>
                
                <div className="space-y-1 text-sm text-gray-600">
                  <div className="flex justify-between">
                    <span>ID:</span>
                    <span>#{equipement.id}</span>
                  </div>
                </div>
                
                <div className="mt-4 pt-4 border-t border-gray-100">
                  <button className="text-blue-600 hover:text-blue-800 text-sm font-medium">
                    Voir les détails →
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Modal de détails */}
          {selectedEquipement && (
            <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
              <div className="bg-white rounded-lg p-6 w-full max-w-md">
                <div className="flex justify-between items-start mb-4">
                  <h2 className="text-xl font-bold text-gray-800">
                    Détails de l'équipement
                  </h2>
                  <button
                    onClick={() => setSelectedEquipement(null)}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    ✕
                  </button>
                </div>
                
                <div className="space-y-3">
                  <div>
                    <label className="text-sm font-medium text-gray-500">ID</label>
                    <p className="text-gray-900">#{selectedEquipement.id}</p>
                  </div>
                  
                  <div>
                    <label className="text-sm font-medium text-gray-500">Nom</label>
                    <p className="text-gray-900">{selectedEquipement.nom}</p>
                  </div>
                </div>
                
                <div className="mt-6 flex justify-end">
                  <button
                    onClick={() => setSelectedEquipement(null)}
                    className="px-4 py-2 bg-blue-900 text-white rounded-lg hover:bg-blue-800"
                  >
                    Fermer
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Statistiques simples */}
          <div className="bg-white p-6 rounded-lg shadow">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">Statistiques</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="flex items-center">
                <div className="p-2 bg-blue-100 rounded-lg mr-3">
                  <span>⚙️</span>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total équipements</p>
                  <p className="text-xl font-bold text-gray-900">{equipements.length}</p>
                </div>
              </div>
              
              <div className="flex items-center">
                <div className="p-2 bg-green-100 rounded-lg mr-3">
                  <span>📅</span>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Ajoutés récemment</p>
                  <p className="text-xl font-bold text-gray-900">-</p>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default MesEquipementsPage;
