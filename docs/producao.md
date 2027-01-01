# Publicação em servidor Linux

Use Python 3.12, um ambiente virtual e uma conta de serviço sem privilégios administrativos. O servidor WSGI e o ASGI usam a configuração de produção por padrão. Para os comandos de gerenciamento, defina `DEBUG=0`. Se usar `DJANGO_SETTINGS_MODULE`, defina explicitamente `config.settings.production`.

## Ambiente

Configure as variáveis no serviço e na sessão de migração. O projeto lê o ambiente do processo diretamente.

| Variável | Valor |
| --- | --- |
| DEBUG | 0 |
| SERVICE_OPERATOR | Identificação do responsável pela plataforma |
| PRIVACY_CONTACT | E-mail de atendimento a solicitações sobre dados pessoais |
| HOSTS | Domínios separados por vírgula, sem protocolo ou caminho |
| SECRET_KEY | Segredo persistente com pelo menos 50 caracteres |
| DB_PATH | Caminho absoluto em diretório persistente com permissão de escrita, como /var/lib/obraextra/db.sqlite3 |

Gere uma chave uma única vez com `python -c "import secrets; print(secrets.token_urlsafe(64))"`. Guarde-a no gerenciador de segredos. Preserve o banco existente ao atualizar e teste a restauração de um backup antes de migrar.

## Inicialização

Com o ambiente virtual ativo e as variáveis configuradas, execute na raiz do projeto

```sh
python -m pip install -r requirements.txt
python manage.py check --deploy
python manage.py migrate --noinput
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 1 --threads 4
```

Mantenha o Gunicorn atrás de um proxy HTTPS que preserve Host e substitua X-Forwarded-Proto pelo protocolo real. Bloqueie conexões diretas ao servidor de aplicação. O WhiteNoise serve os arquivos estáticos. Só habilite HSTS em subdomínios e pré-carregamento depois de confirmar suporte permanente a HTTPS em todos os subdomínios.

Use uma única instância com baixo volume de escritas para SQLite. Faça backups consistentes pela API de backup do SQLite. O limite interno de login é por processo e endereço de conexão. Configure limites por cliente no proxy e evite registrar os links privados de proposta nos logs. Antes de abrir o cadastro, defina uma política de privacidade, retenção e recuperação de contas.

## Atualizar a partir da versão inicial

1. Suspenda as gravações, faça o backup e valide a restauração em um caminho separado.
2. Use a mesma configuração de produção e o mesmo banco ao executar `python manage.py migrate --plan`. Confira as migrações de `admin`, `obras.0002_profile_and_receipts`, `obras.0003_commercial` e `obras.0004_acordos`.
3. Aplique as migrações e atualize os arquivos estáticos antes de reiniciar o serviço. Recibos antigos permanecem ativos. Propostas antigas preservam seus links e não recebem dados de perfil retroativamente.
4. Verifique um saldo conhecido e um link de teste após reiniciar. Se precisar voltar à versão anterior, restaure também o backup correspondente antes de reabrir o serviço. O código antigo ignora anulações.
5. Crie um superusuário apenas se precisar da consulta operacional. Restrinja o acesso a `/admin/` no proxy à equipe responsável. Não use essa conta na operação cotidiana.

## Serviços comerciais

Siga o [guia de integrações](integracoes.md) para configurar domínio, SMTP, Pix e Stripe.

## Backup e restauração

Para SQLite, execute a partir da raiz da aplicação com um diretório de destino privado já existente. Use um nome novo a cada execução. O comando recusa sobrescritas.

```sh
python -m checks.backup "$DB_PATH" "/backup/obraextra-$(date +%Y%m%d-%H%M%S).sqlite3"
```

A cópia usa a API de backup do SQLite, inclui anexos e comprovantes e passa por restauração temporária, conferência de integridade, chaves estrangeiras e contagens. Reserve espaço para duas cópias. O arquivo contém dados pessoais e links privados. Agende no provedor, monitore falhas e mantenha uma cópia externa criptografada, com acesso e retenção definidos.

Para um ensaio completo, restaure a cópia em outro caminho e use o código correspondente. Exemplo em um ambiente isolado com integrações externas desativadas

```sh
python -m checks.backup /backup/copia.sqlite3 /tmp/ensaio.sqlite3
DB_PATH=/tmp/ensaio.sqlite3 python manage.py migrate --check
DB_PATH=/tmp/ensaio.sqlite3 python manage.py check
```

Antes de uma recuperação real, interrompa escritas, preserve o banco atual e valide o saldo e um anexo conhecidos na cópia. Configure o serviço para o novo arquivo, reinicie e concilie lançamentos e eventos de assinatura ocorridos após a cópia. Proteja e descarte os arquivos de ensaio conforme a política de retenção.
