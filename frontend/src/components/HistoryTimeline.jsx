import { useState, useEffect, useCallback } from 'react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPPHistory, addDPPEvent } from '../services/api';
import { eventLabelKey } from '../config/events';
import EventList from './EventList';

const EMPTY = { event_type: '', occurred_on: '', location: '', description: '' };

function HistoryTimeline({ dppId }) {
  const { t } = useTranslation();
  const [history, setHistory] = useState(null);
  const [error, setError] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    getDPPHistory(dppId)
      .then(response => setHistory(response.data))
      .catch(() => setError(true));
  }, [dppId]);

  useEffect(load, [load]);

  if (error) return <p className="page-error">{t('history_load_error')}</p>;
  if (!history) return <div className="loader-container"><div className="modern-spinner"></div></div>;

  const eventType = form.event_type || history.can_add[0];
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await addDPPEvent(dppId, {
        event_type: eventType,
        occurred_on: form.occurred_on || null,
        location: form.location || null,
        description: form.description || null,
      });
      toast.success(t('event_saved'));
      setForm(EMPTY);
      load();
    } catch (err) {
      console.error('Add event error:', err);
      toast.error(t('event_save_error'));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {history.can_add.length > 0 && (
        <form onSubmit={submit} className="card" style={{ padding: '24px' }}>
          <h3 style={{ marginTop: 0 }}>{t('add_event')}</h3>
          <div className="event-form">
            <label>
              {t('event_type')}
              <select name="event_type" value={eventType} onChange={change}>
                {history.can_add.map(type => <option key={type} value={type}>{t(eventLabelKey(type))}</option>)}
              </select>
            </label>
            <label>
              {t('event_date')}
              <input type="date" name="occurred_on" value={form.occurred_on} max={new Date().toISOString().slice(0, 10)} onChange={change} />
            </label>
            <label>
              {t('event_location')}
              <input type="text" name="location" maxLength={200} value={form.location} onChange={change} />
            </label>
            <label className="event-form-wide">
              {t('event_note')}
              <textarea name="description" rows={2} maxLength={2000} value={form.description} onChange={change} />
            </label>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
            <small style={{ color: 'var(--text-secondary)' }}>{t('events_permanent')}</small>
            <button type="submit" className="btn-primary" disabled={saving}>{t('save_event')}</button>
          </div>
        </form>
      )}

      <EventList events={history.events} />
    </div>
  );
}

export default HistoryTimeline;
