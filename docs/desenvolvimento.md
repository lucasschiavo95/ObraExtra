# Desenvolvimento do ObraExtra

[Voltar ao README](../README.md)

## Executar localmente

Use Python 3.12. Abra o terminal na pasta onde está o arquivo `manage.py`.

### Linux e macOS

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements/base.txt
python manage.py migrate
python manage.py runserver
```

### Windows (Prompt de Comando)

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements/base.txt
python manage.py migrate
python manage.py runserver
```

### Primeiro acesso

Abra [o site local](http://127.0.0.1:8000/) e clique em **Testar sem cadastro** para simular uma proposta. Para salvar seus dados, escolha **Começar grátis**. No desenvolvimento, o código de verificação aparece no terminal.

Para testar a resposta do cliente, copie o link da proposta e abra uma janela privativa no mesmo computador. Para encerrar o servidor, pressione `Ctrl+C`.

O servidor de desenvolvimento usa DEBUG e uma chave temporária. Após reiniciá-lo, entre de novo. Os dados continuam no SQLite. Para redefinir uma senha localmente, use `python manage.py changepassword USUARIO` no ambiente virtual.

## Administração

Para habilitar a consulta administrativa, execute `python manage.py createsuperuser` em um terminal seguro. Entre pela tela normal e abra **Minha conta → Administração**. Somente superusuários ativos com acesso à equipe podem consultar as listas de usuários, obras, propostas e recebimentos de todas as contas. Os registros comerciais não têm comandos de inclusão, edição ou exclusão nesse painel.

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

A fonte DM Sans é servida localmente com a [licença SIL OFL](../static/fonts/DM-Sans-LICENSE.txt).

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

A verificação executa o Ruff, valida a sintaxe dos scripts, checa o Django e detecta migrações ausentes. O módulo `checks.upgrade` atualiza um banco SQLite temporário desde a primeira versão e simula recebimentos, devoluções e decisões simultâneas. A suíte também testa a restauração de backup e os fluxos de uso em um servidor temporário. Com `--webkit`, os mesmos fluxos rodam no Chromium e no WebKit. A geração de PDF via Playwright é exclusiva do Chromium. Os testes conferem o foco pelo teclado, o filtro de adicionais, a navegação em propostas longas e o contraste de combinações selecionadas de texto, bordas e foco. O teste de layout cobre nove larguras de 320 a 1440 pixels, navegação por toque e teclado e textos extensos.

Para formatar o Python, execute `python -m ruff format .`. As regras ficam em `pyproject.toml` e preservam as migrações existentes.

### Capturas do fluxo

Para repetir o primeiro acesso em uma conta vazia, execute `python manage.py test checks.first_use`. O teste cria o profissional pela página de cadastro, confirma o e-mail local, emite a proposta, abre a prévia e simula o cliente em outra sessão.

Com o Chromium instalado, execute `SCREENSHOTS=/tmp/telas python manage.py test checks.browser checks.first_use` em um terminal POSIX. São 16 etapas do fluxo geral, 8 capturas na subpasta `primeiro-acesso` e 12 capturas em três tamanhos na subpasta `responsivo`. O teste oculta o endereço privado nas imagens. Os pagamentos e dados de contato são fictícios. As respostas comerciais da Stripe são simuladas nos testes locais.

## Publicação

Consulte o [roteiro do piloto](piloto.md), as [integrações](integracoes.md) e o [guia de produção](producao.md).
