# Build e assinatura OTA

O workflow **Build signed OTA** compila a revisão exata de Eleanor main com CI Update aprovado, assina com chave persistente e publica somente após validação. Sem chave e fingerprint configurados, não há distribuição. Não utilizar chave de debug para o canal OTA.

No repositório Eleanor-ota, configurar em Settings > Secrets and variables > Actions:

- Secrets: ELEANOR_KEYSTORE_B64 (arquivo de chave em Base64), ELEANOR_KEYSTORE_PASSWORD e ELEANOR_KEY_PASSWORD.
- Variables: ELEANOR_KEY_ALIAS e APK_CERT_SHA256 (64 dígitos hexadecimais sem dois-pontos, fingerprint público).

Gerar uma chave dedicada no computador, se ainda não existir, com keytool. Guardar backup seguro fora do GitHub. Nunca publicar a chave nem enviar a senha em conversa.
Exemplo:
```sh
keytool -genkeypair -keystore eleanor.p12 -storetype PKCS12 -alias eleanor -keyalg RSA -keysize 3072 -validity 10000
keytool -list -v -keystore eleanor.p12 -alias eleanor
```

Em PowerShell, após autenticar GitHub CLI:
```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path .\eleanor.p12).Path)) | gh secret set ELEANOR_KEYSTORE_B64 -R KozeiroKodak/Eleanor-ota
gh secret set ELEANOR_KEYSTORE_PASSWORD -R KozeiroKodak/Eleanor-ota
gh secret set ELEANOR_KEY_PASSWORD -R KozeiroKodak/Eleanor-ota
gh variable set ELEANOR_KEY_ALIAS -R KozeiroKodak/Eleanor-ota --body eleanor
```
O último fingerprint deve ser cadastrado separadamente. Em PKCS12, a senha da chave normalmente é a mesma do keystore. Digitar senhas apenas no prompt local. A chave precisa persistir para todas as atualizações.

Quando CI passar no SHA exato de main, disparar Build signed OTA manualmente com source_sha. Conferir o manifesto após o pipeline. Se ocorrer falha entre publicação e atualização do manifesto, usar Publish OTA para recuperar a release existente sem alterar seu APK.

## Termux (configuração única)
Com GitHub CLI autenticado, OpenSSL e keytool disponíveis, execute localmente `scripts/setup-signing.sh` após revisar o conteúdo. Gera uma chave dedicada e cadastra secrets sem expor senhas na conversa. Se já existir certificado diferente, o script recusa substituição. A versão de laboratório anterior foi assinada com chave de desenvolvimento; se a chave original não estiver disponível, uma instalação inicial com chave definitiva será necessária antes de aceitar novas OTAs. Não desinstale sem salvar seus arquivos e dados. O novo canal exige minSdk 29, as quatro ABIs e alinhamento ZIP de 16 KiB.
