import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPPComponents, getDPPHistory, removeDPPComponent } from '../services/api';
import TraceabilityView from './TraceabilityView';
import AddComponentForm from './AddComponentForm';

const hrefFor = (part) => part.dpp_id && `/passports/${part.dpp_id}?tab=traceability`;

function TraceabilityTab({ dpp }) {
  const { t } = useTranslation();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);

  const load = useCallback(() => {
    Promise.all([getDPPComponents(dpp.id), getDPPHistory(dpp.id)])
      .then(([links, history]) => setData({ ...links.data, events: history.data.events }))
      .catch(() => setError(true));
  }, [dpp.id]);

  useEffect(load, [load]);

  if (error) return <p className="page-error">{t('trace_load_error')}</p>;
  if (!data) return <div className="loader-container"><div className="modern-spinner"></div></div>;

  const remove = async (part) => {
    if (!window.confirm(t('remove_component_confirm'))) return;
    try {
      await removeDPPComponent(dpp.id, part.link_id);
      load();
    } catch (err) {
      console.error('Remove component error:', err);
      toast.error(t('component_error'));
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
      <TraceabilityView
        title={dpp.title}
        components={data.components}
        events={data.events}
        hrefFor={hrefFor}
        onRemove={data.can_manage ? remove : undefined}
      />

      {data.used_in.length > 0 && (
        <section>
          <h3>{t('used_in')}</h3>
          <ul>
            {data.used_in.map(parent => (
              <li key={parent.link_id}><Link to={hrefFor(parent)}>{parent.title}</Link> · {parent.role}</li>
            ))}
          </ul>
        </section>
      )}

      {data.can_manage && (
        <AddComponentForm dppId={dpp.id} linkedIds={data.components.map(c => c.dpp_id)} onAdded={load} />
      )}
    </div>
  );
}

export default TraceabilityTab;
