import React, { useState, useEffect, useMemo } from 'react';
import { useParams } from 'react-router-dom';
import { projectApi, tracingApi } from '../api/api';
import Graph from '../components/Graph';
import TraceabilityMatrix from '../components/Matrix';
import { MarkerType } from 'reactflow';
import { Upload, Play, Download, BarChart2, Table as TableIcon, Share2 } from 'lucide-react';

const ProjectDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<any>(null);
  const [requirements, setRequirements] = useState<any[]>([]);
  const [experiments, setExperiments] = useState<any[]>([]);
  const [links, setLinks] = useState<any[]>([]);
  const [selectedMethod, setSelectedMethod] = useState('TF-IDF');
  const [threshold, setThreshold] = useState(0.5);
  const [view, setView] = useState<'graph' | 'matrix' | 'stats'>('graph');
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  useEffect(() => {
    if (id) {
      fetchData();
    }
  }, [id]);

  const fetchData = async () => {
    try {
      const p = await projectApi.getProject(id!);
      const r = await projectApi.getRequirements(id!);
      const e = await tracingApi.getExperiments(id!);
      const l = await tracingApi.getLinks(id!);
      setProject(p.data);
      setRequirements(r.data);
      setExperiments(e.data);
      setLinks(l.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleRunTracing = async () => {
    try {
      await tracingApi.runTracing(id!, { method: selectedMethod, threshold });
      fetchData();
    } catch (err) {
      alert('Помилка виконання трасування');
    }
  };

  const handleUpload = async () => {
    if (!uploadFile) return;
    try {
      await projectApi.uploadArtifacts(id!, uploadFile);
      setUploadFile(null);
      fetchData();
    } catch (err) {
      alert('Завантаження не вдалося');
    }
  };

  const handleExport = () => {
    window.open(`http://localhost:8000/export/${id}/csv`, '_blank');
  };

  const onToggleLink = async (sourceId: string, targetId: string, exists: boolean) => {
    try {
      if (exists) {
        const link = links.find(l => (l.source_id === sourceId && l.target_id === targetId) || (l.source_id === targetId && l.target_id === sourceId));
        if (link) {
          await tracingApi.deleteLink(id!, link._id);
        }
      } else {
        await tracingApi.addManualLink(id!, { source_id: sourceId, target_id: targetId, similarity_score: 1.0, method: 'Ручний' });
      }
      fetchData();
    } catch (err) {
      alert('Дія не вдалася');
    }
  };

  const nodes = useMemo(() => {
    return requirements.map((r) => ({
      id: r._id,
      data: { label: r.custom_id },
      position: { x: Math.random() * 800, y: Math.random() * 600 },
      style: { background: '#fff', border: '1px solid #3b82f6', borderRadius: '5px', padding: '10px' }
    }));
  }, [requirements]);

  const edges = useMemo(() => {
    return links.map((l) => ({
      id: l._id,
      source: l.source_id,
      target: l.target_id,
      label: l.similarity_score.toFixed(2),
      animated: true,
      markerEnd: { type: MarkerType.ArrowClosed, color: '#3b82f6' },
      style: { stroke: '#3b82f6' }
    }));
  }, [links]);

  if (!project) return <div className="flex justify-center mt-20 italic">Завантаження...</div>;

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start bg-white p-6 rounded-lg shadow-sm border border-gray-100">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">{project.name}</h1>
          <p className="text-gray-500 mt-1">{project.description || 'Без опису'}</p>
        </div>
        <button onClick={handleExport} className="mt-4 md:mt-0 flex items-center gap-2 bg-gray-100 hover:bg-gray-200 p-2 px-4 rounded transition font-medium">
          <Download size={18} /> Експорт CSV
        </button>
      </div>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-100">
            <div className="flex gap-4 mb-4 border-b overflow-x-auto">
              <button 
                onClick={() => setView('graph')} 
                className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition ${view === 'graph' ? 'border-b-2 border-blue-600 text-blue-600 font-bold' : 'text-gray-500 hover:text-gray-700'}`}
              >
                <Share2 size={18} /> Граф
              </button>
              <button 
                onClick={() => setView('matrix')} 
                className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition ${view === 'matrix' ? 'border-b-2 border-blue-600 text-blue-600 font-bold' : 'text-gray-500 hover:text-gray-700'}`}
              >
                <TableIcon size={18} /> Матриця
              </button>
              <button 
                onClick={() => setView('stats')} 
                className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition ${view === 'stats' ? 'border-b-2 border-blue-600 text-blue-600 font-bold' : 'text-gray-500 hover:text-gray-700'}`}
              >
                <BarChart2 size={18} /> Статистика
              </button>
            </div>

            <div className="min-h-[500px]">
              {view === 'graph' && <Graph nodes={nodes} edges={edges} />}
              {view === 'matrix' && <TraceabilityMatrix requirements={requirements} links={links} onToggleLink={onToggleLink} />}
              {view === 'stats' && (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Метод</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Поріг</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Час (с)</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Знайдено зв'язків</th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      {experiments.map(e => (
                        <tr key={e._id} className="hover:bg-gray-50">
                          <td className="px-4 py-2 text-sm text-gray-900">{e.method}</td>
                          <td className="px-4 py-2 text-sm text-gray-500">{e.threshold}</td>
                          <td className="px-4 py-2 text-sm text-gray-500">{e.execution_time.toFixed(4)}</td>
                          <td className="px-4 py-2 text-sm text-gray-500">{links.filter(l => l.experiment_id === e._id).length}</td>
                        </tr>
                      ))}
                      {experiments.length === 0 && (
                        <tr>
                          <td colSpan={4} className="px-4 py-8 text-center text-gray-500 italic">Експериментів ще не проводилось</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="space-y-6">
          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-100">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800"><Upload size={20} /> Завантажити артефакти</h2>
            <div className="border-2 border-dashed border-gray-200 rounded-lg p-4 text-center hover:border-blue-300 transition cursor-pointer relative">
              <input 
                type="file" 
                onChange={(e) => setUploadFile(e.target.files ? e.target.files[0] : null)} 
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
              <p className="text-sm text-gray-500">
                {uploadFile ? uploadFile.name : 'Натисніть або перетягніть файл (.txt)'}
              </p>
            </div>
            <button 
              onClick={handleUpload} 
              disabled={!uploadFile}
              className="mt-4 w-full bg-blue-600 text-white p-2 rounded font-bold disabled:bg-gray-300 hover:bg-blue-700 transition shadow-sm"
            >
              Завантажити
            </button>
          </div>

          <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-100">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800"><Play size={20} /> Запустити трасування</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Метод</label>
                <select 
                  value={selectedMethod} 
                  onChange={(e) => setSelectedMethod(e.target.value)} 
                  className="w-full border rounded p-2 focus:ring-2 focus:ring-blue-500 outline-none"
                >
                  <option value="Lexical">Лексичний збіг</option>
                  <option value="TF-IDF">TF-IDF аналіз</option>
                  <option value="Semantic">Семантичний (MiniLM)</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1 flex justify-between">
                  <span>Поріг подібності</span>
                  <span className="font-bold text-blue-600">{threshold}</span>
                </label>
                <input 
                  type="range" 
                  step="0.05" 
                  min="0" 
                  max="1" 
                  value={threshold} 
                  onChange={(e) => setThreshold(parseFloat(e.target.value))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                />
              </div>
              <button 
                onClick={handleRunTracing} 
                className="w-full bg-green-600 text-white p-2 rounded font-bold hover:bg-green-700 transition shadow-sm"
              >
                Виконати алгоритм
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-100">
        <h2 className="text-xl font-bold mb-4 text-gray-800">Деталі вимог</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {requirements.map((r) => (
            <div key={r._id} className="p-4 border border-gray-100 rounded-lg hover:border-blue-300 hover:bg-blue-50 transition group shadow-sm bg-white">
              <div className="font-bold text-blue-600 mb-2 flex justify-between items-center">
                <span>{r.custom_id}</span>
                <span className="text-[10px] text-gray-400 font-normal">{r.file_name}</span>
              </div>
              <div className="text-sm text-gray-700 leading-relaxed">{r.text}</div>
            </div>
          ))}
          {requirements.length === 0 && <p className="text-gray-500 italic col-span-full">Вимог поки не завантажено.</p>}
        </div>
      </div>
    </div>
  );
};

export default ProjectDetails;
