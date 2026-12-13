import { useState, useEffect } from 'react';
import { X, Copy, FileDown } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getPublicLink } from '../services/api';

function PublicLinkModal({ dpp, onClose }) {
  const { t } = useTranslation();
  const [link, setLink] = useState(null);

  useEffect(() => {
    getPublicLink(dpp.id)
      .then(response => setLink(response.data))
      .catch(() => toast.error(t('public_link_error')));
  }, [dpp.id, t]);

  const copy = () => navigator.clipboard.writeText(link.url)
    .then(() => toast.success(t('copied')))
    .catch(() => toast.error(t('copy_failed')));

  const qr = link?.token && `/dpp/public/${link.token}/qr.svg`;

  const body = () => {
    if (!link) return <div className="loader-container"><div className="modern-spinner"></div></div>;
    if (!dpp.is_published || !link.token) return <p>{t('public_link_needs_publish')}</p>;
    return (
      <>
        <p>{t('public_link_explain')}</p>
        <img src={qr} alt="QR" className="qr-image" />
        <a href={link.url} target="_blank" rel="noopener noreferrer" style={{ wordBreak: 'break-all' }}>{link.url}</a>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', justifyContent: 'center' }}>
          <button onClick={copy} className="btn-secondary"><Copy size={16} /> {t('copy_link')}</button>
          <a href={qr} download={`dpp_${dpp.id}_qr.svg`} className="btn-primary"><FileDown size={16} /> {t('download_qr')}</a>
        </div>
      </>
    );
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-box" onClick={e => e.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
          <h3 style={{ margin: 0 }}>{t('public_link_title')}</h3>
          <button onClick={onClose} className="btn-secondary" style={{ padding: '6px' }} aria-label={t('close')}><X size={20} /></button>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px', textAlign: 'center' }}>
          {body()}
        </div>
      </div>
    </div>
  );
}

export default PublicLinkModal;
