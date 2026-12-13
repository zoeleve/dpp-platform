import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Database, Globe, Search } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { findPublicDPP } from '../services/api';

// The front door for people without an account: find one product's passport.
// There is deliberately no list to browse.
function Home() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const [code, setCode] = useState('');
  const [error, setError] = useState('');

  const search = async (e) => {
    e.preventDefault();
    setError('');
    // A pasted passport link opens directly
    const token = code.match(/\/p\/([\w-]+)/)?.[1];
    if (token) {
      navigate(`/p/${token}`);
      return;
    }
    try {
      const response = await findPublicDPP(code.trim());
      navigate(`/p/${response.data.token}`);
    } catch (err) {
      setError(t(err.response?.status === 404 ? 'lookup_not_found' : 'lookup_error'));
    }
  };

  return (
    <main className="public-page home">
      <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
        <button onClick={() => i18n.changeLanguage(i18n.language === 'en' ? 'el' : 'en')} className="btn-secondary">
          <Globe size={16} /> {i18n.language === 'en' ? 'Ελληνικά' : 'English'}
        </button>
        <Link to="/login" className="btn-secondary">{t('login')}</Link>
      </div>

      <div className="home-head">
        <Database size={48} />
        <h1>{t('digital_passport')}</h1>
        <p>{t('lookup_explain')}</p>
      </div>

      <form onSubmit={search} className="card home-search">
        <label htmlFor="code" className="form-label">{t('lookup_label')}</label>
        <div>
          <input id="code" type="text" value={code} onChange={e => setCode(e.target.value)} required minLength={3} maxLength={200} />
          <button type="submit" className="btn-primary"><Search size={16} /> {t('lookup_button')}</button>
        </div>
        {error && <p className="page-error" role="alert">{error}</p>}
      </form>
    </main>
  );
}

export default Home;
