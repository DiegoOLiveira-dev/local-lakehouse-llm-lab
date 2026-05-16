# Módulo Text-to-SQL — Lakehouse Chat

Chat em linguagem natural sobre o Lakehouse local. O usuário faz perguntas em português, o LLM gera o SQL, executa no Trino e devolve uma resposta interpretada em linguagem natural — com tabela de resultados e gráfico automático quando cabível.

## Arquitetura

```
┌─────────────────────────────────────────────────────────────┐
│                      módulo text-to-sql                     │
│                                                             │
│   ┌──────────────┐      ┌──────────────────────────────┐   │
│   │   Streamlit  │◄────►│        LangChain Chain        │   │
│   │  (chat UI)   │      │  prompt → SQL → result → NL  │   │
│   └──────────────┘      └──────────────┬─────────────-─┘   │
│        :8501                           │                    │
│                                        ▼                    │
│                              ┌──────────────────┐          │
│                              │      Ollama       │          │
│                              │  (LLM local CPU)  │          │
│                              └──────────────────┘          │
│                                       :11434                │
└────────────────────────────────────────────────────────────-┘
                                         │
                          rede externa: lakehouse
                                         │
                                         ▼
                              ┌──────────────────┐
                              │      Trino        │  ← stack principal
                              │  iceberg.analise  │
                              └──────────────────┘
                                       :8080
```

### Fluxo de uma pergunta

```
1. Usuário digita a pergunta no chat
2. LangChain injeta o schema das tabelas no prompt e envia ao Ollama
3. Ollama gera o SQL (temperature=0, determinístico)
4. Trino executa o SQL no schema iceberg.analise
5. LangChain envia o resultado de volta ao Ollama para interpretação
6. Streamlit exibe: resposta em português + SQL colapsável + tabela + gráfico
```

## Pré-requisitos

- Docker e Docker Compose instalados
- Stack principal do Lakehouse rodando (`docker-compose.yml` na raiz do projeto)
- ~3 GB de espaço livre para o modelo `llama3.2` (padrão)

## Configuração

Copie o arquivo de exemplo e ajuste conforme necessário:

```bash
cp .env.example .env
```

### Variáveis disponíveis

| Variável | Padrão | Descrição |
|---|---|---|
| `OLLAMA_MODEL` | `llama3.2` | Modelo LLM a ser usado |
| `LAKEHOUSE_NETWORK` | `local-lakehouse-llm-lab_lakehouse` | Nome da rede Docker do stack principal |

### Identificar o nome da rede

```bash
docker network ls | grep lakehouse
```

O nome geralmente segue o padrão `<pasta-do-projeto>_lakehouse`. Se diferente do padrão, ajuste no `.env`:

```env
LAKEHOUSE_NETWORK=meu-projeto_lakehouse
```

## Subir o módulo

```bash
cd modules/text-to-sql
docker compose up -d
```

Na primeira execução o `ollama-init` baixa o modelo — aguarde o download antes de usar o chat. Acompanhe o progresso:

```bash
docker logs -f ollama-init
```

Quando aparecer `success`, o modelo está pronto. O chat já está disponível em **http://localhost:8501**.

## Trocar o modelo LLM

Edite o `.env` e reinicie:

```bash
# .env
OLLAMA_MODEL=qwen2.5-coder:7b
```

```bash
docker compose up -d
```

O `ollama-init` baixará o novo modelo automaticamente. Modelos disponíveis e suas trocas de qualidade por velocidade:

| Modelo | Tamanho | RAM mínima | Qualidade SQL | Observação |
|---|---|---|---|---|
| `llama3.2` | 2 GB | 4 GB | ★★★☆☆ | Padrão — roda bem em CPU |
| `llama3.1:8b` | 5 GB | 8 GB | ★★★★☆ | Bom balanço |
| `qwen2.5-coder:7b` | 4 GB | 8 GB | ★★★★★ | Recomendado para SQL |
| `codellama:7b` | 4 GB | 8 GB | ★★★★☆ | Alternativa para código |

> Sem GPU, modelos acima de 8B ficam lentos (>30s por resposta). Com GPU NVIDIA basta adicionar `deploy.resources.reservations.devices` no `docker-compose.yml`.

## Usar o chat

Acesse **http://localhost:8501**.

### Interface

- **Campo de texto** — digite a pergunta em português e pressione Enter
- **Botões de exemplo** — perguntas prontas na sidebar para começar rápido
- **SQL gerado** — cada resposta traz um expander "🔍 SQL gerado" para inspecionar a query
- **Tabela** — resultados exibidos como dataframe interativo
- **Gráfico** — gerado automaticamente quando há coluna numérica + coluna categórica
- **Limpar conversa** — botão na sidebar reinicia o histórico

### Exemplos de perguntas

```
Quais são as 5 pessoas que mais enviaram dinheiro via PIX?
Qual o total movimentado por região?
Mostre transações acima de R$100.000
Quais CNPJs do setor de tecnologia receberam mais dinheiro?
Liste pares de familiares que fizeram transações entre si
Qual a média de idade das pessoas por região?
Quantas transações foram feitas por mês em 2024?
Quais são os graus de parentesco mais comuns?
Quais empresas de construção civil receberam mais transferências?
Há algum CPF que recebe de muitos CNPJs diferentes?
```

## Estrutura de arquivos

```
modules/text-to-sql/
├── docker-compose.yml      # Ollama + ollama-init + Streamlit chat
├── .env.example            # variáveis de ambiente comentadas
├── .env                    # sua configuração local (não versionar)
├── README.md               # este arquivo
└── app/
    ├── Dockerfile          # imagem Python 3.11 slim
    ├── requirements.txt    # dependências Python
    ├── agent.py            # LangChain: geração de SQL + interpretação
    └── main.py             # Streamlit: interface do chat
```

## Detalhes técnicos

### `agent.py` — LangChain chain

O agente usa duas chains encadeadas:

**Chain 1 — pergunta → SQL**

```
ChatPromptTemplate(system=schema+regras, human=pergunta)
    │
    ▼
ChatOllama(model, temperature=0)
    │
    ▼
StrOutputParser()  →  SQL puro
```

O prompt de sistema inclui o schema completo das três tabelas com tipos, valores válidos e regras específicas do dialeto Trino (prefixo `iceberg.analise`, sintaxe de TIMESTAMP, CAST para decimais, etc.).

**Chain 2 — SQL + resultado → linguagem natural**

```
ChatPromptTemplate(pergunta original + SQL + resultado CSV)
    │
    ▼
ChatOllama(model, temperature=0)
    │
    ▼
StrOutputParser()  →  resposta em português
```

### `main.py` — Streamlit UI

- O agente é instanciado com `@st.cache_resource` — criado uma vez, reutilizado em toda a sessão
- O histórico de mensagens fica em `st.session_state.messages` (incluindo DataFrame para re-renderização)
- Gráfico Plotly gerado automaticamente: detecta colunas numéricas e categóricas no DataFrame e plota um bar chart com as primeiras 20 linhas

### Rede Docker

O container `chat` participa de duas redes:

| Rede | Propósito |
|---|---|
| `text-to-sql` | Comunicação interna com o Ollama |
| `lakehouse` (externa) | Acesso ao Trino do stack principal |

O Ollama fica isolado na rede interna e não precisa acessar o Trino diretamente.

## Parar o módulo

```bash
docker compose down          # para os containers, mantém o volume do modelo
docker compose down -v       # apaga também o volume (modelo será baixado novamente)
```

## Resolução de problemas

**Chat não carrega / erro de conexão com Trino**

Verifique se o stack principal está rodando e se o nome da rede está correto:

```bash
docker compose -f ../../docker-compose.yml ps
docker network ls | grep lakehouse
```

**Modelo ainda não disponível / erro no Ollama**

Aguarde o download terminar e verifique:

```bash
docker logs ollama-init
docker logs ollama
curl http://localhost:11434/api/tags    # lista modelos disponíveis
```

**SQL gerado incorreto / erros de sintaxe**

Troque para um modelo com melhor capacidade de código (ex: `qwen2.5-coder:7b`) e ajuste o `OLLAMA_MODEL` no `.env`.

**Pergunta retorna erro `Table not found`**

Confirme que os dados foram carregados no Trino:

```bash
docker exec trino trino --execute "SHOW TABLES IN iceberg.analise;"
```

Se a tabela não existir, execute os scripts da pasta `data/` do projeto:

```bash
docker cp ../../data/01_schema.sql trino:/tmp/ && docker exec trino trino --file /tmp/01_schema.sql
```
