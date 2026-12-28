# AWS Cloud Labs · Disponibilidade da camada web

**Cleiton Saturnino dos Santos** · [Portfólio](https://cleitonsaturninodossantos.github.io/#aws) · [Testes](https://github.com/CleitonSaturninoDosSantos/aws-cloud-labs/actions/workflows/verify.yml) · [English](#english)

Em 2026, no laboratório orientado do Cloud Trilhas, montei uma infraestrutura web na AWS para praticar uma tarefa de suporte que me interessa especialmente. Se o site abre para uma pessoa e falha para outra, por onde começo a investigação?

Nesse exercício, distribuí a aplicação entre duas zonas de disponibilidade. Para explicar como eu investigaria uma falha em uma delas, incluí aqui uma demonstração local em Python, separada do ambiente que configurei na AWS.

[Conheça os outros quatro projetos](https://github.com/CleitonSaturninoDosSantos)

## 01 · Por que um destino com falha ainda recebe tráfego?

Para investigar uma falha intermitente, comparo o histórico de verificações de cada instância com o estado das demais. Uma única resposta HTTP 503 pode ter consequências diferentes dependendo do que aconteceu nas rodadas anteriores.

### Minha prática na AWS

1. **Rede.** Criei uma VPC com sub-redes públicas e privadas em duas zonas de disponibilidade. Configurei o Internet Gateway, as tabelas de rotas e os Security Groups para controlar os caminhos de rede e o tráfego permitido.
2. **Servidores.** Configurei instâncias EC2 com Amazon Linux 2023. Usei User Data para automatizar a configuração inicial. Criei uma imagem de máquina (AMI) e um Launch Template para que as próximas instâncias partissem da mesma configuração.
3. **Distribuição de tráfego.** Configurei o Application Load Balancer, o Target Group e as verificações de integridade. Integrei o grupo de destinos ao Auto Scaling Group, com mínimo de duas e máximo de quatro instâncias nas sub-redes privadas.
4. **Acompanhamento.** Configurei o Amazon CloudWatch para acompanhar a saúde das instâncias e o Amazon SNS para as notificações.

Na hora de diagnosticar uma falha, separo duas perguntas. A instância está em execução? A aplicação nela consegue responder à requisição do balanceador? É a segunda pergunta que exploro no exemplo abaixo.

~~~mermaid
flowchart TD
  client["Requisição web"] --> alb["Application Load Balancer"]
  alb --> tg["Grupo de destinos"]
  subgraph asg["EC2 Auto Scaling · 2 a 4 instâncias"]
    a["Zona A · EC2 privada"]
    b["Zona B · EC2 privada"]
  end
  tg --> a
  tg --> b
  a -.-> cw["CloudWatch"]
  b -.-> cw
  cw --> sns["Amazon SNS"]
~~~

O diagrama resume o laboratório. Os dois destinos representam a capacidade mínima. As linhas pontilhadas indicam monitoramento.

### Reprodução local

Na simulação, uso um programa em Python que inicia dois servidores HTTP em portas temporárias de 127.0.0.1, consulta /health e calcula os destinos elegíveis. Os servidores são encerrados ao final. As respostas HTTP são locais e a lógica de seleção é simulada. Nenhum recurso AWS é criado.

Com Python 3.10 ou superior, na raiz deste repositório, execute:

~~~sh
python3 lab.py
python3 -m unittest -v
~~~

No Windows, use `py` no lugar de `python3`. Não há dependências externas. Compare a saída com [expected.tsv](expected.tsv).

| Rodada | HTTP A / B | Elegíveis | Interpretação |
| --- | --- | --- | --- |
| 2 | 200 / 503 | A e B | Uma falha ainda não altera o estado de B. |
| 3 | 200 / 503 | A | B acumulou duas falhas consecutivas. |
| 5 | 503 / 503 | A e B | Ambos estão marcados como não saudáveis. O modelo entra em *fail-open*. |
| 6 | 200 / 503 | A e B | O primeiro sucesso de A ainda não encerra o *fail-open*. |
| 7 | 200 / 503 | A | A completou duas verificações bem-sucedidas. |
| 9 | 200 / 200 | A e B | B também recuperou a saúde. |

O exemplo começa com destinos saudáveis já registrados e usa HTTP 200 como único sucesso. Os dois limites foram definidos em 2 para encurtar o exercício. O ALB usa por padrão 5 sucessos para recuperação e 2 falhas para retirada. Quando todos os destinos registrados falham em todas as zonas habilitadas, o ALB pode encaminhar tráfego a destinos não saudáveis. Isso não garante resposta bem-sucedida.

### Como eu investigaria um chamado

1. Registraria o horário, o sintoma e quem foi afetado. Consultaria o grupo de destinos para identificar as instâncias com falha e o motivo indicado.
2. Se recebesse um código HTTP inesperado, compararia a rota e o código configurados com a resposta do servidor. Em caso de timeout, verificaria a porta, o endereço de escuta e o caminho de rede.
3. Cruzaria o horário da falha com eventos de inicialização, alterações de configuração e métricas do CloudWatch.
4. Antes de encerrar o chamado, confirmaria a recuperação no grupo de destinos e repetiria a requisição pelo balanceador.

### Limites

O programa não encaminha requisições de usuários, não substitui instâncias e não reproduz intervalos reais de monitoramento. Os resultados são evidências do exercício local. Medições de carga e tempo de recuperação na AWS ficam fora deste ensaio.

[Referência oficial da AWS sobre verificações de integridade e fail-open](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html)

## English

In a guided Cloud Trilhas lab, I configured a two-zone AWS network, an Application Load Balancer, an Auto Scaling group of 2–4 EC2 instances, CloudWatch and SNS.

Run `python3 lab.py` and `python3 -m unittest -v` with Python 3.10+. I use two local HTTP servers to illustrate how a sequence of checks affects routing decisions. The model starts with healthy targets and uses two consecutive failures or successes to change state. In rounds 5 and 6 both targets are eligible under fail-open. Round 7 restores normal selection. The exercise models eligibility only. It does not forward traffic or deploy AWS infrastructure.

## Documentação técnica

- [Arquitetura do laboratório](docs/architecture.md) — ambiente AWS descrito, simulador local, máquina de estados e limites do modelo.
- [Plano de validação](docs/validation-plan.md) — testes existentes, pipeline e cenários AWS ainda não executados.
- [Verificador de documentação](scripts/check_docs.py) — links locais, blocos de código e padrões óbvios de credenciais.
