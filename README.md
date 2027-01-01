# ObraExtra

Gestão de serviços adicionais em obras. Cada profissional tem uma conta e uma carteira de obras. O cliente consulta uma proposta por link, sem precisar criar conta.

## Recursos comerciais

- Página pública com demonstração interativa em `/#demo` para visitantes e painel para usuários autenticados.
- Logotipo e contato preservados por versão. Anexe até quatro fotos por proposta (JPEG, PNG ou WebP, 5 MB por arquivo).
- Decisão sem ressalvas, solicitação de revisão e recusa. Comprovante independente com imagens para novas aprovações.
- Modelos de serviço, validade, parcelas mensais, atraso e lembrete manual pelo WhatsApp.
- Redução e cancelamento por acordo, com controle de devoluções e exportação CSV.
- Verificação e recuperação de conta por e-mail. Código opcional para respostas do cliente.
- Pix direto ao prestador, com QR Code e código para copiar. Confirmação manual pelo extrato.
- Plano Essencial de duas obras ativas e Profissional mensal com checkout, portal e webhooks da Stripe.

Veja [Domínio, Pix, SMTP e assinaturas](docs/integracoes.md) para configurar serviços externos. A instalação local não cobra clientes nem publica o site.

## Executar localmente

Use Python 3.12. No terminal, dentro do projeto, execute

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements/base.txt
python manage.py migrate
python manage.py runserver
```

No Windows, ative com `.venv\Scripts\activate`. Abra http://127.0.0.1:8000/ e clique em **Criar conta**. O servidor de desenvolvimento usa DEBUG e uma chave temporária. Após reiniciá-lo, entre de novo. Os dados continuam no SQLite. Para redefinir uma senha localmente, use `python manage.py changepassword USUARIO` no ambiente virtual.

## Conta e administração

Em **Minha conta**, escolha o nome profissional e o contato comercial que o cliente poderá ver nas propostas e nos PDFs. O preenchimento é opcional. Cada emissão ou revisão guarda os dados da época. Documentos anteriores continuam como estavam. A troca de senha exige a senha atual e mantém a sessão atual aberta.

Para habilitar a consulta administrativa, execute `python manage.py createsuperuser` em um terminal seguro. Entre pela tela normal e abra **Minha conta → Administração**. Somente superusuários ativos com acesso à equipe podem consultar as listas de usuários, obras, propostas e recebimentos de todas as contas. Os registros comerciais não têm comandos de inclusão, edição ou exclusão nesse painel.

## Fluxo de trabalho

1. Cadastre uma obra com cliente e valor original. Use valores como 12500,50 ou R$ 12.500,50. Com separador de milhar, inclua os centavos.
2. Emita um adicional com escopo, prazo, materiais e mão de obra. Confira a visualização antes de compartilhar. Links de localhost só funcionam no mesmo dispositivo.
3. Envie o link por um canal confiável. Quem tem o link vê a proposta e o saldo atualizado. A primeira resposta encerra a decisão. As formas de pagamento ficam restritas ao profissional. O nome é autodeclarado. O código opcional comprova acesso à caixa de e-mail cadastrada. Isso não certifica a identidade civil. Use **Trocar link** para invalidar o endereço anterior. Evite registrar links em logs de acesso.
4. Revise propostas recusadas, pendentes, expiradas ou com pedido de revisão. Cada revisão preserva o registro anterior e substitui a versão pendente. Só valores aprovados entram no contrato atualizado.
5. Registre recebimentos parciais ou totais já realizados. Para corrigir um registro, abra **Anular lançamento**, informe o motivo e confirme. O sistema preserva o histórico e devolve o valor ao saldo. Registre o valor correto separadamente. Não há movimentação bancária. O motivo é interno. Para corrigir uma obra arquivada, primeiro reative-a. Use a impressão para salvar PDF e o CSV para conciliação. O CSV inclui todas as situações da obra selecionada ou das obras ativas, independentemente da busca.
6. Para reduzir o total aprovado ou cancelar, proponha um ajuste e reenvie o mesmo link. O cliente deve aceitar a mudança. O comprovante original permanece disponível.
7. Arquive obras sem pendências. Elas continuam disponíveis no seletor.

A versão anterior está em [docs/prototipo.html](docs/prototipo.html). Seus dados ficam no navegador e não são importados automaticamente. Para preservar registros locais anteriores, mantenha o arquivo e o endereço originais.

## Organização

- `config/` reúne as configurações comuns, de desenvolvimento e de produção. As rotas da aplicação ficam em `obras/urls.py`.
- `obras/models.py` define obras, propostas e recebimentos. As regras de entrada ficam em `obras/forms.py`. A emissão de versões e a anulação de lançamentos ficam em `obras/services.py`.
- `obras/views/` separa contas, obras, propostas e relatórios. O painel e o CSV compartilham a seleção de registros por usuário.
- `templates/` contém as páginas e o formulário de decisão do cliente. Os estilos, scripts e ilustrações ficam em `static/`. A fonte DM Sans é servida localmente com a [licença SIL OFL](static/fonts/DM-Sans-LICENSE.txt).
- `obras/tests.py` e `obras/test_operations.py` cobrem as regras do servidor. O cenário de ponta a ponta fica em `checks/browser.py`.

## Testes

```sh
python manage.py test
python -m pip install -r requirements/dev.txt
python -m playwright install chromium webkit
python -m checks.upgrade
python manage.py test obras checks.browser checks.test_backup
LAYOUT_BROWSER=webkit python manage.py test checks.browser.BrowserWorkflow.test_responsive_layout
```

`checks.upgrade` cria um arquivo SQLite temporário, verifica a migração com dados da versão anterior e testa gravações simultâneas. A suíte completa usa Chromium. O último comando repete o teste de layout no WebKit. A verificação cobre nove larguras de 320 a 1440 pixels, navegação por toque e teclado, formulários e valores extensos. O Django inicia um servidor temporário em uma porta livre e usa um banco de testes separado. Para usar um Chromium já instalado, configure a variável CHROMIUM com o caminho do executável.

### Capturas do fluxo

Com o Chromium do Playwright instalado, execute `SCREENSHOTS=/tmp/telas python manage.py test checks.browser` em um terminal POSIX para salvar 16 etapas com dados fictícios e 12 capturas em três tamanhos na subpasta `responsivo`. O teste oculta o endereço privado nas imagens. Os pagamentos e dados de contato são fictícios. As respostas comerciais da Stripe são simuladas nos testes locais.

## Publicação

Veja [Como testar o piloto](docs/piloto.md). Consulte o [guia de produção](docs/producao.md) para configurar HTTPS, persistência e Gunicorn.
