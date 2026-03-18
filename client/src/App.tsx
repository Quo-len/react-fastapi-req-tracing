import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import Login from './pages/Login';
import Register from './pages/Register';
import Projects from './pages/Projects';
import ProjectDetails from './pages/ProjectDetails';
import './App.css';

const PrivateRoute = ({ children }: { children: React.ReactNode }) => {
  const token = localStorage.getItem('token');
  return token ? <>{children}</> : <Navigate to="/login" />;
};

function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <nav className="bg-white shadow-sm p-4 mb-4 flex justify-between items-center">
          <h1 className="text-xl font-bold text-blue-600">Інструмент Трасування</h1>
          {localStorage.getItem('token') && (
            <button 
              onClick={() => { localStorage.removeItem('token'); window.location.href = '/login'; }}
              className="text-gray-600 hover:text-red-500 font-medium"
            >
              Вийти
            </button>
          )}
        </nav>
        <div className="container mx-auto px-4 pb-8">
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/projects" element={<PrivateRoute><Projects /></PrivateRoute>} />
            <Route path="/projects/:id" element={<PrivateRoute><ProjectDetails /></PrivateRoute>} />
            <Route path="/" element={<Navigate to="/projects" />} />
          </Routes>
        </div>
      </div>
    </BrowserRouter>
  );
}

export default App;
