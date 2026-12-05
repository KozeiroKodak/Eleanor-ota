# OTA Express — ponte de transição

Estado desta ordem: planejamento verificável, sem publicação. O canal público continua sendo `manifest.json` schema 1 (`alpha`). O workflow `OTA Express dry-run` recebe um SHA completo e o número da PR draft autorizada, confere a identidade da PR e os gates Update/Android/Brain já concluídos para o mesmo SHA, classifica o diff e preserva somente o plano como artefato temporário. Ele possui permissões apenas de leitura, não usa environment de assinatura, não recebe segredos e não altera manifestos ou releases.

## Ativação futura

1. Aprovar a ponte no aplicativo após CI e teste físico do seletor, migração e rollback.
2. Criar manifestos separados `channels/preview/manifest.json` e `channels/official/manifest.json`, ambos assinados pela chave persistente já vinculada ao APK.
3. Serializar toda publicação Express em um único grupo global; conferir high-water do canal e versionCode global imediatamente antes do commit.
4. Publicar Preview somente do SHA autorizado e aprovado. Armazenar hash, certificado, source SHA, revisão modular e conjunto de compatibilidade.
5. Promover Oficial copiando exatamente o objeto `latest` de Preview e assinando apenas a nova identidade de canal/sequência/validade. Não reconstruir o APK.
6. Revalidar os manifestos publicados e o asset antes de liberar a ponte.

Mudança apenas modular mantém `versionCode` e APK. Mudança nativa exige versionCode global maior. Backend e documentação não podem mascarar mudança nativa. Falha ou ausência de qualquer gate bloqueia a publicação. O código de uma PR nunca executa em job com segredos de assinatura.

## Retenção restrita do preview

O workflow `OTA Express preview retain` só aceita `workflow_dispatch` na `main`. Antes de compilar, cria e apaga um release draft de prova e exige que o acesso anônimo não receba o arquivo. O APK resultante, uma única vez, fica no release draft `express-preview-<sha>`. O manifesto público, `publication-state.json` e o canal official não são alterados. Não há artefato de Actions, porque o repositório é público. Build e assinatura permanecem no mesmo job para o binário não atravessar um artefato público; esse workflow não tem etapa de publicação.
