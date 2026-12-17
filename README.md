# 💙 Conexão Azul

**Desenvolver. Acompanhar. Transformar.**

Plataforma de acompanhamento terapêutico infantil (TEA/TDAH), idealizada por
**Suzana Helena**, terapeuta. Conecta profissionais e famílias em um só lugar:
plano individual da criança, atividades da semana, registro da família,
supervisões por videochamada, prontuário/documentos, evolução e biblioteca
de apoio.

## ⚠️ Status: MVP / protótipo de piloto

Esta versão serve para validar o conceito e a experiência de uso.

- A persistência é um **SQLite local**. No Streamlit Cloud o disco é efêmero:
  os dados podem ser apagados em reinicializações e **não há backup**.
- **Não cadastre dados reais de crianças** nesta versão.
- Para produção é obrigatório: banco de dados externo com backups, controle
  de acesso reforçado (ex.: recuperação de senha, registro de acessos),
  criptografia em trânsito/repouso e **revisão de LGPD** — são dados
  sensíveis de crianças, com consentimento dos responsáveis e finalidade clara.

## Contas de demonstração

Criadas automaticamente na primeira execução, com criança, plano e atividades
de exemplo:

| Papel | E-mail | Senha |
|---|---|---|
| Profissional | `demo@conexaoazul.app` | `demo123` |
| Responsável | `familia@demo.app` | `demo123` |

Responsáveis também podem criar conta própria na tela inicial, vinculada ao
perfil da criança; o profissional pode cadastrar famílias, crianças e
atividades e ativar/desativar acessos.

## O que já funciona

**Família (responsável):** atividade do dia, perfil e plano individual,
atividades da semana (segunda comunicação, terça atenção, quarta interação
social, quinta autonomia, sexta regulação), registro da família (como foi,
dificuldades, conquistas e humor), evolução, supervisões/videochamadas,
documentos e biblioteca de apoio.

**Profissional:** gestão de famílias e crianças, criação de contas de
responsáveis, permissões de acesso, planos individuais, atividades da
semana, leitura dos registros e da evolução, agendamento de supervisões e
documentos do prontuário.

Autenticação própria com login e senha (hash PBKDF2 com salt, via `hashlib`).

## Rodar localmente

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Publicar no Streamlit Cloud

1. Acesse [share.streamlit.io](https://share.streamlit.io) e entre com a
   conta do GitHub.
2. Clique em **New app** (ou **Create app**).
3. Selecione o repositório **`sandro20450/conexao-azul`**, branch **`main`**
   e arquivo principal **`app.py`**.
4. Clique em **Deploy** e aguarde a instalação das dependências.
5. Abra o link gerado e entre com uma das contas de demonstração acima.

## Estrutura

- `app.py` — interface Streamlit (login, área da família e área profissional)
- `db.py` — banco SQLite, autenticação e dados de demonstração
- `requirements.txt` — dependências

## Próximos passos sugeridos

Banco externo (ex.: Postgres/Supabase), recuperação de senha, upload de
documentos, notificações, relatórios em PDF, textos completos da biblioteca
e revisão jurídica/LGPD antes de qualquer uso com famílias reais.
