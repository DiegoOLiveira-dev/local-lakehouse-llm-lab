-- ==========================================================================
-- Schema: analise  |  Catálogo: iceberg  |  Ambiente: Trino + Nessie + MinIO
-- ==========================================================================

CREATE SCHEMA IF NOT EXISTS iceberg.analise
WITH (location = 's3://warehouse/analise/');

-- --------------------------------------------------------------------------
-- Tabela: documentos
-- Contém todos os CPFs (pessoas físicas) e CNPJs (empresas) do cenário.
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS iceberg.analise.documentos (
    documento       VARCHAR,
    tipo_documento  VARCHAR,   -- 'CPF' | 'CNPJ'
    nome            VARCHAR,
    idade           INTEGER,   -- preenchido apenas para CPF
    regiao          VARCHAR,
    cidade          VARCHAR,
    cnae_codigo     VARCHAR,   -- preenchido apenas para CNPJ
    cnae_descricao  VARCHAR    -- preenchido apenas para CNPJ
)
WITH (
    format = 'PARQUET',
    location = 's3://warehouse/analise/documentos/'
);

-- --------------------------------------------------------------------------
-- Tabela: transacoes
-- Movimentações financeiras entre documentos (origem → destino).
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS iceberg.analise.transacoes (
    id                  VARCHAR,
    documento_origem    VARCHAR,
    documento_destino   VARCHAR,
    tipo_transacao      VARCHAR,   -- pix | doc | ted | pagamento_cartao_credito
    data_transacao      TIMESTAMP,
    valor               DECIMAL(15, 2)
)
WITH (
    format = 'PARQUET',
    partitioning = ARRAY['month(data_transacao)'],
    location = 's3://warehouse/analise/transacoes/'
);

-- --------------------------------------------------------------------------
-- Tabela: relacoes_familiares
-- Parentesco entre pessoas físicas (subconjunto dos CPFs).
-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS iceberg.analise.relacoes_familiares (
    id               VARCHAR,
    documento_p1     VARCHAR,
    documento_p2     VARCHAR,
    grau_parentesco  VARCHAR
    -- pai | mae | filho | filha | irmao | irma | meio_irmao | meio_irma
    -- conjuge | tio | tia | sobrinho | sobrinha | avo_paterno | avo_materna
)
WITH (
    format = 'PARQUET',
    location = 's3://warehouse/analise/relacoes_familiares/'
);
