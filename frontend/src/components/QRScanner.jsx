import { useState, useEffect, useRef } from 'react';
import { Image as ImageIcon, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { readQR } from '../services/qr';

// Reads a code with the camera, or from a photo of it. The camera needs https
// or localhost; the photo works everywhere.
function QRScanner({ onRead, onClose }) {
  const { t } = useTranslation();
  const video = useRef(null);
  const [problem, setProblem] = useState('');
  // The latest callback, without restarting the camera when it changes
  const done = useRef(onRead);
  done.current = onRead;

  useEffect(() => {
    let stream;
    let timer;
    let closed = false;

    const look = () => {
      const view = video.current;
      const text = view?.videoWidth && readQR(view, view.videoWidth, view.videoHeight);
      if (text) done.current(text);
      else timer = setTimeout(look, 250);
    };

    if (!navigator.mediaDevices?.getUserMedia) {
      setProblem(t('scan_no_camera'));
      return undefined;
    }
    navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
      .then(async (opened) => {
        stream = opened;
        // Closed while the browser was still asking for permission
        if (closed) return opened.getTracks().forEach(track => track.stop());
        video.current.srcObject = opened;
        await video.current.play();
        look();
      })
      .catch(() => !closed && setProblem(t('scan_no_camera')));

    return () => {
      closed = true;
      clearTimeout(timer);
      stream?.getTracks().forEach(track => track.stop());
    };
  }, [t]);

  const fromPhoto = async (e) => {
    const file = e.target.files[0];
    e.target.value = '';
    if (!file) return;
    const url = URL.createObjectURL(file);
    try {
      const image = new window.Image();
      image.src = url;
      await image.decode();
      const text = readQR(image, image.naturalWidth, image.naturalHeight);
      if (text) done.current(text);
      else setProblem(t('scan_no_code'));
    } catch {
      setProblem(t('scan_no_code'));
    } finally {
      URL.revokeObjectURL(url);
    }
  };

  return (
    <div className="card scanner">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '12px' }}>
        <strong>{t('scan_title')}</strong>
        <button type="button" className="icon-button" onClick={onClose} aria-label={t('close')}><X size={20} /></button>
      </div>
      <video ref={video} muted playsInline />
      {problem && <p className="page-error" role="alert">{problem}</p>}
      <label className="btn-secondary scanner-photo">
        <ImageIcon size={16} /> {t('scan_photo')}
        <input type="file" accept="image/*" onChange={fromPhoto} />
      </label>
    </div>
  );
}

export default QRScanner;
