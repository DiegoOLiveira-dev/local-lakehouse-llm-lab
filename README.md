# Local Lakehouse + LLM Lab

Stack equivalente a **S3 + Glue Catalog + Athena + Lake Formation** rodando 100% na sua máquina — com um chatbot que responde perguntas sobre os dados em linguagem natural.

Projeto de estudo que cobre lakehouse, Apache Iceberg, Text-to-SQL com LLM e Data Mesh em ambiente local com Docker.

---

## Stack

| AWS | Equivalente local | Porta |
|---|---|---|
| S3 | MinIO | 9000 (API) / 9001 (console) |
| Glue Data Catalog | Nessie | 19120 |
| Athena | Trino | 8080 |
| Iceberg / Parquet | Apache Iceberg | — |

---

## Estrutura do projeto

```
local-lakehouse-llm-lab/
├── docker-compose.yml          # infra principal: MinIO + Nessie + Trino
├── trino/
│   └── catalog/
│       ├── iceberg.properties  # conector Iceberg → Nessie + MinIO
│       └── memory.properties   # catálogo in-memory para testes rápidos
├── data/
│   ├── generate_data.py        # gerador de dados fictícios (seed fixo)
│   ├── 01_schema.sql           # criação do schema iceberg.analise
│   ├── 02_documentos.sql       # carga: 200 CPFs/CNPJs fictícios
│   ├── 03_transacoes.sql       # carga: 1.124 transações financeiras
│   ├── 04_relacoes_familiares.sql  # carga: 107 relações de parentesco
│   └── ESTRUTURA_TABELAS.md    # documentação detalhada do schema
└── modules/
    ├── text-to-sql/            # chatbot Text-to-SQL com Ollama + Groq
    └── openmetadata/           # data catalog com discovery e lineage
```

---

## Início rápido

### 1. Subir a infra principal

```bash
docker compose up -d
```

Aguarde ~30s. Verifique com:

```bash
docker compose ps
```

### 2. Carregar os dados de exemplo

```bash
cd data
python3 generate_data.py
```

Em seguida, execute os SQLs no Trino:

```bash
for f in 01_schema.sql 02_documentos.sql 03_transacoes.sql 04_relacoes_familiares.sql; do
  docker cp $f trino:/tmp/ && docker exec trino trino --file /tmp/$f
done
```

### 3. Subir o módulo de chat

```bash
cd modules/text-to-sql
cp .env.example .env
# edite .env e adicione GROQ_API_KEY se quiser usar o Groq
docker compose up -d
```

Acesse **http://localhost:8501** e converse com os dados.

---

## Acessos

| Serviço | URL | Credenciais |
|---|---|---|
| MinIO Console | http://localhost:9001 | `admin` / `admin12345` |
| Nessie UI | http://localhost:19120 | — |
| Trino UI | http://localhost:8080 | `admin` (sem senha) |
| Chat UI | http://localhost:8501 | — |

---

## Dados de exemplo

O cenário simula uma base de **análise financeira** com dados 100% fictícios:

- **`documentos`** — 200 registros: 130 CPFs e 70 CNPJs com CNAE
- **`transacoes`** — 1.124 movimentações financeiras (PIX, TED, DOC, cartão) entre 2023–2024
- **`relacoes_familiares`** — 107 relações de parentesco entre os CPFs

Os dados foram gerados com seed fixo (reproduzíveis) e incluem padrões intencionais de anomalia — um grupo de "laranjas" que concentra e redistribui valores, útil para detecção de *smurfing*.

Veja `data/ESTRUTURA_TABELAS.md` para a documentação completa do schema.

---

## Testar SQL direto no Trino

```bash
docker exec -it trino trino
```

```sql
-- Listar tabelas
SHOW TABLES IN iceberg.analise;

-- Top 5 quem mais enviou via PIX
SELECT d.nome, SUM(t.valor) AS total
FROM iceberg.analise.transacoes t
JOIN iceberg.analise.documentos d ON d.documento = t.documento_origem
WHERE t.tipo_transacao = 'pix'
GROUP BY d.nome
ORDER BY total DESC
LIMIT 5;

-- Time travel (Iceberg)
SELECT * FROM iceberg.analise.transacoes FOR VERSION AS OF <snapshot_id>;
```

---

## Módulos

### [Text-to-SQL](modules/text-to-sql/)

Chat em linguagem natural sobre o lakehouse. Suporta dois modos:

- **Ollama (local)** — sem enviar dados para fora, roda em CPU (~40–80s por resposta)
- **Groq (API)** — mesma qualidade, 1–3s por resposta, free tier generoso

### [OpenMetadata](modules/openmetadata/) *(opcional)*

Data catalog com discovery, lineage e documentação das tabelas.

```bash
cd modules/openmetadata
docker compose up -d
# UI: http://localhost:8585  →  admin / Admin@1234
```

---

## Conectar via DBeaver

- Driver: **Trino JDBC**
- URL: `jdbc:trino://localhost:8080`
- Usuário: `admin`
- Catálogo padrão: `iceberg`

## Conectar via Python

```python
from sqlalchemy import create_engine
engine = create_engine("trino://admin@localhost:8080/iceberg")
```

---

## Derrubar a infra

```bash
docker compose down          # mantém volumes (dados persistidos)
docker compose down -v       # apaga volumes (recomeço limpo)
```

---

## Tecnologias

- [MinIO](https://min.io/) — object storage compatível com S3
- [Project Nessie](https://projectnessie.org/) — catálogo Iceberg com versionamento Git-like
- [Trino](https://trino.io/) — query engine SQL distribuído
- [Apache Iceberg](https://iceberg.apache.org/) — formato de tabela open table format
- [LangChain](https://langchain.com/) — orquestração do agente Text-to-SQL
- [Ollama](https://ollama.com/) — servidor de LLMs locais
- [Groq](https://groq.com/) — inferência rápida via API (free tier)
- [Streamlit](https://streamlit.io/) — interface do chat
