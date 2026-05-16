import os
import re
from typing import Generator
import pandas as pd
import trino
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.language_models.chat_models import BaseChatModel

SCHEMA_CONTEXT = """
Tabela: iceberg.analise.documentos
Colunas:
  documento       VARCHAR  -- CPF (ex: '123.456.789-00') ou CNPJ (ex: '12.345.678/0001-00')
  tipo_documento  VARCHAR  -- 'CPF' | 'CNPJ'
  nome            VARCHAR  -- nome fictício da pessoa ou empresa
  idade           INTEGER  -- preenchido apenas para CPF; NULL para CNPJ
  regiao          VARCHAR  -- 'Norte' | 'Nordeste' | 'Centro-Oeste' | 'Sudeste' | 'Sul'
  cidade          VARCHAR
  cnae_codigo     VARCHAR  -- somente CNPJ (ex: '6201-5/01'); NULL para CPF
  cnae_descricao  VARCHAR  -- somente CNPJ; NULL para CPF

Tabela: iceberg.analise.transacoes
Colunas:
  id                VARCHAR        -- UUID da transação
  documento_origem  VARCHAR        -- quem enviou (CPF ou CNPJ)
  documento_destino VARCHAR        -- quem recebeu (CPF ou CNPJ)
  tipo_transacao    VARCHAR        -- 'pix' | 'doc' | 'ted' | 'pagamento_cartao_credito'
  data_transacao    TIMESTAMP      -- período: 2023-01-02 a 2024-12-29
  valor             DECIMAL(15,2)  -- valor em reais

Tabela: iceberg.analise.relacoes_familiares
Colunas:
  id               VARCHAR  -- UUID
  documento_p1     VARCHAR  -- CPF da primeira pessoa
  documento_p2     VARCHAR  -- CPF da segunda pessoa
  grau_parentesco  VARCHAR  -- 'pai' | 'mae' | 'filho' | 'filha' | 'irmao' | 'irma'
                            -- 'meio_irmao' | 'meio_irma' | 'conjuge'
                            -- 'tio' | 'tia' | 'sobrinho' | 'sobrinha'
                            -- 'avo_paterno' | 'avo_materna'
  Nota: relação é armazenada em uma única direção.
        Para busca bidirecional use OR nas condições de join.
"""

SQL_SYSTEM = """\
Você é um especialista em SQL para Trino (compatível com ANSI SQL).

Schema disponível:
{schema}

REGRAS OBRIGATÓRIAS:
1. Sempre use o prefixo completo: iceberg.analise.<tabela>
2. Timestamps: TIMESTAMP '2023-01-01 00:00:00'
3. Strings: aspas simples apenas
4. Sempre inclua LIMIT (máximo 50 linhas) para evitar respostas longas
5. CAST(expr AS DECIMAL(15,2)) para somas e médias monetárias
6. Para relacoes_familiares bidirecional: use OR em ambas as direções
7. Retorne APENAS o SQL puro — sem comentários, sem ```sql, sem explicações
"""

ANSWER_SYSTEM = """\
Você é um analista de dados que interpreta resultados de queries SQL.
Responda SEMPRE em português brasileiro, de forma clara e natural.
Destaque insights relevantes quando existirem.
Se a query não retornar resultados, informe educadamente.
Se os dados contiverem valores monetários, formate como reais (R$).
"""


def build_llm(provider: str) -> BaseChatModel:
    if provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(
            model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
            api_key=os.getenv("GROQ_API_KEY", ""),
            temperature=0,
        )
    else:
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", "llama3.2"),
            base_url=os.getenv("OLLAMA_HOST", "http://ollama:11434"),
            temperature=0,
        )


class TextToSQLAgent:
    def __init__(self, provider: str = "ollama"):
        self.provider = provider
        self.llm = build_llm(provider)
        self.trino_host    = os.getenv("TRINO_HOST",     "trino")
        self.trino_port    = int(os.getenv("TRINO_PORT", "8080"))
        self.trino_user    = os.getenv("TRINO_USER",     "admin")
        self.trino_catalog = os.getenv("TRINO_CATALOG",  "iceberg")
        self.trino_schema  = os.getenv("TRINO_SCHEMA",   "analise")
        self._build_chains()

    def _build_chains(self):
        sql_prompt = ChatPromptTemplate.from_messages([
            ("system", SQL_SYSTEM.format(schema=SCHEMA_CONTEXT)),
            ("human", "{question}"),
        ])
        self.sql_chain = sql_prompt | self.llm | StrOutputParser()

        answer_prompt = ChatPromptTemplate.from_messages([
            ("system", ANSWER_SYSTEM),
            ("human", (
                "Pergunta original: {question}\n\n"
                "SQL executado:\n{sql}\n\n"
                "Resultado (até 50 linhas):\n{result}\n\n"
                "Forneça uma resposta clara e informativa:"
            )),
        ])
        self.answer_chain = answer_prompt | self.llm | StrOutputParser()

    def _clean_sql(self, raw: str) -> str:
        sql = re.sub(r"```sql\s*", "", raw, flags=re.IGNORECASE)
        sql = re.sub(r"```\s*", "", sql)
        return sql.strip()

    def generate_sql(self, question: str) -> str:
        return self._clean_sql(self.sql_chain.invoke({"question": question}))

    def execute(self, sql: str) -> pd.DataFrame:
        conn = trino.dbapi.connect(
            host=self.trino_host,
            port=self.trino_port,
            user=self.trino_user,
            catalog=self.trino_catalog,
            schema=self.trino_schema,
        )
        cur = conn.cursor()
        cur.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
        conn.close()
        return pd.DataFrame(rows, columns=cols)

    def stream_answer(self, question: str, sql: str, df: pd.DataFrame) -> Generator:
        result_str = (
            df.to_string(index=False) if not df.empty
            else "Nenhum resultado encontrado."
        )
        return self.answer_chain.stream({
            "question": question,
            "sql":      sql,
            "result":   result_str[:4000],
        })
