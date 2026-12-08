# Frontend

Interface do Aprova.ia em React, TypeScript e Vite. Consome a API FastAPI do [backend](../backend/README.md).

## Requisitos

- Node.js 20.19+

## Execução

```bash
cd frontend
npm install
npm run dev
```

A aplicação fica disponível em `http://localhost:5173`, com recarregamento automático.

## Configuração

| Variável       | Finalidade                                                     |
| -------------- | -------------------------------------------------------------- |
| `VITE_API_URL` | URL base da API. Padrão: `http://localhost:8000`.              |

Para outro endereço, copie `.env.example` para `.env` e ajuste o valor.

## Scripts

| Comando           | Função                                                       |
| ----------------- | ------------------------------------------------------------ |
| `npm run dev`     | Servidor de desenvolvimento.                                 |
| `npm run build`   | Checagem de tipos (`tsc -b`) e build de produção em `dist/`. |
| `npm run preview` | Serve localmente o build gerado.                             |
| `npm run lint`    | ESLint.                                                      |

## Estrutura

```
src/
├── pages/        # Telas por rota (início, planos, questões, RedaCoach, conta)
│   └── auth/     # Cadastro, login, verificação de e-mail e recuperação de senha
├── components/   # Cabeçalho, rodapé e chat
├── auth/         # Sessão do usuário e proteção de rotas (RequireAuth)
├── lib/api.ts    # Cliente HTTP da API
└── styles/       # Estilos globais e de autenticação
```

## Autenticação

A sessão fica em cookie `HttpOnly` definido pela API. Todas as chamadas usam `credentials: 'include'` (em `src/lib/api.ts`), então o navegador envia o cookie automaticamente. O frontend nunca lê nem armazena o token.

Para que o cookie funcione entre origens, a API precisa aceitar a origem do frontend em `CORS_ORIGINS`. Detalhes em [backend/README.md](../backend/README.md).
