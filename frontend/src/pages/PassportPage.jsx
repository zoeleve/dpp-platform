import { useState, useEffect } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Edit, FileDown, FileText, Network } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPP, exportDPP, exportDPPPdf, getCurrentUser } from '../services/api';
import { downloadBlob } from '../services/download';
import GraphModal from '../components/GraphModal';
import HistoryTimeline from '../components/HistoryTimeline';
import ValueRenderer from '../components/ValueRenderer';

const TABS = ['details', 'history'];

const Field = ({ label, children }) => (
  <div>
    <div style={{ fontSize: '0.85rem', color: 'var(--secondary-color)', fontWeight: '600' }}>{label}</div>
    <div style={{ marginTop: '4px', fontWeight: '500', wordBreak: 'break-word' }}>{children || '-'}</div>
  </div>
);

const Details = ({ dpp }) => {
  const { t } = useTranslation();
  const description = dpp.description || dpp.dpp_data?.description || dpp.attributes?.description;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div className="card field-grid">
        <Field label={t('product_id')}>{dpp.dpp_uuid || dpp.product_id}</Field>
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

      {dpp.submodels?.length > 0 && (
        <div>
          <h3>{t('submodels')}</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {dpp.submodels.map((sm, index) => (
              <div key={index} className="card" style={{ padding: '20px' }}>
                <h4 style={{ margin: 0 }}>{sm.idShort || `Submodel #${index + 1}`}</h4>
                {sm.semanticId && <div style={{ fontSize: '0.8rem', color: 'var(--secondary-color)', wordBreak: 'break-all' }}>{sm.semanticId}</div>}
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
};

function PassportView({ id }) {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const [dpp, setDpp] = useState(null);
  const [error, setError] = useState(false);
  const [showGraph, setShowGraph] = useState(false);

  const tab = TABS.includes(searchParams.get('tab')) ? searchParams.get('tab') : 'details';
  const user = getCurrentUser();
  const role = user?.role?.toLowerCase();

  useEffect(() => {
    getDPP(id)
      .then(response => setDpp(response.data))
      .catch(() => setError(true));
  }, [id]);

  const back = (
    <Link to="/dashboard" style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', color: 'var(--primary-color)' }}>
      <ArrowLeft size={16} /> {t('back')}
    </Link>
  );

  if (error) return <div>{back}<p className="page-error">{t('dpp_load_error')}</p></div>;
  if (!dpp) return <div className="loader-container"><div className="modern-spinner"></div></div>;

  const canEdit = role === 'admin' || (role === 'user' && dpp.is_owner);

  const download = async (request, extension, type) => {
    try {
      const response = await request(dpp.id);
      downloadBlob(response.data, `dpp_${dpp.id}.${extension}`, type);
    } catch (err) {
      console.error('Export error:', err);
      toast.error(t('file_error'));
    }
  };

  return (
    <div>
      {back}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '16px', flexWrap: 'wrap', margin: '12px 0 20px' }}>
        <div>
          <h2 style={{ margin: 0, fontSize: '1.8rem', wordBreak: 'break-word' }}>{dpp.title}</h2>
          <span className={dpp.is_published ? 'status-pill published' : 'status-pill'}>
            {dpp.is_published ? t('status_published') : t('status_draft')}
          </span>
        </div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
          <button onClick={() => setShowGraph(true)} className="btn-secondary"><Network size={16} /> {t('graph')}</button>
          <button onClick={() => download(exportDPP, 'json', 'application/json')} className="btn-secondary"><FileDown size={16} /> {t('export_json')}</button>
          <button onClick={() => download(exportDPPPdf, 'pdf', 'application/pdf')} className="btn-secondary"><FileText size={16} /> {t('export_pdf')}</button>
          {canEdit && <Link to={`/edit-dpp/${dpp.id}`} className="btn-primary"><Edit size={16} /> {t('edit')}</Link>}
        </div>
      </div>

      <div className="tabs">
        {TABS.map(name => (
          <button key={name} className={name === tab ? 'tab active' : 'tab'} onClick={() => setSearchParams({ tab: name }, { replace: true })}>
            {t(`tab_${name}`)}
          </button>
        ))}
      </div>

      {tab === 'details' ? <Details dpp={dpp} /> : <HistoryTimeline dppId={dpp.id} />}

      {showGraph && <GraphModal dppId={dpp.id} onClose={() => setShowGraph(false)} />}
    </div>
  );
}

function PassportPage() {
  const { id } = useParams();
  // A new id starts from an empty page
  return <PassportView key={id} id={id} />;
}

export default PassportPage;
