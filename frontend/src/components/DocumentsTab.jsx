import { useState, useEffect, useCallback } from 'react';
import { Upload } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { addDPPDocument, getDPPDocumentFile, getDPPDocuments, removeDPPDocument } from '../services/api';
import { downloadBlob } from '../services/download';
import DocumentList from './DocumentList';

const KINDS = ['declaration', 'manual', 'certificate', 'other'];
export const VISIBILITIES = ['public', 'professional', 'private'];

function DocumentsTab({ dppId }) {
  const { t } = useTranslation();
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => getDPPDocuments(dppId)
    .then(response => setData(response.data))
    .catch(() => setError(true)), [dppId]);

  useEffect(() => { load(); }, [load]);

  const fail = (err) => {
    const detail = err.response?.data?.detail;
    toast.error(typeof detail === 'string' ? detail : t('file_error'));
  };

  const add = async (e) => {
    e.preventDefault();
    const form = e.target;
    setBusy(true);
    try {
      await addDPPDocument(dppId, new FormData(form));
      form.reset();
      toast.success(t('document_added'));
      await load();
    } catch (err) {
      fail(err);
    } finally {
      setBusy(false);
    }
  };

  const open = (doc) => getDPPDocumentFile(dppId, doc.id)
    .then(response => downloadBlob(response.data, doc.filename, response.data.type))
    .catch(fail);

  const remove = async (doc) => {
    if (!window.confirm(t('remove_document_confirm', { name: doc.title }))) return;
    await removeDPPDocument(dppId, doc.id).catch(fail);
    await load();
  };

  if (error) return <p className="page-error">{t('documents_load_error')}</p>;
  if (!data) return <div className="loader-container"><div className="modern-spinner"></div></div>;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      {data.documents.length === 0 && <p style={{ color: 'var(--text-secondary)' }}>{t('no_documents')}</p>}
      <DocumentList documents={data.documents} onOpen={open} onRemove={data.can_manage ? remove : undefined} />

      {data.can_manage && (
        <form onSubmit={add} className="card form-section">
          <h3>{t('add_document')}</h3>
          <div className="form-grid">
            <div>
              <label htmlFor="doc-title" className="form-label">{t('document_title')} *</label>
              <input id="doc-title" type="text" name="title" maxLength={200} required />
            </div>
            <div>
              <label htmlFor="doc-kind" className="form-label">{t('document_kind')}</label>
              <select id="doc-kind" name="kind">
                {KINDS.map(kind => <option key={kind} value={kind}>{t(`document_${kind}`)}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="doc-visibility" className="form-label">{t('visibility')}</label>
              <select id="doc-visibility" name="visibility">
                {VISIBILITIES.map(v => <option key={v} value={v}>{t(`visibility_${v}`)}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="doc-file" className="form-label">{t('document_file')} *</label>
              <input id="doc-file" type="file" name="file" accept=".pdf,.png,.jpg,.jpeg" required />
            </div>
          </div>
          <button type="submit" className="btn-primary" disabled={busy} style={{ marginTop: '16px' }}>
            <Upload size={16} /> {t('upload_document')}
          </button>
        </form>
      )}
    </div>
  );
}

export default DocumentsTab;
