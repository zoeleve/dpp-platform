import { Link } from 'react-router-dom';
import { ArrowDown, ClipboardCheck, Factory, Package, Recycle, StickyNote, Truck, Wrench, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { eventLabelKey } from '../config/events';

const ICONS = {
  production: Factory,
  inspection: ClipboardCheck,
  transport: Truck,
  repair: Wrench,
  recycling: Recycle,
  note: StickyNote,
};

const Part = ({ part, href, onRemove }) => {
  const { t } = useTranslation();
  const name = part.title || t('part_private');

  return (
    <div className="trace-card">
      <div className="trace-role">{part.role}</div>
      {href ? <Link to={href} className="trace-name">{name}</Link> : <div className={part.title ? 'trace-name' : 'trace-meta'}>{name}</div>}
      {part.manufacturer && <div className="trace-meta">{part.manufacturer}</div>}
      {part.origin && <div className="trace-meta">{t('made_in', { place: part.origin })}</div>}
      {onRemove && (
        <button type="button" className="trace-remove" onClick={() => onRemove(part)} title={t('remove_component')} aria-label={t('remove_component')}>
          <X size={14} />
        </button>
      )}
    </div>
  );
};

// What the product is made from, and where it has been. Used by the logged-in and the public page.
function TraceabilityView({ title, components, events, hrefFor, onRemove }) {
  const { t, i18n } = useTranslation();
  // The API lists newest first; a journey reads from the start
  const steps = events.filter(event => ICONS[event.event_type]).slice().reverse();

  return (
    <div className="trace">
      <section>
        <h3>{t('made_from')}</h3>
        {components.length === 0 ? (
          <p className="trace-meta">{t('no_components')}</p>
        ) : (
          <>
            <div className="trace-parts">
              {components.map((part, index) => (
                <Part key={part.link_id ?? index} part={part} href={hrefFor(part)} onRemove={onRemove} />
              ))}
            </div>
            <div className="trace-join"><ArrowDown size={22} /></div>
            <div className="trace-product"><Package size={18} /> {title}</div>
          </>
        )}
      </section>

      <section>
        <h3>{t('journey')}</h3>
        {steps.length === 0 ? (
          <p className="trace-meta">{t('no_journey')}</p>
        ) : (
          <ol className="journey">
            {steps.map(step => {
              const Icon = ICONS[step.event_type];
              return (
                <li key={step.id}>
                  <span className="journey-icon"><Icon size={18} /></span>
                  <strong>{t(eventLabelKey(step.event_type))}</strong>
                  {step.location && <span>{step.location}</span>}
                  <span className="trace-meta">{new Date(step.occurred_on).toLocaleDateString(i18n.language)}</span>
                </li>
              );
            })}
          </ol>
        )}
      </section>
    </div>
  );
}

export default TraceabilityView;
