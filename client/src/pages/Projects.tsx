import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { projectApi } from '../api/api';

const Projects: React.FC = () => {
  const [projects, setProjects] = useState<any[]>([]);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');

  useEffect(() => {
    fetchProjects();
  }, []);

  const fetchProjects = async () => {
    try {
      const res = await projectApi.getProjects();
      setProjects(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await projectApi.createProject({ name, description });
      setName('');
      setDescription('');
      fetchProjects();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="space-y-8">
      <h1 className="text-3xl font-bold text-gray-900">Мої Проєкти</h1>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-1">
          <h2 className="text-xl font-bold mb-4 text-gray-800">Створити новий проєкт</h2>
          <form onSubmit={handleCreate} className="bg-white p-6 rounded-lg shadow-sm border border-gray-100">
            <div className="mb-4">
              <label className="block mb-1 text-sm font-medium text-gray-700">Назва проєкту</label>
              <input 
                className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none"
                value={name} 
                onChange={e => setName(e.target.value)} 
                required 
              />
            </div>
            <div className="mb-4">
              <label className="block mb-1 text-sm font-medium text-gray-700">Опис</label>
              <textarea 
                className="w-full border p-2 rounded h-24 focus:ring-2 focus:ring-blue-500 outline-none"
                value={description} 
                onChange={e => setDescription(e.target.value)} 
              />
            </div>
            <button className="w-full bg-blue-600 text-white p-2 rounded font-bold hover:bg-blue-700 transition">Створити</button>
          </form>
        </div>

        <div className="lg:col-span-2">
          <h2 className="text-xl font-bold mb-4 text-gray-800">Існуючі проєкти</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {projects.map(p => (
              <div key={p._id} className="bg-white p-6 rounded-lg shadow-sm border-l-4 border-blue-600 border border-gray-100 flex flex-col justify-between">
                <div>
                  <h3 className="text-lg font-bold text-gray-900 mb-2">{p.name}</h3>
                  <p className="text-gray-500 text-sm mb-4 line-clamp-3">{p.description || 'Немає опису'}</p>
                </div>
                <Link to={`/projects/${p._id}`} className="text-blue-600 font-bold hover:text-blue-800 transition flex items-center gap-1">
                  Переглянути деталі &rarr;
                </Link>
              </div>
            ))}
            {projects.length === 0 && <p className="text-gray-500 italic col-span-2">Проєктів поки немає.</p>}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Projects;
