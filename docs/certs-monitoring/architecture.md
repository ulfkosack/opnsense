# Architecture: os-certs-monitoring

**English** · [Deutsch](architektur.de.md)

Last updated: 2026-12-30

**Contents:**
[Goal](#goal) ·
[Background](#background) ·
[Design](#design) ·
[Rules](#rules) ·
[Test status](#test-status) ·
[Open items](#open-items) ·
[Sources](#sources)

## Goal

The plugin extends the OPNsense API with a **read-only** endpoint that returns the expiry
dates of all certificates and CAs from *System → Trust*. A **dedicated privilege** grants
access to this endpoint only. The plugin is not tied to a particular monitoring system:
any system that supports HTTPS and JSON can retrieve the data. The Icinga check plugin is
being developed in a separate repository.

Not part of the first version: web interface, menu entry, settings of its own, write
operations and further checks.

## Background

- The existing endpoint `/api/trust/cert/search` does return `valid_to`, but also the
  **private keys in plain text** (`prv`, `prv_payload`).
- The corresponding privilege “System: Trust: Certificates” covers `api/trust/cert/*` and
  therefore also allows modifying and deleting.
- An API key with this privilege therefore does not belong on a monitoring server.

## Design

```text
Monitoring (e.g. Icinga)
   │  HTTPS, API key of the user "certs-monitoring"
   ▼
/api/certs_monitoring/certificates/list     ← privilege from ACL.xml
   │  CertificatesController::listAction()
   ▼
OPNsense\Trust\Cert and OPNsense\Trust\Ca    ← core models, read only
```

The router turns `certs_monitoring` in the URL into the namespace `CertsMonitoring`.

## Rules

1. **Allowlist only:** Every output field is named individually. Never return
   `searchBase()`, `getNodes()` or entire records, otherwise the private keys end up in
   the response.
2. **Read only:** Controllers inherit from `ApiControllerBase`, not from
   `ApiMutableModelControllerBase`. The latter is intended for write access.
3. **No evaluation in the plugin:** Thresholds and filters belong in the monitoring system.
4. **Privilege without wildcards:** `ACL.xml` contains the exact path, no `*`. Any further
   endpoint gets its own privilege.
5. **Load models completely:** Call `new Cert()` and `new Ca()` without `true` as a
   parameter. With lazy loading (`lazyload`), the certificate model skips parsing, and
   `valid_to` and `in_use` remain empty.

## Test status

Tested on 2026-12-27 on a fresh test VM with OPNsense 26.7.11p3 (Community). The package
repositories (Forgejo registry, GitHub release) were simulated locally.

| Test | Result |
|---|---|
| Plugin listed; installation, update and removal via the firmware functions | passed |
| Privilege appears immediately after installation, no warnings | passed |
| Installation in the strict TLS mode of the Business Edition | passed |
| Download of a release from the real GitHub in strict TLS mode | passed |
| Signed catalogue is accepted, foreign key and modified package are rejected | passed (OPNsense 26.7 with pkg 2.8.4) |
| [Acceptance tests](acceptance-tests.md) with a restricted user | passed |
| Broken certificate (`invalid`) | only tested locally with the core source code, passed |

Tested on 2026-12-30 with the real releases from GitHub (0.1 unless stated otherwise):

| Test | Result |
|---|---|
| Release: signatures, fingerprint, checksums and package contents | passed |
| Adding the package repository and installing on Business Edition 26.10.1p1, strict TLS mode | passed |
| Request via IPv6 (`200`), wrong credentials (`401`), `POST` (`405`) | passed |
| Trust endpoints blocked (`403`), no key fields in the output | passed |
| Access from an address outside the source networks (`403`) | passed |
| Expired CA is returned (`valid_to` in the past, `status` `ok`, from 0.2 on `readable`) | passed |
| Update from 0.1 to 0.2 via the web interface, strict TLS mode | passed |
| Response of 0.2: `api_version` 2, `status` `readable` | passed |
| Number of entries, expiry dates and `in_use` match the web interface | passed |
| `config.xml` unchanged after the requests | passed |
| Pending CSR | not tested, none present on the firewall |

## Open items

- [x] Set up the secrets and the variable in Forgejo, see
      [Packaging](packaging.md#one-time-setup).
- [x] Run the workflow on the Forgejo runner and publish the first release.
- [x] Installation on Business Edition 26.10.1.
- [x] Acceptance tests on Business Edition 26.10.1 (except for a pending CSR).
- [x] Publish version 0.2 and test the update via the web interface.
- [ ] Repeat the acceptance tests after major OPNsense updates, because the plugin uses
      internal core classes.

## Sources

- [Example plugin “Hello World”](https://github.com/opnsense/plugins/tree/master/devel/helloworld)
- [Guide to the example plugin](https://docs.opnsense.org/development/examples/helloworld.html)
- [Using the OPNsense API](https://docs.opnsense.org/development/how-tos/api.html)
- [Core: `CertController.php`](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/controllers/OPNsense/Trust/Api/CertController.php)
- [Core: `CertificatesField.php`](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/models/OPNsense/Trust/FieldTypes/CertificatesField.php)
- [Core: `ACL.php`](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/models/OPNsense/Core/ACL.php)
