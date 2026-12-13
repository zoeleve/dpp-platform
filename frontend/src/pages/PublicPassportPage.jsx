import { useState, useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Globe, LogIn } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { getPublicDPP, publicDocumentUrl } from '../services/api';
import DocumentList from '../components/DocumentList';
import PassportDetails from '../components/PassportDetails';
import EventList from '../components/EventList';
import TraceabilityView from '../components/TraceabilityView';

const hrefFor = (part) => part.token && `/p/${part.token}`;

// What someone sees after scanning the QR code. No login, no app navigation.
function PublicPassportPage() {
  const { token } = useParams();
  const { t, i18n } = useTranslation();
  const [dpp, setDpp] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (navigator.language?.startsWith('el')) i18n.changeLanguage('el');
  }, [i18n]);

  // Following a part opens another passport in this same component
  useEffect(() => {
    let outdated = false;
    setDpp(null);
    setError(false);
    getPublicDPP(token)
      .then(response => !outdated && setDpp(response.data))
      .catch(() => !outdated && setError(true));
    return () => { outdated = true; };
  }, [token]);

  return (
    <main className="public-page">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
        <span style={{ fontWeight: '600', color: 'var(--text-secondary)' }}>{t('digital_passport')}</span>
        <button onClick={() => i18n.changeLanguage(i18n.language === 'en' ? 'el' : 'en')} className="btn-secondary">
          <Globe size={16} /> {i18n.language === 'en' ? 'Ελληνικά' : 'English'}
        </button>
      </div>

      {error && <p className="page-error">{t('public_unavailable')}</p>}
      {!error && !dpp && <div className="loader-container"><div className="modern-spinner"></div></div>}
      {dpp && (
        <>
          <h1 style={{ margin: '16px 0 20px', fontSize: '1.8rem', wordBreak: 'break-word' }}>{dpp.title}</h1>
          <div className="notice" style={{ marginBottom: '16px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: '12px' }}>
            <span>{t('more_details')}</span>
            <Link to={localStorage.getItem('token') ? `/open/${token}` : `/login?next=/open/${token}`} className="btn-primary">
              <LogIn size={16} /> {t(localStorage.getItem('token') ? 'open_in_app' : 'login_for_more')}
            </Link>
          </div>
          <PassportDetails dpp={dpp} productId={dpp.product_id} />
          {dpp.documents.length > 0 && (
            <>
              <h3 style={{ marginTop: '32px' }}>{t('tab_documents')}</h3>
              <DocumentList documents={dpp.documents} hrefFor={doc => publicDocumentUrl(token, doc.id)} />
            </>
          )}
          <div style={{ marginTop: '32px' }}>
            <TraceabilityView title={dpp.title} components={dpp.components} events={dpp.events} hrefFor={hrefFor} />
          </div>
          <h3 style={{ marginTop: '32px' }}>{t('lifecycle')}</h3>
          <EventList events={dpp.events} />
        </>
      )}
    </main>
  );
}

export default PublicPassportPage;
