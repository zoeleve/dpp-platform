// Starting points per product category: which data a passport of that kind usually carries.
// Examples to adapt, not the legal requirements of any regulation.

const submodel = (idShort, visibility, elements) => ({ idShort, visibility, elements });

export const TEMPLATES = {
  battery: [
    submodel('Identification', 'public', ['chemistry', 'ratedCapacityKWh', 'weightKg']),
    submodel('CarbonFootprint', 'public', ['totalKgCO2e', 'calculationMethod']),
    submodel('Circularity', 'public', ['recycledContentPercent', 'endOfLifeInstructions']),
    submodel('Performance', 'professional', ['stateOfHealthPercent', 'chargeCycles']),
    submodel('SupplyChain', 'private', ['cellSupplier', 'batchNumber']),
  ],
  electronics: [
    submodel('Identification', 'public', ['productType', 'weightKg']),
    submodel('CarbonFootprint', 'public', ['totalKgCO2e', 'calculationMethod']),
    submodel('Circularity', 'public', ['repairabilityScore', 'sparePartsYears', 'endOfLifeInstructions']),
    submodel('Repair', 'professional', ['disassemblySteps', 'toolsNeeded']),
    submodel('SupplyChain', 'private', ['mainSupplier', 'batchNumber']),
  ],
  textile: [
    submodel('Composition', 'public', ['fibres', 'countryOfManufacture']),
    submodel('Care', 'public', ['washingInstructions', 'repairInstructions']),
    submodel('Circularity', 'public', ['recycledContentPercent', 'endOfLifeInstructions']),
    submodel('SupplyChain', 'private', ['fabricSupplier', 'batchNumber']),
  ],
};

const filled = (value) => value !== undefined && value !== null && String(value).trim() !== '';

// The template fields without a value, as "Submodel.element"
export const missingFields = (category, submodels = []) =>
  (TEMPLATES[category] || []).flatMap(({ idShort, elements }) => {
    const values = submodels.find(sm => sm.idShort?.trim() === idShort)?.submodelElements || {};
    return elements.filter(name => !filled(values[name])).map(name => `${idShort}.${name}`);
  });
