import { describe, it, expect } from 'vitest';
import { fromDPP, findProblem, toPayload } from '../config/dppForm';

const dpp = {
  title: 'Pump', product_id: 'pump-1',
  attributes: { description: 'Old', colour: 'blue' },
  submodels: [{ idShort: 'Carbon', submodelElements: { co2: '10', parts: { a: 1 } } }],
};

describe('passport form conversion', () => {
  it('keeps imported structures and other attributes', () => {
    const form = fromDPP(dpp);
    const payload = toPayload(form.fields, form.submodels, form.attributes);
    expect(payload.attributes).toEqual({ description: 'Old', colour: 'blue' });
    expect(payload.submodels[0].submodelElements).toEqual({ co2: '10', parts: { a: 1 } });
  });

  it('saves the description with the attributes and can clear it', () => {
    const form = fromDPP(dpp);
    const payload = toPayload({ ...form.fields, description: '' }, form.submodels, form.attributes);
    expect(payload.attributes).toEqual({ colour: 'blue' });
    expect(payload).not.toHaveProperty('description');
  });

  it('refuses names that would overwrite each other', () => {
    const { submodels } = fromDPP(dpp);
    expect(findProblem(submodels)).toBeNull();
    submodels[0].rows[1].key = 'co2';
    expect(findProblem(submodels)).toEqual({ key: 'error_duplicate_element', name: 'co2' });
  });
});
