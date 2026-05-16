"""
Gerador de dados fictícios para cenário de análise financeira no Lakehouse.
Cria três tabelas:
  - documentos    : CPFs e CNPJs com dados cadastrais
  - transacoes    : movimentações financeiras entre documentos
  - relacoes_fam  : grau de parentesco entre pessoas físicas (subconjunto)
"""

import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

# ---------------------------------------------------------------------------
# Helpers de documento
# ---------------------------------------------------------------------------

def _digitos_cpf(nums):
    soma = sum((10 - i) * nums[i] for i in range(9))
    r = soma % 11
    d1 = 0 if r < 2 else 11 - r
    nums = nums + [d1]
    soma = sum((11 - i) * nums[i] for i in range(10))
    r = soma % 11
    d2 = 0 if r < 2 else 11 - r
    return nums + [d2]


def gerar_cpf():
    nums = [random.randint(0, 9) for _ in range(9)]
    nums = _digitos_cpf(nums)
    return f"{''.join(map(str,nums[:3]))}.{''.join(map(str,nums[3:6]))}.{''.join(map(str,nums[6:9]))}-{''.join(map(str,nums[9:]))}"


def gerar_cnpj():
    nums = [random.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(pesos1[i] * nums[i] for i in range(12))
    r = soma % 11
    d1 = 0 if r < 2 else 11 - r
    nums.append(d1)
    pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    soma = sum(pesos2[i] * nums[i] for i in range(13))
    r = soma % 11
    d2 = 0 if r < 2 else 11 - r
    nums.append(d2)
    return (f"{''.join(map(str,nums[:2]))}.{''.join(map(str,nums[2:5]))}."
            f"{''.join(map(str,nums[5:8]))}/{''.join(map(str,nums[8:12]))}-"
            f"{''.join(map(str,nums[12:]))}")


# ---------------------------------------------------------------------------
# Dados de referência
# ---------------------------------------------------------------------------

REGIOES_CIDADES = {
    "Norte":        ["Manaus", "Belém", "Porto Velho", "Macapá", "Rio Branco", "Boa Vista", "Palmas"],
    "Nordeste":     ["Salvador", "Fortaleza", "Recife", "Natal", "Maceió", "São Luís", "João Pessoa", "Teresina", "Aracaju"],
    "Centro-Oeste": ["Brasília", "Goiânia", "Campo Grande", "Cuiabá", "Anápolis"],
    "Sudeste":      ["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Vitória", "Campinas", "Guarulhos",
                     "São Bernardo do Campo", "Ribeirão Preto", "Sorocaba", "Osasco"],
    "Sul":          ["Curitiba", "Porto Alegre", "Florianópolis", "Londrina", "Joinville", "Caxias do Sul",
                     "Maringá", "Ponta Grossa", "Blumenau"],
}

CNAES = [
    ("4711-3/01", "Comércio varejista de mercadorias em geral (supermercados)"),
    ("4712-1/00", "Comércio varejista - minimercados, mercearias e armazéns"),
    ("4721-1/02", "Padaria e confeitaria com predominância de revenda"),
    ("4781-4/00", "Comércio varejista de artigos do vestuário e acessórios"),
    ("4744-0/05", "Comércio varejista de materiais de construção"),
    ("6201-5/01", "Desenvolvimento de programas de computador sob encomenda"),
    ("6202-3/00", "Desenvolvimento e licenciamento de programas de computador customizáveis"),
    ("6209-1/00", "Suporte técnico, manutenção e outros serviços em TI"),
    ("4530-7/01", "Comércio por atacado de peças e acessórios para veículos"),
    ("4511-1/01", "Comércio a varejo de automóveis, camionetas e utilitários novos"),
    ("4512-9/01", "Representantes comerciais e agentes do comércio de veículos"),
    ("5611-2/01", "Restaurantes e similares"),
    ("5620-1/01", "Fornecimento de alimentos preparados para empresas"),
    ("8630-5/02", "Atividade médica ambulatorial com recursos cirúrgicos"),
    ("8630-5/04", "Atividade odontológica"),
    ("8011-1/01", "Atividades de vigilância e segurança privada"),
    ("4722-9/01", "Comércio varejista de carnes - açougues"),
    ("7320-3/00", "Pesquisas de mercado e de opinião pública"),
    ("6422-1/00", "Bancos múltiplos, com carteira comercial"),
    ("6424-7/01", "Bancos cooperativos"),
    ("6431-0/00", "Bancos múltiplos, sem carteira comercial"),
    ("6619-3/99", "Outras atividades auxiliares dos serviços financeiros"),
    ("6612-6/04", "Corretoras de contratos de mercadorias"),
    ("7490-1/04", "Atividades de intermediação e agenciamento de serviços"),
    ("8599-6/04", "Treinamento em desenvolvimento profissional e gerencial"),
    ("8531-7/00", "Educação superior - graduação"),
    ("8541-4/00", "Educação profissional de nível técnico"),
    ("4120-4/00", "Construção de edifícios"),
    ("4330-4/05", "Tratamentos e revestimentos em metais e madeiras"),
    ("4941-5/01", "Transporte rodoviário de carga municipal"),
    ("4922-1/02", "Transporte rodoviário coletivo de passageiros intermunicipal"),
    ("7111-1/00", "Serviços de arquitetura"),
    ("7112-0/00", "Serviços de engenharia"),
    ("6911-7/01", "Serviços advocatícios"),
    ("6920-6/01", "Atividades de contabilidade"),
    ("6920-6/02", "Escritórios de auditoria"),
    ("4771-7/01", "Comércio varejista de produtos farmacêuticos sem manipulação de fórmulas"),
    ("4771-7/02", "Comércio varejista de produtos farmacêuticos com manipulação de fórmulas"),
    ("5510-8/01", "Hotéis"),
    ("5590-6/01", "Albergues, exceto assistenciais"),
    ("7912-1/00", "Operadores turísticos"),
    ("9001-9/01", "Produção teatral"),
    ("9003-5/00", "Gestão de espaços para artes cênicas, espetáculos e outras atividades artísticas"),
    ("3512-3/00", "Transmissão de energia elétrica"),
    ("3600-6/01", "Captação, tratamento e distribuição de água"),
    ("7210-0/00", "Pesquisa e desenvolvimento experimental em ciências físicas e naturais"),
    ("6321-1/00", "Portais, provedores de conteúdo e outros serviços de informação na internet"),
    ("4651-6/01", "Comércio atacadista de equipamentos de informática"),
    ("4520-0/08", "Serviços de manutenção e reparação elétrica de veículos automotores"),
    ("4729-6/99", "Comércio varejista de produtos alimentícios em geral"),
    ("8121-4/00", "Limpeza em prédios e em domicílios"),
    ("7719-5/99", "Locação de outros meios de transporte não especificados anteriormente"),
    ("6010-1/00", "Atividades de rádio"),
    ("6021-7/00", "Atividades de televisão aberta"),
    ("1811-3/01", "Impressão de jornais"),
    ("4631-1/00", "Comércio atacadista de leite e laticínios"),
    ("0111-3/01", "Cultivo de arroz"),
    ("0151-2/01", "Criação de bovinos para corte"),
    ("0322-1/02", "Cultivo de flores, exceto em vasos"),
    ("4673-7/00", "Comércio atacadista de madeira e produtos derivados"),
    ("2392-3/00", "Fabricação de cal e gesso"),
    ("2930-1/01", "Fabricação de peças e acessórios para o sistema motor de veículos automotores"),
    ("4634-6/02", "Comércio atacadista de aves abatidas e derivados"),
    ("4642-7/01", "Comércio atacadista de artigos do vestuário e complementos, exceto profissionais e de segurança"),
]

NOMES_MASC = [
    "João", "José", "Carlos", "Paulo", "Pedro", "Lucas", "Marcos", "Luis", "Gabriel", "Rafael",
    "Daniel", "Marcelo", "Bruno", "Eduardo", "Felipe", "Diego", "Fernando", "Rodrigo", "Anderson",
    "Thiago", "Alexandre", "Roberto", "Sergio", "Gustavo", "Ricardo", "Henrique", "Mateus", "Vitor",
    "Leonardo", "Fabio", "Wilson", "Gilberto", "Renato", "Leandro", "Adriano", "Márcio", "Rogério",
    "Cláudio", "Eder", "Valter", "Dionísio", "Raimundo", "Benedito", "Sebastião", "Heraldo",
]

NOMES_FEM = [
    "Maria", "Ana", "Francisca", "Antônia", "Adriana", "Juliana", "Márcia", "Fernanda", "Patrícia",
    "Aline", "Sandra", "Camila", "Amanda", "Bruna", "Jéssica", "Letícia", "Natália", "Vanessa",
    "Cristina", "Luciana", "Denise", "Simone", "Priscila", "Beatriz", "Carla", "Daniela", "Tatiana",
    "Gabriela", "Viviane", "Renata", "Elaine", "Cláudia", "Mônica", "Débora", "Lúcia", "Mariana",
    "Paula", "Isabela", "Carolina", "Larissa", "Suelen", "Aparecida", "Rosangela", "Cleide",
]

SOBRENOMES = [
    "Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Rodrigues", "Alves",
    "Nascimento", "Carvalho", "Ferreira", "Gomes", "Martins", "Araujo", "Melo", "Barbosa", "Ribeiro",
    "Rocha", "Cardoso", "Correia", "Dias", "Castro", "Pinto", "Nunes", "Medeiros", "Teixeira",
    "Monteiro", "Freitas", "Moura", "Campos", "Ramos", "Rezende", "Vieira", "Batista", "Borges",
    "Fonseca", "Machado", "Cunha", "Pires", "Cavalcante", "Andrade", "Duarte", "Mendes",
]

EMP_BASE  = ["Alpha", "Beta", "Delta", "Omega", "Nova", "Prime", "Max", "Plus", "Pro", "Top",
             "Brasil", "Nacional", "Central", "Global", "Smart", "Fast", "Best", "Quality",
             "Premium", "Master", "Super", "Mega", "Flex", "Tech", "Net", "Digital", "Connect",
             "Verde", "Azul", "Forte", "Real", "Total", "Ideal", "Multi", "Inter", "Sul", "Norte",
             "Leste", "Oeste", "Sol", "Mar", "Terra", "Vivo", "Ativo", "Novo", "Ágil", "Claro"]

EMP_TIPO  = ["Comercial", "Serviços", "Distribuidora", "Indústria", "Construtora", "Tecnologia",
             "Consultoria", "Transportes", "Agro", "Saúde", "Alimentação", "Soluções", "Sistemas",
             "Logística", "Finanças", "Mídia", "Energia", "Educação", "Eventos", "Projetos"]

EMP_SUFX  = ["LTDA", "S.A.", "EIRELI", "ME", "EPP", "S/A", "LTDA ME"]

PARENTESCOS = [
    "pai", "mae", "filho", "filha", "irmao", "irma",
    "avo_paterno", "avo_materna", "avo_paterno", "avo_materna",
    "tio", "tia", "sobrinho", "sobrinha", "conjuge", "meio_irmao", "meio_irma",
]

TIPOS_TX = ["pix", "pix", "pix", "doc", "ted", "ted", "pagamento_cartao_credito"]

# ---------------------------------------------------------------------------
# Geração dos documentos
# ---------------------------------------------------------------------------

def sortear_regiao_cidade():
    regiao = random.choice(list(REGIOES_CIDADES.keys()))
    cidade = random.choice(REGIOES_CIDADES[regiao])
    return regiao, cidade


def gerar_nome_pf():
    genero = random.choice(["M", "F"])
    if genero == "M":
        return f"{random.choice(NOMES_MASC)} {random.choice(SOBRENOMES)} {random.choice(SOBRENOMES)}"
    return f"{random.choice(NOMES_FEM)} {random.choice(SOBRENOMES)} {random.choice(SOBRENOMES)}"


def gerar_nome_pj():
    return (f"{random.choice(EMP_BASE)} {random.choice(EMP_TIPO)} "
            f"{random.choice(EMP_SUFX)}")


NUM_CPF  = 130
NUM_CNPJ = 70

cpfs   = [gerar_cpf()  for _ in range(NUM_CPF)]
cnpjs  = [gerar_cnpj() for _ in range(NUM_CNPJ)]
todos_docs = cpfs + cnpjs

documentos = []

for cpf in cpfs:
    regiao, cidade = sortear_regiao_cidade()
    documentos.append({
        "documento":      cpf,
        "tipo_documento": "CPF",
        "nome":           gerar_nome_pf(),
        "idade":          random.randint(18, 75),
        "regiao":         regiao,
        "cidade":         cidade,
        "cnae_codigo":    None,
        "cnae_descricao": None,
    })

for cnpj in cnpjs:
    regiao, cidade = sortear_regiao_cidade()
    cnae_codigo, cnae_desc = random.choice(CNAES)
    documentos.append({
        "documento":      cnpj,
        "tipo_documento": "CNPJ",
        "nome":           gerar_nome_pj(),
        "idade":          None,
        "regiao":         regiao,
        "cidade":         cidade,
        "cnae_codigo":    cnae_codigo,
        "cnae_descricao": cnae_desc,
    })

# ---------------------------------------------------------------------------
# Geração das transações  (≥ 1 000 registros com padrões variados)
# ---------------------------------------------------------------------------

DATA_INI = datetime(2023, 1, 1)
DATA_FIM = datetime(2024, 12, 31)


def data_aleatoria():
    delta = DATA_FIM - DATA_INI
    return DATA_INI + timedelta(seconds=random.randint(0, int(delta.total_seconds())))


def valor_aleatorio(tipo):
    if tipo == "pagamento_cartao_credito":
        return round(random.uniform(10, 8_000), 2)
    if tipo == "pix":
        # mistura de valores pequenos e altos
        return round(random.choice([
            random.uniform(5, 500),
            random.uniform(500, 10_000),
            random.uniform(10_000, 150_000),
        ]), 2)
    if tipo == "ted":
        return round(random.uniform(1_000, 200_000), 2)
    # doc
    return round(random.uniform(500, 100_000), 2)


transacoes = []

# 1. Fluxo normal: pessoa → empresa (compras, pagamentos)
for _ in range(400):
    origem  = random.choice(cpfs)
    destino = random.choice(cnpjs)
    tipo    = random.choice(["pix", "pagamento_cartao_credito", "ted"])
    transacoes.append({
        "id":                str(uuid.uuid4()),
        "documento_origem":  origem,
        "documento_destino": destino,
        "tipo_transacao":    tipo,
        "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
        "valor":             valor_aleatorio(tipo),
    })

# 2. Pessoa → pessoa (transferências entre físicos)
for _ in range(350):
    origem, destino = random.sample(cpfs, 2)
    tipo = random.choice(["pix", "pix", "ted", "doc"])
    transacoes.append({
        "id":                str(uuid.uuid4()),
        "documento_origem":  origem,
        "documento_destino": destino,
        "tipo_transacao":    tipo,
        "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
        "valor":             valor_aleatorio(tipo),
    })

# 3. Empresa → pessoa (pagamentos de salário, reembolso, etc.)
for _ in range(150):
    origem  = random.choice(cnpjs)
    destino = random.choice(cpfs)
    tipo    = random.choice(["ted", "doc", "pix"])
    transacoes.append({
        "id":                str(uuid.uuid4()),
        "documento_origem":  origem,
        "documento_destino": destino,
        "tipo_transacao":    tipo,
        "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
        "valor":             valor_aleatorio(tipo),
    })

# 4. Empresa → empresa (B2B)
for _ in range(150):
    origem, destino = random.sample(cnpjs, 2)
    tipo = random.choice(["ted", "doc", "pix"])
    transacoes.append({
        "id":                str(uuid.uuid4()),
        "documento_origem":  origem,
        "documento_destino": destino,
        "tipo_transacao":    tipo,
        "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
        "valor":             valor_aleatorio(tipo),
    })

# 5. "Laranjas": grupo pequeno recebe muito e redistribui
laranjas = random.sample(cpfs, 8)
intermediario = laranjas[0]
for doc_origem in random.sample(cnpjs, 6):
    for _ in range(random.randint(4, 8)):
        tipo = "pix"
        transacoes.append({
            "id":                str(uuid.uuid4()),
            "documento_origem":  doc_origem,
            "documento_destino": intermediario,
            "tipo_transacao":    tipo,
            "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
            "valor":             round(random.uniform(9_000, 49_000), 2),
        })
for destino in laranjas[1:]:
    for _ in range(random.randint(3, 6)):
        tipo = "pix"
        transacoes.append({
            "id":                str(uuid.uuid4()),
            "documento_origem":  intermediario,
            "documento_destino": destino,
            "tipo_transacao":    tipo,
            "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
            "valor":             round(random.uniform(5_000, 40_000), 2),
        })

# Garante ≥ 1000
while len(transacoes) < 1000:
    origem  = random.choice(todos_docs)
    destino = random.choice(todos_docs)
    if origem == destino:
        continue
    tipo = random.choice(TIPOS_TX)
    transacoes.append({
        "id":                str(uuid.uuid4()),
        "documento_origem":  origem,
        "documento_destino": destino,
        "tipo_transacao":    tipo,
        "data_transacao":    data_aleatoria().strftime("%Y-%m-%d %H:%M:%S"),
        "valor":             valor_aleatorio(tipo),
    })

random.shuffle(transacoes)

# ---------------------------------------------------------------------------
# Geração das relações familiares (subconjunto dos CPFs)
# ---------------------------------------------------------------------------

# Sorteia ~40 % dos CPFs para ter algum parentesco
cpfs_com_familia = random.sample(cpfs, int(NUM_CPF * 0.45))
relacoes = []
pares_vistos = set()

def adicionar_relacao(p1, p2, grau):
    chave = tuple(sorted([p1, p2]))
    if chave not in pares_vistos:
        pares_vistos.add(chave)
        relacoes.append({
            "id":               str(uuid.uuid4()),
            "documento_p1":    p1,
            "documento_p2":    p2,
            "grau_parentesco": grau,
        })

# Famílias nucleares
i = 0
while i + 1 < len(cpfs_com_familia):
    pai  = cpfs_com_familia[i]
    mae  = cpfs_com_familia[i + 1]
    adicionar_relacao(pai, mae, "conjuge")
    num_filhos = random.randint(1, 3)
    filhos_disponiveis = [c for c in cpfs_com_familia[i+2:i+2+num_filhos]
                          if c not in [pai, mae]]
    for filho in filhos_disponiveis:
        grau_filho = random.choice(["filho", "filha"])
        adicionar_relacao(pai, filho, grau_filho)
        adicionar_relacao(mae, filho, grau_filho)
    i += 2 + len(filhos_disponiveis)

# Relações extras (tios, avós, meio-irmãos)
extras = random.sample(cpfs, min(30, len(cpfs)))
for _ in range(40):
    p1, p2 = random.sample(extras, 2)
    grau = random.choice(["tio", "tia", "sobrinho", "sobrinha",
                          "avo_paterno", "avo_materna", "meio_irmao", "meio_irma", "irmao", "irma"])
    adicionar_relacao(p1, p2, grau)

# ---------------------------------------------------------------------------
# Escrita dos arquivos SQL
# ---------------------------------------------------------------------------

OUT = Path(__file__).parent

def esc(v):
    """Escapa aspas simples em strings."""
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return str(v)


# ── 01_schema.sql ──────────────────────────────────────────────────────────
schema_sql = """\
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
"""

(OUT / "01_schema.sql").write_text(schema_sql, encoding="utf-8")
print("✔ 01_schema.sql gerado")


# ── 02_documentos.sql ──────────────────────────────────────────────────────
linhas_doc = []
for d in documentos:
    linha = (
        f"  ({esc(d['documento'])}, {esc(d['tipo_documento'])}, {esc(d['nome'])}, "
        f"{esc(d['idade'])}, {esc(d['regiao'])}, {esc(d['cidade'])}, "
        f"{esc(d['cnae_codigo'])}, {esc(d['cnae_descricao'])})"
    )
    linhas_doc.append(linha)

doc_sql = "-- Inserção de {} documentos ({} CPFs + {} CNPJs)\n".format(
    len(documentos), NUM_CPF, NUM_CNPJ)
doc_sql += "INSERT INTO iceberg.analise.documentos\n"
doc_sql += "  (documento, tipo_documento, nome, idade, regiao, cidade, cnae_codigo, cnae_descricao)\nVALUES\n"
doc_sql += ",\n".join(linhas_doc) + ";\n"

(OUT / "02_documentos.sql").write_text(doc_sql, encoding="utf-8")
print(f"✔ 02_documentos.sql gerado  ({len(documentos)} registros)")


# ── 03_transacoes.sql ──────────────────────────────────────────────────────
CHUNK = 200   # Trino aceita bem blocos de até ~200 VALUES por INSERT
tx_blocos = [transacoes[i:i+CHUNK] for i in range(0, len(transacoes), CHUNK)]

tx_parts = []
for bloco in tx_blocos:
    linhas = []
    for t in bloco:
        linhas.append(
            f"  ({esc(t['id'])}, {esc(t['documento_origem'])}, {esc(t['documento_destino'])}, "
            f"{esc(t['tipo_transacao'])}, TIMESTAMP {esc(t['data_transacao'])}, "
            f"CAST({t['valor']} AS DECIMAL(15,2)))"
        )
    tx_parts.append(
        "INSERT INTO iceberg.analise.transacoes\n"
        "  (id, documento_origem, documento_destino, tipo_transacao, data_transacao, valor)\nVALUES\n"
        + ",\n".join(linhas) + ";\n"
    )

tx_sql = f"-- Inserção de {len(transacoes)} transações em {len(tx_blocos)} blocos\n\n"
tx_sql += "\n".join(tx_parts)

(OUT / "03_transacoes.sql").write_text(tx_sql, encoding="utf-8")
print(f"✔ 03_transacoes.sql gerado  ({len(transacoes)} registros)")


# ── 04_relacoes_familiares.sql ─────────────────────────────────────────────
linhas_rel = []
for r in relacoes:
    linhas_rel.append(
        f"  ({esc(r['id'])}, {esc(r['documento_p1'])}, {esc(r['documento_p2'])}, "
        f"{esc(r['grau_parentesco'])})"
    )

rel_sql = f"-- Inserção de {len(relacoes)} relações familiares\n"
rel_sql += "INSERT INTO iceberg.analise.relacoes_familiares\n"
rel_sql += "  (id, documento_p1, documento_p2, grau_parentesco)\nVALUES\n"
rel_sql += ",\n".join(linhas_rel) + ";\n"

(OUT / "04_relacoes_familiares.sql").write_text(rel_sql, encoding="utf-8")
print(f"✔ 04_relacoes_familiares.sql gerado  ({len(relacoes)} registros)")

print(f"\nProntos em: {OUT.resolve()}")
print(f"  Documentos : {len(documentos):>5}")
print(f"  Transações : {len(transacoes):>5}")
print(f"  Relações   : {len(relacoes):>5}")
