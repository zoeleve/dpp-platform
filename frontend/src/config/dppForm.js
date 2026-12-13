// Conversion between a passport as the API has it and as the form edits it

import { TEMPLATES } from './templates';

let lastId = 0;
export const newRow = (key = '', value = '') => ({ id: ++lastId, key, value });

const FIELDS = ['title', 'manufacturer', 'model_number', 'serial_number', 'production_date'];

export const fromDPP = (dpp = {}) => {
  // The description lives with the other free attributes
  const attributes = dpp.attributes || dpp.dpp_data?.attributes || {};
  return {
    attributes,
    fields: {
      ...Object.fromEntries(FIELDS.map(name => [name, dpp[name] || ''])),
      product_id: dpp.product_id || dpp.dpp_uuid || '',
      category: dpp.category || '',
      description: attributes.description || '',
    },
    submodels: (dpp.submodels || []).map(sm => ({
      id: newRow().id,
      idShort: sm.idShort || '',
      semanticId: sm.semanticId || '',
      visibility: sm.visibility || 'public',
      rows: Object.entries(sm.submodelElements || {}).map(([key, value]) => newRow(key, value)),
    })),
  };
};

const hasValue = (value) => value !== '' && value !== null && value !== undefined;
const repeated = (names) => names.find((name, i) => name && names.indexOf(name) !== i);

// Elements are saved by name, so a repeated or missing name would silently lose data
export const findProblem = (submodels) => {
  const submodel = repeated(submodels.map(sm => sm.idShort.trim()));
  if (submodel) return { key: 'error_duplicate_submodel', name: submodel };
  for (const sm of submodels) {
    const element = repeated(sm.rows.map(row => row.key.trim()));
    if (element) return { key: 'error_duplicate_element', name: element };
    if (sm.rows.some(row => !row.key.trim() && hasValue(row.value))) {
      return { key: 'error_unnamed_element', name: sm.idShort };
    }
  }
  return null;
};

export const toPayload = ({ description, ...fields }, submodels, attributes = {}) => {
  const rest = { ...attributes };
  if (description.trim()) rest.description = description;
  else delete rest.description;

  return {
    ...fields,
    category: fields.category || null,
    attributes: rest,
    submodels: submodels.map(sm => ({
      idShort: sm.idShort.trim(),
      semanticId: sm.semanticId,
      visibility: sm.visibility || 'public',
      submodelElements: Object.fromEntries(
        sm.rows.filter(row => row.key.trim()).map(row => [row.key.trim(), row.value])
      ),
    })),
  };
};

// Adds what the chosen template expects and takes back what another template
// added and nobody filled in. Anything typed stays.
export const applyTemplate = (submodels, category) => {
  const kept = submodels
    .map(sm => ({ ...sm, rows: sm.rows.filter(row => !row.template || hasValue(row.value)) }))
    .filter(sm => !sm.template || sm.rows.length > 0);

  for (const { idShort, visibility, elements } of TEMPLATES[category] || []) {
    let index = kept.findIndex(sm => sm.idShort.trim() === idShort);
    if (index < 0) {
      index = kept.push({ id: newRow().id, idShort, semanticId: '', visibility, rows: [], template: true }) - 1;
    }
    const names = kept[index].rows.map(row => row.key.trim());
    kept[index] = {
      ...kept[index],
      rows: [...kept[index].rows,
        ...elements.filter(name => !names.includes(name)).map(name => ({ ...newRow(name), template: true }))],
    };
  }
  return kept;
};
