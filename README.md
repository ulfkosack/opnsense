# OPNsense

**English** · [Deutsch](README.de.md)

Last updated: 2026-12-30

**Contents:**
[Purpose](#purpose) ·
[Plugins](#plugins) ·
[Project structure](#project-structure) ·
[Adding another plugin](#adding-another-plugin) ·
[License](#license)

## Purpose

Custom developments for OPNsense firewalls.

## Plugins

| Plugin | Purpose | Status |
|---|---|---|
| [`os-certs-monitoring`](sysutils/certs-monitoring/) | Read-only API with the expiry dates of all certificates and CAs, for any monitoring system | 0.2, tested with Business 26.10.1 (Community 26.7.11: tested with 0.1) |

### os-certs-monitoring

The plugin provides `GET /api/certs_monitoring/certificates/list` and comes with its own
privilege for it. Private keys and certificate contents are never returned. The Icinga
check plugin that retrieves this data is being developed in a separate repository.

| Document | Contents |
|---|---|
| [Architecture](docs/certs-monitoring/architecture.md) | background, design, implementation rules, open items |
| [API contract](docs/certs-monitoring/api-contract.md) | binding response format for clients |
| [Installation](docs/certs-monitoring/installation.md) | package repository, installation via the web interface, privileges and API key |
| [Acceptance tests](docs/certs-monitoring/acceptance-tests.md) | test commands and checklist |
| [Packaging](docs/certs-monitoring/packaging.md) | Forgejo Actions, signing, GitHub mirror, releasing a new version |

## Project structure

The layout follows the official repository
[`opnsense/plugins`](https://github.com/opnsense/plugins): `<category>/<plugin>/`.
A plugin directory can therefore be copied into its build system without changes.

```text
├── README.md, README.de.md         ← English, German (same in docs/)
├── .forgejo/workflows/paket.yml    ← builds and publishes the packages
├── docs/
│   └── certs-monitoring/           ← documentation, one directory per plugin
├── tools/                          ← build and publishing scripts
├── keys/                           ← public signing key
└── sysutils/
    └── certs-monitoring/
        ├── Makefile                ← name, version, maintainer
        ├── pkg-descr               ← package description
        └── src/                    ← corresponds to /usr/local/ on the firewall
            └── opnsense/mvc/app/
                ├── controllers/OPNsense/CertsMonitoring/Api/CertificatesController.php
                └── models/OPNsense/CertsMonitoring/ACL/ACL.xml
```

## Adding another plugin

1. Create the directory `<category>/<plugin>/` with `Makefile`, `pkg-descr` and `src/`.
2. Put the documentation in `docs/<plugin>/`, English as `<name>.md` and German as
   `<name>.de.md`, each with a file name in its own language and a link to the other.
3. Add the plugin to the table above.

The workflow automatically builds all plugins in the repository. For the limitations of
the build script, see [Packaging](docs/certs-monitoring/packaging.md#technical-details).

## License

[BSD-2-Clause](LICENSE)
