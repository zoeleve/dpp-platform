import { useTranslation } from 'react-i18next';
import ValueRenderer from './ValueRenderer';
import VisibilityBadge from './VisibilityBadge';
import { TEMPLATES, missingFields } from '../config/templates';

const Field = ({ label, children }) => (
  <div>
    <div style={{ fontSize: '0.85rem', color: 'var(--secondary-color)', fontWeight: '600' }}>{label}</div>
    <div style={{ marginTop: '4px', fontWeight: '500', wordBreak: 'break-word' }}>{children || '-'}</div>
  </div>
);

// Used by the logged-in passport page and by the public one
function PassportDetails({ dpp, productId, checkTemplate }) {
  const { t } = useTranslation();
  const description = dpp.description || dpp.dpp_data?.description || dpp.attributes?.description;
  const category = TEMPLATES[dpp.category] ? dpp.category : null;
  // Only for whoever can fill the gaps
  const missing = checkTemplate && category ? missingFields(category, dpp.submodels) : [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="card field-grid">
        <Field label={t('product_id')}>{productId}</Field>
        {category && <Field label={t('category')}>{t(`category_${category}`)}</Field>}
        <Field label={t('manufacturer')}>{dpp.manufacturer}</Field>
        <Field label={t('model_number')}>{dpp.model_number}</Field>
        <Field label={t('serial_number')}>{dpp.serial_number}</Field>
        <Field label={t('production_date')}>{dpp.production_date}</Field>
      </div>

      {description && (
        <div className="card" style={{ padding: '24px' }}>
          <Field label={t('description')}>{description}</Field>
        </div>
      )}

      {missing.length > 0 && (
        <p className="notice">{t('template_missing', { count: missing.length, names: missing.join(', ') })}</p>
      )}

      {dpp.hidden_sections > 0 && <p className="notice">{t('hidden_sections', { count: dpp.hidden_sections })}</p>}

      {dpp.submodels?.length > 0 && (
        <div>
          <h3>{t('submodels')}</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {dpp.submodels.map((sm, index) => (
              <div key={index} className="card" style={{ padding: '20px' }}>
                <h4 style={{ margin: 0 }}>{sm.idShort || `Submodel #${index + 1}`} <VisibilityBadge visibility={sm.visibility} /></h4>
                {sm.semanticId && <div style={{ fontSize: '0.8rem', color: 'var(--secondary-color)', wordBreak: 'break-all' }}><ValueRenderer value={sm.semanticId} /></div>}
                {Object.keys(sm.submodelElements || {}).length > 0 ? (
                  <dl className="element-list">
                    {Object.entries(sm.submodelElements).map(([key, value]) => (
                      <div key={key} style={{ display: 'contents' }}>
                        <dt>{key}</dt>
                        <dd><ValueRenderer value={value} /></dd>
                      </div>
                    ))}
                  </dl>
                ) : (
                  <p style={{ color: '#94a3b8' }}>{t('no_elements')}</p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default PassportDetails;
