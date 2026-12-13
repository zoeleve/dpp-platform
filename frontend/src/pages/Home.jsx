import { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Database, ScanLine, Search } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { findPublicDPP, getCatalog } from '../services/api';
import { TEMPLATES } from '../config/templates';
import QRScanner from '../components/QRScanner';
import TopBar from '../components/TopBar';

const PAGE = 24;

// The front door, with or without an account: the listed passports, and any other
// published one by its link or exact product ID.
function Home() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [text, setText] = useState('');
  const [catalog, setCatalog] = useState(null);
  const [limit, setLimit] = useState(PAGE);
  const [error, setError] = useState('');
  const [scanning, setScanning] = useState(false);

  // The list follows what is typed, once typing pauses
  useEffect(() => {
    let outdated = false;
    const timer = setTimeout(() => {
      // A product ID can be longer than the list search accepts
      getCatalog({ q: text.trim().slice(0, 100), limit })
        .then(response => !outdated && setCatalog(response.data))
        .catch(() => !outdated && setError(t('lookup_error')));
    }, 250);
    return () => { outdated = true; clearTimeout(timer); };
  }, [text, limit, t]);

  // A passport link or a product ID, typed or read from a code. Only the token is
  // taken from a link, so a code can never send the reader to another site
  const open = async (value) => {
    setError('');
    const token = value.match(/\/p\/([\w-]+)/)?.[1];
    if (token) {
      navigate(`/p/${token}`);
      return;
    }
    try {
      const response = await findPublicDPP(value.trim());
      navigate(`/p/${response.data.token}`);
    } catch (err) {
      // Not an ID: a name, whose matches are already listed below
      if (err.response?.status !== 404) setError(t('lookup_error'));
      else if (!catalog?.items?.length) setError(t('lookup_not_found'));
    }
  };

  const search = (e) => {
    e.preventDefault();
    open(text);
  };

  const scanned = (value) => {
    setScanning(false);
    setText(value);
    open(value);
  };

  const items = catalog?.items || [];

  return (
    <main className="public-page home">
      <TopBar>
        {localStorage.getItem('token') && <Link to="/dashboard" className="btn-secondary">{t('back_to_app')}</Link>}
      </TopBar>

      <div className="home-head">
        <Database size={48} />
        <h1>{t('digital_passport')}</h1>
        <p>{t('lookup_explain')}</p>
      </div>

      <form onSubmit={search} className="card home-search">
        <label htmlFor="code" className="form-label">{t('lookup_label')}</label>
        <div>
          <input id="code" type="text" value={text} onChange={e => { setText(e.target.value); setError(''); setLimit(PAGE); }} required minLength={2} maxLength={200} />
          <button type="submit" className="btn-primary"><Search size={16} /> {t('lookup_button')}</button>
          <button type="button" className="btn-secondary" onClick={() => setScanning(!scanning)}><ScanLine size={16} /> {t('scan_button')}</button>
        </div>
        {error && <p className="page-error" role="alert">{error}</p>}
      </form>

      {scanning && <QRScanner onRead={scanned} onClose={() => setScanning(false)} />}

      {items.length > 0 && (
        <section>
          <h3>{t('catalog_title')}</h3>
          <ul className="catalog">
            {items.map(item => (
              <li key={item.token}>
                <Link to={`/p/${item.token}`} className="card">
                  <strong>{item.title}</strong>
                  {item.manufacturer && <span>{item.manufacturer}</span>}
                  <small>{[TEMPLATES[item.category] && t(`category_${item.category}`), item.product_id].filter(Boolean).join(' · ')}</small>
                </Link>
              </li>
            ))}
          </ul>
          {catalog.total > items.length && limit < 50 && (
            <button type="button" className="btn-secondary" onClick={() => setLimit(50)}>{t('show_more')}</button>
          )}
          {catalog.total > items.length && limit >= 50 && <p className="notice">{t('catalog_narrow', { count: catalog.total - items.length })}</p>}
        </section>
      )}
    </main>
  );
}

export default Home;
