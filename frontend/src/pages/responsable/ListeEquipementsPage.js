// ============================================================
// PAGE LISTE ÉQUIPEMENTS (RESPONSABLE)
// Read-only view for responsables
// ============================================================
import React, { useState, useEffect } from 'react';
import { equipementsAPI } from '../../api';

const ListeEquipementsPage = () => {
  const [equipements, setEquipements] = useState([]);
  const [loading, setLoading] = useState(true);
  const [erreur, setErreur] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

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

  // Filtrer les équipements
  const equipementsFiltres = equipements.filter(equipement =>
    equipement.nom.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="p-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Liste des Équipements</h1>
        <div className="text-sm text-gray-500">
          {equipements.length} équipement(s) trouvé(s)
        </div>
      </div>

      {/* Barre de recherche */}
      <div className="mb-6">
        <input
          type="text"
          placeholder="Rechercher un équipement..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="w-full max-w-md px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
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
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <table className="min-w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  ID
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Nom
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {equipementsFiltres.map((equipement) => (
                <tr key={equipement.id} className="hover:bg-gray-50">
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    #{equipement.id}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                    {equipement.nom}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          
          {equipementsFiltres.length === 0 && (
            <div className="text-center py-8 text-gray-500">
              {searchTerm 
                ? 'Aucun équipement trouvé pour cette recherche'
                : 'Aucun équipement trouvé'
              }
            </div>
          )}
        </div>
      )}

      {/* Cartes statistiques */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-8">
        <div className="bg-white p-6 rounded-lg shadow">
          <div className="flex items-center">
            <div className="p-3 bg-blue-100 rounded-full">
              <span className="text-2xl">⚙️</span>
            </div>
            <div className="ml-4">
              <h3 className="text-lg font-semibold text-gray-800">Total Équipements</h3>
              <p className="text-2xl font-bold text-blue-900">{equipements.length}</p>
            </div>
          </div>
        </div>
        
        <div className="bg-white p-6 rounded-lg shadow">
          <div className="flex items-center">
            <div className="p-3 bg-green-100 rounded-full">
              <span className="text-2xl">📊</span>
            </div>
            <div className="ml-4">
              <h3 className="text-lg font-semibold text-gray-800">Ajoutés récemment</h3>
              <p className="text-2xl font-bold text-green-900">-</p>
            </div>
          </div>
        </div>
        
        <div className="bg-white p-6 rounded-lg shadow">
          <div className="flex items-center">
            <div className="p-3 bg-purple-100 rounded-full">
              <span className="text-2xl">🔧</span>
            </div>
            <div className="ml-4">
              <h3 className="text-lg font-semibold text-gray-800">Disponibles</h3>
              <p className="text-2xl font-bold text-purple-900">{equipements.length}</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ListeEquipementsPage;
