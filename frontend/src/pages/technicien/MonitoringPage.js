// ============================================================
// MONITORING PAGE - TECHNICIEN
// Gestion complète des données de monitoring avec CRUD
// ============================================================
import React, { useState, useEffect } from 'react';
import { monitoringAPI } from '../../api';

const TechnicienMonitoringPage = () => {
  const [activeTab, setActiveTab] = useState('eau');
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [formData, setFormData] = useState({});

  const tabs = [
    { id: 'eau', label: 'Consommation Eau', icon: '💧' },
    { id: 'electricite', label: 'Consommation Électricité', icon: '⚡' },
    { id: 'photovoltaique', label: 'Production Photovoltaïque', icon: '☀️' },
    { id: 'interventions', label: 'Interventions', icon: '🔧' }
  ];

  useEffect(() => {
    loadData();
  }, [activeTab]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError('');
      let response;
      
      switch (activeTab) {
        case 'eau':
          response = await monitoringAPI.getWaterConsumption();
          break;
        case 'electricite':
          response = await monitoringAPI.getElectricityConsumption();
          break;
        case 'photovoltaique':
          response = await monitoringAPI.getPhotovoltaicProduction();
          break;
        case 'interventions':
          response = await monitoringAPI.getInterventions();
          break;
        default:
          response = { data: [] };
      }
      
      setData(response.data || []);
    } catch (err) {
      setError('Erreur lors du chargement des données');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      setError('');
      
      const submitData = { ...formData };
      
      if (editingItem) {
        // Update
        await updateData(activeTab, editingItem.id, submitData);
      } else {
        // Create
        await createData(activeTab, submitData);
      }
      
      setShowModal(false);
      setEditingItem(null);
      setFormData({});
      loadData();
    } catch (err) {
      setError('Erreur lors de la sauvegarde');
      console.error(err);
    }
  };

  const createData = async (type, data) => {
    switch (type) {
      case 'eau':
        return await monitoringAPI.addWaterConsumption(data);
      case 'electricite':
        return await monitoringAPI.addElectricityConsumption(data);
      case 'photovoltaique':
        return await monitoringAPI.addPhotovoltaicProduction(data);
      case 'interventions':
        return await monitoringAPI.addIntervention(data);
      default:
        throw new Error('Type non supporté');
    }
  };

  const updateData = async (type, id, data) => {
    switch (type) {
      case 'eau':
        return await monitoringAPI.updateWaterConsumption(id, data);
      case 'electricite':
        return await monitoringAPI.updateElectricityConsumption(id, data);
      case 'photovoltaique':
        return await monitoringAPI.updatePhotovoltaicProduction(id, data);
      case 'interventions':
        return await monitoringAPI.updateIntervention(id, data);
      default:
        throw new Error('Type non supporté');
    }
  };

  const deleteData = async (type, id) => {
    if (!window.confirm('Êtes-vous sûr de vouloir supprimer cet enregistrement?')) {
      return;
    }
    
    try {
      setError('');
      
      switch (type) {
        case 'eau':
          await monitoringAPI.deleteWaterConsumption(id);
          break;
        case 'electricite':
          await monitoringAPI.deleteElectricityConsumption(id);
          break;
        case 'photovoltaique':
          await monitoringAPI.deletePhotovoltaicProduction(id);
          break;
        case 'interventions':
          await monitoringAPI.deleteIntervention(id);
          break;
        default:
          throw new Error('Type non supporté');
      }
      
      loadData();
    } catch (err) {
      setError('Erreur lors de la suppression');
      console.error(err);
    }
  };

  const openModal = (item = null) => {
    setEditingItem(item);
    setFormData(item || {});
    setShowModal(true);
  };

  const renderForm = () => {
    switch (activeTab) {
      case 'eau':
        return (
          <>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Date de relevé</label>
              <input
                type="date"
                required
                value={formData.date_releve || ''}
                onChange={(e) => setFormData({...formData, date_releve: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Compteur (m³)</label>
              <input
                type="number"
                step="0.01"
                required
                value={formData.compteur || ''}
                onChange={(e) => setFormData({...formData, compteur: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </>
        );
        
      case 'electricite':
        return (
          <>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Date de relevé</label>
              <input
                type="date"
                required
                value={formData.date_releve || ''}
                onChange={(e) => setFormData({...formData, date_releve: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="grid grid-cols-3 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Phase 1 (kWh)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={formData.phase1 || ''}
                  onChange={(e) => setFormData({...formData, phase1: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Phase 2 (kWh)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={formData.phase2 || ''}
                  onChange={(e) => setFormData({...formData, phase2: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Phase 3 (kWh)</label>
                <input
                  type="number"
                  step="0.01"
                  required
                  value={formData.phase3 || ''}
                  onChange={(e) => setFormData({...formData, phase3: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </>
        );
        
      case 'photovoltaique':
        return (
          <>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Date</label>
              <input
                type="date"
                required
                value={formData.date || ''}
                onChange={(e) => setFormData({...formData, date: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Production journalière (kWh)</label>
              <input
                type="number"
                step="0.01"
                required
                value={formData.production_journaliere_kwh || ''}
                onChange={(e) => setFormData({...formData, production_journaliere_kwh: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </>
        );
        
      case 'interventions':
        return (
          <>
            <div className="grid grid-cols-2 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Date d'intervention</label>
                <input
                  type="date"
                  required
                  value={formData.date_intervention || ''}
                  onChange={(e) => setFormData({...formData, date_intervention: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Type d'intervention</label>
                <input
                  type="text"
                  required
                  value={formData.type_intervention || ''}
                  onChange={(e) => setFormData({...formData, type_intervention: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
              <textarea
                rows="3"
                value={formData.description || ''}
                onChange={(e) => setFormData({...formData, description: e.target.value})}
                className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div className="grid grid-cols-3 gap-4 mb-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Technicien</label>
                <input
                  type="text"
                  required
                  value={formData.technicien || ''}
                  onChange={(e) => setFormData({...formData, technicien: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Statut</label>
                <select
                  required
                  value={formData.statut || ''}
                  onChange={(e) => setFormData({...formData, statut: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Sélectionner...</option>
                  <option value="Planifié">Planifié</option>
                  <option value="En cours">En cours</option>
                  <option value="Terminé">Terminé</option>
                  <option value="Annulé">Annulé</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Coût (dt)</label>
                <input
                  type="number"
                  step="0.01"
                  value={formData.cout || ''}
                  onChange={(e) => setFormData({...formData, cout: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </>
        );
        
      default:
        return null;
    }
  };

  const renderTable = () => {
    const columns = getColumns();
    
    return (
      <div className="overflow-x-auto">
        <table className="min-w-full bg-white border border-gray-200 rounded-lg">
          <thead className="bg-gray-50">
            <tr>
              {columns.map((col, index) => (
                <th key={index} className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  {col.header}
                </th>
              ))}
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {data.map((item, index) => (
              <tr key={index} className="hover:bg-gray-50">
                {columns.map((col, colIndex) => (
                  <td key={colIndex} className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                    {col.accessor(item)}
                  </td>
                ))}
                <td className="px-6 py-4 whitespace-nowrap text-sm font-medium">
                  <button
                    onClick={() => openModal(item)}
                    className="text-blue-600 hover:text-blue-900 mr-3"
                  >
                    Modifier
                  </button>
                  <button
                    onClick={() => deleteData(activeTab, item.id)}
                    className="text-red-600 hover:text-red-900"
                  >
                    Supprimer
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  const getColumns = () => {
    switch (activeTab) {
      case 'eau':
        return [
          { header: 'Date', accessor: (item) => new Date(item.date_releve).toLocaleDateString('fr-FR') },
          { header: 'Compteur (m³)', accessor: (item) => item.compteur },
          { header: 'Consommation Jour', accessor: (item) => `${item.consommation_jour} m³` },
          { header: 'Coût Total (dt)', accessor: (item) => item.cout_total }
        ];
        
      case 'electricite':
        return [
          { header: 'Date', accessor: (item) => new Date(item.date_releve).toLocaleDateString('fr-FR') },
          { header: 'Phase 1', accessor: (item) => `${item.phase1} kWh` },
          { header: 'Phase 2', accessor: (item) => `${item.phase2} kWh` },
          { header: 'Phase 3', accessor: (item) => `${item.phase3} kWh` },
          { header: 'Consommation Jour', accessor: (item) => `${item.consommation_jour} kWh` },
          { header: 'Coût Total (dt)', accessor: (item) => item.cout_total }
        ];
        
      case 'photovoltaique':
        return [
          { header: 'Date', accessor: (item) => new Date(item.date).toLocaleDateString('fr-FR') },
          { header: 'Production (kWh)', accessor: (item) => item.production_journaliere_kwh },
          { header: 'Puissance (kWp)', accessor: (item) => item.puissance_installee_kwp }
        ];
        
      case 'interventions':
        return [
          { header: 'Date', accessor: (item) => new Date(item.date_intervention).toLocaleDateString('fr-FR') },
          { header: 'Type', accessor: (item) => item.type_intervention },
          { header: 'Technicien', accessor: (item) => item.technicien },
          { header: 'Statut', accessor: (item) => item.statut },
          { header: 'Coût', accessor: (item) => item.cout || 0 }
        ];
        
      default:
        return [];
    }
  };

  return (
    <div className="p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-800">Monitoring</h1>
        <p className="text-gray-600 mt-1">Gérez les données de monitoring</p>
      </div>

      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
          {error}
        </div>
      )}

      {/* Tabs */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="-mb-px flex space-x-8">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`py-2 px-1 border-b-2 font-medium text-sm ${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <span className="mr-2">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Actions */}
      <div className="mb-4 flex justify-between items-center">
        <button
          onClick={() => openModal()}
          className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700"
        >
          Ajouter un enregistrement
        </button>
      </div>

      {/* Table */}
      {loading ? (
        <div className="text-center py-8">
          <div className="text-gray-500">Chargement...</div>
        </div>
      ) : data.length === 0 ? (
        <div className="text-center py-8">
          <div className="text-gray-500">Aucune donnée disponible</div>
        </div>
      ) : (
        renderTable()
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md">
            <h2 className="text-lg font-semibold mb-4">
              {editingItem ? 'Modifier' : 'Ajouter'} un enregistrement
            </h2>
            
            <form onSubmit={handleSubmit}>
              {renderForm()}
              
              <div className="flex justify-end space-x-3 mt-6">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50"
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                >
                  {editingItem ? 'Mettre à jour' : 'Ajouter'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default TechnicienMonitoringPage;
