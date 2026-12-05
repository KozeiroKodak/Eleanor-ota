# PR Autopilot — uso por qualquer agente MCP autorizado

Este repositório automatiza a criação de pull requests para alterações enviadas
por **qualquer agente ou pessoa com permissão de escrita no GitHub**. Não há
verificação do nome do agente, conta de origem ou fornecedor de IA.

## Como usar

1. Partir de `main` e enviar mudanças a uma branch com prefixo
   `work/`, `feature/`, `fix/`, `develop/` ou `chore/`.
2. O GitHub Actions `PR Autopilot validate` verifica o manifesto e executa
   `python3 -m unittest discover -s tests -v` usando token somente leitura.
3. Ao concluir, `PR Autopilot` cria uma **PR em Draft**, se ainda não existir.
   Se o SHA exato passar e o validador for idêntico ao da `main`, a PR
   gerenciada automaticamente vai para **Ready for review**.
4. PRs criadas manualmente não são alteradas pelo autopiloto.
   O fluxo não faz merge, não dispara release, não compila nem publica APK/OTA.

## Segurança

- O workflow com permissão `pull-requests: write` roda a partir da
  `main`, após `workflow_run`; não executa scripts de branches não revisadas.
- Apenas branches do próprio repositório são aceitas; forks são ignorados.
- Um run antigo não autoriza Ready para um commit mais recente.
- As permissões são do workflow GitHub Actions, não do token MCP do agente.
- No GitHub, **Settings → Actions → General → Workflow permissions** deve
  permitir **Allow GitHub Actions to create and approve pull requests**;
  caso contrário, a abertura automática retornará erro sem alterar permissões.
- Pull requests criadas com `GITHUB_TOKEN` podem ter workflows secundários
  exigindo aprovação manual; o validador principal já é executado no push.
- Nunca substitui os gates de merge e publicação. PRs intencionalmente Draft
  ou fluxos de produção não devem ser promovidos automaticamente.

A automação é específica do repositório `Eleanor-ota`; usar outra instalação
ou repositório requer implantar os workflows equivalentes nesse repositório.
