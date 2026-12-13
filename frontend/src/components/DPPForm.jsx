import { useState, useEffect } from 'react';
import { ArrowLeft, RefreshCw, Plus, Trash2, Layers, X, Save } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { applyTemplate, findProblem, newRow, toPayload } from '../config/dppForm';
import { TEMPLATES, missingFields } from '../config/templates';
import { VISIBILITIES } from './DocumentsTab';

const Input = ({ label, id, wide, children, ...props }) => (
  <div className={wide ? 'form-wide' : undefined}>
    <label htmlFor={id} className="form-label">{label}{props.required && ' *'}</label>
    {children || <input id={id} name={id} type="text" {...props} />}
  </div>
);

// The form behind both "new passport" and "edit passport"
function DPPForm({ heading, initial, submitLabel, onSubmit, onCancel }) {
  const { t } = useTranslation();
  const [fields, setFields] = useState(initial.fields);
  const [submodels, setSubmodels] = useState(initial.submodels);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);

  // Closing or reloading the tab would lose what was typed
  useEffect(() => {
    if (!dirty) return;
    const warn = (e) => e.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  const editFields = (name, value) => {
    setDirty(true);
    setFields(current => ({ ...current, [name]: value }));
  };
  const change = (e) => editFields(e.target.name, e.target.value);

  const editSubmodels = (update) => {
    setDirty(true);
    setSubmodels(update);
  };
  const editSubmodel = (index, patch) => editSubmodels(all =>
    all.map((sm, i) => (i === index ? { ...sm, ...patch } : sm)));
  const editRows = (index, update) => editSubmodels(all =>
    all.map((sm, i) => (i === index ? { ...sm, rows: update(sm.rows) } : sm)));
  const editRow = (index, id, patch) => editRows(index, rows =>
    rows.map(row => (row.id === id ? { ...row, ...patch } : row)));

  const chooseCategory = (e) => {
    const { value } = e.target;
    editFields('category', value);
    setSubmodels(all => applyTemplate(all, value));
  };

  const missing = missingFields(fields.category, submodels.map(sm => ({
    idShort: sm.idShort,
    submodelElements: Object.fromEntries(sm.rows.map(row => [row.key.trim(), row.value])),
  })));

  const addSubmodel = () => {
    const added = { id: newRow().id, idShort: '', semanticId: '', visibility: 'public', rows: [newRow()] };
    editSubmodels(all => [...all, added]);
  };

  const generateId = () => editFields('product_id', window.crypto?.randomUUID?.()
    ?? 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
      const r = Math.random() * 16 | 0;
      return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
    }));

  const cancel = () => {
    if (!dirty || window.confirm(t('discard_confirm'))) onCancel();
  };

  const submit = async (e) => {
    e.preventDefault();
    const problem = findProblem(submodels);
    if (problem) {
      setError(t(problem.key, { name: problem.name }));
      return;
    }
    setError('');
    setSaving(true);
    try {
      await onSubmit(toPayload(fields, submodels, initial.attributes));
    } catch (err) {
      console.error('Save error:', err);
      const detail = err.response?.data?.detail;
      const message = Array.isArray(detail) ? detail.map(d => d.msg).join(', ') : detail;
      setError(message || t('save_error'));
      setSaving(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: '800px' }}>
      <button type="button" onClick={cancel} className="back-button">
        <ArrowLeft size={20} /> {t('back')}
      </button>
      <h1 style={{ marginBottom: '24px', fontSize: '1.8rem' }}>{heading}</h1>

      <form onSubmit={submit} style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
        <section className="card form-section">
          <h3>{t('section_product')}</h3>
          <div className="form-grid">
            <Input id="title" label={t('title')} value={fields.title} onChange={change} required wide />
            <Input id="product_id" label={`${t('product_id')} (GlobalAssetId)`} required wide>
              <div style={{ display: 'flex', gap: '10px' }}>
                <input id="product_id" type="text" name="product_id" value={fields.product_id} onChange={change} required minLength={3} placeholder="e.g. UUID, GTIN, DID" style={{ flex: 1 }} />
                <button type="button" onClick={generateId} className="btn-secondary" title={t('generate')} aria-label={t('generate')}><RefreshCw size={16} /></button>
              </div>
            </Input>
            <Input id="category" label={t('category')} wide>
              <select id="category" name="category" value={fields.category} onChange={chooseCategory}>
                <option value="">{t('category_none')}</option>
                {Object.keys(TEMPLATES).map(key => <option key={key} value={key}>{t(`category_${key}`)}</option>)}
              </select>
            </Input>
            <Input id="manufacturer" label={t('manufacturer')} value={fields.manufacturer} onChange={change} />
            <Input id="model_number" label={t('model_number')} value={fields.model_number} onChange={change} />
            <Input id="serial_number" label={t('serial_number')} value={fields.serial_number} onChange={change} />
            <Input id="production_date" label={t('production_date')} type="date" value={fields.production_date} onChange={change} />
            <Input id="description" label={t('description')} wide>
              <textarea id="description" name="description" rows={3} value={fields.description} onChange={change} />
            </Input>
          </div>
        </section>

        <section className="card form-section">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px', flexWrap: 'wrap', marginBottom: '16px' }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '8px', margin: 0 }}><Layers size={20} /> {t('submodels')}</h3>
            <button type="button" className="btn-secondary" onClick={addSubmodel}>
              <Plus size={16} /> {t('add_submodel')}
            </button>
          </div>

          {fields.category && (
            <p className="notice">
              {missing.length === 0 ? t('template_complete') : t('template_missing', { count: missing.length, names: missing.join(', ') })}
              <br /><small>{t('template_note')}</small>
            </p>
          )}

          {submodels.length === 0 && <p style={{ color: 'var(--text-secondary)' }}>{t('no_submodels')}</p>}

          {submodels.map((sm, index) => (
            <fieldset key={sm.id} className="submodel">
              <div className="submodel-head">
                <input type="text" aria-label={t('submodel_name')} placeholder={`${t('submodel_name')} (e.g. CarbonFootprint)`} value={sm.idShort} onChange={e => editSubmodel(index, { idShort: e.target.value })} required />
                <input type="text" aria-label={t('semantic_id')} placeholder={t('semantic_id_optional')} value={sm.semanticId} onChange={e => editSubmodel(index, { semanticId: e.target.value })} />
                <button type="button" className="icon-button" title={t('remove_submodel')} aria-label={t('remove_submodel')}
                  onClick={() => window.confirm(t('remove_submodel_confirm')) && editSubmodels(all => all.filter((_, i) => i !== index))}>
                  <Trash2 size={18} />
                </button>
              </div>

              <label className="submodel-visibility">
                {t('visibility')}
                <select value={sm.visibility} onChange={e => editSubmodel(index, { visibility: e.target.value })}>
                  {VISIBILITIES.map(v => <option key={v} value={v}>{t(`visibility_${v}`)}</option>)}
                </select>
              </label>

              {sm.rows.map(row => (
                <div key={row.id} className="element-row">
                  <input type="text" aria-label={t('element_name')} placeholder={t('element_name')} value={row.key} onChange={e => editRow(index, row.id, { key: e.target.value })} />
                  {row.value !== null && typeof row.value === 'object' ? (
                    // Imported structures cannot be edited here, only kept or removed
                    <code className="complex-value" title={t('complex_value')}>{JSON.stringify(row.value)}</code>
                  ) : (
                    <input type="text" aria-label={t('element_value')} placeholder={t('element_value')} value={row.value ?? ''} onChange={e => editRow(index, row.id, { value: e.target.value })} />
                  )}
                  <button type="button" className="icon-button" title={t('remove_element')} aria-label={t('remove_element')} onClick={() => editRows(index, rows => rows.filter(r => r.id !== row.id))}>
                    <X size={18} />
                  </button>
                </div>
              ))}

              <button type="button" className="add-element" onClick={() => editRows(index, rows => [...rows, newRow()])}>
                <Plus size={14} /> {t('add_element')}
              </button>
            </fieldset>
          ))}
        </section>

        <div className="form-actions">
          {error && <div className="form-error" role="alert">{error}</div>}
          <button type="button" className="btn-secondary" onClick={cancel}>{t('cancel')}</button>
          <button type="submit" className="btn-primary" disabled={saving}><Save size={16} /> {submitLabel}</button>
        </div>
      </form>
    </div>
  );
}

export default DPPForm;
