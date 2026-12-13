import { useState, useEffect } from 'react';
import { X, Copy, FileDown } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getPublicLink, createPublicLink, deletePublicLink } from '../services/api';

function PublicLinkModal({ dpp, onClose }) {
  const { t } = useTranslation();
  const [link, setLink] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getPublicLink(dpp.id)
      .then(response => setLink(response.data))
      .catch(() => toast.error(t('public_link_error')));
  }, [dpp.id, t]);

  const run = async (action) => {
    setBusy(true);
    try {
      await action();
    } catch (err) {
      console.error('Public link error:', err);
      toast.error(t('public_link_error'));
    } finally {
      setBusy(false);
    }
  };

  const create = () => run(async () => setLink((await createPublicLink(dpp.id)).data));

  const disable = () => {
    if (!window.confirm(t('public_link_disable_confirm'))) return;
    run(async () => {
      await deletePublicLink(dpp.id);
      setLink({ ...link, token: null, url: null });
    });
  };

  const copy = () => navigator.clipboard.writeText(link.url)
    .then(() => toast.success(t('copied')))
    .catch(() => toast.error(t('copy_failed')));

  const qr = link?.token && `/dpp/public/${link.token}/qr.svg`;

  const body = () => {
    if (!link) return <div className="loader-container"><div className="modern-spinner"></div></div>;
    if (!dpp.is_published) return <p>{t('public_link_needs_publish')}</p>;
    if (!link.token) {
      if (!link.can_manage) return <p>{t('public_link_none')}</p>;
      return (
        <>
          <p>{t('public_link_explain')}</p>
          <button onClick={create} className="btn-primary" disabled={busy}>{t('public_link_create')}</button>
        </>
      );
    }
    return (
      <>
        <img src={qr} alt="QR" className="qr-image" />
        <a href={link.url} target="_blank" rel="noopener noreferrer" style={{ wordBreak: 'break-all' }}>{link.url}</a>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', justifyContent: 'center' }}>
          <button onClick={copy} className="btn-secondary"><Copy size={16} /> {t('copy_link')}</button>
          <a href={qr} download={`dpp_${dpp.id}_qr.svg`} className="btn-primary"><FileDown size={16} /> {t('download_qr')}</a>
        </div>
        {link.can_manage && <button onClick={disable} className="link-button" disabled={busy}>{t('public_link_disable')}</button>}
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
