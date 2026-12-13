import { useState, useEffect } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Edit, FileDown, FileText, Network, QrCode } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPP, exportDPP, exportDPPPdf, getCurrentUser } from '../services/api';
import { downloadBlob } from '../services/download';
import GraphModal from '../components/GraphModal';
import TraceabilityTab from '../components/TraceabilityTab';
import HistoryTimeline from '../components/HistoryTimeline';
import PassportDetails from '../components/PassportDetails';
import PublicLinkModal from '../components/PublicLinkModal';
import DocumentsTab from '../components/DocumentsTab';
import CatalogToggle from '../components/CatalogToggle';

const TABS = ['details', 'documents', 'traceability', 'history'];

function PassportView({ id }) {
  const { t } = useTranslation();
  const [searchParams, setSearchParams] = useSearchParams();
  const [dpp, setDpp] = useState(null);
  const [error, setError] = useState(false);
  const [showGraph, setShowGraph] = useState(false);
  const [showLink, setShowLink] = useState(false);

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
          <button onClick={() => setShowLink(true)} className="btn-secondary"><QrCode size={16} /> QR</button>
          <button onClick={() => setShowGraph(true)} className="btn-secondary"><Network size={16} /> {t('graph')}</button>
          <button onClick={() => download(exportDPP, 'json', 'application/json')} className="btn-secondary"><FileDown size={16} /> {t('export_json')}</button>
          <button onClick={() => download(exportDPPPdf, 'pdf', 'application/pdf')} className="btn-secondary"><FileText size={16} /> {t('export_pdf')}</button>
          {canEdit && <Link to={`/edit-dpp/${dpp.id}`} className="btn-primary"><Edit size={16} /> {t('edit')}</Link>}
        </div>
      </div>

      {dpp.is_published && canEdit && <CatalogToggle dppId={dpp.id} />}

      <div className="tabs">
        {TABS.map(name => (
          <button key={name} className={name === tab ? 'tab active' : 'tab'} onClick={() => setSearchParams({ tab: name }, { replace: true })}>
            {t(`tab_${name}`)}
          </button>
        ))}
      </div>

      {tab === 'details' && <PassportDetails dpp={dpp} productId={dpp.dpp_uuid || dpp.product_id} checkTemplate={canEdit} />}
      {tab === 'documents' && <DocumentsTab dppId={dpp.id} />}
      {tab === 'traceability' && <TraceabilityTab dpp={dpp} />}
      {tab === 'history' && <HistoryTimeline dppId={dpp.id} />}

      {showLink && <PublicLinkModal dpp={dpp} onClose={() => setShowLink(false)} />}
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
