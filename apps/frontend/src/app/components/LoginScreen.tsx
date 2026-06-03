// src/screens/LoginScreen.tsx
import { useState } from "react";
import { motion } from "motion/react";
import { Droplet, Mail, Lock, Eye, EyeOff, Activity } from "lucide-react";

import {
  loginWithPassword,
  saveAuthToken,
  saveAuthUser,
} from "../../services/authService";

interface LoginScreenProps {
  onLogin: () => void;
  onSwitchToRegister: () => void;
}

const DEFAULT_EMAIL = "admin@aquaguardian.com";
const DEFAULT_PASSWORD = "aquaguardian123";

const DEFAULT_AUTH = {
  access_token: "dev-aquaguardian-token",
  token_type: "bearer",
};

const DEFAULT_USER = {
  id: "dev-admin",
  name: "AquaGuardian Admin",
  email: DEFAULT_EMAIL,
  role: "admin",
};

export function LoginScreen({ onLogin, onSwitchToRegister }: LoginScreenProps) {
  const [email, setEmail] = useState(DEFAULT_EMAIL);
  const [password, setPassword] = useState(DEFAULT_PASSWORD);

  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");

  const [formError, setFormError] = useState("");

  const [isLoading, setIsLoading] = useState(false);

  const validateEmail = (value: string) => {
    if (!value) {
      setEmailError("El correo electrónico es requerido");
      return false;
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailRegex.test(value)) {
      setEmailError("Por favor ingresa un correo válido");
      return false;
    }

    setEmailError("");
    return true;
  };

  const validatePassword = (value: string) => {
    if (!value) {
      setPasswordError("La contraseña es requerida");
      return false;
    }

    if (value.length < 8) {
      setPasswordError("La contraseña debe tener al menos 8 caracteres");
      return false;
    }

    setPasswordError("");
    return true;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    setFormError("");

    const isEmailValid = validateEmail(email);
    const isPasswordValid = validatePassword(password);

    if (!isEmailValid || !isPasswordValid) return;

    setIsLoading(true);

    try {
      const normalizedEmail = email.trim().toLowerCase();

      if (
        normalizedEmail === DEFAULT_EMAIL &&
        password === DEFAULT_PASSWORD
      ) {
        saveAuthToken(DEFAULT_AUTH as any, rememberMe);
        saveAuthUser(DEFAULT_USER as any, rememberMe);
        onLogin();
        return;
      }

      const { auth, user } = await loginWithPassword(
        normalizedEmail,
        password
      );

      saveAuthToken(auth, rememberMe);
      saveAuthUser(user, rememberMe);

      onLogin();
    } catch (e: any) {
      setFormError(
        e?.response?.data?.detail ||
          e?.message ||
          `Credenciales inválidas. Usa ${DEFAULT_EMAIL} / ${DEFAULT_PASSWORD} para modo demo.`
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0B2A4A] via-[#0E3A5D] to-[#1a4d6d] relative flex items-center justify-center p-6 overflow-hidden">
      {/* Animated Background Elements */}
      <div className="absolute inset-0">
        {/* Grid Pattern */}
        <div className="absolute inset-0 opacity-10">
          <div
            className="absolute inset-0"
            style={{
              backgroundImage:
                "radial-gradient(circle at 2px 2px, white 1px, transparent 0)",
              backgroundSize: "40px 40px",
            }}
          />
        </div>

        {/* Floating Gradient Orbs */}
        <div className="absolute top-20 left-10 w-72 h-72 bg-[#3FA9F5] rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-pulse" />
        <div
          className="absolute top-40 right-20 w-96 h-96 bg-[#2ECC71] rounded-full mix-blend-multiply filter blur-3xl opacity-15 animate-pulse"
          style={{ animationDelay: "2s" }}
        />
        <div
          className="absolute bottom-20 left-1/3 w-80 h-80 bg-[#F1C40F] rounded-full mix-blend-multiply filter blur-3xl opacity-10 animate-pulse"
          style={{ animationDelay: "4s" }}
        />

        {/* Floating Icons */}
        <motion.div
          animate={{ y: [0, -20, 0], opacity: [0.1, 0.3, 0.1] }}
          transition={{ duration: 6, repeat: Infinity }}
          className="absolute top-32 right-1/4"
        >
          <Droplet className="w-24 h-24 text-[#3FA9F5] opacity-10" />
        </motion.div>

        <motion.div
          animate={{ y: [0, 20, 0], opacity: [0.1, 0.2, 0.1] }}
          transition={{ duration: 8, repeat: Infinity, delay: 2 }}
          className="absolute bottom-40 left-1/4"
        >
          <Activity className="w-32 h-32 text-[#2ECC71] opacity-10" />
        </motion.div>
      </div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="w-full max-w-md relative z-10"
      >
        {/* Card */}
        <div className="bg-white rounded-2xl shadow-2xl overflow-hidden">
          {/* Header */}
          <div className="bg-gradient-to-r from-[#0B2A4A] to-[#0E3A5D] p-8 text-center">
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.2, type: "spring" }}
              className="w-16 h-16 bg-gradient-to-br from-[#3FA9F5] to-[#2ECC71] rounded-2xl flex items-center justify-center mx-auto mb-4"
            >
              <Droplet className="w-8 h-8 text-white" />
            </motion.div>

            <h1 className="text-white text-2xl mb-2">
              Bienvenido a AquaGuardian
            </h1>

            <p className="text-white/70 text-sm">
              Sistema Inteligente de Monitoreo Acuícola
            </p>
          </div>

          {/* Body */}
          <div className="p-8 space-y-5">
            {/* Demo credentials */}
            <div className="bg-[#EAF6FF] border border-[#3FA9F5]/30 rounded-lg p-3 text-sm text-[#0B2A4A]">
              <p className="font-medium mb-1">Modo demo</p>
              <p>
                <span className="font-medium">Correo:</span> {DEFAULT_EMAIL}
              </p>
              <p>
                <span className="font-medium">Contraseña:</span>{" "}
                {DEFAULT_PASSWORD}
              </p>
            </div>

            {/* Login directo */}
            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Email Input */}
              <div>
                <label className="block text-sm text-gray-700 mb-2">
                  Correo Electrónico / Usuario
                </label>

                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />

                  <input
                    type="email"
                    value={email}
                    onChange={(e) => {
                      setEmail(e.target.value);
                      if (emailError) validateEmail(e.target.value);
                    }}
                    onBlur={(e) => validateEmail(e.target.value)}
                    className={`w-full pl-11 pr-4 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                      emailError
                        ? "border-[#E74C3C] focus:border-[#E74C3C]"
                        : "border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10"
                    }`}
                    placeholder={DEFAULT_EMAIL}
                    autoComplete="email"
                  />
                </div>

                {emailError && (
                  <motion.p
                    initial={{ opacity: 0, y: -5 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="text-xs text-[#E74C3C] mt-1"
                  >
                    {emailError}
                  </motion.p>
                )}
              </div>

              {/* Password Input */}
              <div>
                <label className="block text-sm text-gray-700 mb-2">
                  Contraseña
                </label>

                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />

                  <input
                    type={showPassword ? "text" : "password"}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (passwordError) validatePassword(e.target.value);
                    }}
                    onBlur={(e) => validatePassword(e.target.value)}
                    className={`w-full pl-11 pr-11 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                      passwordError
                        ? "border-[#E74C3C] focus:border-[#E74C3C]"
                        : "border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10"
                    }`}
                    placeholder="••••••••"
                    autoComplete="current-password"
                  />

                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600 transition-colors"
                    aria-label={
                      showPassword
                        ? "Ocultar contraseña"
                        : "Mostrar contraseña"
                    }
                  >
                    {showPassword ? (
                      <EyeOff className="w-5 h-5" />
                    ) : (
                      <Eye className="w-5 h-5" />
                    )}
                  </button>
                </div>

                {passwordError && (
                  <motion.p
                    initial={{ opacity: 0, y: -5 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="text-xs text-[#E74C3C] mt-1"
                  >
                    {passwordError}
                  </motion.p>
                )}
              </div>

              {/* Remember Me & Forgot Password */}
              <div className="flex items-center justify-between">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="w-4 h-4 text-[#3FA9F5] border-gray-300 rounded focus:ring-[#3FA9F5] focus:ring-2"
                  />

                  <span className="text-sm text-gray-600">Recordarme</span>
                </label>

                <button
                  type="button"
                  className="text-sm text-[#3FA9F5] hover:text-[#0E3A5D] transition-colors"
                  onClick={() =>
                    alert("Implementa /auth/forgot-password cuando quieras 🙂")
                  }
                >
                  ¿Olvidaste tu contraseña?
                </button>
              </div>

              {formError && (
                <motion.p
                  initial={{ opacity: 0, y: -5 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="text-xs text-[#E74C3C]"
                >
                  {formError}
                </motion.p>
              )}

              {/* Submit Button */}
              <motion.button
                type="submit"
                disabled={isLoading}
                whileHover={{ scale: isLoading ? 1 : 1.02 }}
                whileTap={{ scale: isLoading ? 1 : 0.98 }}
                className="w-full bg-[#3FA9F5] text-white py-3 rounded-lg hover:bg-[#3FA9F5]/90 transition-all shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <div className="flex items-center justify-center gap-2">
                    <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    <span>Iniciando sesión...</span>
                  </div>
                ) : (
                  "Iniciar Sesión"
                )}
              </motion.button>
            </form>

            {/* Create Account */}
            <div className="text-center">
              <p className="text-sm text-gray-600">
                ¿No tienes una cuenta?{" "}
                <button
                  type="button"
                  onClick={onSwitchToRegister}
                  className="text-[#3FA9F5] hover:text-[#0E3A5D] transition-colors"
                >
                  Crear cuenta
                </button>
              </p>
            </div>
          </div>

          {/* Footer */}
          <div className="bg-gray-50 px-8 py-4 border-t border-gray-100">
            <p className="text-xs text-gray-500 text-center">
              Sistema de Acceso Seguro | AquaGuardian Platform
            </p>
          </div>
        </div>

        {/* Bottom Text */}
        <p className="text-white/60 text-xs text-center mt-6">
          Protegido con encriptación de grado industrial
        </p>
      </motion.div>
    </div>
  );
}