# ObraExtra

Gestão de serviços adicionais em obras. Cada profissional tem uma conta e uma carteira de obras. O cliente consulta uma proposta por link, sem precisar criar conta.

## Executar localmente

Use Python 3.12. No terminal, dentro do projeto, execute

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

No Windows, ative com `.venv\Scripts\activate`. Abra http://127.0.0.1:8000/ e clique em **Criar conta**. O servidor de desenvolvimento usa DEBUG e uma chave temporária. Após reiniciá-lo, entre de novo. Os dados continuam no SQLite. Para redefinir uma senha localmente, use `DEBUG=1 python manage.py changepassword USUARIO` em um terminal POSIX.

## Fluxo de trabalho

1. Cadastre uma obra com cliente e valor original. Use valores como 12500,50 ou R$ 12.500,50. Com separador de milhar, inclua os centavos.
2. Emita um adicional com escopo, prazo, materiais e mão de obra. Confira a visualização antes de compartilhar. Links de localhost só funcionam no mesmo dispositivo.
3. Envie o link por um canal confiável. Quem tem o link vê a proposta e o saldo atualizado. A primeira resposta encerra a decisão. As formas de pagamento ficam restritas ao profissional. O nome é autodeclarado, sem verificação de identidade ou assinatura certificada. Use **Trocar link** para invalidar o endereço anterior. Evite registrar links em logs de acesso.
4. Revise propostas recusadas ou pendentes. Cada revisão preserva o registro anterior e substitui a versão pendente. Só valores aprovados entram no contrato atualizado.
5. Registre recebimentos parciais ou totais já realizados. Confira antes de confirmar, pois não há estorno automático nem integração bancária. Use a impressão para salvar PDF e o CSV para conciliação. O CSV inclui todas as situações da obra selecionada ou das obras ativas, independentemente da busca.
6. Arquive obras sem pendências. Elas continuam disponíveis no seletor.

A versão anterior está em `prototipo.html`. Seus dados ficam no navegador e não são importados automaticamente. Para preservar registros locais anteriores, mantenha o arquivo e o endereço originais.

## Organização

- `config/` reúne as configurações e rotas.
- `obras/models.py` define obras, propostas e recebimentos. As regras de entrada ficam em `obras/forms.py`.
- `obras/views/` separa contas, obras, propostas e relatórios. O painel e o CSV compartilham a seleção de registros por usuário.
- `templates/` contém as páginas e o formulário de decisão do cliente. Os estilos, scripts e ilustrações ficam em `static/`.
- `obras/tests.py` cobre as regras do servidor. O cenário de ponta a ponta fica em `checks/browser.py`.

## Testes

```sh
python manage.py test
python -m pip install playwright
python -m playwright install chromium
python manage.py test obras checks.browser
```

O último comando executa a suíte completa. O Django inicia um servidor temporário em uma porta livre e usa um banco de testes separado. Para usar um Chromium já instalado, configure a variável CHROMIUM com o caminho do executável.

## Hospedagem

Requer servidor Python com armazenamento persistente. GitHub Pages só serve arquivos estáticos. Exemplo para ambiente Linux com Docker e proxy HTTPS já configurado

```sh
docker build -t obraextra .
docker volume create obraextra-data
docker run -d --name obraextra --restart unless-stopped \
  -p 127.0.0.1:8000:8000 -v obraextra-data:/data \
  -e HOSTS=obras.exemplo.com -e SECRET_KEY obraextra
```

Substitua o domínio e exporte SECRET_KEY no ambiente antes de executar. Gere uma chave aleatória longa uma vez, guarde-a em um gerenciador de segredos e reutilize-a. Nunca a envie ao repositório. O proxy deve preservar Host, substituir X-Forwarded-Proto por https e impedir acesso direto à aplicação. O contêiner aplica migrações na inicialização. Para executar sem Docker, defina DEBUG=0, HOSTS, DB_PATH e SECRET_KEY, execute migrate e collectstatic e inicie Gunicorn conforme o Dockerfile.

Planejado para uma instância com baixo volume de escritas. Faça backups consistentes do SQLite com a API de backup antes de atualizar e teste a restauração. Antes de abrir o cadastro ao público, configure limites por IP no proxy, política de privacidade e retenção. O limite interno é por processo e endereço de conexão, que pode ser compartilhado atrás de um proxy. Não há recuperação automática de senha, assinatura comercial ou cobrança online.

### Capturas do fluxo

Com o Chromium do Playwright instalado, execute `SCREENSHOTS=/tmp/telas python manage.py test checks.browser` em um terminal POSIX para salvar as 11 etapas com dados fictícios. O teste oculta o endereço privado nas imagens.
