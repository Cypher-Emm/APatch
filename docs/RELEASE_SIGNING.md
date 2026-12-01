# Release APK signing

The `strip-selinux-hide` workflow builds the release APK and signs it with a
keystore owned by the fork maintainer. The keystore is never stored in Git.

## 1. Create or reuse your own keystore

If you already have a keystore that you intend to use for every future APatch
fork update, reuse it. Do not generate a new one for each build.

To create a new JKS keystore with a local JDK:

```sh
keytool -genkeypair -v \
  -keystore apatch-release.jks \
  -alias apatch \
  -keyalg RSA -keysize 4096 -validity 10000
```

Keep the JKS file, store password, key alias, and key password backed up
securely. Losing the keystore means you cannot sign future APKs with the same
application signing identity.

## 2. Encode the keystore

On Linux, macOS, or Termux:

```sh
base64 -w 0 apatch-release.jks
```

On macOS, if `-w` is unsupported:

```sh
base64 < apatch-release.jks | tr -d '\\n'
```

Copy the complete Base64 output. Do not commit it to the repository or paste it
into an issue, pull request, chat, or workflow log.

## 3. Add GitHub Actions secrets

In the fork repository, open **Settings → Secrets and variables → Actions**
and add these repository secrets:

| Secret name | Value |
|---|---|
| `APATCH_KEYSTORE_BASE64` | Base64 output of your JKS file |
| `APATCH_KEYSTORE_PASSWORD` | JKS store password |
| `APATCH_KEY_ALIAS` | Alias used when creating/importing the key |
| `APATCH_KEY_PASSWORD` | Password for that key |

The manual workflow and tag-release workflow fail early if any of these
secrets are missing. Signing errors are not ignored.

## 4. Build a signed release

Open **Actions → Build Manager → Run workflow**, select
`strip-selinux-hide`, and run it. The workflow builds both variants, signs the
release APK with your JKS using APK Signature Scheme v2, verifies the signature,
and uploads the `APatch-Release-Signed` artifact. The signed debug APK is also
uploaded separately.

Pushing a version tag also creates a GitHub Release containing the signed
release APK, provided the four secrets are configured.

## Important: keep the signing identity stable

Android only accepts an in-place app update when the installed app and the new
APK have compatible signing certificates. If the currently installed APatch
was signed with a different developer's key, your own key will not be accepted
as an update to that installation. Back up anything important before
uninstalling the old app and installing your fork-signed APK. For all later
fork builds, keep using the same JKS and alias.
