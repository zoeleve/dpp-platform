import { useState, useEffect } from 'react';
import { X, Network } from 'lucide-react';
import ForceGraph2D from 'react-force-graph-2d';
import { getDPPGraph } from '../services/api';

const GraphModal = ({ dppId, onClose }) => {
    const [graphData, setGraphData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    useEffect(() => {
        getDPPGraph(dppId)
            .then(response => {
                const data = response.data;
                if (!data || !data.nodes || data.nodes.length === 0) {
                    setError("No semantic graph data available for this DPP.");
                } else {
                    setGraphData({ nodes: data.nodes, links: data.edges });
                }
                setLoading(false);
            })
            .catch(err => {
                console.error("Graph fetch error:", err);
                setError("Failed to load semantic graph.");
                setLoading(false);
            });
    }, [dppId]);

    return (
        <div style={{ position: 'fixed', inset: 0, backgroundColor: 'rgba(0,0,0,0.8)', zIndex: 2000, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ width: '90%', height: '90%', backgroundColor: 'white', borderRadius: '12px', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
                <div style={{ padding: '16px', borderBottom: '1px solid #e2e8f0', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <h3 style={{ margin: 0 }}>Semantic Graph View (DPP #{dppId})</h3>
                    <button onClick={onClose} className="btn-secondary" style={{ padding: '6px' }}><X size={20} /></button>
                </div>
                <div style={{ flex: 1, position: 'relative', backgroundColor: '#f8fafc' }}>
                    {loading && <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>Loading Graph...</div>}
                    {error && <div style={{ position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-secondary)', flexDirection: 'column', gap: '10px' }}>
                        <Network size={48} color="#cbd5e1" />
                        <p>{error}</p>
                    </div>}
                    {!loading && !error && graphData && (
                        <ForceGraph2D
                            graphData={graphData}
                            nodeLabel="label"
                            nodeAutoColorBy="type"
                            linkDirectionalArrowLength={3.5}
                            linkDirectionalArrowRelPos={1}
                            width={window.innerWidth * 0.9}
                            height={window.innerHeight * 0.9 - 60}
                            nodeRelSize={6}
                            linkWidth={2}
                            backgroundColor="#f8fafc"
                            nodeCanvasObject={(node, ctx, globalScale) => {
                                const label = node.label;
                                const fontSize = 12 / globalScale;
                                ctx.font = `${fontSize}px Sans-Serif`;
                                const textWidth = ctx.measureText(label).width;
                                const bckgDimensions = [textWidth, fontSize].map(n => n + fontSize * 0.2);
                                ctx.beginPath();
                                ctx.arc(node.x, node.y, 6, 0, 2 * Math.PI, false);
                                ctx.fillStyle = node.color;
                                ctx.fill();
                                ctx.fillStyle = 'rgba(255, 255, 255, 0.9)';
                                ctx.fillRect(node.x - bckgDimensions[0] / 2, node.y + 8, ...bckgDimensions);
                                ctx.textAlign = 'center';
                                ctx.textBaseline = 'top';
                                ctx.fillStyle = '#000';
                                ctx.fillText(label, node.x, node.y + 8 + fontSize * 0.1);
                            }}
                            nodeCanvasObjectMode={() => 'replace'}
                        />
                    )}
                </div>
            </div>
        </div>
    );
};

export default GraphModal;
