[![AWS Cloud Labs · Cleiton Saturnino](capa.svg)](https://cleitonsaturninodossantos.github.io/#aws)

# Como investigo uma falha intermitente na AWS


[Meu perfil](https://github.com/CleitonSaturninoDosSantos) · [Simulação no navegador](https://cleitonsaturninodossantos.github.io/#aws) · [Testes no GitHub](https://github.com/CleitonSaturninoDosSantos/aws-cloud-labs/actions/workflows/verify.yml) · [English](#english)

**Por que o servidor B ainda recebe tráfego depois do primeiro erro?** Veja as três primeiras rodadas de [uma execução local](expected.tsv) de `python3 lab.py`.

~~~text
round	http_A	http_B	mode	candidates
1	200	200	normal	A,B
2	200	503	normal	A,B
3	200	503	normal	A
~~~

Na rodada 2, B falha uma vez. Na 3, o segundo erro consecutivo atinge o limite que configurei no exercício e só A continua elegível. Para voltar, B precisa de duas respostas bem-sucedidas seguidas. A tabela simula a decisão com dados fictícios.

Se o site abre para uma pessoa e falha para outra, por onde começo? No laboratório individual orientado do **Cloud Trilhas**, em 2026, montei uma infraestrutura web na região de Ohio, na AWS, para treinar esse tipo de diagnóstico em suporte.

Aqui compartilho o [modelo de infraestrutura em CloudFormation](infra/ohio.json) e um [exercício em Python](lab.py) que qualquer pessoa pode rodar no próprio computador. No exercício, mostro por que a mesma resposta HTTP 503 tem efeitos diferentes na segunda e na terceira rodada.

## O que configurei na AWS

1. **Rede.** Criei uma VPC com sub-redes públicas e privadas em duas zonas de disponibilidade. Configurei o Internet Gateway, as tabelas de rotas e os Security Groups para controlar os caminhos de rede e o tráfego permitido.
2. **Servidores.** Configurei instâncias EC2 com Amazon Linux 2023. Usei User Data para automatizar a configuração inicial. Criei uma imagem de máquina (AMI) e um Launch Template para que as próximas instâncias partissem da mesma configuração.
3. **Distribuição de tráfego.** Configurei o Application Load Balancer, o Target Group e as verificações de integridade. Integrei o grupo de destinos ao Auto Scaling Group, com mínimo de duas e máximo de quatro instâncias nas sub-redes privadas.
4. **Acompanhamento.** Escolhi a métrica `HealthyHostCount` no CloudWatch. No modelo, direcionei o alarme de menos de dois destinos saudáveis a um tópico SNS e deixei os assinantes fora do arquivo.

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


## Como reproduzo a falha sem usar a AWS

Com Python 3.10 ou superior, na raiz do repositório, executo estes dois comandos. No Windows, uso `py` no lugar de `python3`.

~~~sh
python3 lab.py
python3 -m unittest -v
~~~

Inicio dois servidores HTTP em portas temporárias de `127.0.0.1`, consulto `/health` e calculo os destinos que ainda podem receber tráfego. Ao terminar, encerro os servidores. Fiz o exercício com a biblioteca padrão do Python, sem credenciais nem chamadas à AWS.

| Rodada | HTTP A / B | Elegíveis | Interpretação |
| --- | --- | --- | --- |
| 2 | 200 / 503 | A e B | Uma falha ainda não altera o estado de B. |
| 3 | 200 / 503 | A | B acumulou duas falhas consecutivas. |
| 5 | 503 / 503 | A e B | Ambos estão marcados como não saudáveis. O modelo entra em *fail-open*. |
| 6 | 200 / 503 | A e B | O primeiro sucesso de A ainda não encerra o *fail-open*. |
| 7 | 200 / 503 | A | A completou duas verificações bem-sucedidas. |
| 9 | 200 / 200 | A e B | B também recuperou a saúde. |

Uso dois sucessos ou duas falhas consecutivas para mudar o estado de um destino. Na rodada 5, ambos ficam indisponíveis. No modo *fail-open*, o modelo volta a considerar os dois candidatos. Isso explica por que ver tráfego em um destino não basta para concluir que ele se recuperou. Só saio desse modo na rodada 7, após o segundo sucesso seguido de A.

Comparo as nove rodadas com [expected.tsv](expected.tsv). Com [test_lab.py](test_lab.py), verifico também o que acontece quando interrompo uma sequência de falhas ou deixo o grupo vazio. O programa simula a seleção de destinos. Não encaminho tráfego de usuários nem meço o tempo real de recuperação com ele.

## Como eu investigaria um chamado

1. Registraria o horário, o sintoma e quem foi afetado. Consultaria o grupo de destinos para identificar as instâncias com falha e o motivo indicado.
2. Se recebesse um código HTTP inesperado, compararia a rota e o código configurados com a resposta do servidor. Em caso de timeout, verificaria a porta, o endereço de escuta e o caminho de rede.
3. Cruzaria o horário da falha com eventos de inicialização, alterações de configuração e métricas do CloudWatch.
4. Antes de encerrar o chamado, confirmaria a recuperação no grupo de destinos e repetiria a requisição pelo balanceador.

## O que publiquei do ambiente de Ohio

No [modelo de CloudFormation](infra/ohio.json), deixei o balanceador na porta 80, as instâncias privadas na 8080 e o caminho de verificação em `/health`. Configurei verificações a cada 15 segundos, com limite de 5 segundos por resposta e meta de CPU média de 60% para o grupo. Para publicar, substituí o identificador da AMI por um parâmetro, troquei os endereços internos e simplifiquei a identificação das instâncias.

Em [test_infra.py](test_infra.py), confiro referências, sub-redes, limites de escala e alarme localmente. Ainda não implantei essa cópia adaptada. Usei HTTP simples para o laboratório. Criar a pilha na AWS pode gerar custos e expõe um endereço público. Para estudar as nove rodadas, basta executar o Python. Em um laboratório temporário, após o exercício, eu excluiria a pilha e conferiria os recursos restantes.

[Minha arquitetura](docs/architecture.md) · [Plano de validação](docs/validation-plan.md) · [Verificação dos documentos](scripts/check_docs.py) · [Referência da AWS](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/target-group-health-checks.html)

## English

I configured a two-zone web environment in a guided Cloud Trilhas lab in Ohio. I used an Application Load Balancer, EC2 Auto Scaling with two to four instances, CloudWatch and SNS. I published a sanitized CloudFormation template and a separate local Python exercise. I compare nine rounds of HTTP checks to explain fail-open and recovery. I tested the local model and the template's configuration offline. I have not deployed the adapted template.

---

[← CRM Kadmus SaaS](https://github.com/CleitonSaturninoDosSantos/kadmus-crm-saas) · [Meu perfil](https://github.com/CleitonSaturninoDosSantos) · [Portal de matrículas na AWS →](https://github.com/CleitonSaturninoDosSantos/aws-enrollment-platform)
