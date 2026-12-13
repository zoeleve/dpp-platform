// Conversion between a passport as the API has it and as the form edits it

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
      description: attributes.description || '',
    },
    submodels: (dpp.submodels || []).map(sm => ({
      id: newRow().id,
      idShort: sm.idShort || '',
      semanticId: sm.semanticId || '',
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
    attributes: rest,
    submodels: submodels.map(sm => ({
      idShort: sm.idShort.trim(),
      semanticId: sm.semanticId,
      submodelElements: Object.fromEntries(
        sm.rows.filter(row => row.key.trim()).map(row => [row.key.trim(), row.value])
      ),
    })),
  };
};
