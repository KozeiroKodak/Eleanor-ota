# Publicação OTA (alpha)

Pré-requisitos:
1. APK de release assinado, testado e com package ID `io.github.kozeirokodak.eleanor` (provisório até a primeira build).
2. SHA completo do código-fonte no repositório Eleanor.
3. Configurar a variável de Actions `APK_CERT_SHA256` com os 64 dígitos hexadecimais do certificado da chave de assinatura. É um fingerprint público, não a chave privada. A chave fica fora dos repositórios.
4. Criar uma draft pre-release neste repositório, tag `v<versionName>`, e anexar somente o APK com nome `eleanor.apk`.
5. Executar o workflow Publish OTA em main com a tag e o SHA de origem. O workflow confere existência do commit, assinatura, package ID, versão monotônica e tamanho/hash do arquivo. Publica a release e só então atualiza o manifesto. Se a publicação ocorrer mas o push do manifesto falhar, executar novamente com a mesma tag; nunca substituir o asset publicado.

O workflow não comprova que o APK foi compilado a partir do SHA informado: essa cadeia de proveniência será integrada à CI Android quando existir. Não publicar builds sem testes. Nenhuma release foi criada neste bootstrap.

## Cliente Android (a implementar)
Validar manifesto e domínio de download, comparar versionCode instalado, baixar para arquivo temporário, verificar SHA-256, tamanho, package ID, versionCode e certificado fixado no aplicativo. Android deve autorizar a instalação. Não permitir downgrade ou troca silenciosa de chave. Falha de rede não pode impedir execução offline.

## Segurança
Não usar tag latest como identificador do APK. Não sobrescrever assets de release publicados. Rollback funcional por nova versão com versionCode superior. Não registrar tokens, keystores ou dados pessoais. Modelos e firmware terão contratos independentes a definir.
