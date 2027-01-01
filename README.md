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

O projeto mantém uma aplicação Django, `obras`, com os mesmos nomes de tabelas e o histórico de migrações. Os módulos separam as tarefas de cada fluxo.

| Pasta ou arquivo | Responsabilidade |
| --- | --- |
| `config/` | Configuração compartilhada, desenvolvimento, produção e rotas principais |
| `obras/urls.py` e `obras/views/` | Rotas, autorização, requisições e respostas HTTP |
| `obras/forms/` | Validação de entradas, valores em reais e imagens |
| `obras/models/` | Contas, obras, propostas, ajustes, parcelas e movimentações |
| `obras/queries.py` | Consultas de detalhes e relatórios em lote |
| `obras/services/` | Emissão, decisões, pagamentos, relatórios, verificação por e-mail, Pix e assinaturas |
| `templates/` | Páginas agrupadas por funcionalidade e componentes compartilhados |
| `static/` | Estilos em `css/`, scripts em `js/`, ilustrações em `img/` e fontes em `fonts/` |
| `obras/tests/` | Testes das regras de negócio, permissões e consultas |
| `checks/` | Verificações de atualização, concorrência, backup e navegadores |
| `deploy/` e `docs/` | Inicialização do servidor e guias de operação |

A fonte DM Sans é servida localmente com a [licença SIL OFL](static/fonts/DM-Sans-LICENSE.txt).

### Onde alterar uma regra

- Para mudar como o cliente responde a uma proposta, veja `DecisionForm` em `forms/proposals.py`, `Proposal.can_decide` em `models/proposals.py` e `record_decision` em `services/decisions.py`, dentro de `obras/`. A view pública recebe o link e controla a transação.
- Para alterar o saldo, mantenha o cálculo no modelo. O painel, o CSV e o Pix usam as mesmas propriedades. Em `obras/queries.py`, carregue apenas os campos que o relatório precisa. Atualize o teste de consultas em `obras/tests/test_reports.py` quando mudar o conjunto de dados.
- Ao criar uma operação financeira, valide o acesso à obra antes de gravar. O decorador `atomic_post` inicia a transação antes de consultar o estado no SQLite. Aplique o mesmo cuidado ao processar um reenvio e cubra operações concorrentes em `checks/upgrade.py`.
- Para mudar a interface, mantenha as regras de autorização no servidor. Carregue scripts específicos no bloco `scripts` da página. Os comportamentos compartilhados ficam em `static/js/app.js`.

## Testes

Para rodar apenas a suíte da aplicação, execute `python manage.py test obras` com as dependências básicas. Para repetir a verificação do GitHub Actions, use o ambiente virtual ativo, Python 3.12 e Node.js LTS.

```sh
python -m pip install -r requirements/dev.txt
python -m playwright install chromium webkit
python -m checks.verify --webkit
```

No Linux, use `python -m playwright install --with-deps chromium webkit` se faltarem bibliotecas do sistema. Para usar um Chromium já instalado, defina `CHROMIUM` com o caminho do executável. Sem `--webkit`, o comando executa todas as etapas até o Chromium.

A verificação executa o Ruff, valida a sintaxe dos scripts, checa o Django e detecta migrações ausentes. O módulo `checks.upgrade` atualiza um banco SQLite temporário desde a primeira versão e simula recebimentos, devoluções e decisões simultâneas. A suíte também testa a restauração de backup e os fluxos de uso em um servidor temporário. O teste de layout cobre nove larguras de 320 a 1440 pixels, navegação por toque e teclado e textos extensos.

Para formatar o Python, execute `python -m ruff format .`. As regras ficam em `pyproject.toml` e preservam as migrações existentes.

### Capturas do fluxo

Com o Chromium do Playwright instalado, execute `SCREENSHOTS=/tmp/telas python manage.py test checks.browser` em um terminal POSIX para salvar 16 etapas com dados fictícios e 12 capturas em três tamanhos na subpasta `responsivo`. O teste oculta o endereço privado nas imagens. Os pagamentos e dados de contato são fictícios. As respostas comerciais da Stripe são simuladas nos testes locais.

## Publicação

Veja [Como testar o piloto](docs/piloto.md). Consulte o [guia de produção](docs/producao.md) para configurar HTTPS, persistência e Gunicorn.
