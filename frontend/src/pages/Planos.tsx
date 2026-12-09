import React from 'react';
import { useNavigate } from 'react-router-dom';

const Planos: React.FC = () => {
  const navigate = useNavigate();
  const startSignup = () => navigate('/cadastro');

  return (
    <main className="main-content">
      <section className="plans-section">
        <div className="section-container">
          <h2 className="section-title"><i className="fas fa-crown"/> Escolha seu Plano</h2>
          <p className="plans-subtitle">Comece sua jornada rumo à aprovação com o plano ideal para você</p>
          <div className="plans-grid">
            <div className="plan-card">
              <div className="plan-header"><h3 className="plan-name">Básico</h3><div className="plan-price"><span className="currency">R$</span><span className="amount">29</span><span className="period">/mês</span></div></div>
              <div className="plan-features">
                <div className="feature"><i className="fas fa-check"/> <span>Acesso a 10.000 questões</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Correção de 5 redações/mês</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Simulados mensais</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Relatórios de desempenho</span></div>
              </div>
              <button className="plan-button" onClick={startSignup}>Começar Agora</button>
            </div>
            <div className="plan-card featured">
              <div className="plan-badge">Mais Popular</div>
              <div className="plan-header"><h3 className="plan-name">Premium</h3><div className="plan-price"><span className="currency">R$</span><span className="amount">59</span><span className="period">/mês</span></div></div>
              <div className="plan-features">
                <div className="feature"><i className="fas fa-check"/> <span>Acesso a 50.000+ questões</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Correções ilimitadas</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>IA Personalizada</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Simulados semanais</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Mentoria online</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Suporte prioritário</span></div>
              </div>
              <button className="plan-button featured" onClick={startSignup}>Começar Agora</button>
            </div>
            <div className="plan-card">
              <div className="plan-header"><h3 className="plan-name">Elite</h3><div className="plan-price"><span className="currency">R$</span><span className="amount">99</span><span className="period">/mês</span></div></div>
              <div className="plan-features">
                <div className="feature"><i className="fas fa-check"/> <span>Tudo do Premium</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Aulas ao vivo</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Consultoria 1:1</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Material exclusivo</span></div>
                <div className="feature"><i className="fas fa-check"/> <span>Garantia de aprovação</span></div>
              </div>
              <button className="plan-button" onClick={startSignup}>Começar Agora</button>
            </div>
          </div>
          <div className="plans-guarantee"><i className="fas fa-shield-alt"/> <p>Garantia de 7 dias. Cancele quando quiser, sem compromisso.</p></div>
        </div>
      </section>

    </main>
  );
};

export default Planos;
