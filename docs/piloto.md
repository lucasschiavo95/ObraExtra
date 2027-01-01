# Roteiro para o piloto do ObraExtra

## Antes de usar dados de clientes

- Configure domínio, HTTPS, volume persistente, limites de requisição e backups conforme [Produção](producao.md).
- Defina o operador e um canal de privacidade acompanhado. Revise os textos em `/termos/` e `/privacidade/` com o responsável jurídico. Registre fornecedores, bases legais, retenção de documentos e procedimento de atendimento. Para cada solicitação, valide o titular por canal confiável, confira as obrigações de guarda, documente a resposta e trate cópias de segurança.
- Siga [Integrações](integracoes.md) para validar SMTP e Stripe em ambiente de teste. Confira no aplicativo bancário se o Pix de uma chave controlada mostra o favorecido e o saldo corretos. O Pix representa o total em aberto, inclusive parcelas futuras. A baixa e a devolução são manuais.

## Ensaio com duas janelas

1. Abra `/#demo` sem conta. Simule a emissão, a aprovação e um recebimento parcial. Recomece. A demonstração não grava dados.
2. Crie uma conta e confirme o código recebido em **Minha conta**. No desenvolvimento, o código aparece no terminal. O código vale dez minutos, tem cinco tentativas e o reenvio exige intervalo de um minuto enquanto estiver pendente. Um novo envio substitui o código anterior para o mesmo endereço.
3. Emita uma pintura de R$ 500 em duas parcelas. Escolha o e-mail do cliente para exigir um código ou mantenha o campo vazio para decisão simples. A validade termina no fim do dia em São Paulo. O código protege a resposta, e o acesso de leitura depende do sigilo do link.
4. Abra o link em janela privada e solicite revisão. Confira que nada foi aprovado. Emita uma nova versão, aprove sem ressalvas e baixe o comprovante HTML. O arquivo inclui as imagens e pode ser impresso offline. Aprovações anteriores à atualização não recebem comprovantes retroativos.
5. Registre R$ 300. Os pagamentos abatem primeiro as parcelas mais antigas. Confira vencidos no painel e abra um lembrete de parcela sem enviar. O WhatsApp pede que o profissional escolha o contato e confirme o envio.
6. Proponha redução para R$ 200. O cliente pode recusar ou aceitar pelo mesmo link. Até lá, novos pagamentos e a exibição do Pix ficam suspensos. O valor reduzido abate as parcelas finais. Após aceite, confira R$ 100 a devolver. Registre a devolução integral somente depois de efetuá-la. O contrato passa a incluir R$ 200. Confira o CSV e o comprovante original de R$ 500.
7. Para cancelar um adicional aprovado, proponha total zero. Compare o histórico com a decisão original e verifique se nenhuma devolução ficou pendente antes de arquivar a obra.

## Avaliação comercial

Convide cinco profissionais, com autorização para acompanhar o uso. Meça tempo de emissão no celular, proporção de propostas respondidas, pagamentos registrados e retorno na semana seguinte. Pergunte quando uma terceira obra ou uma cobrança programada justificaria pagar. Registre a disposição de pagar R$ 29,90, R$ 39,90 ou R$ 49,90 antes de alterar o preço no sistema e no provedor. Evite coletar nomes ou detalhes de clientes em entrevistas.
