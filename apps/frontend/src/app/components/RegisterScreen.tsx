import { useState } from 'react';
import { motion } from 'motion/react';
import { Droplet, Mail, Lock, User, Building, Eye, EyeOff, Check, X, Activity } from 'lucide-react';

interface RegisterScreenProps {
  onRegister: () => void;
  onSwitchToLogin: () => void;
}

export function RegisterScreen({ onRegister, onSwitchToLogin }: RegisterScreenProps) {
  const [formData, setFormData] = useState({
    fullName: '',
    email: '',
    password: '',
    confirmPassword: '',
    role: 'operator',
    pondId: '',
  });

  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [isLoading, setIsLoading] = useState(false);

  const calculatePasswordStrength = (password: string) => {
    let strength = 0;
    if (password.length >= 8) strength++;
    if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength++;
    if (/\d/.test(password)) strength++;
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) strength++;
    return strength;
  };

  const passwordStrength = calculatePasswordStrength(formData.password);
  const strengthLabels = ['Débil', 'Regular', 'Buena', 'Fuerte'];
  const strengthColors = ['#E74C3C', '#F1C40F', '#3FA9F5', '#2ECC71'];

  const validateField = (name: string, value: string) => {
    const newErrors = { ...errors };

    switch (name) {
      case 'fullName':
        if (!value) newErrors.fullName = 'El nombre completo es requerido';
        else if (value.length < 3) newErrors.fullName = 'El nombre debe tener al menos 3 caracteres';
        else delete newErrors.fullName;
        break;
      case 'email':
        if (!value) newErrors.email = 'El correo electrónico es requerido';
        else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) newErrors.email = 'Por favor ingresa un correo válido';
        else delete newErrors.email;
        break;
      case 'password':
        if (!value) newErrors.password = 'La contraseña es requerida';
        else if (value.length < 8) newErrors.password = 'La contraseña debe tener al menos 8 caracteres';
        else if (!/\d/.test(value)) newErrors.password = 'La contraseña debe contener al menos un número';
        else if (/[!@#$%^&*(),.?":{}|<>]/.test(value)) newErrors.password = 'La contraseña debe contener al menos un símbolo';
        else delete newErrors.password;
        break;
      case 'confirmPassword':
        if (!value) newErrors.confirmPassword = 'Por favor confirma tu contraseña';
        else if (value !== formData.password) newErrors.confirmPassword = 'Las contraseñas no coinciden';
        else delete newErrors.confirmPassword;
        break;
      case 'pondId':
        if (!value) newErrors.pondId = 'El ID del estanque / organización es requerido';
        else delete newErrors.pondId;
        break;
    }

    setErrors(newErrors);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    Object.keys(formData).forEach(key => {
      validateField(key, formData[key as keyof typeof formData]);
    });

    if (Object.keys(errors).length === 0) {
      setIsLoading(true);
      setTimeout(() => {
        setIsLoading(false);
        onRegister();
      }, 2000);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0B2A4A] via-[#0E3A5D] to-[#1a4d6d] relative flex items-center justify-center p-6 overflow-hidden">
      {/* Animated Background Elements */}
      <div className="absolute inset-0">
        {/* Grid Pattern */}
        <div className="absolute inset-0 opacity-10">
          <div className="absolute inset-0" style={{
            backgroundImage: 'radial-gradient(circle at 2px 2px, white 1px, transparent 0)',
            backgroundSize: '40px 40px'
          }}></div>
        </div>

        {/* Floating Gradient Orbs */}
        <div className="absolute top-20 left-10 w-72 h-72 bg-[#3FA9F5] rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-pulse"></div>
        <div className="absolute top-40 right-20 w-96 h-96 bg-[#2ECC71] rounded-full mix-blend-multiply filter blur-3xl opacity-15 animate-pulse" style={{ animationDelay: '2s' }}></div>
        <div className="absolute bottom-20 left-1/3 w-80 h-80 bg-[#F1C40F] rounded-full mix-blend-multiply filter blur-3xl opacity-10 animate-pulse" style={{ animationDelay: '4s' }}></div>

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
        className="w-full max-w-2xl relative z-10"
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
            <h1 className="text-white text-2xl mb-2">Crea tu Cuenta en AquaGuardian</h1>
            <p className="text-white/70 text-sm">Comienza a monitorear tu sistema acuícola de forma inteligente</p>
          </div>

          <div className="p-8">
            <form onSubmit={handleSubmit} className="space-y-5">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <div>
                  <label className="block text-sm text-gray-700 mb-2">Nombre Completo</label>
                  <div className="relative">
                    <User className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                    <input
                      type="text"
                      name="fullName"
                      value={formData.fullName}
                      onChange={handleChange}
                      onBlur={(e) => validateField(e.target.name, e.target.value)}
                      className={`w-full pl-11 pr-4 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                        errors.fullName ? 'border-[#E74C3C]' : 'border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10'
                      }`}
                      placeholder="Juan Pérez"
                    />
                  </div>
                  {errors.fullName && <motion.p initial={{ opacity: 0, y: -5 }} animate={{ opacity: 1, y: 0 }} className="text-xs text-[#E74C3C] mt-1">{errors.fullName}</motion.p>}
                </div>

                <div>
                  <label className="block text-sm text-gray-700 mb-2">Correo Electrónico</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                    <input
                      type="email"
                      name="email"
                      value={formData.email}
                      onChange={handleChange}
                      onBlur={(e) => validateField(e.target.name, e.target.value)}
                      className={`w-full pl-11 pr-4 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                        errors.email ? 'border-[#E74C3C]' : 'border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10'
                      }`}
                      placeholder="juan@aquaguardian.com"
                    />
                  </div>
                  {errors.email && <motion.p initial={{ opacity: 0, y: -5 }} animate={{ opacity: 1, y: 0 }} className="text-xs text-[#E74C3C] mt-1">{errors.email}</motion.p>}
                </div>
              </div>

              <div>
                <label className="block text-sm text-gray-700 mb-2">Contraseña</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    name="password"
                    value={formData.password}
                    onChange={handleChange}
                    onBlur={(e) => validateField(e.target.name, e.target.value)}
                    className={`w-full pl-11 pr-11 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                      errors.password ? 'border-[#E74C3C]' : 'border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10'
                    }`}
                    placeholder="••••••••"
                  />
                  <button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600">
                    {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>

                {formData.password && (
                  <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} className="mt-2">
                    <div className="flex gap-1 mb-1">
                      {[0, 1, 2, 3].map((index) => (
                        <div key={index} className="h-1 flex-1 rounded-full transition-all" style={{ backgroundColor: index < passwordStrength ? strengthColors[passwordStrength - 1] : '#E5E7EB' }}></div>
                      ))}
                    </div>
                    <p className="text-xs" style={{ color: strengthColors[passwordStrength - 1] || '#9CA3AF' }}>
                      Fortaleza de contraseña: {strengthLabels[passwordStrength - 1] || 'Muy débil'}
                    </p>
                  </motion.div>
                )}

                <div className="mt-2 p-3 bg-gray-50 rounded-lg text-xs space-y-1">
                  <div className={`flex items-center gap-2 ${formData.password.length >= 8 ? 'text-[#2ECC71]' : 'text-gray-500'}`}>
                    {formData.password.length >= 8 ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />}
                    Al menos 8 caracteres
                  </div>
                  <div className={`flex items-center gap-2 ${/\d/.test(formData.password) ? 'text-[#2ECC71]' : 'text-gray-500'}`}>
                    {/\d/.test(formData.password) ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />}
                    Al menos un número
                  </div>
                  <div className={`flex items-center gap-2 ${/[!@#$%^&*(),.?":{}|<>]/.test(formData.password) ? 'text-[#2ECC71]' : 'text-gray-500'}`}>
                    {/[!@#$%^&*(),.?":{}|<>]/.test(formData.password) ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />}
                    Al menos un símbolo
                  </div>
                </div>
                {errors.password && <motion.p initial={{ opacity: 0, y: -5 }} animate={{ opacity: 1, y: 0 }} className="text-xs text-[#E74C3C] mt-1">{errors.password}</motion.p>}
              </div>

              <div>
                <label className="block text-sm text-gray-700 mb-2">Confirmar Contraseña</label>
                <div className="relative">
                  <Lock className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                  <input
                    type={showConfirmPassword ? 'text' : 'password'}
                    name="confirmPassword"
                    value={formData.confirmPassword}
                    onChange={handleChange}
                    onBlur={(e) => validateField(e.target.name, e.target.value)}
                    className={`w-full pl-11 pr-11 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                      errors.confirmPassword ? 'border-[#E74C3C]' : formData.confirmPassword && formData.password === formData.confirmPassword ? 'border-[#2ECC71]' : 'border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10'
                    }`}
                    placeholder="••••••••"
                  />
                  <button type="button" onClick={() => setShowConfirmPassword(!showConfirmPassword)} className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600">
                    {showConfirmPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                  </button>
                </div>
                {errors.confirmPassword && <motion.p initial={{ opacity: 0, y: -5 }} animate={{ opacity: 1, y: 0 }} className="text-xs text-[#E74C3C] mt-1">{errors.confirmPassword}</motion.p>}
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                <div>
                  <label className="block text-sm text-gray-700 mb-2">Rol</label>
                  <select name="role" value={formData.role} onChange={handleChange} className="w-full px-4 py-3 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10">
                    <option value="operator">Operador</option>
                    <option value="admin">Administrador</option>
                    <option value="observer">Observador</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm text-gray-700 mb-2">ID del Estanque / Organización</label>
                  <div className="relative">
                    <Building className="absolute left-3 top-1/2 transform -translate-y-1/2 w-5 h-5 text-gray-400" />
                    <input
                      type="text"
                      name="pondId"
                      value={formData.pondId}
                      onChange={handleChange}
                      onBlur={(e) => validateField(e.target.name, e.target.value)}
                      className={`w-full pl-11 pr-4 py-3 border-2 rounded-lg focus:outline-none transition-all ${
                        errors.pondId ? 'border-[#E74C3C]' : 'border-gray-200 focus:border-[#3FA9F5] focus:ring-4 focus:ring-[#3FA9F5]/10'
                      }`}
                      placeholder="pond_alpha"
                    />
                  </div>
                  {errors.pondId && <motion.p initial={{ opacity: 0, y: -5 }} animate={{ opacity: 1, y: 0 }} className="text-xs text-[#E74C3C] mt-1">{errors.pondId}</motion.p>}
                </div>
              </div>

              <motion.button
                type="submit"
                disabled={isLoading}
                whileHover={{ scale: isLoading ? 1 : 1.02 }}
                whileTap={{ scale: isLoading ? 1 : 0.98 }}
                className="w-full bg-[#3FA9F5] text-white py-3 rounded-lg hover:bg-[#3FA9F5]/90 transition-all shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {isLoading ? (
                  <div className="flex items-center justify-center gap-2">
                    <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                    <span>Creando cuenta...</span>
                  </div>
                ) : (
                  'Crear Cuenta'
                )}
              </motion.button>
            </form>

            <div className="text-center mt-6">
              <p className="text-sm text-gray-600">
                ¿Ya tienes una cuenta?{' '}
                <button onClick={onSwitchToLogin} className="text-[#3FA9F5] hover:text-[#0E3A5D] transition-colors">
                  Volver al Login
                </button>
              </p>
            </div>
          </div>

          <div className="bg-gray-50 px-8 py-4 border-t border-gray-100">
            <p className="text-xs text-gray-500 text-center">
              Al crear una cuenta, aceptas nuestros Términos de Servicio y Política de Privacidad
            </p>
          </div>
        </div>

        <p className="text-white/60 text-xs text-center mt-6">
          Protegido con encriptación de grado industrial
        </p>
      </motion.div>
    </div>
  );
}