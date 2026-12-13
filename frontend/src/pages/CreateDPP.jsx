import { useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import api from '../services/api';
import DPPForm from '../components/DPPForm';
import { fromDPP } from '../config/dppForm';

const EMPTY = fromDPP();

function CreateDPP() {
  const navigate = useNavigate();
  const { t } = useTranslation();

  const create = async (payload) => {
    const { data } = await api.post('/dpp/json/', payload);
    toast.success(t('success_dpp_created'));
    navigate(`/passports/${data.id}`);
  };

  return (
    <DPPForm
      heading={t('create_new_dpp')}
      initial={EMPTY}
      submitLabel={t('create_dpp')}
      onSubmit={create}
      onCancel={() => navigate('/dashboard')}
    />
  );
}

export default CreateDPP;
