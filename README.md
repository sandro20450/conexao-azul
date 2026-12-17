# 💙 Conexão Azul

**Desenvolver. Acompanhar. Transformar.**

Plataforma de acompanhamento terapêutico infantil (TEA/TDAH), idealizada por
**Suzana Helena**, terapeuta. Conecta profissionais e famílias em um só lugar:
plano individual da criança, atividades da semana, registro da família,
supervisões por videochamada, prontuário/documentos, evolução e biblioteca
de apoio.

## ⚠️ Status: MVP / protótipo de piloto

Esta versão serve para validar o conceito e a experiência de uso.

- A persistência do piloto é a planilha **ConexaoAzulDB** no Google Sheets
  (uma aba por tabela: usuarios, criancas, planos, atividades, registros,
  documentos, supervisoes, biblioteca). Sem a conta de serviço configurada,
  o app cai para um SQLite local de demonstração, cujo disco no Streamlit
  Cloud é efêmero.
- Planilha não é banco de dados definitivo: com muitos usuários simultâneos
  ela fica lenta e pode haver conflito de escrita. Serve para o piloto.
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

## Ativar o banco no Google Sheets (passo a passo)

O app lê a planilha **ConexaoAzulDB** usando uma "conta de serviço" do
Google — é como um usuário robô que só enxerga o que for compartilhado com
ele. Se você já tem a conta de serviço do Pentágono (a que acessa a planilha
CentralBichos), pode reusar a mesma: pule para o passo 3.

1. **Criar a conta de serviço** (só na primeira vez): acesse
   [console.cloud.google.com](https://console.cloud.google.com), crie ou
   escolha um projeto, ative as APIs **Google Sheets API** e **Google Drive
   API** (menu APIs e serviços → Biblioteca). Depois, em IAM e administração
   → Contas de serviço → Criar conta de serviço, dê um nome (ex.:
   `conexao-azul`) e conclua. Abra a conta criada → aba Chaves → Adicionar
   chave → JSON. Um arquivo `.json` será baixado — guarde bem, ele é a
   "senha" do robô.
2. **Anotar o e-mail da conta de serviço**: é o campo `client_email` dentro
   do JSON, algo como `conexao-azul@seu-projeto.iam.gserviceaccount.com`.
3. **Compartilhar a planilha**: abra a planilha **ConexaoAzulDB** no Google
   Sheets → botão Compartilhar → cole o e-mail da conta de serviço → permissão
   **Editor** → Enviar.
4. **Colar a credencial no Streamlit**: em
   [share.streamlit.io](https://share.streamlit.io), abra o app
   `conexao-azul` → menu (⋮) → **Settings** → **Secrets** e cole o conteúdo
   do JSON neste formato (uma chave por linha, entre aspas):

   ```toml
   [gcp_service_account]
   type = "service_account"
   project_id = "..."
   private_key_id = "..."
   private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
   client_email = "conexao-azul@seu-projeto.iam.gserviceaccount.com"
   client_id = "..."
   auth_uri = "https://accounts.google.com/o/oauth2/auth"
   token_uri = "https://oauth2.googleapis.com/token"
   ```

   Copie os valores exatamente como estão no arquivo JSON baixado. Opcional:
   para apontar para outra planilha, adicione acima do bloco
   `conexao_azul_planilha = "NomeDaPlanilha"` ou
   `conexao_azul_spreadsheet_id = "ID_DA_PLANILHA"`.
5. **Salvar e reiniciar**: clique em Save; o Streamlit reinicia o app
   sozinho. Na barra lateral, após o login, deve aparecer
   "banco: Google Sheets". Entre com as contas de demonstração para conferir.

Nunca coloque o JSON da conta de serviço no repositório do GitHub — ele vive
só nos Secrets do Streamlit. As senhas dos usuários ficam na planilha apenas
como hash (PBKDF2 com salt), nunca em texto puro.

## Estrutura

- `app.py` — interface Streamlit (login, área da família e área profissional)
- `db.py` — camada de dados (Google Sheets no piloto, SQLite local sem
  segredo), autenticação e dados de demonstração
- `requirements.txt` — dependências

## Próximos passos sugeridos

Banco externo definitivo (ex.: Postgres/Supabase) quando o piloto crescer,
recuperação de senha, upload de
documentos, notificações, relatórios em PDF, textos completos da biblioteca
e revisão jurídica/LGPD antes de qualquer uso com famílias reais.
