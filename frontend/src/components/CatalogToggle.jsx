import { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getPublicLink, setCatalogListing } from '../services/api';

// The owner's choice to show a published passport in the public list
function CatalogToggle({ dppId }) {
  const { t } = useTranslation();
  const [link, setLink] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getPublicLink(dppId).then(response => setLink(response.data)).catch(() => setLink(null));
  }, [dppId]);

  if (!link?.can_manage) return null;

  const change = async (e) => {
    setBusy(true);
    try {
      setLink((await setCatalogListing(dppId, e.target.checked)).data);
    } catch (err) {
      console.error('Catalog error:', err);
      toast.error(t('catalog_error'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <label className="catalog-toggle">
      <input type="checkbox" checked={link.listed} onChange={change} disabled={busy} />
      <span>{t('catalog_show')}<small>{t('catalog_explain')}</small></span>
    </label>
  );
}

export default CatalogToggle;
