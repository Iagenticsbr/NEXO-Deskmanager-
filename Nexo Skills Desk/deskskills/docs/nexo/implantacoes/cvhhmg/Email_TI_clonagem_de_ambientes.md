# Rascunho — e-mail ao TI sobre clonagem de ambientes (não enviado)

> Redigido em 23/11/2026 e revisado em 25/11/2026 com o que se descobriu no teste de 24/11.

**Assunto:** [TI / Desk Manager] Bloqueios encontrados na clonagem do ambiente cvhhmg e checklist para as próximas clonagens

**Para:** Equipe de TI / Administradores Desk Manager

Prezada equipe,

Durante a implantação do módulo **Nexo** no ambiente de homologação `cvhhmg.desk.ms`, clonado da produção, encontramos bloqueios causados pela forma como a clonagem é feita. Já contornamos todos eles. Compartilhamos as causas e um checklist para evitar que se repitam.

## 1. Bloqueios encontrados

1. **Cota de Tables com anexo**
   - A criação de Tables foi recusada com a mensagem "Você atingiu o limite contratado".
   - **Causa:** o ambiente clonado não tinha cota para Tables com anexo (`Anexo = S`).
   - **Contorno:** criamos as 28 Tables sem anexo.
   - **Efeito colateral:** os anexos enviados junto com a requisição de compra precisam dessa opção. Pedimos que a cota de anexos seja igual à da produção.

2. **Webhooks dos Maestros com o prefixo da produção**
   - Os Maestros clonados mantiveram nas URLs o token do ambiente original (`cvh.`).
   - **Risco:** sistemas ou testes que chamem esses webhooks podem disparar execuções na produção.

3. **Crons com as credenciais da produção**
   - Crons de autenticação foram clonados com a chave do operador e a chave pública da produção.
   - **Risco:** a homologação gera tokens válidos para a base real.

4. **Perfis de operador com outra numeração**
   - Os perfis do ambiente clonado não têm o mesmo número da origem. Por exemplo, o perfil 4 é outro.
   - Permissões copiadas pelo número deixaram o operador da integração sem acesso às Tables, com o erro "Este método não pode ser acessado diretamente".
   - **Contorno:** incluímos o perfil correto em cada Table.

## 2. Checklist para as próximas clonagens

- [ ] Confirmar com a Desk Manager que o clone herda as mesmas cotas da produção (Tables, anexos, execuções).
- [ ] Republicar os Maestros do clone, para que os webhooks passem a usar o prefixo do novo ambiente.
- [ ] Gerar novas chaves de API (operador e ambiente) no clone e atualizar todos os Crons de autenticação.
- [ ] Manter desligados os Crons que enviam e-mail a clientes ou integram com ERP até a conferência.
- [ ] Conferir as permissões de perfis nas Tables customizadas: os números de perfil podem mudar.
- [ ] Configurar um SMTP de teste no clone.

O ambiente `cvhhmg` está provisionado e validado: o teste de ponta a ponta do Nexo passou em todas as 19 etapas.

Atenciosamente,
Equipe Nexo
