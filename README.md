# Eleanor OTA

Canal alpha de distribuição do projeto [Eleanor](https://github.com/KozeiroKodak/Eleanor).

O arquivo público [manifest.json](https://raw.githubusercontent.com/KozeiroKodak/Eleanor-ota/main/manifest.json) é a fonte de descoberta de atualizações. O estado inicial `unreleased` indica que não existe APK disponível. Não deve gerar aviso de atualização.

## Infraestrutura
- GitHub Releases: distribuição de APKs.
- Manifesto versionado com versionCode, SHA-256, tamanho, identidade e certificado de assinatura.
- Workflow **Update**: validação do manifesto e testes.
- Workflow **Publish OTA**: promoção manual de APK real, após validação de metadados, assinatura e versão.

O app Android ainda não existe. A verificação no cliente será implementada nele; este repositório não instala APK nem firmware automaticamente.

Veja [procedimento de publicação](docs/publishing.md). Não armazene chaves privadas, memórias ou dados pessoais.

O workflow [Build signed OTA](.github/workflows/build-release.yml) prepara o APK a partir de Eleanor main com CI aprovado. Veja [assinatura e configuração](docs/signing.md). Não executado até configurar a chave dedicada.
