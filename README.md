# auditoria-conta-hospitalar

**Confere a conta do hospital contra o prontuário e o contrato da operadora antes do envio, e mostra quanto está em risco de glosa e quanto deixou de ser cobrado.**

A glosa acontece quando a operadora recusa parte da conta: item sem registro, preço diferente do contrato, exame sem autorização. O erro contrário é mais silencioso: o procedimento foi feito, está no prontuário e nunca entrou na conta. Este projeto procura os dois.

Python puro e SQLite, sem dependências. **Todos os dados são fictícios**: operadoras, códigos, preços e contas saem de um gerador.

## Usar

```bash
pip install -e .
conta-hospitalar
```

O comando gera 120 contas, audita e imprime o relatório. Exemplo completo em [docs/relatorio-exemplo.md](docs/relatorio-exemplo.md).

## Regras

| Regra | Natureza | O que procura |
|---|---|---|
| `DUPLICIDADE` | risco de glosa | Linha idêntica lançada de novo |
| `FORA_DO_PERIODO` | risco de glosa | Data antes da internação ou depois da alta |
| `SEM_REGISTRO` | risco de glosa | Cobrado a mais do que o prontuário registra |
| `PRECO_ACIMA` | risco de glosa | Preço maior que o do contrato |
| `INCLUSO_NO_PACOTE` | risco de glosa | Item que o pacote já paga |
| `SEM_AUTORIZACAO` | risco de glosa | Exame que exige autorização prévia e não tem |
| `ACIMA_DO_LIMITE` | risco de glosa | Quantidade por dia acima do contrato |
| `FORA_DO_CONTRATO` | risco de glosa | Código sem preço negociado |
| `NAO_COBRADO` | receita perdida | Está no prontuário e não está na conta |
| `PRECO_ABAIXO` | receita perdida | Preço menor que o do contrato |

Cada regra é uma consulta SQL em [regras.py](src/conta_hospitalar/regras.py), sobre as views de [esquema.sql](src/conta_hospitalar/esquema.sql). O relatório traz ainda o funil (fechamento → auditoria → envio → enviada) e as contas paradas além do prazo, da mais cara para a mais barata.

## Decisões

- **Um erro, um achado.** A linha duplicada também está "sem registro no prontuário". Sem cuidado, o mesmo problema seria somado duas vezes. Por isso duplicidade e data fora do período saem da base antes das outras regras.
- **Só a diferença conta.** Se cobraram 2 e o prontuário tem 1, o risco é de 1.
- **Dinheiro em centavos inteiros**, sem ponto flutuante.
- **Item incluso no pacote e não cobrado está certo**, então não aparece como receita perdida.

## Como sei que funciona

O gerador planta um erro em duas de cada três contas e guarda o gabarito em uma tabela que a auditoria não lê. Na base de exemplo, são 80 erros plantados, 80 encontrados e nenhum falso alarme. Os testes repetem a medição com 10 sementes diferentes.

Isso prova que as regras fazem o que dizem, **não** que pegariam tudo em uma conta real: o gerador e as regras foram escritos pela mesma pessoa.

## Limites

- Os códigos são internos e fictícios. Um uso real precisaria das tabelas TUSS e do padrão TISS.
- Um achado é um item para revisar, não uma decisão. Quem decide é a auditoria do hospital.
- Não avalia se o procedimento era clinicamente necessário.

## Testes

```bash
pip install -e ".[dev]"
pytest
```

Licença MIT.
