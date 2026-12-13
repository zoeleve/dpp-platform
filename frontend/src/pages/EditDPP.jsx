import { useState, useEffect } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPP, updateDPP } from '../services/api';
import DPPForm from '../components/DPPForm';
import { fromDPP } from '../config/dppForm';

function EditForm({ id }) {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [initial, setInitial] = useState(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    getDPP(id)
      .then(response => setInitial(fromDPP(response.data)))
      .catch(err => {
        console.error('Error fetching DPP:', err);
        setError(true);
      });
  }, [id]);

  if (error) return <div><p className="page-error">{t('dpp_load_error')}</p><Link to="/dashboard">{t('back')}</Link></div>;
  if (!initial) return <div className="loader-container"><div className="modern-spinner"></div><p>{t('loading')}</p></div>;

  const back = () => navigate(`/passports/${id}`);
  const save = async (payload) => {
    await updateDPP(id, payload);
    toast.success(t('dpp_saved'));
    back();
  };

  return (
    <DPPForm
      heading={t('edit_dpp')}
      initial={initial}
      submitLabel={t('save_changes')}
      onSubmit={save}
      onCancel={back}
    />
  );
}

function EditDPP() {
  const { id } = useParams();
  return <EditForm key={id} id={id} />;
}

export default EditDPP;
