# Estrutura das Tabelas — Cenário de Análise Financeira

**Catálogo:** `iceberg`  
**Schema:** `analise`  
**Ambiente:** Trino 455 + Nessie 0.99.0 + MinIO (formato Parquet)  
**Período dos dados:** 2023-01-02 a 2024-12-29

---

## 1. `iceberg.analise.documentos`

Cadastro central de todos os participantes do cenário — pessoas físicas (CPF) e jurídicas (CNPJ).

```sql
CREATE TABLE iceberg.analise.documentos (
    documento       VARCHAR,        -- CPF (000.000.000-00) ou CNPJ (00.000.000/0000-00)
    tipo_documento  VARCHAR,        -- 'CPF' | 'CNPJ'
    nome            VARCHAR,        -- nome fictício da pessoa ou empresa
    idade           INTEGER,        -- somente CPF; NULL para CNPJ
    regiao          VARCHAR,        -- Norte | Nordeste | Centro-Oeste | Sudeste | Sul
    cidade          VARCHAR,        -- cidade dentro da região
    cnae_codigo     VARCHAR,        -- somente CNPJ (ex: '6201-5/01'); NULL para CPF
    cnae_descricao  VARCHAR         -- somente CNPJ; descrição do CNAE; NULL para CPF
)
```

**Armazenamento:** `s3://warehouse/analise/documentos/` (Parquet, sem particionamento)

### Volume e distribuição

| tipo_documento | Registros |
|---|---|
| CPF  | 130 |
| CNPJ | 70  |
| **Total** | **200** |

| Região | Registros |
|---|---|
| Centro-Oeste | 45 |
| Sudeste      | 45 |
| Sul          | 39 |
| Nordeste     | 37 |
| Norte        | 34 |

### CNAEs cadastrados (70 CNPJs · 60 códigos distintos)

| CNAE | Descrição | Qtd |
|---|---|---|
| 6612-6/04 | Corretoras de contratos de mercadorias | 3 |
| 8121-4/00 | Limpeza em prédios e domicílios | 3 |
| 4512-9/01 | Representantes comerciais — veículos | 3 |
| 4520-0/08 | Manutenção e reparação elétrica de veículos | 3 |
| 6021-7/00 | Atividades de televisão aberta | 3 |
| 8531-7/00 | Educação superior — graduação | 3 |
| 7912-1/00 | Operadores turísticos | 3 |
| 8630-5/02 | Atividade médica ambulatorial com recursos cirúrgicos | 2 |
| 6209-1/00 | Suporte técnico, manutenção e outros serviços em TI | 2 |
| 4941-5/01 | Transporte rodoviário de carga municipal | 2 |
| 4673-7/00 | Comércio atacadista de madeira e derivados | 2 |
| 7112-0/00 | Serviços de engenharia | 2 |
| 6424-7/01 | Bancos cooperativos | 2 |
| 4744-0/05 | Comércio varejista de materiais de construção | 2 |
| 6201-5/01 | Desenvolvimento de software sob encomenda | 2 |
| 2930-1/01 | Fabricação de peças para sistema motor de veículos | 2 |
| 7111-1/00 | Serviços de arquitetura | 2 |
| 6010-1/00 | Atividades de rádio | 2 |
| 4642-7/01 | Comércio atacadista de artigos do vestuário | 1 |
| 4712-1/00 | Minimercados, mercearias e armazéns | 1 |
| 4631-1/00 | Comércio atacadista de leite e laticínios | 1 |
| 2392-3/00 | Fabricação de cal e gesso | 1 |
| 8630-5/04 | Atividade odontológica | 1 |
| 6920-6/01 | Atividades de contabilidade | 1 |
| 7320-3/00 | Pesquisas de mercado e opinião pública | 1 |
| 0322-1/02 | Cultivo de flores | 1 |
| 4530-7/01 | Comércio por atacado de peças para veículos | 1 |
| 9003-5/00 | Gestão de espaços para artes cênicas | 1 |
| 5590-6/01 | Albergues, exceto assistenciais | 1 |
| 9001-9/01 | Produção teatral | 1 |
| 4771-7/02 | Farmácia com manipulação de fórmulas | 1 |
| 0151-2/01 | Criação de bovinos para corte | 1 |
| 4711-3/01 | Supermercados | 1 |
| 8599-6/04 | Treinamento em desenvolvimento profissional | 1 |
| 4330-4/05 | Tratamentos e revestimentos em metais e madeiras | 1 |
| 4120-4/00 | Construção de edifícios | 1 |
| 6202-3/00 | Licenciamento de programas de computador | 1 |
| 6920-6/02 | Escritórios de auditoria | 1 |
| 7490-1/04 | Intermediação e agenciamento de serviços | 1 |
| 4511-1/01 | Comércio a varejo de automóveis novos | 1 |
| 3512-3/00 | Transmissão de energia elétrica | 1 |
| 6619-3/99 | Outras atividades auxiliares dos serviços financeiros | 1 |
| 4729-6/99 | Comércio varejista de produtos alimentícios em geral | 1 |
| 0111-3/01 | Cultivo de arroz | 1 |
| 5611-2/01 | Restaurantes e similares | 1 |

> **Observação:** O CNAE **não está codificado no número do CNPJ**. Ele é um atributo cadastral separado (Receita Federal). No cenário, foi associado diretamente na tabela `documentos` durante a geração dos dados.

---

## 2. `iceberg.analise.transacoes`

Movimentações financeiras entre documentos (CPF ou CNPJ), cobrindo o período 2023–2024.

```sql
CREATE TABLE iceberg.analise.transacoes (
    id                  VARCHAR,        -- UUID da transação
    documento_origem    VARCHAR,        -- quem enviou (CPF ou CNPJ)
    documento_destino   VARCHAR,        -- quem recebeu (CPF ou CNPJ)
    tipo_transacao      VARCHAR,        -- 'pix' | 'doc' | 'ted' | 'pagamento_cartao_credito'
    data_transacao      TIMESTAMP,      -- data e hora da transação
    valor               DECIMAL(15, 2)  -- valor em reais
)
```

**Armazenamento:** `s3://warehouse/analise/transacoes/` (Parquet, particionado por `month(data_transacao)`)

### Volume e estatísticas por tipo

| Tipo | Qtd | Valor mínimo | Valor médio | Valor máximo |
|---|---|---|---|---|
| pix                    | 456 | R$ 19,39      | R$ 28.515,30  | R$ 149.574,30 |
| ted                    | 330 | R$ 2.585,87   | R$ 100.190,87 | R$ 198.955,99 |
| doc                    | 187 | R$ 1.712,98   | R$ 49.608,68  | R$ 99.513,09  |
| pagamento_cartao_credito | 151 | R$ 52,27    | R$ 4.307,65   | R$ 7.994,51   |
| **Total**              | **1.124** | | | |

### Fluxos simulados

| Fluxo | Descrição | Aprox. registros |
|---|---|---|
| CPF → CNPJ | Compras e pagamentos de pessoa para empresa | 400 |
| CPF → CPF  | Transferências entre pessoas físicas | 350 |
| CNPJ → CPF | Pagamentos de salário, reembolso, prêmios | 150 |
| CNPJ → CNPJ | Transações B2B entre empresas | 150 |
| Padrão "laranja" | 6 CNPJs enviam grandes volumes para 1 CPF intermediário, que redistribui para 7 CPFs receptores | ~70 |

> **Padrão de anomalia embutido:** um grupo de 8 CPFs concentra recebimentos de alto valor vindos de múltiplos CNPJs e os redistribui em seguida — útil para demonstrar análise de grafo ou detecção de *smurfing*.

---

## 3. `iceberg.analise.relacoes_familiares`

Grau de parentesco entre pessoas físicas. Cobre aproximadamente 45% dos CPFs cadastrados.

```sql
CREATE TABLE iceberg.analise.relacoes_familiares (
    id               VARCHAR,   -- UUID do relacionamento
    documento_p1     VARCHAR,   -- CPF da primeira pessoa
    documento_p2     VARCHAR,   -- CPF da segunda pessoa
    grau_parentesco  VARCHAR    -- ver valores válidos abaixo
)
```

**Armazenamento:** `s3://warehouse/analise/relacoes_familiares/` (Parquet, sem particionamento)

### Valores de `grau_parentesco`

| Valor | Descrição |
|---|---|
| `conjuge`      | Cônjuge / companheiro(a) |
| `filho`        | Filho |
| `filha`        | Filha |
| `irmao`        | Irmão |
| `irma`         | Irmã |
| `meio_irmao`   | Meio-irmão |
| `meio_irma`    | Meia-irmã |
| `tio`          | Tio |
| `tia`          | Tia |
| `sobrinho`     | Sobrinho |
| `sobrinha`     | Sobrinha |
| `avo_paterno`  | Avô/avó paterno(a) |
| `avo_materna`  | Avô/avó materna(a) |

### Distribuição dos 107 registros

| grau_parentesco | Qtd |
|---|---|
| filho       | 36 |
| filha       | 16 |
| conjuge     | 16 |
| tia         |  8 |
| avo_materna |  6 |
| sobrinho    |  6 |
| irma        |  4 |
| sobrinha    |  4 |
| tio         |  3 |
| meio_irmao  |  3 |
| avo_paterno |  2 |
| irmao       |  2 |
| meio_irma   |  1 |

> **Nota:** a relação é simétrica por conteúdo, mas armazenada em uma única direção. Para consultas bidirecionais, use `OR` ou `UNION` na condição de join com `transacoes`.

---

## Joins úteis

```sql
-- Identificar o CNAE de quem enviou uma transação
SELECT t.id, t.tipo_transacao, t.valor,
       d.nome, d.tipo_documento, d.cnae_codigo, d.cnae_descricao
FROM iceberg.analise.transacoes t
JOIN iceberg.analise.documentos d ON d.documento = t.documento_origem;

-- Transações entre parentes (bidirecional)
SELECT rf.grau_parentesco, d1.nome AS remetente, d2.nome AS destinatario,
       t.tipo_transacao, t.valor, t.data_transacao
FROM iceberg.analise.relacoes_familiares rf
JOIN iceberg.analise.transacoes t
     ON (t.documento_origem = rf.documento_p1 AND t.documento_destino = rf.documento_p2)
     OR (t.documento_origem = rf.documento_p2 AND t.documento_destino = rf.documento_p1)
JOIN iceberg.analise.documentos d1 ON d1.documento = t.documento_origem
JOIN iceberg.analise.documentos d2 ON d2.documento = t.documento_destino;

-- Volume movimentado por CNAE
SELECT d.cnae_codigo, d.cnae_descricao,
       COUNT(t.id)                              AS num_transacoes,
       CAST(SUM(t.valor) AS DECIMAL(15,2))      AS total_recebido
FROM iceberg.analise.transacoes t
JOIN iceberg.analise.documentos d ON d.documento = t.documento_destino
WHERE d.tipo_documento = 'CNPJ'
GROUP BY d.cnae_codigo, d.cnae_descricao
ORDER BY total_recebido DESC;
```
