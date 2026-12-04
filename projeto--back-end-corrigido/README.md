# projeto--back-end (Versão Corrigida — Projeto 2)

API REST em Flask + MySQL com padrão MVC (`app.py` como controller/rotas + `models/`), autenticação JWT, hash de senha com `bcrypt`, validação com Pydantic + sanitização XSS com `bleach`, rate limiting com `Flask-Limiter` e front-end PinkMercado.

## Como executar

1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. (Opcional) Defina as variáveis de ambiente `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` e `JWT_SECRET_KEY`.
3. Inicialize o banco MySQL com as tabelas e dados iniciais:
   ```bash
   python bootstrap.py
   ```
   Usuários iniciais: `ana@email.com` e `bia@email.com` (senha: `senha123`).
4. Inicie o servidor:
   ```bash
   python app.py
   ```
   Acesse `http://127.0.0.1:3000`.
