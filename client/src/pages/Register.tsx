import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { authApi } from "../api/api";

const Register: React.FC = () => {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (password.length < 8) {
      setError("Пароль повинен містити не менше 8 символів");
      return;
    }
    try {
      await authApi.register({ username, password });
      navigate("/login");
    } catch (err: any) {
      if (err.response?.status === 422) {
        setError("Некоректні дані. Перевірте довжину пароля (мін. 8 символів)");
      } else {
        setError(
          "Помилка реєстрації. Можливо, це ім’я користувача вже зайняте.",
        );
      }
    }
  };

  return (
    <div className="max-w-md mx-auto mt-20 p-6 bg-white rounded-lg shadow-md border border-gray-100">
      <h2 className="text-2xl font-bold mb-6 text-center text-gray-800">
        Реєстрація
      </h2>
      {error && (
        <p className="text-red-500 mb-4 text-sm text-center bg-red-50 p-2 rounded">
          {error}
        </p>
      )}
      <form onSubmit={handleSubmit}>
        <div className="mb-4">
          <label className="block mb-1 text-sm font-medium text-gray-700">
            Ім’я користувача
          </label>
          <input
            className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </div>
        <div className="mb-6">
          <label className="block mb-1 text-sm font-medium text-gray-700">
            Пароль
          </label>
          <input
            type="password"
            className="w-full border p-2 rounded focus:ring-2 focus:ring-blue-500 outline-none"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>
        <button className="w-full bg-green-600 text-white p-2 rounded font-bold hover:bg-green-700 transition">
          Зареєструватися
        </button>
      </form>
      <p className="mt-4 text-center text-sm text-gray-600">
        Вже маєте акаунт?{" "}
        <Link to="/login" className="text-blue-600 hover:underline">
          Увійти
        </Link>
      </p>
    </div>
  );
};

export default Register;
