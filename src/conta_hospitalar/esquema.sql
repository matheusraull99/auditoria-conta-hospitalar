-- Dinheiro sempre em centavos (INTEGER). Datas em ISO (YYYY-MM-DD).
CREATE TABLE contrato_item (
    operadora TEXT NOT NULL,
    codigo TEXT NOT NULL,
    descricao TEXT NOT NULL,
    preco_centavos INTEGER NOT NULL CHECK (preco_centavos >= 0),
    limite_dia INTEGER,                       -- NULL = sem limite
    exige_autorizacao INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (operadora, codigo)
);
CREATE TABLE pacote_item (                    -- o que já está incluso no preço do pacote
    operadora TEXT NOT NULL,
    codigo_pacote TEXT NOT NULL,
    codigo_incluso TEXT NOT NULL,
    PRIMARY KEY (operadora, codigo_pacote, codigo_incluso)
);
CREATE TABLE conta (
    id INTEGER PRIMARY KEY,
    operadora TEXT NOT NULL,
    internacao TEXT NOT NULL,
    alta TEXT NOT NULL,
    etapa TEXT NOT NULL,
    etapa_desde TEXT NOT NULL,
    CHECK (alta >= internacao)
);
CREATE TABLE conta_item (
    id INTEGER PRIMARY KEY,
    conta_id INTEGER NOT NULL REFERENCES conta(id),
    codigo TEXT NOT NULL,
    data TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_centavos INTEGER NOT NULL
);
CREATE TABLE prontuario_evento (              -- o que a equipe registrou que aconteceu
    id INTEGER PRIMARY KEY,
    conta_id INTEGER NOT NULL REFERENCES conta(id),
    codigo TEXT NOT NULL,
    data TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0)
);
CREATE TABLE autorizacao (
    conta_id INTEGER NOT NULL REFERENCES conta(id),
    codigo TEXT NOT NULL,
    PRIMARY KEY (conta_id, codigo)
);
-- Gabarito dos erros plantados pelo gerador. A auditoria NUNCA lê esta tabela.
CREATE TABLE gabarito (
    conta_id INTEGER NOT NULL,
    codigo TEXT NOT NULL,
    regra TEXT NOT NULL,
    valor_centavos INTEGER NOT NULL,
    PRIMARY KEY (conta_id, codigo, regra)
);
CREATE INDEX ix_item ON conta_item (conta_id, codigo, data);
CREATE INDEX ix_evento ON prontuario_evento (conta_id, codigo, data);

-- Linhas repetidas (mesmo código, dia, quantidade e preço) numeradas: a 1ª vale, as outras são duplicidade.
CREATE VIEW item_numerado AS
SELECT i.*, c.operadora, c.internacao, c.alta,
       ROW_NUMBER() OVER (
           PARTITION BY i.conta_id, i.codigo, i.data, i.quantidade, i.preco_centavos ORDER BY i.id
       ) AS repeticao
FROM conta_item i JOIN conta c ON c.id = i.conta_id;

-- Base das demais regras: sem duplicadas e dentro da internação, para um erro não virar dois achados.
CREATE VIEW item_valido AS
SELECT * FROM item_numerado WHERE repeticao = 1 AND data BETWEEN internacao AND alta;

CREATE VIEW cobrado_dia AS
SELECT conta_id, operadora, codigo, data, SUM(quantidade) AS quantidade, MAX(preco_centavos) AS preco_centavos
FROM item_valido GROUP BY conta_id, operadora, codigo, data;

CREATE VIEW registrado_dia AS
SELECT conta_id, codigo, data, SUM(quantidade) AS quantidade
FROM prontuario_evento GROUP BY conta_id, codigo, data;

-- Itens que o pacote cobrado na conta já paga.
CREATE VIEW coberto_por_pacote AS
SELECT DISTINCT v.conta_id, p.codigo_incluso AS codigo, p.codigo_pacote
FROM item_valido v JOIN pacote_item p ON p.operadora = v.operadora AND p.codigo_pacote = v.codigo;
