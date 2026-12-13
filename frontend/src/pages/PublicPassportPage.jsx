import { useState, useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { getPublicDPP, publicDocumentUrl } from '../services/api';
import DocumentList from '../components/DocumentList';
import TopBar from '../components/TopBar';
import PassportDetails from '../components/PassportDetails';
import EventList from '../components/EventList';
import TraceabilityView from '../components/TraceabilityView';

const hrefFor = (part) => part.token && `/p/${part.token}`;

// What someone sees after scanning the QR code. No login, no app navigation.
function PublicPassportPage() {
  const { token } = useParams();
  const { t } = useTranslation();
  const [dpp, setDpp] = useState(null);
  const [error, setError] = useState(false);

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
      <TopBar next={`/open/${token}`}>
        <Link to="/lookup" className="public-brand">{t('digital_passport')}</Link>
      </TopBar>

      {error && <p className="page-error">{t('public_unavailable')}</p>}
      {!error && !dpp && <div className="loader-container"><div className="modern-spinner"></div></div>}
      {dpp && (
        <>
          <h1 style={{ margin: '16px 0 20px', fontSize: '1.8rem', wordBreak: 'break-word' }}>{dpp.title}</h1>
          <PassportDetails dpp={dpp} productId={dpp.product_id} />
          {/* The header signs in; here is why one would */}
          <p className="notice" style={{ marginTop: '16px' }}>
            {t('more_details')}{' '}
            <Link to={localStorage.getItem('token') ? `/open/${token}` : `/login?next=/open/${token}`}>
              {t(localStorage.getItem('token') ? 'open_in_app' : 'login_for_more')}
            </Link>
          </p>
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
