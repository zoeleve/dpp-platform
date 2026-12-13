import { useState, useEffect, useRef } from 'react';
import { X, Network, Maximize2 } from 'lucide-react';
import ForceGraph2D from 'react-force-graph-2d';
import { useTranslation } from 'react-i18next';
import { getDPPGraph } from '../services/api';

const COLORS = {
  passport: '#004494',
  submodel: '#7c3aed',
  organization: '#0d9488',
  reference: '#d97706',
  value: '#94a3b8',
  resource: '#64748b',
};
const LEGEND = ['passport', 'submodel', 'organization', 'reference', 'value'];

const short = (text) => (text.length > 28 ? `${text.slice(0, 27)}…` : text);

// The canvas needs pixel sizes, so follow the size of its container
function useSize(ref) {
  const [size, setSize] = useState(null);
  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => {
      setSize({ width: entry.contentRect.width, height: entry.contentRect.height });
    });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [ref]);
  return size;
}

const drawNode = (node, ctx, scale) => {
  const radius = node.kind === 'passport' ? 9 : node.kind === 'value' ? 4 : 7;
  ctx.beginPath();
  ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI);
  ctx.fillStyle = COLORS[node.kind] || COLORS.resource;
  ctx.fill();

  const fontSize = 12 / scale;
  ctx.font = `${node.kind === 'value' ? '' : '600 '}${fontSize}px sans-serif`;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  ctx.fillStyle = '#0f172a';
  ctx.fillText(short(node.label), node.x, node.y + radius + 2);
};

// Property names, drawn on the middle of each link once there is room to read them
const drawLinkLabel = (link, ctx, scale) => {
  if (scale < 0.7 || typeof link.source !== 'object') return;
  const x = (link.source.x + link.target.x) / 2;
  const y = (link.source.y + link.target.y) / 2;
  const fontSize = 10 / scale;
  ctx.font = `${fontSize}px sans-serif`;
  const width = ctx.measureText(link.label).width;
  ctx.fillStyle = 'rgba(248, 250, 252, 0.9)';
  ctx.fillRect(x - width / 2 - 2, y - fontSize / 2 - 1, width + 4, fontSize + 2);
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillStyle = '#475569';
  ctx.fillText(link.label, x, y);
};

const GraphModal = ({ dppId, onClose }) => {
  const { t } = useTranslation();
  const [graphData, setGraphData] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);
  const area = useRef(null);
  const graph = useRef(null);
  const fitted = useRef(false);
  const size = useSize(area);

  useEffect(() => {
    getDPPGraph(dppId)
      .then(({ data }) => {
        if (!data?.nodes?.length) setError('graph_empty');
        else setGraphData({ nodes: data.nodes, links: data.edges });
      })
      .catch(err => {
        console.error('Graph fetch error:', err);
        setError('graph_error');
      });
  }, [dppId]);

  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  // Spread the nodes enough for the labels to be readable
  const ready = Boolean(graphData && size);
  useEffect(() => {
    if (!ready || !graph.current) return;
    graph.current.d3Force('charge').strength(-300);
    graph.current.d3Force('link').distance(110);
  }, [ready]);

  const fit = () => graph.current?.zoomToFit(400, 60);
  const fitOnce = () => {
    if (fitted.current) return;
    fitted.current = true;
    fit();
  };

  const title = graphData?.nodes.find(node => node.kind === 'passport')?.label;

  return (
    <div className="modal-backdrop">
      <div className="graph-box">
        <div className="graph-bar">
          <h3 style={{ margin: 0, wordBreak: 'break-word' }}>{t('graph')}{title && `: ${title}`}</h3>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button onClick={fit} className="btn-secondary" style={{ padding: '6px' }} title={t('graph_fit')} aria-label={t('graph_fit')}><Maximize2 size={20} /></button>
            <button onClick={onClose} className="btn-secondary" style={{ padding: '6px' }} aria-label={t('close')}><X size={20} /></button>
          </div>
        </div>

        <div className="graph-area" ref={area}>
          {!graphData && !error && <div className="graph-message">{t('loading')}</div>}
          {error && (
            <div className="graph-message">
              <Network size={48} color="#cbd5e1" />
              <p>{t(error)}</p>
            </div>
          )}
          {ready && (
            <ForceGraph2D
              ref={graph}
              graphData={graphData}
              width={size.width}
              height={size.height}
              backgroundColor="#f8fafc"
              nodeLabel={() => ''}
              nodeCanvasObject={drawNode}
              nodeCanvasObjectMode={() => 'replace'}
              linkColor={() => '#cbd5e1'}
              linkWidth={1.5}
              linkDirectionalArrowLength={4}
              linkDirectionalArrowRelPos={0.9}
              linkCanvasObject={drawLinkLabel}
              linkCanvasObjectMode={() => 'after'}
              cooldownTicks={100}
              onEngineStop={fitOnce}
              onNodeClick={setSelected}
              onBackgroundClick={() => setSelected(null)}
            />
          )}
        </div>

        <div className="graph-bar graph-footer">
          <div className="graph-legend">
            {LEGEND.map(kind => (
              <span key={kind}><i style={{ background: COLORS[kind] }} />{t(`graph_kind_${kind}`)}</span>
            ))}
          </div>
          <div className="graph-selected">{selected ? selected.value : t('graph_hint')}</div>
        </div>
      </div>
    </div>
  );
};

export default GraphModal;
