# Auditoria de contas — 15/12/2026

120 contas lidas, 80 com pelo menos um achado.

- **Risco de glosa:** R$ 9.197,88
- **Receita não cobrada:** R$ 1.284,08

## Por regra

| Regra | O que significa | Achados | Valor |
|---|---|---:|---:|
| `DUPLICIDADE` | Mesma cobrança lançada mais de uma vez | 8 | R$ 535,60 |
| `FORA_DO_PERIODO` | Data fora da internação | 8 | R$ 540,80 |
| `SEM_REGISTRO` | Cobrado sem registro correspondente no prontuário | 8 | R$ 533,00 |
| `NAO_COBRADO` | Registrado no prontuário e ausente da conta | 8 | R$ 1.164,80 |
| `PRECO_ACIMA` | Preço acima do contratado | 8 | R$ 117,04 |
| `PRECO_ABAIXO` | Preço abaixo do contratado | 8 | R$ 119,28 |
| `INCLUSO_NO_PACOTE` | Item já pago dentro do pacote | 8 | R$ 114,24 |
| `SEM_AUTORIZACAO` | Procedimento exige autorização prévia e não há registro dela | 8 | R$ 6.019,20 |
| `ACIMA_DO_LIMITE` | Quantidade diária acima do limite contratual | 8 | R$ 546,00 |
| `FORA_DO_CONTRATO` | Código que não existe no contrato da operadora | 8 | R$ 792,00 |

## 10 maiores achados

| Conta | Item | Regra | Valor | Motivo |
|---:|---|---|---:|---|
| 11 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 777,60 | contrato exige autorização prévia para Ressonância de coluna |
| 56 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 777,60 | contrato exige autorização prévia para Ressonância de coluna |
| 71 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 777,60 | contrato exige autorização prévia para Ressonância de coluna |
| 26 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 748,80 | contrato exige autorização prévia para Ressonância de coluna |
| 41 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 748,80 | contrato exige autorização prévia para Ressonância de coluna |
| 101 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 748,80 | contrato exige autorização prévia para Ressonância de coluna |
| 86 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 720,00 | contrato exige autorização prévia para Ressonância de coluna |
| 116 | RM-COLUNA | `SEM_AUTORIZACAO` | R$ 720,00 | contrato exige autorização prévia para Ressonância de coluna |
| 80 | US-ABDOME | `NAO_COBRADO` | R$ 151,20 | prontuário registra 1, cobrado 0 |
| 5 | US-ABDOME | `NAO_COBRADO` | R$ 145,60 | prontuário registra 1, cobrado 0 |

## Funil

| Etapa | Contas | Valor | Atrasadas |
|---|---:|---:|---:|
| fechamento | 24 | R$ 114.837,84 | 20 |
| auditoria | 32 | R$ 142.091,72 | 18 |
| envio | 28 | R$ 138.923,56 | 18 |
| enviada | 36 | R$ 176.517,84 | 1 |

## Contas paradas além do prazo (57)

- Conta 94: 5 dias em *envio* (prazo 2), R$ 9.491,04
- Conta 70: 7 dias em *fechamento* (prazo 3), R$ 9.288,00
- Conta 107: 27 dias em *auditoria* (prazo 5), R$ 8.997,04
- Conta 25: 20 dias em *auditoria* (prazo 5), R$ 8.944,00
- Conta 63: 8 dias em *auditoria* (prazo 5), R$ 8.862,48
- Conta 93: 11 dias em *envio* (prazo 2), R$ 8.862,48
- Conta 51: 14 dias em *fechamento* (prazo 3), R$ 8.793,36
- Conta 62: 32 dias em *envio* (prazo 2), R$ 8.639,28
- Conta 82: 32 dias em *envio* (prazo 2), R$ 8.590,40
- Conta 61: 6 dias em *fechamento* (prazo 3), R$ 8.565,44
