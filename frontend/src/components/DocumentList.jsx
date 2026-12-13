import { Download, FileText, Trash2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import VisibilityBadge from './VisibilityBadge';

const size = (bytes) => (bytes < 1024 * 1024
  ? `${Math.max(1, Math.round(bytes / 1024))} KB`
  : `${(bytes / 1024 / 1024).toFixed(1)} MB`);

// Attached files. `onOpen` downloads with the login; `hrefFor` is for the public page
function DocumentList({ documents, onOpen, hrefFor, onRemove }) {
  const { t } = useTranslation();

  return (
    <ul className="document-list">
      {documents.map(doc => (
        <li key={doc.id} className="card">
          <FileText size={20} />
          <div className="document-name">
            <strong>{doc.title}</strong>
            <span>{t(`document_${doc.kind}`)} · {doc.filename} · {size(doc.size)}</span>
          </div>
          <VisibilityBadge visibility={doc.visibility} />
          {hrefFor ? (
            <a className="btn-secondary" href={hrefFor(doc)} download><Download size={16} /> {t('download')}</a>
          ) : (
            <button type="button" className="btn-secondary" onClick={() => onOpen(doc)}><Download size={16} /> {t('download')}</button>
          )}
          {onRemove && (
            <button type="button" className="icon-button" title={t('remove_document')} aria-label={t('remove_document')} onClick={() => onRemove(doc)}>
              <Trash2 size={18} />
            </button>
          )}
        </li>
      ))}
    </ul>
  );
}

export default DocumentList;
