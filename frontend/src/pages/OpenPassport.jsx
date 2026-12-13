import { useState, useEffect } from 'react';
import { Link, Navigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { openPublicDPP } from '../services/api';

// Behind the login: takes a reader of the public page to the same passport in the app
function OpenPassport() {
  const { token } = useParams();
  const { t } = useTranslation();
  const [id, setId] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    openPublicDPP(token)
      .then(response => setId(response.data.id))
      .catch(() => setError(true));
  }, [token]);

  if (id) return <Navigate to={`/passports/${id}`} replace />;
  if (error) return <div><p className="page-error">{t('public_unavailable')}</p><Link to="/dashboard">{t('back')}</Link></div>;
  return <div className="loader-container"><div className="modern-spinner"></div></div>;
}

export default OpenPassport;
