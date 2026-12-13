import { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Globe } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { getPublicDPP } from '../services/api';
import PassportDetails from '../components/PassportDetails';
import EventList from '../components/EventList';

// What someone sees after scanning the QR code. No login, no app navigation.
function PublicPassportPage() {
  const { token } = useParams();
  const { t, i18n } = useTranslation();
  const [dpp, setDpp] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (navigator.language?.startsWith('el')) i18n.changeLanguage('el');
  }, [i18n]);

  useEffect(() => {
    getPublicDPP(token)
      .then(response => setDpp(response.data))
      .catch(() => setError(true));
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
          <PassportDetails dpp={dpp} productId={dpp.product_id} />
          <h3 style={{ marginTop: '32px' }}>{t('lifecycle')}</h3>
          <EventList events={dpp.events} />
        </>
      )}
    </main>
  );
}

export default PublicPassportPage;
