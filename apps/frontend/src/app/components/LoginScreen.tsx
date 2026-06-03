import { useState } from "react";
import { motion } from "motion/react";
import { Activity, Droplet, Eye, EyeOff, Lock, Mail } from "lucide-react";

import { loginWithPassword, saveAuthToken, saveAuthUser } from "../../services/authService";

interface LoginScreenProps {
  onLogin: () => void;
  onSwitchToRegister: () => void;
  onNavigate?: (path: string) => void;
}

const DEFAULT_EMAIL = "admin@aquaguardian.com";
const DEFAULT_PASSWORD = "aquaguardian123";

const DEMO_CREDENTIALS = [
  ["Admin", "admin@aquaguardian.com", "aquaguardian123"],
  ["Finca", "finca@aquaguardian.com", "finca12345"],
  ["Tecnico", "tecnico@aquaguardian.com", "tecnico123"],
];

export function LoginScreen({ onLogin, onSwitchToRegister, onNavigate }: LoginScreenProps) {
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
      setEmailError("El correo electronico es requerido");
      return false;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      setEmailError("Por favor ingresa un correo valido");
      return false;
    }
    setEmailError("");
    return true;
  };

  const validatePassword = (value: string) => {
    if (!value) {
      setPasswordError("La contrasena es requerida");
      return false;
    }
    if (value.length < 8) {
      setPasswordError("La contrasena debe tener al menos 8 caracteres");
      return false;
    }
    setPasswordError("");
    return true;
  };

  const pickCredential = (demoEmail: string, demoPassword: string) => {
    setEmail(demoEmail);
    setPassword(demoPassword);
    setEmailError("");
    setPasswordError("");
    setFormError("");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");

    if (!validateEmail(email) || !validatePassword(password)) return;

    setIsLoading(true);
    try {
      const { auth, user } = await loginWithPassword(email.trim().toLowerCase(), password);
      saveAuthToken(auth, rememberMe);
      saveAuthUser(user, rememberMe);
      onLogin();
    } catch (e: any) {
      setFormError(
        e?.response?.data?.detail ||
          e?.message ||
          "No se pudo iniciar sesion. Verifica credenciales y que el backend este en http://localhost:8000."
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0B2A4A] via-[#0E3A5D] to-[#1a4d6d] relative flex items-center justify-center p-6 overflow-hidden">
      <div className="absolute inset-0">
        <div className="absolute inset-0 opacity-10">
          <div
            className="absolute inset-0"
            style={{
              backgroundImage: "radial-gradient(circle at 2px 2px, white 1px, transparent 0)",
              backgroundSize: "40px 40px",
            }}
          />
        </div>

        <div className="absolute top-20 left-10 w-72 h-72 bg-[#3FA9F5] rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-pulse" />
        <div
          className="absolute top-40 right-20 w-96 h-96 bg-[#2ECC71] rounded-full mix-blend-multiply filter blur-3xl opacity-15 animate-pulse"
          style={{ animationDelay: "2s" }}
        />
        <div
          className="absolute bottom-20 left-1/3 w-80 h-80 bg-[#F1C40F] rounded-full mix-blend-multiply filter blur-3xl opacity-10 animate-pulse"
          style={{ animationDelay: "4s" }}
        />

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
        <div className="bg-white rounded-2xl shadow-2xl overflow-hidden">
          <div className="bg-gradient-to-r from-[#0B2A4A] to-[#0E3A5D] p-8 text-center">
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.2, type: "spring" }}
              className="w-16 h-16 bg-gradient-to-br from-[#3FA9F5] to-[#2ECC71] rounded-2xl flex items-center justify-center mx-auto mb-4"
            >
              <Droplet className="w-8 h-8 text-white" />
            </motion.div>
            <h1 className="text-white text-2xl mb-2">Bienvenido a AquaGuardian</h1>
            <p className="text-white/70 text-sm">Sistema Inteligente de Monitoreo Acuicola</p>
          </div>

          <div className="p-8 space-y-5">
            <div className="bg-[#EAF6FF] border border-[#3FA9F5]/30 rounded-lg p-3 text-sm text-[#0B2A4A]">
              <p className="font-medium mb-1">Credenciales demo</p>
              <div className="space-y-1">
                {DEMO_CREDENTIALS.map(([label, demoEmail, demoPassword]) => (
                  <button
                    key={demoEmail}
                    type="button"
                    onClick={() => pickCredential(demoEmail, demoPassword)}
                    className="block w-full text-left rounded-md px-2 py-1 hover:bg-white/70 transition-colors"
                  >
                    <span className="font-medium">{label}:</span> {demoEmail} / {demoPassword}
                  </button>
                ))}
              </div>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
              <div>
                <label className="block text-sm text-gray-700 mb-2">Correo Electronico / Usuario</label>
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
                {emailError && <p className="text-xs text-[#E74C3C] mt-1">{emailError}</p>}
              </div>

              <div>
                <label className="block text-sm text-gray-700 mb-2">Contrasena</label>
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
                    placeholder="********"
                    autoComplete="current-password"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600 transition-colors"
                    aria-label={showPassword ? "Ocultar contrasena" : "Mostrar contrasena"}
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {passwordError && <p className="text-xs text-[#E74C3C] mt-1">{passwordError}</p>}
              </div>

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
                  onClick={() => onNavigate?.("/forgot-password")}
                  className="text-sm text-[#3FA9F5] hover:text-[#0E3A5D] transition-colors"
                >
                  Olvide mi password
                </button>
              </div>

              {formError && <p className="text-xs text-[#E74C3C]">{formError}</p>}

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
                    <span>Iniciando sesion...</span>
                  </div>
                ) : (
                  "Iniciar Sesion"
                )}
              </motion.button>
            </form>

            <div className="text-center">
              <p className="text-sm text-gray-600">
                No tienes una cuenta?{" "}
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

          <div className="bg-gray-50 px-8 py-4 border-t border-gray-100">
            <p className="text-xs text-gray-500 text-center">Sistema de Acceso Seguro | AquaGuardian Platform</p>
          </div>
        </div>

        <p className="text-white/60 text-xs text-center mt-6">Protegido con seguridad de grado industrial</p>
      </motion.div>
    </div>
  );
}
