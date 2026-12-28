# Plano de validação

Este plano separa os testes automatizados existentes dos cenários que ainda exigem um ambiente AWS real.

## Testes automatizados existentes

Execute na raiz do repositório com Python 3.10 ou superior:

~~~bash
python3 -m unittest -v
python3 lab.py | diff -u expected.tsv -
~~~

No Windows, use `py` no lugar de `python3`.

| Teste | Evidência esperada |
| --- | --- |
| Endpoint HTTP | `/health` retorna 200, rota inexistente retorna 404 e o endpoint pode simular 503. |
| Sequência de falhas | Uma resposta de sucesso interrompe a sequência de falhas; a segunda falha consecutiva muda o estado. |
| Sequência de recuperação | Uma falha interrompe a sequência de sucessos; a segunda resposta 200 recupera o destino. |
| Grupo vazio | O resultado é `empty`, sem candidatos. |
| Fail-open | Quando todos os destinos estão não saudáveis, o modelo retorna todos como candidatos. |
| Sequência completa | As nove rodadas correspondem a `expected.tsv`; o modo fail-open aparece nas rodadas 5 e 6. |

## Pipeline

O GitHub Actions executa:

1. Verificação dos links locais e dos blocos Markdown.
2. `python3 -m unittest -v`.
3. Comparação da saída de `lab.py` com `expected.tsv`.

Workflow: [verify.yml](../.github/workflows/verify.yml).

## Cenários ainda não executados

| Cenário | Como validar em AWS | Status |
| --- | --- | --- |
| Falha de uma instância | Interromper uma instância de laboratório e observar o Target Group. | Não executado neste repositório |
| Falha de zona | Avaliar destinos distribuídos em duas AZs e a capacidade restante. | Não executado neste repositório |
| Health check real | Comparar caminho, porta, códigos esperados e thresholds configurados no ALB. | Não executado neste repositório |
| Recuperação e Auto Scaling | Correlacionar eventos do ASG, métricas e estado dos destinos. | Não executado neste repositório |
| Carga e latência | Gerar tráfego controlado e medir latência e taxa de erro. | Não executado neste repositório |

## Critérios de aceite

- Os testes locais passam sem dependências externas.
- A saída do simulador permanece idêntica a `expected.tsv`.
- A documentação deixa explícito que o modelo local não é um ALB real.
- Nenhum segredo, dado pessoal ou recurso de produção é necessário para executar o laboratório.
