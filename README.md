# AWS Cloud Labs · Disponibilidade da camada web

**Cleiton Saturnino dos Santos** · [Portfólio](https://cleitonsaturninodossantos.github.io/#aws) · [Testes](https://github.com/CleitonSaturninoDosSantos/aws-cloud-labs/actions/workflows/verify.yml) · [English](#english)

**Público e objetivo** · Desenvolvi este estudo para praticar o diagnóstico de incidentes em uma equipe de suporte ou operações de nuvem. O laboratório mostra como investigar uma aplicação web intermitente antes de decidir se é preciso substituir uma instância. A simulação local usa dados fictícios.

[Conheça os outros quatro projetos](https://github.com/CleitonSaturninoDosSantos)

## 01 · Por que um destino com falha ainda recebe tráfego?

Em um chamado de indisponibilidade, uma resposta HTTP isolada conta apenas parte da história. Para entender a decisão do balanceador, é preciso comparar a sequência de verificações com a saúde dos demais destinos.

### Minha prática na AWS

No laboratório orientado do Cloud Trilhas, configurei uma VPC em duas zonas de disponibilidade, sub-redes públicas e privadas e grupos de segurança. Usei Amazon Linux 2023, User Data, uma AMI e um Launch Template. Integrei o Application Load Balancer ao grupo de destinos e configurei o Auto Scaling entre 2 e 4 instâncias, além de monitoramento com CloudWatch e notificações por SNS.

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

O exemplo em Python foi preparado para este portfólio. Ele inicia dois servidores HTTP em portas temporárias de 127.0.0.1, consulta /health e calcula os destinos elegíveis. Os servidores são encerrados ao final. As respostas HTTP são locais e a lógica de seleção é simulada. Nenhum recurso AWS é criado.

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

### Roteiro para um chamado de suporte

1. Registrar horário, sintoma e alcance. Identificar no grupo de destinos quais instâncias falharam e o motivo informado.
2. Em caso de código inesperado, comparar a rota e o código esperado com a resposta do servidor. Em caso de timeout, conferir a porta, o endereço de escuta e o caminho de rede.
3. Comparar o horário da falha com eventos de inicialização, alterações de configuração e métricas do CloudWatch.
4. Confirmar recuperação no grupo e repetir uma requisição pelo balanceador antes de encerrar o chamado.

### Limites

O programa não encaminha requisições de usuários, não substitui instâncias e não reproduz intervalos reais de monitoramento. Os resultados são evidências do exercício local. Medições de carga e tempo de recuperação na AWS ficam fora deste ensaio.

[Referência oficial da AWS sobre verificações de integridade e fail-open](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html)

## English

In a guided Cloud Trilhas lab, I configured a two-zone AWS network, an Application Load Balancer, an Auto Scaling group of 2–4 EC2 instances, CloudWatch and SNS.

Run `python3 lab.py` and `python3 -m unittest -v` with Python 3.10+. Two loopback HTTP servers simulate target responses. The model starts with healthy targets and uses two consecutive failures or successes to change state. In rounds 5 and 6 both targets are eligible under fail-open. Round 7 restores normal selection. The exercise models eligibility only. It does not forward traffic or deploy AWS infrastructure.
