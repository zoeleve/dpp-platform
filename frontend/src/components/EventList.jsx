import { useTranslation } from 'react-i18next';
import { eventLabelKey } from '../config/events';

const show = (value) => (value === null || value === undefined ? '-' : String(value));

function EventList({ events }) {
  const { t, i18n } = useTranslation();
  const formatDate = (value) => new Date(value).toLocaleDateString(i18n.language);

  if (events.length === 0) return <p style={{ color: 'var(--text-secondary)' }}>{t('no_history')}</p>;

  return (
    <ol className="timeline">
      {events.map(event => (
        <li key={event.id}>
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: '12px', flexWrap: 'wrap' }}>
            <strong>{t(eventLabelKey(event.event_type))}</strong>
            <span style={{ color: 'var(--text-secondary)' }}>{formatDate(event.occurred_on)}</span>
          </div>
          <div style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
            {[event.actor_name, event.actor_subrole, event.location].filter(Boolean).join(' · ')}
          </div>
          {event.description && <p style={{ margin: '8px 0 0 0', whiteSpace: 'pre-wrap' }}>{event.description}</p>}
          {event.changes && (
            <ul style={{ margin: '8px 0 0 0', paddingLeft: '18px', fontSize: '0.9rem', wordBreak: 'break-word' }}>
              {event.changes.map(c => (
                <li key={c.field}><code>{c.field.replace(/^submodels\./, '')}</code>: {show(c.old)} → {show(c.new)}</li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ol>
  );
}

export default EventList;
