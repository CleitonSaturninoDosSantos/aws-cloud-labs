# Arquitetura do AWS Cloud Labs

**Status:** laboratório orientado em AWS + simulador local executável. Os testes e o simulador rodam sem criar recursos na AWS. Incluí uma versão adaptada do modelo de CloudFormation para consulta.

## Objetivo

Investigar como verificações HTTP consecutivas alteram a elegibilidade de destinos em um grupo de balanceamento e como interpretar a recuperação após falhas.

## Ambiente AWS descrito no laboratório

O exercício orientado utilizou uma VPC com sub-redes públicas e privadas em duas zonas de disponibilidade, instâncias EC2 com Amazon Linux 2023, User Data, AMI e Launch Template. Um Application Load Balancer encaminha tráfego a um Target Group integrado a um Auto Scaling Group com capacidade entre 2 e 4 instâncias. CloudWatch acompanha a operação e o alarme aponta para um tópico SNS sem assinantes definidos no modelo.

~~~mermaid
flowchart TD
    U[Cliente web] --> ALB[Application Load Balancer]
    ALB --> TG[Target Group]
    subgraph VPC["VPC · duas zonas de disponibilidade"]
      subgraph AZA["Zona A · sub-rede privada"]
        A[EC2]
      end
      subgraph AZB["Zona B · sub-rede privada"]
        B[EC2]
      end
      TG --> A
      TG --> B
    end
    A -. métricas .-> CW[CloudWatch]
    B -. métricas .-> CW
    CW --> SNS[Amazon SNS]
~~~

## Simulador local

O arquivo `lab.py` implementa uma demonstração isolada:

1. Inicia dois servidores HTTP em portas temporárias de `127.0.0.1`.
2. Responde a `/health` com o status configurado para cada rodada; outros caminhos retornam 404.
3. Mantém um estado de saúde por destino. O estado inicial é saudável.
4. Considera HTTP 200 como sucesso. Qualquer outro resultado, inclusive erro de conexão, é falha.
5. Altera o estado após duas verificações consecutivas que contradizem o estado atual. Uma resposta que confirma o estado reinicia a sequência.
6. Se todos os destinos registrados estiverem não saudáveis, o modelo retorna todos como candidatos e identifica o modo `fail-open`.

~~~mermaid
stateDiagram-v2
    [*] --> Healthy
    Healthy --> Unhealthy: 2 falhas consecutivas
    Unhealthy --> Healthy: 2 sucessos consecutivos
    Healthy --> Healthy: sucesso / zera sequência de falhas
    Unhealthy --> Unhealthy: falha / zera sequência de sucessos
~~~

## Diferença entre o modelo e o serviço AWS

O simulador usa limites didáticos de duas falhas e dois sucessos e executa nove rodadas sem intervalos reais. O Application Load Balancer tem parâmetros configuráveis e comportamento operacional próprio. O fail-open do ALB não significa que a aplicação esteja saudável: significa que, quando todos os destinos registrados estão não saudáveis, o balanceador pode encaminhar tráfego a esses destinos.

A demonstração local não encaminha requisições de usuários, não reproduz o plano de dados do ALB, não substitui instâncias e não mede tempo de recuperação.

## Segurança e operação

- O simulador escuta somente em loopback (`127.0.0.1`) e usa portas efêmeras.
- Não exige credenciais, SDK, conta AWS ou dependências externas.
- Os servidores são encerrados ao final da execução.
- Não inclua chaves AWS, arquivos `.env`, dados de clientes ou identificadores de contas nos exemplos.

## Limitações e próximos passos

- No [modelo do laboratório](../infra/ohio.json), deixei a AMI como parâmetro para Amazon Linux 2023 x86_64. O arquivo usa as zonas us-east-2a e us-east-2b. Revisei a configuração localmente. A implantação desta cópia e a entrega de alertas ficam pendentes.
- Não há teste de carga, medição de latência ou evidência de recuperação em produção.
- Um próximo incremento útil seria adicionar cenários de timeout, falha de processo e validação de configuração de health check sem confundir o modelo local com o comportamento real do ALB.

## Referências

- [AWS — Target group health checks](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html)
- [AWS — Application Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html)
