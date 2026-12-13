import { useState, useEffect, useRef } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ChevronDown, Globe, LogIn, LogOut, User } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getCurrentUser } from '../services/api';

// The account: an avatar that opens a menu with who is signed in, profile and sign out
function AccountMenu({ user, onSignOut }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  const { pathname } = useLocation();

  useEffect(() => setOpen(false), [pathname]);

  useEffect(() => {
    if (!open) return;
    const outside = (e) => !box.current.contains(e.target) && setOpen(false);
    const escape = (e) => e.key === 'Escape' && setOpen(false);
    document.addEventListener('mousedown', outside);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('mousedown', outside);
      document.removeEventListener('keydown', escape);
    };
  }, [open]);

  const name = user?.full_name || user?.username || user?.sub || '';
  const roles = [user?.role, user?.subrole || user?.sub_role].filter(Boolean).join(' · ').toLowerCase();

  return (
    <div className="account" ref={box}>
      <button type="button" className="account-button" onClick={() => setOpen(!open)} aria-haspopup="menu" aria-expanded={open} aria-label={t('account_menu', { name })}>
        <span className="avatar">{name ? name[0].toUpperCase() : <User size={16} />}</span>
        <span className="account-name">{name}</span>
        <ChevronDown size={14} />
      </button>
      {open && (
        <div className="account-menu card" role="menu">
          <div className="account-who">
            <strong>{name}</strong>
            <span>{roles}</span>
          </div>
          <Link to="/profile" role="menuitem"><User size={16} /> {t('my_profile')}</Link>
          <button type="button" role="menuitem" onClick={onSignOut}><LogOut size={16} /> {t('logout')}</button>
        </div>
      )}
    </div>
  );
}

// Top right of every page: language, and either "sign in" or the account menu
function TopBar({ children, user, next }) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const [, setSignedOut] = useState(false);
  const signedIn = !!localStorage.getItem('token');
  const english = i18n.language === 'en';

  const signOut = () => {
    localStorage.removeItem('token');
    setSignedOut(true);
    toast.success(t('signed_out'));
    navigate('/');
  };

  return (
    <div className="top-bar">
      {children}
      <button type="button" onClick={() => i18n.changeLanguage(english ? 'el' : 'en')} className="btn-secondary"
        title={english ? 'Ελληνικά' : 'English'} aria-label={english ? 'Ελληνικά' : 'English'}>
        <Globe size={16} /> {english ? 'ΕΛ' : 'EN'}
      </button>
      {signedIn ? (
        <AccountMenu user={user || getCurrentUser()} onSignOut={signOut} />
      ) : (
        <Link to={next ? `/login?next=${next}` : '/login'} className="btn-primary">
          <LogIn size={16} /> {t('sign_in')}
        </Link>
      )}
    </div>
  );
}

export default TopBar;
