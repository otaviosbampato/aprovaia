import React, { useEffect, useMemo, useState } from 'react';
import { api, ApiError, errorMessage } from '../lib/api';

interface Evidencia { trecho: string; comentario: string }
interface Ajuste { regra: string; de: number; para: number; motivo: string }
interface Competencia {
  id: string;
  nome: string;
  nota: number;
  justificativa: string;
  evidencias: Evidencia[];
  pontos_fortes: string[];
  melhorias: string[];
  confianca: 'baixa' | 'media' | 'alta';
  ajustes: Ajuste[];
}
interface Anulacao { criterio: string; descricao: string; evidencia: string; origem: 'regra' | 'modelo' }
interface Versoes {
  regras: string;
  cartilha_sha256: string;
  pipeline: string;
  configuracao: string;
  provedor: string;
  modelo: string;
}
interface Resultado {
  status: 'avaliada' | 'anulada';
  nota_geral: number;
  competencias: Competencia[];
  anulacao: Anulacao | null;
  alertas: string[];
  revisao_recomendada: boolean;
  aviso: string;
  versoes: Versoes;
  uso: { latencia_ms: number };
}
interface Status { disponivel: boolean; versao_regras: string }

const MIN_WORDS = 50;
const MAX_ESSAY = 10000;
const MAX_THEME = 300;
const MAX_MOTIVATORS = 8000;

const countWords = (text: string) => (text.trim() ? text.trim().split(/\s+/).length : 0);

const RedaCoach: React.FC = () => {
  const [essay, setEssay] = useState('');
  const [theme, setTheme] = useState('');
  const [motivators, setMotivators] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [result, setResult] = useState<Resultado | null>(null);
  const [error, setError] = useState('');
  const [status, setStatus] = useState<Status | null>(null);
  const wordCount = useMemo(() => countWords(essay), [essay]);

  useEffect(() => {
    let active = true;
    api<Status>('/corrections/status')
      .then((data) => { if (active) setStatus(data); })
      .catch(() => { if (active) setStatus({ disponivel: false, versao_regras: '' }); });
    return () => { active = false; };
  }, []);

  const unavailable = status !== null && !status.disponivel;

  const analyze = async () => {
    setError('');
    if (!essay.trim()) { setError('Digite sua redação.'); return; }
    if (theme.trim().length < 3) { setError('Informe o tema da redação.'); return; }
    if (essay.length > MAX_ESSAY) { setError(`A redação deve ter no máximo ${MAX_ESSAY} caracteres.`); return; }
    setAnalyzing(true);
    try {
      const data = await api<Resultado>('/corrections', {
        method: 'POST',
        body: { texto: essay, tema: theme, textos_motivadores: motivators },
      });
      setResult(data);
    } catch (e) {
      if (e instanceof ApiError && e.code === 'grading_unavailable') {
        setStatus({ disponivel: false, versao_regras: status?.versao_regras ?? '' });
      }
      setError(errorMessage(e));
    } finally {
      setAnalyzing(false);
    }
  };

  const reset = () => { setResult(null); setEssay(''); setTheme(''); setMotivators(''); setError(''); };

  return (
    <main className="main-content">
      <section className="redacoach-hero">
        <div className="section-container">
          <div className="hero-content">
            <div className="hero-icon"><i className="fas fa-edit" /></div>
            <h1 className="hero-title">RedaCoach</h1>
            <p className="hero-subtitle">Segunda opinião automatizada para sua redação, organizada pelas cinco competências da cartilha do ENEM</p>
          </div>
        </div>
      </section>

      <section className="upload-section">
        <div className="section-container">
          <h2 className="section-title"><i className="fas fa-keyboard" /> Escreva sua Redação</h2>
          {unavailable && (
            <div role="status" style={{ background: '#fff6e0', color: '#6b4a00', padding: '12px 16px', borderRadius: 8, fontSize: 14, marginBottom: 16 }}>
              A correção automática está temporariamente indisponível. Você ainda pode preparar seu texto, mas não será possível enviá-lo agora.
            </div>
          )}
          <div className="upload-container">
            <div className="upload-methods">
              <div className="upload-method active">
                <div className="text-input-container">
                  <div className="essay-info">
                    <div className="essay-theme">
                      <label htmlFor="essayTheme">Tema da Redação:</label>
                      <input id="essayTheme" className="theme-input" value={theme} maxLength={MAX_THEME} onChange={(e) => setTheme(e.target.value)} placeholder="Ex.: Desafios para a valorização de comunidades tradicionais no Brasil" />
                    </div>
                    <div className="word-count"><span id="wordCount">{wordCount}</span> palavras</div>
                  </div>
                  <label htmlFor="essayMotivators" style={{ display: 'block', margin: '12px 0 4px' }}>Textos motivadores (opcional, mas melhora a avaliação do tema):</label>
                  <textarea id="essayMotivators" className="essay-textarea" value={motivators} maxLength={MAX_MOTIVATORS} onChange={(e) => setMotivators(e.target.value)} placeholder="Cole aqui os textos motivadores da proposta" rows={5} />
                  <label htmlFor="essayText" style={{ display: 'block', margin: '12px 0 4px' }}>Sua redação:</label>
                  <textarea id="essayText" className="essay-textarea" value={essay} maxLength={MAX_ESSAY} onChange={(e) => setEssay(e.target.value)} placeholder={`Digite ou cole sua redação aqui (mínimo ${MIN_WORDS} palavras, máximo ${MAX_ESSAY} caracteres)`} rows={15} />
                  <p style={{ fontSize: 12, opacity: 0.7 }}>
                    Não inclua nome, endereço ou outros dados pessoais no texto. A redação é enviada a um provedor de IA para ser corrigida.
                  </p>
                  <div className="input-actions">
                    <button type="button" className="btn-secondary" disabled={analyzing} onClick={() => { if (window.confirm('Limpar o texto?')) reset(); }}>
                      <i className="fas fa-eraser" /> Limpar
                    </button>
                    <button type="button" className="btn-primary" disabled={analyzing || unavailable} onClick={analyze}>
                      <i className="fas fa-search" /> {analyzing ? 'Analisando... (pode levar um minuto)' : 'Analisar Redação'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
            <p style={{ fontSize: 13, opacity: 0.8, marginTop: 12 }}>
              O envio de arquivos (PDF, DOCX e imagem) ainda não está disponível.
            </p>
          </div>
        </div>
      </section>

      {error && (
        <div className="section-container" style={{ marginTop: '1rem' }}>
          <div role="alert" style={{ background: '#ffe5e5', color: '#900', padding: '12px 16px', borderRadius: 8, fontSize: 14 }}>
            <strong>Erro:</strong> {error}
          </div>
        </div>
      )}

      {result && (
        <section className="results-section" id="resultsSection">
          <div className="section-container">
            <h2 className="section-title"><i className="fas fa-chart-bar" /> Resultado da Análise</h2>
            <div className="results-container">
              <div className="detailed-feedback"><div className="feedback-content"><p><strong>{result.aviso}</strong></p></div></div>

              {result.revisao_recomendada && (
                <div role="status" style={{ background: '#fff6e0', color: '#6b4a00', padding: '12px 16px', borderRadius: 8, fontSize: 14, margin: '12px 0' }}>
                  Este resultado tem pontos de incerteza. Recomendamos a revisão por um professor.
                </div>
              )}

              {result.status === 'anulada' && result.anulacao ? (
                <div className="detailed-feedback">
                  <h3><i className="fas fa-ban" /> Redação com indício de anulação</h3>
                  <div className="feedback-content">
                    <p>{result.anulacao.descricao}</p>
                    {result.anulacao.evidencia && <p><em>Trecho: “{result.anulacao.evidencia}”</em></p>}
                    <p style={{ fontSize: 12, opacity: 0.7 }}>
                      Origem da detecção: {result.anulacao.origem === 'regra' ? 'regra automática' : 'modelo de IA'}. Nota atribuída: {result.nota_geral}.
                    </p>
                  </div>
                </div>
              ) : (
                <>
                  <div className="overall-score">
                    <div className="score-circle" style={{ background: `conic-gradient(var(--lime) ${(result.nota_geral / 1000) * 360}deg, var(--seashell-light) 0deg)` }}>
                      <div className="score-value">{result.nota_geral}</div>
                      <div className="score-max">/1000</div>
                    </div>
                    <div className="score-description"><h3>Nota Estimada</h3><p>Soma das cinco competências.</p></div>
                  </div>
                  <div className="competencies-grid">
                    {result.competencias.map((c) => (
                      <div key={c.id} className="competency-card">
                        <div className="competency-header"><h4>{c.id}</h4><div className="competency-score">{c.nota}</div></div>
                        <div className="competency-title">{c.nome}</div>
                        <div className="competency-description">
                          <p>{c.justificativa}</p>
                          {c.evidencias.length > 0 && (
                            <>
                              <strong>Trechos citados:</strong>
                              <ul>{c.evidencias.map((ev, i) => <li key={i}>“{ev.trecho}”{ev.comentario ? ` — ${ev.comentario}` : ''}</li>)}</ul>
                            </>
                          )}
                          {c.pontos_fortes.length > 0 && (
                            <>
                              <strong>Pontos fortes:</strong>
                              <ul>{c.pontos_fortes.map((p, i) => <li key={i}>{p}</li>)}</ul>
                            </>
                          )}
                          {c.melhorias.length > 0 && (
                            <>
                              <strong>Como melhorar:</strong>
                              <ul>{c.melhorias.map((p, i) => <li key={i}>{p}</li>)}</ul>
                            </>
                          )}
                          {c.ajustes.map((a, i) => (
                            <p key={i} style={{ fontSize: 12, opacity: 0.8 }}>Ajuste da regra {a.regra}: {a.de} → {a.para}. {a.motivo}</p>
                          ))}
                          <p style={{ fontSize: 12, opacity: 0.7 }}>Confiança da avaliação: {c.confianca}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}

              {result.alertas.length > 0 && (
                <div className="detailed-feedback">
                  <h3><i className="fas fa-exclamation-triangle" /> Alertas</h3>
                  <div className="feedback-content"><ul>{result.alertas.map((a, i) => <li key={i}>{a}</li>)}</ul></div>
                </div>
              )}

              <p style={{ fontSize: 12, opacity: 0.7, marginTop: 12 }}>
                Cartilha {result.versoes.regras} · pipeline {result.versoes.pipeline} · configuração {result.versoes.configuracao} · processado em {(result.uso.latencia_ms / 1000).toFixed(1)}s
              </p>
              <div className="results-actions">
                <button className="btn-primary" onClick={reset}><i className="fas fa-plus" /> Nova Análise</button>
              </div>
            </div>
          </div>
        </section>
      )}

      <section className="tips-section">
        <div className="section-container">
          <h2 className="section-title"><i className="fas fa-lightbulb" /> Dicas para uma Boa Redação</h2>
          <div className="tips-grid">
            <div className="tip-card"><div className="tip-icon"><i className="fas fa-pencil-alt" /></div><h3>Estrutura</h3><p>Organize o texto em introdução com tese, desenvolvimento e conclusão com proposta de intervenção.</p></div>
            <div className="tip-card"><div className="tip-icon"><i className="fas fa-book" /></div><h3>Repertório</h3><p>Use referências pertinentes ao tema e relacione-as ao seu argumento, sem copiar os textos motivadores.</p></div>
            <div className="tip-card"><div className="tip-icon"><i className="fas fa-link" /></div><h3>Coesão</h3><p>Use conectivos variados para articular as ideias dentro e entre os parágrafos.</p></div>
            <div className="tip-card"><div className="tip-icon"><i className="fas fa-bullseye" /></div><h3>Proposta</h3><p>A proposta de intervenção deve ter agente, ação, meio, finalidade e detalhamento, respeitando os direitos humanos.</p></div>
          </div>
        </div>
      </section>
    </main>
  );
};

export default RedaCoach;
