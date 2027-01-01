# Ativação comercial

## Domínio e serviços

O aplicativo roda como um serviço Python com um volume persistente. Uma página estática não executa Django. O arquivo `railway.toml` usa Railpack e chama `deploy/start.sh` na inicialização. Antes de contratar um plano, confirme os custos de hospedagem, armazenamento, domínio e e-mail.

1. Conecte o repositório e selecione a branch `main`. Use uma réplica. Monte um volume em `/data` e defina `DB_PATH=/data/db.sqlite3`. Faça backup se o volume já contiver um banco. Se estiver migrando de outro servidor, transfira o banco por canal privado antes de abrir o serviço.
2. Defina `SECRET_KEY` uma única vez no gerenciador de segredos. Use um valor aleatório com 50 caracteres ou mais. Defina `HOSTS` com o domínio final, sem protocolo. Para testar com o endereço temporário do provedor, inclua esse host separado por vírgula e retire-o ao finalizar a migração. O servidor usa o host da requisição para gerar os links.
3. Na configuração de rede do serviço, adicione o domínio escolhido e use exatamente os registros DNS solicitados pelo provedor. Prefira um subdomínio dedicado. Preserve os registros MX, SPF e DKIM. Aguarde a emissão do certificado e valide a página inicial, o login e um link de proposta por HTTPS.
4. Use o endereço definitivo em todos os testes seguintes. Proteja o acesso ao proxy, limite as requisições e uploads (até quatro imagens de 5 MB, mais a margem do formulário), configure backups e evite gravar URLs privadas em logs. Os arquivos das propostas estão incluídos no banco. Monitore o espaço utilizado.

As configurações abaixo vêm do ambiente do processo. Não coloque senhas, chaves ou o arquivo do banco no Git. Consulte também [Produção](producao.md).

## Verificação de e-mail e recuperação de senha

Configure `EMAIL_HOST`, `EMAIL_PORT` (587 com STARTTLS ou 465 com TLS), `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` e `DEFAULT_FROM_EMAIL` com um remetente verificado. O serviço precisa permitir conexões SMTP de saída. Sem SMTP, o desenvolvimento usa o console e a produção informa indisponibilidade. As contas antigas usam **Minha conta → Editar e-mail** para cadastrar um endereço com a senha atual. Use um endereço sob seu controle. O cadastro envia um código. Em **Minha conta → Verificar meu e-mail**, confirme o endereço para poder exigir códigos de clientes. A troca do e-mail invalida a verificação. Use apenas endereços de teste ao validar os fluxos. O link de redefinição expira em uma hora e perde a validade depois da troca.

## Pix das propostas

O prestador configura sua chave cadastrada no banco, cidade e nome em **Minha conta**. A chave é opcional e passa a integrar somente novas propostas e revisões. Use preferencialmente uma chave aleatória, pois quem tiver o link pode vê-la depois da aprovação enquanto houver saldo. Revogue links antigos se mudar a chave. O sistema valida o formato, sem consultar a titularidade no banco.

O QR Code estático e o Pix Copia e Cola representam o saldo no momento em que a tela é carregada. Uma cópia anterior pode continuar pagável pelo valor anterior. Oriente o cliente a reabrir o link e conferir o favorecido. Não há iniciação bancária, divisão de valores ou baixa automática. Depois de verificar o extrato, registre o recebimento na proposta. Quando o saldo chega a zero, o sistema deixa de mostrar o código.

## Assinatura da plataforma

1. Comece no modo de testes da Stripe, usando uma conta ou ambiente dedicado. Crie um produto com preço fixo mensal em BRL. O padrão é R$ 49,90. Para alterá-lo, ajuste `PRO_CENTS` em centavos e cadastre o mesmo valor no provedor. Configure o portal de clientes para permitir gestão do pagamento e cancelamento. Não habilite troca para preços não oferecidos pelo sistema.
2. Crie um webhook de eventos completos em `https://SEU-DOMINIO/stripe/webhook/` para `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid` e `invoice.payment_failed`.
3. Defina no ambiente `STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID` e `STRIPE_WEBHOOK_SECRET` do mesmo modo de operação. Sem os três valores, o checkout fica indisponível. O servidor confere o preço antes de abrir o checkout hospedado. A aplicação não recebe números de cartão.
4. Confira em **Minha conta → Minha assinatura** o checkout, a entrega de eventos e o cancelamento com dados de teste. A concessão de acesso consulta a assinatura na Stripe. O retorno do checkout, sozinho, não concede acesso. Em caso de falha de entrega, reenvie o evento ou clique em **Atualizar situação**. Use bancos e credenciais separados para homologação e produção.
5. Valide as condições comerciais, os avisos de privacidade e o atendimento ao cliente antes de ativar cobranças reais.

O Essencial permite duas obras ativas. O Profissional libera mais obras enquanto a assinatura estiver ativa ou em período de teste válido. Após o vencimento, os dados continuam acessíveis. Criar ou reativar acima do limite exige liberar vagas ou renovar. Contas antigas com mais de duas obras preservam as obras existentes.
