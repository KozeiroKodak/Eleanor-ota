#!/usr/bin/env bash
# Execute localmente, não em Actions. Cria uma chave privada dedicada fora do repo.
set -euo pipefail
umask 077
repo=KozeiroKodak/Eleanor-ota
for c in gh keytool openssl base64; do
  command -v "$c" >/dev/null || { echo "Comando ausente: $c"; exit 1; }
done
gh auth status
dir="$HOME/.eleanor-signing"
mkdir -p "$dir"
chmod 700 "$dir"
ks="$dir/eleanor.p12"
pw="$dir/password"
if [[ ! -f "$ks" && ! -f "$pw" ]]; then
  openssl rand -hex 32 > "$pw"
  export ELEANOR_PASSWORD="$(cat "$pw")"
  keytool -genkeypair -keystore "$ks" -storetype PKCS12 -alias eleanor -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=Eleanor OTA" -storepass:env ELEANOR_PASSWORD -keypass:env ELEANOR_PASSWORD
elif [[ ! -f "$ks" || ! -f "$pw" ]]; then
  echo "Backup incompleto; não substitua a chave existente."
  exit 1
else
  export ELEANOR_PASSWORD="$(cat "$pw")"
fi
trap 'unset ELEANOR_PASSWORD' EXIT
cert="$(keytool -exportcert -keystore "$ks" -alias eleanor -storepass:env ELEANOR_PASSWORD | openssl dgst -sha256 -r | cut -d' ' -f1)"
[[ "$cert" =~ ^[a-f0-9]{64}$ ]]
# Não rotacionar uma chave já cadastrada.
current="$(gh variable list -R "$repo" --json name,value --jq '.[] | select(.name=="APK_CERT_SHA256") | .value')"
if [[ -n "$current" && "${current,,}" != "$cert" ]]; then
  echo "O repositório já possui outro certificado. Restaure a chave original; não rotacione."
  exit 1
fi
base64 < "$ks" | tr -d '\n' | gh secret set ELEANOR_KEYSTORE_B64 -R "$repo"
printf '%s' "$ELEANOR_PASSWORD" | gh secret set ELEANOR_KEYSTORE_PASSWORD -R "$repo"
printf '%s' "$ELEANOR_PASSWORD" | gh secret set ELEANOR_KEY_PASSWORD -R "$repo"
gh variable set ELEANOR_KEY_ALIAS -R "$repo" --body eleanor
gh variable set APK_CERT_SHA256 -R "$repo" --body "$cert"
echo "Assinatura cadastrada. Guarde backup seguro de $dir (fora de qualquer repo)."
