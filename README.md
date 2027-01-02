# ObraExtra

Combine o preço de serviços extras em uma reforma e acompanhe quanto falta receber.

Você envia a proposta pelo WhatsApp. O cliente abre o link no celular e responde **sem precisar criar conta**.

![Painel da obra Residência Jardim com R$ 100,25 recebidos e R$ 1.250,00 a receber pelo revestimento da suíte](docs/imagens/09-painel.png)

## Da obra ao pagamento

Durante a reforma, Carla pede um revestimento para a suíte. O serviço ficou fora do orçamento original. Clique em cada etapa para ver a tela.

1. **[Cadastre a obra](docs/imagens/02-obra.png).** Informe o nome da obra, o cliente e o valor combinado no início da reforma.
2. **[Crie a proposta](docs/imagens/03-adicional.png).** Em **Novo adicional**, descreva o serviço. Neste exemplo, são R$ 500,00 de mão de obra e R$ 850,25 de materiais.
3. **[Envie o link](docs/imagens/04-link.png).** Clique em **Emitir proposta** e depois em **WhatsApp**. Confira o contato antes de enviar.
4. **[Aguarde a resposta](docs/imagens/06-aprovacao.png).** A cliente pode aprovar, pedir uma revisão ou recusar. Só depois da aprovação os **R$ 1.350,25** entram no valor da obra.
5. **[Registre o pagamento](docs/imagens/07-parcela.png).** Carla paga R$ 100,25 de entrada. Você registra o valor e os dois veem que faltam **R$ 1.250,00**.

**Recebeu por Pix?** Confira o extrato antes de clicar em **Registrar recebimento**. O dinheiro vai direto para sua conta e a confirmação é manual.

## O que a cliente vê no celular

Pelo mesmo link, ela acompanha a proposta até o último pagamento. Toque nas imagens para ampliar.

| Proposta | Entrada | Quitação |
| :---: | :---: | :---: |
| [![Proposta com as opções de aprovar, pedir revisão ou recusar](docs/imagens/05-cliente.png)](docs/imagens/05-cliente.png) | [![A cliente já pagou R$ 100,25 e ainda deve R$ 1.250,00](docs/imagens/08-saldo.png)](docs/imagens/08-saldo.png) | [![Pagamento concluído com saldo de R$ 0,00](docs/imagens/10-quitacao.png)](docs/imagens/10-quitacao.png) |

_As telas usam dados fictícios. O link privado foi ocultado._

## Como testar no computador

Siga o [passo a passo para Windows, Linux ou macOS](docs/desenvolvimento.md#executar-localmente). Com o projeto em execução, abra [a demonstração](http://127.0.0.1:8000/#demo) e escolha os valores de uma proposta. A simulação não salva dados.

Para testar o fluxo completo, crie uma conta e emita uma proposta. **Visualizar** abre uma prévia sem permitir respostas. Para responder como cliente, use **Copiar link** e abra o endereço em uma janela anônima no mesmo computador.

## Outros guias

- [Usar fotos, parcelas, revisões e devoluções](docs/guia.md)
- [Conhecer a estrutura do código e rodar os testes](docs/desenvolvimento.md#organização)
- [Configurar e-mail, Pix e assinaturas](docs/integracoes.md)
- [Preparar o piloto](docs/piloto.md) e [publicar o sistema](docs/producao.md)
