# Packaging and publishing: os-certs-monitoring

**English** · [Deutsch](paketbau.de.md)

Last updated: 2026-12-30

**Contents:**
[Process](#process) ·
[One-time setup](#one-time-setup) ·
[Releasing a new version](#releasing-a-new-version) ·
[Building locally](#building-locally) ·
[Technical details](#technical-details) ·
[Troubleshooting](#troubleshooting)

## Process

```text
Forgejo:  push / tag  →  Actions: check and build
                             │  tags only: sign
                             ├──►  Forgejo package registry (own storage)
                             └──►  GitHub release (public)
GitHub:   source code via push mirror        │  HTTPS, signature check
                                             ▼
                             Firewall: System → Firmware → Plugins
```

| Trigger | Result |
|---|---|
| Push to `main`, pull request | build packages, unsigned, as artifact `opnsense-repo` of the run |
| Tag `<plugin>-<version>` | build, sign, publish in Forgejo and on GitHub |

Workflow: [`.forgejo/workflows/paket.yml`](../../.forgejo/workflows/paket.yml). Building and
signing only take place in Forgejo, the private key never reaches GitHub.

## One-time setup

### Signing key

Generate a key pair on your workstation in the root directory of this repository. The
private key is stored outside the repository:

```bash
(umask 077; openssl genrsa -out ~/opnsense-signing.key 4096)
mkdir -p keys
openssl pkey -in ~/opnsense-signing.key -pubout -out keys/opnsense.pub
sha256sum keys/opnsense.pub
```

- The checksum shown is the **fingerprint** for the
  [firewalls](installation.md#setting-up-the-package-repository).
- Commit `keys/opnsense.pub` and do not change it afterwards, otherwise the fingerprint
  changes.
- Back up the private key in a password store and delete it from the workstation after
  creating the secret. If it is lost, a new fingerprint has to be entered on every
  firewall.

### GitHub

1. Create an empty, public repository without README and license.
2. Under *Settings → Developer settings → Personal access tokens → Fine-grained tokens*,
   generate a token for this repository only, with the permission *Contents: Read and
   write*. Make a note of the expiry date.
3. In Forgejo, in the repository settings under *Repository*, create a **push mirror** to
   the address of the GitHub repository, authenticating with the GitHub user name and
   token. Enable synchronisation on new commits and do not set a branch filter.

The mirror deletes all branches and tags on GitHub that do not exist in Forgejo. Therefore
only make changes in Forgejo.

### Forgejo

In the repository settings under *Actions*:

| Kind | Name | Content |
|---|---|---|
| Secret | `PACKAGE_TOKEN` | Forgejo token with `package` = read and write |
| Secret | `SIGNING_KEY` | complete content of `opnsense-signing.key` |
| Secret | `MIRROR_TOKEN` | the GitHub token |
| Variable | `MIRROR_REPO` | `ulfkosack/opnsense` |

Without `MIRROR_REPO`, the workflow only publishes in Forgejo.

**Generating the Forgejo token:** Access tokens belong to a user, not to the organisation.
Click your own profile picture in the top right corner, then *Settings → Applications →
Access tokens*. For a private organisation, do not restrict the token to public content.
The runner needs the label `docker`.

## Releasing a new version

1. Increase `PLUGIN_VERSION` in the `Makefile`, commit and push.
2. Create a tag from the plugin name and version, replacing `<version>` (e.g. `0.1`):

```bash
git tag certs-monitoring-<version>
git push origin certs-monitoring-<version>
```

If the tag does not match the version in the `Makefile`, the run aborts. Do not publish an
already released version again with different content, because the firewalls do not offer an
update for it.

## Building locally

In the root directory of this repository. Only requires Python 3 and git:

```bash
tools/build_repo.py
```

The result is placed in `work/repo/`.

## Technical details

- **One package for everything:** The plugin only contains PHP and XML. `PLUGIN_NO_ABI`
  makes it independent of the FreeBSD version and architecture. The same package works for
  the Community and Business Edition.
- **Custom build script:** The official build system requires FreeBSD, the runner is Linux.
  [`tools/build_repo.py`](../../tools/build_repo.py) creates the same package format and the
  same installation scripts. It deliberately only supports files under `src/opnsense/mvc/`
  and aborts on anything else. If a plugin needs more, the script has to be extended.
- **The official way remains possible:** The plugin directory can still be copied into a
  clone of `opnsense/plugins` and built on an OPNsense with `make package`.
- **Signature:** The catalogue is signed (RSA 4096). It contains the checksums of all
  packages, so the firewall rejects modified packages. Anyone who can read `SIGNING_KEY` or
  create tags in Forgejo can bring code onto the firewalls. Grant write access accordingly
  sparingly.
- **GitHub release:** It always contains the complete package directory and is only made
  public once all files have been uploaded. The firewalls always use the latest release.

## Troubleshooting

The scripts print their messages in German:

| Message in the run | Cause |
|---|---|
| `Tag … passt zu keinem Plugin` | tag and `PLUGIN_VERSION` do not match |
| `Secret SIGNING_KEY fehlt` | secret not created in Forgejo |
| `Schlüssel passt nicht zu …` | `SIGNING_KEY` and `keys/opnsense.pub` do not belong together |
| `Tag … ist nicht … auf GitHub angekommen` | push mirror broken or GitHub token expired |
| `HTTP 401` during upload | `PACKAGE_TOKEN` or `MIRROR_TOKEN` invalid |
| `HTTP 403` during upload | token is not allowed to write there |
| `wird nicht unterstützt` | plugin uses a feature the build script does not know |
