import React, { useState, useEffect, useMemo } from "react";
import { useParams } from "react-router-dom";
import { projectApi, tracingApi } from "../api/api";
import Graph from "../components/Graph";
import TraceabilityMatrix from "../components/Matrix";
import { MarkerType } from "reactflow";
import {
  Upload,
  Play,
  Download,
  BarChart2,
  Table as TableIcon,
  Share2,
  Trash2,
  Edit2,
  Check,
  X,
  Plus,
} from "lucide-react";

const ProjectDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<any>(null);
  const [requirements, setRequirements] = useState<any[]>([]);
  const [experiments, setExperiments] = useState<any[]>([]);
  const [links, setLinks] = useState<any[]>([]);
  const [previewLinks, setPreviewLinks] = useState<any[] | null>(null);
  const [selectedMethod, setSelectedMethod] = useState("TF-IDF");
  const [threshold, setThreshold] = useState(0.1);
  const [view, setView] = useState<"graph" | "matrix" | "stats">("graph");
  const [uploadFile, setUploadFile] = useState<File | null>(null);

  // Requirement Editing & Manual Adding State
  const [editingReqId, setEditingId] = useState<string | null>(null);
  const [editReqText, setEditReqText] = useState("");
  const [editReqCustomId, setEditReqCustomId] = useState("");
  const [showAddForm, setShowAddForm] = useState(false);
  const [newReqText, setNewReqText] = useState("");
  const [newReqCustomId, setNewReqCustomId] = useState("");

  const [selectedReqs, setSelectedReqs] = useState<Set<string>>(new Set());
  const [selectedExps, setSelectedExps] = useState<Set<string>>(new Set());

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
      setSelectedReqs(new Set());
      setSelectedExps(new Set());
    } catch (err) {
      console.error(err);
    }
  };

  const handleRunTracing = async () => {
    try {
      const response = await tracingApi.runTracing(id!, {
        method: selectedMethod,
        threshold,
      });
      setPreviewLinks(response.data.links || []);
      const e = await tracingApi.getExperiments(id!);
      setExperiments(e.data);
      alert(
        "Трасування виконано! Результати відображено у режимі попереднього перегляду (жовтим).",
      );
    } catch (err) {
      alert("Помилка виконання трасування");
    }
  };

  const handleApplyExperiment = async (expId: string) => {
    try {
      await tracingApi.applyExperiment(id!, expId);
      setPreviewLinks(null);
      alert("Зв’язки експерименту успішно застосовано до проєкту!");
      fetchData();
    } catch (err) {
      alert("Не вдалося застосувати експеримент");
    }
  };

  const handleDeleteAllLinks = async () => {
    if (
      window.confirm(
        "Ви впевнені, що хочете видалити УСІ зв’язки в цьому проєкті?",
      )
    ) {
      try {
        await tracingApi.deleteAllLinks(id!);
        fetchData();
      } catch (err) {
        alert("Помилка видалення зв’язків");
      }
    }
  };

  const handleDeleteExpsBatch = async () => {
    if (
      window.confirm(`Видалити ${selectedExps.size} обраних експериментів?`)
    ) {
      try {
        await tracingApi.deleteExperimentsBatch(id!, Array.from(selectedExps));
        fetchData();
      } catch (err) {
        alert("Помилка видалення експериментів");
      }
    }
  };

  const handleDeleteAllExperiments = async () => {
    if (
      window.confirm(
        "Ви впевнені, що хочете видалити УСІ експерименти та їх результати? Ця дія не вплине на поточні зв’язки проєкту.",
      )
    ) {
      try {
        await tracingApi.deleteAllExperiments(id!);
        fetchData();
      } catch (err) {
        alert("Помилка видалення експериментів");
      }
    }
  };

  const toggleExpSelect = (expId: string) => {
    const newSelection = new Set(selectedExps);
    if (newSelection.has(expId)) {
      newSelection.delete(expId);
    } else {
      newSelection.add(expId);
    }
    setSelectedExps(newSelection);
  };

  const handleUpload = async () => {
    if (!uploadFile) return;
    try {
      await projectApi.uploadArtifacts(id!, uploadFile);
      setUploadFile(null);
      fetchData();
    } catch (err) {
      alert("Завантаження не вдалося");
    }
  };

  const handleAddManual = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newReqText.trim()) return;
    try {
      await projectApi.addRequirementManual(id!, {
        text: newReqText,
        custom_id: newReqCustomId || `REQ-${requirements.length + 1}`,
        file_name: "Manual",
      });
      setNewReqText("");
      setNewReqCustomId("");
      setShowAddForm(false);
      fetchData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleExport = async () => {
    try {
      const response = await tracingApi.exportCsv(id!);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `traceability_${project.name}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      alert("Помилка експорту файлу");
    }
  };

  const onToggleLink = async (
    sourceId: string,
    targetId: string,
    exists: boolean,
  ) => {
    try {
      if (exists) {
        await tracingApi.deleteLinksBetween(id!, sourceId, targetId);
      } else {
        await tracingApi.addManualLink(id!, {
          source_id: sourceId,
          target_id: targetId,
          similarity_score: 1.0,
          method: "Ручний",
        });
      }
      fetchData();
    } catch (err) {
      alert("Дія не вдалася");
    }
  };

  const handleDeleteReq = async (reqId: string) => {
    if (window.confirm("Видалити цю вимогу та всі її зв'язки?")) {
      try {
        await projectApi.deleteRequirement(id!, reqId);
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const startEditReq = (r: any) => {
    setEditingId(r._id);
    setEditReqText(r.text);
    setEditReqCustomId(r.custom_id);
  };

  const handleUpdateReq = async () => {
    try {
      await projectApi.updateRequirement(id!, editingReqId!, {
        text: editReqText,
        custom_id: editReqCustomId,
        file_name: "Updated",
      });
      setEditingId(null);
      fetchData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteAllRequirements = async () => {
    if (
      window.confirm(
        "Ви впевнені, що хочете видалити УСІ вимоги цього проєкту? Цю дію неможливо скасувати.",
      )
    ) {
      try {
        await projectApi.deleteRequirements(id!);
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const handleDeleteSelected = async () => {
    if (window.confirm(`Видалити ${selectedReqs.size} обраних вимог?`)) {
      try {
        await projectApi.deleteRequirementsBatch(id!, Array.from(selectedReqs));
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const toggleSelect = (reqId: string) => {
    const newSelection = new Set(selectedReqs);
    if (newSelection.has(reqId)) {
      newSelection.delete(reqId);
    } else {
      newSelection.add(reqId);
    }
    setSelectedReqs(newSelection);
  };

  const handleDeleteExperiment = async (expId: string) => {
    if (window.confirm("Видалити цей експеримент та всі його результати?")) {
      try {
        await tracingApi.deleteExperiment(id!, expId);
        fetchData();
      } catch (err) {
        console.error(err);
      }
    }
  };

  const nodes = useMemo(() => {
    return requirements.map((r) => ({
      id: r._id,
      data: {
        label: r.custom_id,
        fullText: r.text,
      },
      position: { x: 0, y: 0 },
    }));
  }, [requirements]);

  const onConnect = async (params: any) => {
    try {
      await tracingApi.addManualLink(id!, {
        source_id: params.source,
        target_id: params.target,
        similarity_score: 1.0,
        method: "Ручний",
      });
      fetchData();
    } catch (err) {
      alert("Не вдалося створити зв’язок");
    }
  };

  const onEdgeDelete = async (edgeId: string) => {
    try {
      if (previewLinks?.some((l) => l._id === edgeId)) {
        setPreviewLinks(previewLinks.filter((l) => l._id !== edgeId));
        return;
      }
      await tracingApi.deleteLink(id!, edgeId);
      fetchData();
    } catch (err) {
      alert("failed to delete link");
    }
  };

  const onEdgeAccept = async (edgeId: string) => {
    try {
      await tracingApi.acceptLink(id!, edgeId);
      // Remove from preview if it was there
      if (previewLinks) {
        setPreviewLinks(previewLinks.filter((l) => l._id !== edgeId));
      }
      fetchData();
    } catch (err) {
      alert("failed to accept link");
    }
  };

  const allLinks = useMemo(() => {
    const baseLinks = links || [];
    const preview = previewLinks || [];
    const combined = [...baseLinks];
    preview.forEach((pl) => {
      if (
        !combined.some(
          (bl) =>
            (bl.source_id === pl.source_id && bl.target_id === pl.target_id) ||
            (bl.source_id === pl.target_id && bl.target_id === pl.source_id),
        )
      ) {
        combined.push(pl);
      }
    });
    return combined;
  }, [links, previewLinks]);

  const edges = useMemo(() => {
    return allLinks.map((l) => {
      const isPreview = previewLinks?.some((pl) => pl._id === l._id);
      const isManual = l.is_manual || l.method === "Ручний";
      const isApplied = l.is_applied;

      let label = l.similarity_score.toFixed(2);
      if (isManual) label = "Ручний";

      let strokeColor = "#3b82f6";
      if (isPreview) strokeColor = "#fbbf24";
      if (isManual) strokeColor = "#10b981";
      if (isApplied) strokeColor = "#6366f1";

      return {
        id: l._id,
        source: l.source_id,
        target: l.target_id,
        label: label,
        animated: isPreview,
        markerEnd: {
          type: MarkerType.ArrowClosed,
          color: strokeColor,
        },
        style: {
          stroke: strokeColor,
          strokeDasharray: isPreview ? "5,5" : "none",
          strokeWidth: isPreview ? 2 : 1.5,
        },
        data: {
          method: l.method,
          isManual,
          isApplied,
          isPreview,
          score: l.similarity_score,
        },
      };
    });
  }, [allLinks, previewLinks]);

  if (!project)
    return (
      <div className="flex justify-center mt-20 italic text-blue-600">
        Завантаження...
      </div>
    );

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start bg-white p-6 rounded-lg shadow-sm border border-gray-100">
        <div className="flex-1">
          <h1 className="text-3xl font-bold text-gray-900">{project.name}</h1>
          <p className="text-gray-500 mt-1 max-w-2xl">
            {project.description || "Без опису"}
          </p>
        </div>
        <div className="flex gap-2">
          {previewLinks && (
            <button
              onClick={() => setPreviewLinks(null)}
              className="mt-4 md:mt-0 flex items-center gap-2 bg-yellow-50 hover:bg-yellow-100 p-2 px-4 rounded transition font-bold text-yellow-700 border border-yellow-200"
            >
              <X size={18} /> Прибрати попередній перегляд
            </button>
          )}
          <button
            onClick={handleExport}
            className="mt-4 md:mt-0 flex items-center gap-2 bg-gray-100 hover:bg-gray-200 p-2 px-4 rounded transition font-medium text-gray-700"
          >
            <Download size={18} /> Експорт CSV
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-100">
            <div className="flex gap-4 mb-4 border-b overflow-x-auto scrollbar-hide justify-between items-center">
              <div className="flex gap-4">
                <button
                  onClick={() => setView("graph")}
                  className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all ${view === "graph" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                >
                  <Share2 size={18} /> Граф
                </button>
                <button
                  onClick={() => setView("matrix")}
                  className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all ${view === "matrix" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                >
                  <TableIcon size={18} /> Матриця
                </button>
                <button
                  onClick={() => setView("stats")}
                  className={`pb-2 px-4 flex items-center gap-2 whitespace-nowrap transition-all ${view === "stats" ? "border-b-2 border-blue-600 text-blue-600 font-bold" : "text-gray-500 hover:text-gray-700"}`}
                >
                  <BarChart2 size={18} /> Статистика
                </button>
              </div>

              <div className="pb-2 flex gap-2">
                {links.length > 0 && (
                  <button
                    onClick={handleDeleteAllLinks}
                    className="flex items-center gap-1 text-xs bg-red-50 text-red-600 p-1.5 px-3 rounded-lg hover:bg-red-100 transition font-bold"
                    title="Видалити всі зв’язки"
                  >
                    <Trash2 size={14} /> Видалити всі зв’язки
                  </button>
                )}
                {selectedExps.size > 0 && (
                  <button
                    onClick={handleDeleteExpsBatch}
                    className="flex items-center gap-1 text-xs bg-red-600 text-white p-1.5 px-3 rounded-lg hover:bg-red-700 transition font-bold shadow-sm"
                  >
                    <Trash2 size={14} /> Видалити обрані експерименти (
                    {selectedExps.size})
                  </button>
                )}
                {experiments.length > 0 && (
                  <button
                    onClick={handleDeleteAllExperiments}
                    className="flex items-center gap-1 text-xs bg-red-50 text-red-600 p-1.5 px-3 rounded-lg hover:bg-red-100 transition font-bold"
                    title="Видалити всю історію"
                  >
                    <Trash2 size={14} /> Видалити всі експерименти
                  </button>
                )}
              </div>
            </div>

            <div className="min-h-[500px]">
              {view === "graph" && (
                <Graph
                  nodes={nodes}
                  edges={edges}
                  onConnect={onConnect}
                  onEdgeDelete={onEdgeDelete}
                  onEdgeAccept={onEdgeAccept}
                />
              )}
              {view === "matrix" && (
                <TraceabilityMatrix
                  requirements={requirements}
                  links={allLinks}
                  onToggleLink={onToggleLink}
                  onAcceptLink={onEdgeAccept}
                />
              )}
              {view === "stats" && (
                <div className="overflow-x-auto">
                  <table className="min-w-full divide-y divide-gray-200">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider w-10">
                          <Check size={14} />
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Метод
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Поріг
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Час (с)
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Знайдено зв'язків
                        </th>
                        <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                          Дії
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white divide-y divide-gray-200">
                      {experiments.map((e) => (
                        <tr
                          key={e._id}
                          className={`hover:bg-gray-50 group ${selectedExps.has(e._id) ? "bg-blue-50/50" : ""}`}
                        >
                          <td className="px-4 py-2">
                            <input
                              type="checkbox"
                              checked={selectedExps.has(e._id)}
                              onChange={() => toggleExpSelect(e._id)}
                              className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
                            />
                          </td>
                          <td className="px-4 py-2 text-sm text-gray-900 font-medium">
                            {e.method}
                          </td>
                          <td className="px-4 py-2 text-sm text-gray-500">
                            {e.threshold}
                          </td>
                          <td className="px-4 py-2 text-sm text-gray-500">
                            {e.execution_time.toFixed(4)}
                          </td>
                          <td className="px-4 py-2 text-sm text-gray-500">
                            <span className="bg-gray-100 px-2 py-0.5 rounded-full text-xs font-bold text-gray-600">
                              {e.link_count}
                            </span>
                          </td>
                          <td className="px-4 py-2 text-right">
                            <div className="flex justify-end gap-2">
                              <button
                                onClick={async () => {
                                  const response = await tracingApi.getLinks(
                                    id!,
                                    e._id,
                                  );
                                  setPreviewLinks(response.data);
                                  setView("graph");
                                }}
                                className="flex items-center gap-1 text-xs bg-yellow-50 text-yellow-700 p-1.5 px-3 rounded-lg hover:bg-yellow-100 transition font-bold"
                                title="Подивитися зв’язки на графі"
                              >
                                <Share2 size={14} /> Перегляд
                              </button>
                              <button
                                onClick={() => handleApplyExperiment(e._id)}
                                className="flex items-center gap-1 text-xs bg-blue-50 text-blue-600 p-1.5 px-3 rounded-lg hover:bg-blue-100 transition font-bold"
                                title="Зробити ці зв’язки постійними"
                              >
                                <Check size={14} /> Застосувати
                              </button>
                              <button
                                onClick={() => handleDeleteExperiment(e._id)}
                                className="text-gray-400 hover:text-red-600 transition-colors p-1.5"
                                title="Видалити експеримент"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                      {experiments.length === 0 && (
                        <tr>
                          <td
                            colSpan={6}
                            className="px-4 py-10 text-center text-gray-500 italic"
                          >
                            Експериментів поки не проведено.
                          </td>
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
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
              <Upload size={20} /> Завантажити артефакти
            </h2>
            <div className="border-2 border-dashed border-gray-200 rounded-lg p-4 text-center hover:border-blue-300 transition-colors cursor-pointer relative">
              <input
                type="file"
                onChange={(e) =>
                  setUploadFile(e.target.files ? e.target.files[0] : null)
                }
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
              <div className="flex flex-col items-center">
                <Upload className="text-gray-400 mb-2" size={32} />
                <p className="text-sm text-gray-500">
                  {uploadFile
                    ? uploadFile.name
                    : "Натисніть або перетягніть файл (.txt)"}
                </p>
              </div>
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
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2 text-gray-800">
              <Play size={20} /> Запустити трасування
            </h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Метод
                </label>
                <select
                  value={selectedMethod}
                  onChange={(e) => setSelectedMethod(e.target.value)}
                  className="w-full border rounded p-2 focus:ring-2 focus:ring-blue-500 outline-none"
                >
                  {/* <option value="Lexical">Лексичний збіг</option> */}
                  <option value="TF-IDF">TF-IDF аналіз</option>
                  <option value="LSA">LSA (латентно-семантичний)</option>
                  <option value="BERT">BERT (семантичний трансформер)</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1 flex justify-between items-center">
                  <span>Поріг подібності (0-1)</span>
                  <input
                    type="number"
                    step="0.01"
                    value={threshold}
                    onChange={(e) => setThreshold(parseFloat(e.target.value))}
                    className={`w-24 border rounded p-1 text-center font-bold outline-none transition-all ${
                      threshold < 0 || threshold > 1 || isNaN(threshold)
                        ? "border-red-500 text-red-600 focus:ring-red-500 bg-red-50"
                        : "border-gray-200 text-blue-600 focus:ring-blue-500"
                    }`}
                  />
                </label>
                <input
                  type="range"
                  step="0.001"
                  min="0"
                  max="1"
                  value={
                    isNaN(threshold)
                      ? 0
                      : threshold > 1
                        ? 1
                        : threshold < 0
                          ? 0
                          : threshold
                  }
                  onChange={(e) => setThreshold(parseFloat(e.target.value))}
                  className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-blue-600"
                />
                {(threshold < 0 || threshold > 1) && (
                  <p className="text-red-500 text-[10px] mt-1 font-bold">
                    Значення має бути від 0 до 1
                  </p>
                )}
              </div>
              <button
                onClick={handleRunTracing}
                disabled={threshold < 0 || threshold > 1 || isNaN(threshold)}
                className="w-full bg-green-600 text-white p-2 rounded font-bold hover:bg-green-700 transition shadow-sm disabled:bg-gray-300 disabled:cursor-not-allowed disabled:text-gray-500"
              >
                Виконати алгоритм
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-white p-6 rounded-lg shadow-sm border border-gray-100">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-xl font-bold text-gray-800 flex items-center gap-2">
            <span>Деталі вимог</span>
            <span className="text-sm font-normal text-gray-500 bg-gray-100 px-2 py-0.5 rounded-full">
              {requirements.length}
            </span>
          </h2>
          <div className="flex gap-2">
            {selectedReqs.size > 0 && (
              <button
                onClick={handleDeleteSelected}
                className="flex items-center gap-1 text-sm bg-red-600 text-white p-2 px-3 rounded-lg hover:bg-red-700 transition font-bold shadow-sm animate-in fade-in zoom-in duration-200"
              >
                <Trash2 size={16} /> Видалити обрані ({selectedReqs.size})
              </button>
            )}
            {requirements.length > 0 && (
              <button
                onClick={handleDeleteAllRequirements}
                className="flex items-center gap-1 text-sm bg-red-50 text-red-600 p-2 px-3 rounded-lg hover:bg-red-100 transition font-bold"
              >
                <Trash2 size={16} /> Видалити всі
              </button>
            )}
            <button
              onClick={() => setShowAddForm(!showAddForm)}
              className="flex items-center gap-1 text-sm bg-blue-50 text-blue-600 p-2 px-3 rounded-lg hover:bg-blue-100 transition font-bold"
            >
              <Plus size={16} /> Додати вимогу
            </button>
          </div>
        </div>

        {showAddForm && (
          <form
            onSubmit={handleAddManual}
            className="mb-6 p-6 border-2 border-blue-100 rounded-xl bg-blue-50/20 space-y-4 animate-in fade-in slide-in-from-top-4 duration-300"
          >
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="md:col-span-1">
                <label className="block text-xs font-bold text-gray-500 uppercase mb-1">
                  ID (опційно)
                </label>
                <input
                  className="w-full border p-2 rounded-lg bg-white outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="напр. REQ-001"
                  value={newReqCustomId}
                  onChange={(e) => setNewReqCustomId(e.target.value)}
                />
              </div>
              <div className="md:col-span-3">
                <label className="block text-xs font-bold text-gray-500 uppercase mb-1">
                  Текст вимоги
                </label>
                <input
                  className="w-full border p-2 rounded-lg bg-white outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="Введіть зміст вимоги..."
                  value={newReqText}
                  onChange={(e) => setNewReqText(e.target.value)}
                  required
                />
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setShowAddForm(false)}
                className="px-4 py-2 text-gray-600 hover:bg-gray-100 rounded-lg font-medium"
              >
                Скасувати
              </button>
              <button
                type="submit"
                className="px-6 py-2 bg-blue-600 text-white rounded-lg font-bold hover:bg-blue-700 shadow-sm transition"
              >
                Зберегти вимогу
              </button>
            </div>
          </form>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {requirements.map((r) => (
            <div
              key={r._id}
              className="p-4 border border-gray-100 rounded-lg hover:border-blue-200 hover:bg-blue-50/30 transition-all group shadow-sm bg-white relative flex flex-col justify-between"
            >
              {editingReqId === r._id ? (
                <div className="space-y-2">
                  <input
                    className="w-full border p-1.5 text-sm font-bold rounded bg-white"
                    value={editReqCustomId}
                    onChange={(e) => setEditReqCustomId(e.target.value)}
                  />
                  <textarea
                    className="w-full border p-1.5 text-sm rounded h-28 bg-white"
                    value={editReqText}
                    onChange={(e) => setEditReqText(e.target.value)}
                  />
                  <div className="flex justify-end gap-2 pt-1">
                    <button
                      onClick={handleUpdateReq}
                      className="flex items-center gap-1 bg-green-600 text-white px-3 py-1 rounded text-xs font-bold"
                    >
                      <Check size={14} /> Зберегти
                    </button>
                    <button
                      onClick={() => setEditingId(null)}
                      className="flex items-center gap-1 bg-gray-200 text-gray-700 px-3 py-1 rounded text-xs font-bold"
                    >
                      <X size={14} /> Скасувати
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="absolute top-2 left-2 z-10">
                    <input
                      type="checkbox"
                      checked={selectedReqs.has(r._id)}
                      onChange={() => toggleSelect(r._id)}
                      className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500 cursor-pointer"
                    />
                  </div>
                  <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                    <button
                      onClick={() => startEditReq(r)}
                      className="p-1.5 text-gray-400 hover:text-blue-600 hover:bg-white rounded shadow-sm border border-transparent hover:border-blue-100 transition"
                      title="Редагувати"
                    >
                      <Edit2 size={14} />
                    </button>
                    <button
                      onClick={() => handleDeleteReq(r._id)}
                      className="p-1.5 text-gray-400 hover:text-red-600 hover:bg-white rounded shadow-sm border border-transparent hover:border-red-100 transition"
                      title="Видалити"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                  <div className="pl-6">
                    <div className="font-bold text-blue-600 mb-2 flex justify-between items-center pr-10">
                      <span>{r.custom_id}</span>
                    </div>
                    <div className="text-sm text-gray-700 leading-relaxed line-clamp-4 group-hover:line-clamp-none transition-all">
                      {r.text}
                    </div>
                  </div>
                </>
              )}
            </div>
          ))}
          {requirements.length === 0 && (
            <p className="text-gray-500 italic col-span-full py-10 text-center bg-gray-50 rounded-xl border border-dashed border-gray-200">
              Вимог поки не завантажено.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

export default ProjectDetails;
