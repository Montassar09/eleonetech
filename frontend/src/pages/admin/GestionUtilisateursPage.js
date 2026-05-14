// ============================================================
// PAGE GESTION UTILISATEURS (Administrateur)
// ============================================================
import React, { useState, useEffect } from 'react';
import { usersAPI } from '../../api';

const ROLES = ['Administrateur', 'Responsable', 'Technicien', 'Lecteur'];

const ROLE_COLORS = {
  Administrateur: 'bg-red-100 text-red-800',
  Responsable:    'bg-blue-100 text-blue-800',
  Technicien:     'bg-green-100 text-green-800',
  Lecteur:        'bg-gray-100 text-gray-700',
};

const initForm = { nom: '', prenom: '', email: '', mot_de_passe: '', role: 'Technicien' };

const GestionUtilisateursPage = () => {
  const [users, setUsers]       = useState([]);
  const [loading, setLoading]   = useState(true);
  const [modal, setModal]       = useState(false);
  const [editUser, setEditUser] = useState(null);
  const [form, setForm]         = useState(initForm);
  const [erreur, setErreur]     = useState('');
  const [formLoading, setFormLoading] = useState(false);
  const [search, setSearch]     = useState('');
  const [filterRole, setFilterRole] = useState('');

  const chargerUsers = async () => {
    try {
      const res = await usersAPI.getAll();
      setUsers(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { chargerUsers(); }, []);

  const ouvrirCreer = () => {
    setEditUser(null);
    setForm(initForm);
    setErreur('');
    setModal(true);
  };

  const ouvrirModifier = (user) => {
    setEditUser(user);
    setForm({ nom: user.nom, prenom: user.prenom, email: user.email, mot_de_passe: '', role: user.role });
    setErreur('');
    setModal(true);
  };

  const sauvegarder = async (e) => {
    e.preventDefault();
    setErreur('');
    setFormLoading(true);
    try {
      if (editUser) {
        const data = { ...form };
        if (!data.mot_de_passe) delete data.mot_de_passe;
        await usersAPI.update(editUser.id, data);
      } else {
        await usersAPI.create(form);
      }
      setModal(false);
      chargerUsers();
    } catch (err) {
      setErreur(err.response?.data?.message || 'Erreur lors de la sauvegarde.');
    } finally {
      setFormLoading(false);
    }
  };

  const desactiver = async (user) => {
    if (!window.confirm(`Desactiver le compte de ${user.prenom} ${user.nom} ?`)) return;
    try {
      await usersAPI.desactiver(user.id);
      chargerUsers();
    } catch (err) {
      alert(err.response?.data?.message || 'Erreur.');
    }
  };

  const forcerDeconnexion = async (user) => {
    if (!window.confirm(`Forcer la deconnexion de ${user.prenom} ${user.nom} ?`)) return;
    try {
      await usersAPI.forcerDeconnexion(user.id);
      alert('Utilisateur deconnecte de force.');
    } catch (err) {
      alert(err.response?.data?.message || 'Erreur.');
    }
  };

  // Filtrer les utilisateurs
  const filtres = users.filter((u) => {
    const q = search.toLowerCase();
    const matchSearch = !q || `${u.nom} ${u.prenom} ${u.email}`.toLowerCase().includes(q);
    const matchRole   = !filterRole || u.role === filterRole;
    return matchSearch && matchRole;
  });

  return (
    <div className="p-6">

      {/* En-tete */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Gestion des Utilisateurs</h1>
          <p className="text-gray-500 text-sm mt-1">{users.length} compte(s) enregistre(s)</p>
        </div>
        <button onClick={ouvrirCreer}
          className="flex items-center gap-2 px-4 py-2 bg-blue-900 text-white rounded-lg hover:bg-blue-800 transition font-medium">
          + Nouvel utilisateur
        </button>
      </div>

      {/* Filtres */}
      <div className="flex gap-3 mb-5 flex-wrap">
        <input type="text" placeholder="🔍 Rechercher nom, email..."
          value={search} onChange={(e) => setSearch(e.target.value)}
          className="px-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 w-64"/>
        <select value={filterRole} onChange={(e) => setFilterRole(e.target.value)}
          className="px-4 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
          <option value="">Tous les roles</option>
          {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
      </div>

      {/* Tableau */}
      <div className="bg-white rounded-xl shadow border border-gray-100 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center py-16">
            <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-900"></div>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-gray-50 text-gray-600 text-xs uppercase">
              <tr>
                <th className="px-5 py-3 text-left">Utilisateur</th>
                <th className="px-5 py-3 text-left">Email</th>
                <th className="px-5 py-3 text-left">Role</th>
                <th className="px-5 py-3 text-left">Statut</th>
                <th className="px-5 py-3 text-left">Cree le</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {filtres.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-gray-400">
                    Aucun utilisateur trouve.
                  </td>
                </tr>
              ) : filtres.map((u) => (
                <tr key={u.id} className="hover:bg-gray-50 transition">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <div className="w-9 h-9 rounded-full bg-blue-900 text-white flex items-center justify-center font-bold text-sm">
                        {u.prenom?.[0]}{u.nom?.[0]}
                      </div>
                      <span className="font-medium text-gray-900">{u.prenom} {u.nom}</span>
                    </div>
                  </td>
                  <td className="px-5 py-3 text-gray-500">{u.email}</td>
                  <td className="px-5 py-3">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${ROLE_COLORS[u.role]}`}>
                      {u.role}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                      u.est_actif ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
                    }`}>
                      {u.est_actif ? '✅ Actif' : '❌ Desactive'}
                    </span>
                  </td>
                  <td className="px-5 py-3 text-gray-500 text-xs">
                    {u.date_creation ? new Date(u.date_creation).toLocaleDateString('fr-FR') : '—'}
                  </td>
                  <td className="px-5 py-3 text-right">
                    <div className="flex items-center justify-end gap-1">
                      <button onClick={() => ouvrirModifier(u)}
                        className="px-3 py-1 bg-blue-100 text-blue-800 rounded text-xs hover:bg-blue-200 transition">
                        ✏️ Modifier
                      </button>
                      {u.est_actif && (
                        <button onClick={() => desactiver(u)}
                          className="px-3 py-1 bg-orange-100 text-orange-800 rounded text-xs hover:bg-orange-200 transition">
                          🚫 Desactiver
                        </button>
                      )}
                      <button onClick={() => forcerDeconnexion(u)}
                        className="px-3 py-1 bg-red-100 text-red-800 rounded text-xs hover:bg-red-200 transition">
                        🔌 Deconnecter
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Modal Creer / Modifier */}
      {modal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md">

            <div className="flex items-center justify-between px-6 py-4 border-b">
              <h2 className="text-lg font-bold text-gray-900">
                {editUser ? 'Modifier utilisateur' : 'Creer un utilisateur'}
              </h2>
              <button onClick={() => setModal(false)}
                className="text-gray-400 hover:text-gray-600 text-2xl leading-none">×</button>
            </div>

            <form onSubmit={sauvegarder} className="px-6 py-5 space-y-4">
              {erreur && (
                <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
                  ⚠️ {erreur}
                </div>
              )}

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Prenom *</label>
                  <input type="text" value={form.prenom}
                    onChange={(e) => setForm({...form, prenom: e.target.value})}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Nom *</label>
                  <input type="text" value={form.nom}
                    onChange={(e) => setForm({...form, nom: e.target.value})}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Email *</label>
                <input type="email" value={form.email}
                  onChange={(e) => setForm({...form, email: e.target.value})}
                  required
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  {editUser ? 'Mot de passe (vide = inchange)' : 'Mot de passe *'}
                </label>
                <input type="password" value={form.mot_de_passe}
                  onChange={(e) => setForm({...form, mot_de_passe: e.target.value})}
                  required={!editUser}
                  placeholder="Minimum 8 caracteres"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"/>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Role *</label>
                <select value={form.role}
                  onChange={(e) => setForm({...form, role: e.target.value})}
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
                </select>
              </div>

              <div className="flex gap-3 pt-2">
                <button type="button" onClick={() => setModal(false)}
                  className="flex-1 py-2.5 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 text-sm transition">
                  Annuler
                </button>
                <button type="submit" disabled={formLoading}
                  className="flex-1 py-2.5 bg-blue-900 text-white rounded-lg hover:bg-blue-800 text-sm font-medium disabled:opacity-60 flex items-center justify-center gap-2">
                  {formLoading ? (
                    <><div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>Enregistrement...</>
                  ) : editUser ? '💾 Modifier' : '✅ Creer'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default GestionUtilisateursPage;
