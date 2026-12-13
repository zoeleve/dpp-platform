import { describe, it, expect } from 'vitest';
import { applyTemplate, fromDPP, findProblem, toPayload } from '../config/dppForm';
import { missingFields } from '../config/templates';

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

describe('category templates', () => {
  it('adds the expected fields and keeps what was typed', () => {
    const form = fromDPP(dpp);
    const battery = applyTemplate(form.submodels, 'battery');
    expect(battery.map(sm => sm.idShort)).toContain('SupplyChain');
    expect(battery.find(sm => sm.idShort === 'SupplyChain').visibility).toBe('private');

    battery.find(sm => sm.idShort === 'CarbonFootprint').rows[0].value = '42';
    const textile = applyTemplate(battery, 'textile');
    expect(textile.find(sm => sm.idShort === 'CarbonFootprint').rows.map(row => row.key)).toEqual(['totalKgCO2e']);
    expect(textile.find(sm => sm.idShort === 'Carbon').rows).toHaveLength(2);
    expect(textile.map(sm => sm.idShort)).not.toContain('Performance');
  });

  it('lists what is still empty', () => {
    const submodels = [{ idShort: 'Composition', submodelElements: { fibres: 'cotton', countryOfManufacture: ' ' } }];
    const missing = missingFields('textile', submodels);
    expect(missing).toContain('Composition.countryOfManufacture');
    expect(missing).not.toContain('Composition.fibres');
    expect(missingFields('', submodels)).toEqual([]);
  });

  it('saves who sees each submodel', () => {
    const form = fromDPP({ ...dpp, submodels: [{ idShort: 'S', visibility: 'private' }] });
    expect(toPayload(form.fields, form.submodels, form.attributes).submodels[0].visibility).toBe('private');
  });
});
