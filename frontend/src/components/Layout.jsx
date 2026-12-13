import { useState, useEffect } from 'react';
import { Link, Outlet, useNavigate, useLocation } from 'react-router-dom';
import { Database, LayoutDashboard, Users, FilePlus, Upload, Code, Menu, X, Settings, Search } from 'lucide-react';
import { getCurrentUser, getMe } from '../services/api'; // Updated import
import { useTranslation } from 'react-i18next';
import TopBar from './TopBar';

const Layout = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [isSidebarOpen, setIsSidebarOpen] = useState(window.innerWidth > 768);
  const [isMobile, setIsMobile] = useState(window.innerWidth <= 768);
  const [userDetails, setUserDetails] = useState(null);
  const { t } = useTranslation();
  
  const currentUser = getCurrentUser();
  const isAdmin = currentUser && (currentUser.role === 'admin' || currentUser.role === 'ADMIN');
  const isViewer = currentUser && (currentUser.role === 'viewer' || currentUser.role === 'VIEWER');

  useEffect(() => {
    const handleResize = () => {
      const mobile = window.innerWidth <= 768;
      setIsMobile(mobile);
      if (!mobile) setIsSidebarOpen(true);
      else setIsSidebarOpen(false);
    };

    window.addEventListener('resize', handleResize);
    
    getMe()
      .then(response => {
        setUserDetails(response.data);
      })
      .catch(err => {
        console.error("Failed to fetch user details from /auth/me", err);
      });

    return () => window.removeEventListener('resize', handleResize);
  }, []);

  const isActive = (path) => location.pathname === path;

  const NavItem = ({ path, icon: Icon, label }) => (
    <button
      onClick={() => {
        navigate(path);
        if (isMobile) setIsSidebarOpen(false);
      }}
      style={{
        width: '100%',
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
        padding: '12px 16px',
        backgroundColor: isActive(path) ? 'var(--primary-color)' : 'transparent',
        color: isActive(path) ? 'white' : '#64748b',
        border: 'none',
        borderRadius: '12px',
        cursor: 'pointer',
        textAlign: 'left',
        fontSize: '0.95rem',
        fontWeight: isActive(path) ? '600' : '500',
        marginBottom: '8px',
        transition: 'all 0.2s',
        boxShadow: isActive(path) ? '0 4px 6px -1px rgba(0, 68, 148, 0.4)' : 'none'
      }}
    >
      <Icon size={20} />
      {(isSidebarOpen || isMobile) && <span>{label}</span>}
    </button>
  );

  return (
    <div style={{ display: 'flex', minHeight: '100vh', backgroundColor: '#f8fafc' }}>
      
      {/* Mobile Header */}
      {isMobile && (
        <div style={{ 
          position: 'fixed', top: 0, left: 0, right: 0, height: '60px', 
          backgroundColor: 'white', borderBottom: '1px solid #e2e8f0', 
          display: 'flex', alignItems: 'center', padding: '0 16px', zIndex: 1000,
          justifyContent: 'space-between'
        }}>
           <Link to="/dashboard" className="home-link" style={{ gap: '10px' }}>
              <div style={{ background: 'var(--primary-color)', padding: '6px', borderRadius: '8px' }}>
                <Database size={20} color="white" />
              </div>
              <span style={{ fontWeight: '700', color: '#1e293b' }}>{t('dpp_system')}</span>
           </Link>
           <div className="top-bar">
             <TopBar user={userDetails} />
             <button onClick={() => setIsSidebarOpen(!isSidebarOpen)} aria-label={t('menu')} style={{ background: 'none', border: 'none', padding: 0, color: '#64748b' }}>
               {isSidebarOpen ? <X size={24} /> : <Menu size={24} />}
             </button>
           </div>
        </div>
      )}

      {/* Sidebar Overlay for Mobile */}
      {isMobile && isSidebarOpen && (
        <div 
          onClick={() => setIsSidebarOpen(false)}
          style={{ position: 'fixed', inset: 0, backgroundColor: 'rgba(0,0,0,0.5)', zIndex: 1001 }}
        />
      )}

      {/* Sidebar */}
      <div 
        style={{ 
          width: isSidebarOpen ? '280px' : '88px', 
          backgroundColor: 'white', 
          borderRight: '1px solid #e2e8f0',
          display: 'flex',
          flexDirection: 'column',
          transition: 'transform 0.3s ease-in-out, width 0.3s ease-in-out',
          position: 'fixed',
          height: '100vh',
          zIndex: 1002,
          visibility: isMobile && !isSidebarOpen ? 'hidden' : 'visible',
          boxShadow: '4px 0 24px rgba(0,0,0,0.02)',
          transform: isMobile ? (isSidebarOpen ? 'translateX(0)' : 'translateX(-100%)') : 'none',
          top: 0, left: 0
        }}
      >
        {/* Desktop Logo Area */}
        {!isMobile && (
          <Link to="/dashboard" className="home-link" aria-label={t('dpp_system')} style={{ padding: '32px 24px', gap: '16px' }}>
            <div style={{ 
              background: 'linear-gradient(135deg, var(--primary-color) 0%, var(--primary-hover) 100%)', 
              padding: '10px', 
              borderRadius: '12px',
              boxShadow: '0 4px 6px -1px rgba(0, 68, 148, 0.2)'
            }}>
              <Database size={24} color="white" />
            </div>
            {isSidebarOpen && (
              <h1 style={{ fontSize: '1.4rem', fontWeight: '800', color: '#1e293b', margin: 0, letterSpacing: '-0.025em' }}>{t('dpp_system')}</h1>
            )}
          </Link>
        )}

        {/* Mobile Sidebar Header */}
        {isMobile && (
           <div style={{ padding: '20px', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <span style={{ fontWeight: '800', fontSize: '1.2rem' }}>{t('menu')}</span>
              <button onClick={() => setIsSidebarOpen(false)} style={{ background: 'none', border: 'none', padding: 0 }}>
                <X size={20} />
              </button>
           </div>
        )}

        {/* Navigation */}
        <div style={{ padding: '0 16px', flex: 1, minHeight: 0, overflowY: 'auto' }}>
          <p style={{ 
            fontSize: '0.75rem', 
            fontWeight: '700', 
            color: '#94a3b8', 
            textTransform: 'uppercase', 
            letterSpacing: '0.05em', 
            marginBottom: '16px',
            paddingLeft: '16px',
            display: (isSidebarOpen || isMobile) ? 'block' : 'none'
          }}>
            {t('menu')}
          </p>
          <NavItem path="/dashboard" icon={LayoutDashboard} label={t('dashboard')} />
          
          {!isViewer && (
            <>
              <NavItem path="/create-dpp" icon={FilePlus} label={t('new_dpp')} />
              <NavItem path="/upload-aasx" icon={Upload} label={t('upload_aasx')} />
            </>
          )}
          
          <NavItem path="/sparql" icon={Code} label={t('sparql_query')} />
          <NavItem path="/lookup" icon={Search} label={t('public_search')} />
          
          <div style={{ height: '1px', backgroundColor: '#f1f5f9', margin: '16px 0' }}></div>
          <p style={{ 
            fontSize: '0.75rem', 
            fontWeight: '700', 
            color: '#94a3b8', 
            textTransform: 'uppercase', 
            letterSpacing: '0.05em', 
            marginBottom: '16px',
            paddingLeft: '16px',
            display: (isSidebarOpen || isMobile) ? 'block' : 'none'
          }}>
            {t('account')}
          </p>
          <NavItem path="/profile" icon={Settings} label={t('my_profile')} />

          {isAdmin && (
            <>
              <div style={{ height: '1px', backgroundColor: '#f1f5f9', margin: '16px 0' }}></div>
              <p style={{ 
                fontSize: '0.75rem', 
                fontWeight: '700', 
                color: '#94a3b8', 
                textTransform: 'uppercase', 
                letterSpacing: '0.05em', 
                marginBottom: '16px',
                paddingLeft: '16px',
                display: (isSidebarOpen || isMobile) ? 'block' : 'none'
              }}>
                {t('admin')}
              </p>
              <NavItem path="/users" icon={Users} label={t('user_management')} />
            </>
          )}
        </div>

        {/* Desktop Toggle Button */}
        {!isMobile && (
            <button 
                onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                style={{ 
                    position: 'absolute', 
                    right: '-14px', 
                    top: '42px', 
                    backgroundColor: 'white', 
                    border: '1px solid #e2e8f0', 
                    borderRadius: '50%', 
                    width: '28px', 
                    height: '28px', 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'center',
                    padding: 0,
                    cursor: 'pointer',
                    boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)',
                    color: '#64748b',
                    zIndex: 1001
                }}
            >
                {isSidebarOpen ? <X size={16} /> : <Menu size={16} />}
            </button>
        )}
      </div>

      {/* Main Content Area */}
      <div style={{ 
          flex: 1, 
          marginLeft: isMobile ? '0' : (isSidebarOpen ? '280px' : '88px'), 
          marginTop: isMobile ? '60px' : '0',
          transition: 'margin-left 0.3s cubic-bezier(0.4, 0, 0.2, 1)', 
          minWidth: 0 /* Lets wide content shrink or scroll inside instead of widening the page */
      }}>
        {!isMobile && (
          <header className="app-header">
            <TopBar user={userDetails} />
          </header>
        )}
        <main style={{ padding: isMobile ? '20px' : '32px 40px' }}>
          <Outlet />
        </main>
      </div>
    </div>
  );
};

export default Layout;