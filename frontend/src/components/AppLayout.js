// ============================================================
// APP LAYOUT - Sidebar + contenu principal
// ============================================================
import React from 'react';
import { NavLink, useNavigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const MENUS = {
  Administrateur: [
    { path: '/admin/utilisateurs', label: 'Utilisateurs',    icon: '👥' },
    { path: '/admin/equipements',  label: 'Equipements',     icon: '⚙️'  },
    { path: '/admin/monitoring',   label: 'Monitoring',      icon: '📊'  },
    { path: '/admin/audit',        label: "Journal d'audit", icon: '📋' },
  ],
  Responsable: [
    { path: '/responsable/dashboard',     label: 'Tableau de bord', icon: '📊' },
    { path: '/responsable/equipements',   label: 'Equipements',     icon: '⚙️'  },
    { path: '/responsable/interventions', label: 'Interventions',   icon: '🔧' },
    { path: '/responsable/kpis',          label: 'KPIs',            icon: '📈' },
    { path: '/responsable/energie',       label: 'Energie',         icon: '⚡' },
  ],
  Technicien: [
    { path: '/technicien/dashboard',      label: 'Mon tableau de bord', icon: '📊' },
    { path: '/technicien/equipements',    label: 'Mes equipements',      icon: '⚙️'  },
    { path: '/technicien/monitoring',     label: 'Monitoring',           icon: '📊'  },
    { path: '/technicien/seuils',         label: 'Seuils et Alertes', icon: '⚠️' },
    { path: '/technicien/interventions',  label: 'Mes interventions',   icon: '🔧' },
    { path: '/technicien/verifications',  label: 'Verifications',       icon: '✅' },
    { path: '/technicien/energie',        label: 'Releves energie',     icon: '⚡' },
  ],
  Lecteur: [
    { path: '/lecteur/dashboard', label: 'Tableau de bord', icon: '📊' },
  ],
};

const ROLE_COLORS = {
  Administrateur: 'bg-red-100 text-red-800',
  Responsable:    'bg-blue-100 text-blue-800',
  Technicien:     'bg-green-100 text-green-800',
  Lecteur:        'bg-gray-100 text-gray-700',
};

const AppLayout = () => {
  const { user, logout } = useAuth();
  const navigate          = useNavigate();
  const menuItems         = MENUS[user?.role] || [];

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="flex h-screen bg-gray-100 overflow-hidden">

      {/* Sidebar */}
      <aside className="w-64 bg-blue-950 text-white flex flex-col flex-shrink-0">

        {/* Logo */}
        <div className="px-6 py-5 border-b border-blue-900">
          <h1 className="text-xl font-bold tracking-wide">ELEONETECH</h1>
          <p className="text-blue-300 text-xs mt-0.5">Maintenance Batiment & Infrastructure</p>
        </div>

        {/* Navigation */}
        <nav className="flex-1 py-4 px-3 space-y-1 overflow-y-auto">
          {menuItems.map((item) => (
            <NavLink key={item.path} to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  isActive
                    ? 'bg-blue-700 text-white'
                    : 'text-blue-200 hover:bg-blue-900 hover:text-white'
                }`
              }>
              <span className="text-base">{item.icon}</span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        {/* Infos utilisateur + deconnexion */}
        <div className="border-t border-blue-900 p-4">
          <div className="flex items-center gap-3 mb-3">
            <div className="w-10 h-10 rounded-full bg-blue-700 flex items-center justify-center font-bold text-sm flex-shrink-0">
              {user?.prenom?.[0]}{user?.nom?.[0]}
            </div>
            <div className="overflow-hidden">
              <p className="text-white text-sm font-medium truncate">{user?.prenom} {user?.nom}</p>
              <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${ROLE_COLORS[user?.role]}`}>
                {user?.role}
              </span>
            </div>
          </div>
          <button onClick={handleLogout}
            className="w-full flex items-center gap-2 px-3 py-2 text-blue-200 hover:bg-blue-900 rounded-lg text-sm transition">
            🚪 <span>Deconnexion</span>
          </button>
        </div>
      </aside>

      {/* Contenu principal */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>
    </div>
  );
};

export default AppLayout;
