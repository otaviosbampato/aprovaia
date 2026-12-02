import React from 'react';
import { Routes, Route } from 'react-router-dom';
import Header from './components/Layout/Header';
import Footer from './components/Layout/Footer';
import Home from './pages/Home';
import Planos from './pages/Planos';
import Questoes from './pages/Questoes';
import RedaCoach from './pages/RedaCoach';
import RequireAuth from './auth/RequireAuth';
import Login from './pages/auth/Login';
import Cadastro from './pages/auth/Cadastro';
import EsqueciSenha from './pages/auth/EsqueciSenha';
import RedefinirSenha from './pages/auth/RedefinirSenha';
import VerificarEmail from './pages/auth/VerificarEmail';
import Conta from './pages/auth/Conta';
import './styles/root-styles.css';

const App: React.FC = () => {
  return (
    <div className="app-shell">
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/planos" element={<Planos />} />
        <Route path="/questoes" element={<Questoes />} />
        <Route path="/login" element={<Login />} />
        <Route path="/cadastro" element={<Cadastro />} />
        <Route path="/esqueci-senha" element={<EsqueciSenha />} />
        <Route path="/redefinir-senha" element={<RedefinirSenha />} />
        <Route path="/verificar-email" element={<VerificarEmail />} />
        <Route element={<RequireAuth />}>
          <Route path="/conta" element={<Conta />} />
          <Route path="/redacoach" element={<RedaCoach />} />
        </Route>
      </Routes>
      <Footer />
    </div>
  );
};

export default App;
