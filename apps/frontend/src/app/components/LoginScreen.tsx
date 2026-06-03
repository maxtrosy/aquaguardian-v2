// src/screens/LoginScreen.tsx
import { useEffect, useRef, useState } from "react";
import { motion } from "motion/react";
import { Droplet, Mail, Lock, Eye, EyeOff, Activity } from "lucide-react";

import {
  loginWithPassword,
  loginWithGoogleIdToken,
  saveAuthToken,
  saveAuthUser,
} from "../../services/authService";

declare global {
  interface Window {
    google?: any;
  }
}

interface LoginScreenProps {
  onLogin: () => void;
  onSwitchToRegister: () => void;
}

export function LoginScreen({ onLogin, onSwitchToRegister }: LoginScreenProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");

  const [formError, setFormError] = useState("");
  const [googleError, setGoogleError] = useState("");

  const [isLoading, setIsLoading] = useState(false);
  const [isGoogleLoading, setIsGoogleLoading] = useState(false);

  // Evita dobles inicializaciones por React StrictMode
  const gisInitOnceRef = useRef(false);

  // ✅ IMPORTANTE: el callback de Google se queda con el "rememberMe" inicial,
  // así que usamos ref para tener el valor más reciente.
  const rememberRef = useRef(false);
  useEffect(() => {
    rememberRef.current = rememberMe;
  }, [rememberMe]);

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
    // ✅ recomendado: 8 (para alinearte con tu UI/seguridad)
    if (value.length < 8) {
      setPasswordError("La contraseña debe tener al menos 8 caracteres");
      return false;
    }
    setPasswordError("");
    return true;
  };

  // ============================
  // ✅ Google Identity Services (ID Token) -> Backend /auth/google
  // ============================
  useEffect(() => {
    const clientId = import.meta.env.VITE_GOOGLE_CLIENT_ID as string | undefined;
    const apiUrl = import.meta.env.VITE_API_URL as string | undefined;

    const sessionTag = `[AUTH:${Date.now()}]`;
    const t0 = performance.now();

    console.group(`${sessionTag} LoginScreen GIS init`);
    console.log(`${sessionTag} VITE_GOOGLE_CLIENT_ID =`, clientId);
    console.log(`${sessionTag} VITE_API_URL =`, apiUrl);
    console.log(`${sessionTag} origin =`, window.location.origin);
    console.log(`${sessionTag} href =`, window.location.href);
    console.log(`${sessionTag} userAgent =`, navigator.userAgent);
    console.log(`${sessionTag} has window.google? =`, Boolean(window.google));
    console.log(
      `${sessionTag} has google.accounts.id? =`,
      Boolean(window.google?.accounts?.id)
    );
    console.groupEnd();

    // Validación env vars
    if (!clientId || !apiUrl) {
      setGoogleError("Faltan VITE_GOOGLE_CLIENT_ID o VITE_API_URL en el frontend.");
      console.error(`${sessionTag} Missing env vars`, { clientId, apiUrl });
      return;
    }

    // Validación rápida del formato de client_id
    if (!clientId.endsWith(".apps.googleusercontent.com")) {
      console.error(`${sessionTag} clientId NO parece OAuth Web Client ID:`, clientId);
      setGoogleError(
        "El VITE_GOOGLE_CLIENT_ID no parece válido. Debe terminar en .apps.googleusercontent.com"
      );
      return;
    }

    // Evita doble init (StrictMode)
    if (gisInitOnceRef.current) {
      console.warn(`${sessionTag} GIS init bloqueado (ya inicializado una vez)`);
      return;
    }

    const tryInit = () => {
      const g = window.google?.accounts?.id;

      if (!g) {
        console.log(`${sessionTag} GIS aún no cargó: window.google.accounts.id no disponible`);
        return false;
      }

      const mount = document.getElementById("googleBtn") as HTMLDivElement | null;
      if (!mount) {
        console.warn(`${sessionTag} No existe #googleBtn en el DOM todavía`);
        return false;
      }

      if (mount.dataset.rendered === "1") {
        console.log(`${sessionTag} Botón Google ya renderizado, no re-render`);
        gisInitOnceRef.current = true;
        return true;
      }

      // Marca init (para no reintentar)
      gisInitOnceRef.current = true;

      console.group(`${sessionTag} Inicializando GIS`);
      console.log(`${sessionTag} clientId =`, clientId);
      console.log(`${sessionTag} apiUrl =`, apiUrl);
      console.log(`${sessionTag} origin (para registrar en GCP) =`, window.location.origin);
      console.log(`${sessionTag} ms since effect start =`, Math.round(performance.now() - t0));
      console.groupEnd();

      g.initialize({
        client_id: clientId,
        callback: async (resp: any) => {
          setIsGoogleLoading(true);
          setGoogleError("");

          console.group(`${sessionTag} GIS callback`);
          console.log(`${sessionTag} credential recibido? =`, Boolean(resp?.credential));
          console.log(`${sessionTag} credential length =`, resp?.credential?.length);
          console.groupEnd();

          try {
            if (!resp?.credential) throw new Error("Google no devolvió credenciales (credential).");

            // ✅ Usa tu servicio tipado (axios api) y guarda auth + user
            const { auth, user } = await loginWithGoogleIdToken(resp.credential);

            saveAuthToken(auth, rememberRef.current);
            saveAuthUser(user, rememberRef.current);

            console.log(`${sessionTag} Login Google OK, auth+user guardados`);
            onLogin();
          } catch (e: any) {
            console.error(`${sessionTag} Error login Google:`, e);
            setGoogleError(
              e?.response?.data?.detail ||
                e?.message ||
                "No se pudo iniciar sesión con Google."
            );
          } finally {
            setIsGoogleLoading(false);
          }
        },
      });

      g.renderButton(mount, {
        theme: "outline",
        size: "large",
        width: 380,
      });

      mount.dataset.rendered = "1";
      console.log(`${sessionTag} Botón Google renderizado`);
      return true;
    };

    if (tryInit()) return;

    const t = window.setInterval(() => {
      if (tryInit()) window.clearInterval(t);
    }, 200);

    return () => window.clearInterval(t);
  }, [onLogin]);

  // ============================
  // ✅ Login directo (email/pass)
  // ============================
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    setFormError("");
    const isEmailValid = validateEmail(email);
    const isPasswordValid = validatePassword(password);

    if (!isEmailValid || !isPasswordValid) return;

    setIsLoading(true);
    try {
      // ✅ tu authService nuevo devuelve { auth, user }
      const { auth, user } = await loginWithPassword(email, password);

      saveAuthToken(auth, rememberMe);
      saveAuthUser(user, rememberMe);

      onLogin();
    } catch (e: any) {
      setFormError(
        e?.response?.data?.detail ||
          e?.message ||
          "Credenciales inválidas. Verifica tu correo y contraseña."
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
            <h1 className="text-white text-2xl mb-2">Bienvenido a AquaGuardian</h1>
            <p className="text-white/70 text-sm">
              Sistema Inteligente de Monitoreo Acuícola
            </p>
          </div>

          {/* Body */}
          <div className="p-8 space-y-5">
            {/* ✅ Google login (GIS button) */}
            <div className="space-y-2">
              {isGoogleLoading && (
                <div className="w-full border-2 border-gray-200 bg-white text-gray-700 py-3 rounded-lg shadow-sm flex items-center justify-center gap-3">
                  <div className="w-5 h-5 border-2 border-gray-300 border-t-gray-600 rounded-full animate-spin" />
                  <span>Conectando con Google...</span>
                </div>
              )}

              {/* El botón oficial de Google se renderiza aquí */}
              <div id="googleBtn" className="w-full flex justify-center" />

              {googleError && (
                <motion.p
                  initial={{ opacity: 0, y: -5 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="text-xs text-[#E74C3C]"
                >
                  {googleError}
                </motion.p>
              )}
            </div>

            {/* Divider */}
            <div className="relative my-2">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-gray-200" />
              </div>
              <div className="relative flex justify-center text-sm">
                <span className="px-4 bg-white text-gray-500">o</span>
              </div>
            </div>

            {/* ✅ Login directo */}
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
                    placeholder="admin@aquaguardian.com"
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
                <label className="block text-sm text-gray-700 mb-2">Contraseña</label>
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
                  >
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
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
                  onClick={() => alert("Implementa /auth/forgot-password cuando quieras 🙂")}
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
                disabled={isLoading || isGoogleLoading}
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
