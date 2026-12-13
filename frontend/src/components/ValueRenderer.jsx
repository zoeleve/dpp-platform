import { useState, useEffect } from 'react';
import { FileText, Image as ImageIcon } from 'lucide-react';
import toast from 'react-hot-toast';
import { useTranslation } from 'react-i18next';
import { getDPPFile } from '../services/api';
import { downloadBlob } from '../services/download';

const IMAGE = /\.(jpg|jpeg|png|gif|webp)$/i;
const PDF = /\.pdf$/i;

const AuthImage = ({ path, name }) => {
  const [src, setSrc] = useState(null);

  useEffect(() => {
    let url;
    let cancelled = false;
    getDPPFile(path)
      .then(response => {
        if (cancelled) return;
        url = window.URL.createObjectURL(response.data);
        setSrc(url);
      })
      .catch(err => console.error('Image fetch error:', err));
    return () => {
      cancelled = true;
      if (url) window.URL.revokeObjectURL(url);
    };
  }, [path]);

  return (
    <div style={{ marginTop: '4px' }}>
      <span className="file-chip"><ImageIcon size={14} /> {name}</span>
      {src && <img src={src} alt={name} style={{ display: 'block', maxWidth: '200px', marginTop: '4px', borderRadius: '4px' }} />}
    </div>
  );
};

const FileButton = ({ path, name }) => {
  const { t } = useTranslation();
  const download = () => getDPPFile(path)
    .then(response => downloadBlob(response.data, name, 'application/pdf'))
    .catch(() => toast.error(t('file_error')));

  return (
    <button onClick={download} className="btn-secondary" style={{ padding: '4px 8px', fontSize: '0.85rem' }}>
      <FileText size={14} /> {name} ({t('open_file')})
    </button>
  );
};

const ValueRenderer = ({ value }) => {
  if (value === null || value === undefined || value === '') return <span style={{ color: '#94a3b8' }}>-</span>;

  if (typeof value === 'object') {
    return (
      <div style={{ paddingLeft: '10px', borderLeft: '2px solid var(--border-color)', marginTop: '4px' }}>
        {Object.entries(value).map(([k, v]) => (
          <div key={k} style={{ marginBottom: '4px' }}>
            <span style={{ fontWeight: '600', color: 'var(--secondary-color)', fontSize: '0.85rem' }}>{k}: </span>
            <ValueRenderer value={v} />
          </div>
        ))}
      </div>
    );
  }

  const text = String(value);
  const name = text.split('/').pop();

  // Files that came with an imported AASX are served behind the login
  if (text.startsWith('/dpp/files/')) {
    if (IMAGE.test(text)) return <AuthImage path={text} name={name} />;
    if (PDF.test(text)) return <FileButton path={text} name={name} />;
  }
  // The same files on the public page are open to anyone holding the link
  if (text.startsWith('/dpp/public/')) {
    if (IMAGE.test(text)) return <img src={text} alt={name} style={{ display: 'block', maxWidth: '200px', borderRadius: '4px' }} />;
    return <a href={text} target="_blank" rel="noopener noreferrer">{name}</a>;
  }
  if (/^https?:\/\//.test(text)) {
    return <a href={text} target="_blank" rel="noopener noreferrer" style={{ wordBreak: 'break-all' }}>{text}</a>;
  }
  return <span style={{ wordBreak: 'break-word' }}>{text}</span>;
};

export default ValueRenderer;
