import { useState, useEffect } from 'react';
import { Plus } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPPs, addDPPComponent } from '../services/api';

function AddComponentForm({ dppId, linkedIds, onAdded }) {
  const { t } = useTranslation();
  const [search, setSearch] = useState('');
  const [found, setFound] = useState([]);
  const [childId, setChildId] = useState('');
  const [role, setRole] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let outdated = false;
    // Wait for a pause in the typing before searching
    const timer = setTimeout(() => {
      getDPPs({ mode: 'simple', keywords: search, limit: 20 })
        .then(response => !outdated && setFound(response.data.results))
        .catch(err => console.error('Component search error:', err));
    }, 300);
    return () => {
      outdated = true;
      clearTimeout(timer);
    };
  }, [search]);

  const choices = found.filter(dpp => dpp.id !== dppId && !linkedIds.includes(dpp.id));
  const selected = choices.some(dpp => String(dpp.id) === childId) ? childId : '';

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await addDPPComponent(dppId, { child_id: Number(selected), role });
      toast.success(t('component_added'));
      setChildId('');
      setRole('');
      onAdded();
    } catch (err) {
      console.error('Add component error:', err);
      const detail = err.response?.data?.detail;
      toast.error(typeof detail === 'string' ? detail : t('component_error'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} className="card" style={{ padding: '24px' }}>
      <h3 style={{ marginTop: 0 }}>{t('add_component')}</h3>
      <div className="event-form">
        <label>
          {t('component_search')}
          <input type="text" value={search} onChange={e => setSearch(e.target.value)} />
        </label>
        <label>
          {t('component_passport')}
          <select value={selected} onChange={e => setChildId(e.target.value)} required>
            <option value="">{choices.length ? t('component_choose') : t('component_none_found')}</option>
            {choices.map(dpp => <option key={dpp.id} value={dpp.id}>{dpp.title}</option>)}
          </select>
        </label>
        <label>
          {t('component_role')}
          <input type="text" value={role} onChange={e => setRole(e.target.value)} maxLength={100} placeholder={t('component_role_example')} required />
        </label>
      </div>
      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <button type="submit" className="btn-primary" disabled={saving}><Plus size={16} /> {t('add_component')}</button>
      </div>
    </form>
  );
}

export default AddComponentForm;
