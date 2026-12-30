# OPNsense

[English](README.md) · **Deutsch**

Stand: 30.12.2026

**Inhalt:**
[Zweck](#zweck) ·
[Plugins](#plugins) ·
[Projektstruktur](#projektstruktur) ·
[Weiteres Plugin anlegen](#weiteres-plugin-anlegen) ·
[Lizenz](#lizenz)

## Zweck

Eigenentwicklungen für OPNsense-Firewalls.

## Plugins

| Plugin | Zweck | Stand |
|---|---|---|
| [`os-certs-monitoring`](sysutils/certs-monitoring/) | Nur lesende API mit den Ablaufdaten aller Zertifikate und CAs, für beliebige Monitoring-Systeme | 0.2, getestet mit Business 26.10.1 (Community 26.7.11: mit 0.1 getestet) |

### os-certs-monitoring

Das Plugin stellt `GET /api/certs_monitoring/certificates/list` bereit und bringt dafür
ein eigenes Recht mit. Private Schlüssel und Zertifikatsinhalte werden nie ausgegeben.
Das Icinga-Check-Plugin, das diese Daten abruft, entsteht in einem eigenen Repo.

| Dokument | Inhalt |
|---|---|
| [Architektur](docs/certs-monitoring/architektur.de.md) | Hintergrund, Aufbau, Regeln für die Umsetzung, offene Punkte |
| [API-Vertrag](docs/certs-monitoring/api-vertrag.de.md) | verbindliches Antwortformat für abfragende Programme |
| [Installation](docs/certs-monitoring/installation.de.md) | Paketquelle, Installation über die Weboberfläche, Rechte und API-Key |
| [Abnahmetests](docs/certs-monitoring/abnahmetests.de.md) | Prüfbefehle und Checkliste |
| [Paketbau](docs/certs-monitoring/paketbau.de.md) | Forgejo Actions, Signatur, GitHub-Spiegel, neue Version |

## Projektstruktur

Der Aufbau folgt dem offiziellen Repo
[`opnsense/plugins`](https://github.com/opnsense/plugins): `<kategorie>/<plugin>/`.
Ein Plugin-Verzeichnis lässt sich so ohne Umbau in dessen Buildsystem kopieren.

```text
├── README.md, README.de.md         ← Englisch, Deutsch (ebenso in docs/)
├── .forgejo/workflows/paket.yml    ← baut und veröffentlicht die Pakete
├── docs/
│   └── certs-monitoring/           ← Doku, ein Ordner pro Plugin
├── tools/                          ← Bau- und Veröffentlichungsskript
├── keys/                           ← öffentlicher Signaturschlüssel
└── sysutils/
    └── certs-monitoring/
        ├── Makefile                ← Name, Version, Betreuer
        ├── pkg-descr               ← Paketbeschreibung
        └── src/                    ← entspricht /usr/local/ auf der Firewall
            └── opnsense/mvc/app/
                ├── controllers/OPNsense/CertsMonitoring/Api/CertificatesController.php
                └── models/OPNsense/CertsMonitoring/ACL/ACL.xml
```

## Weiteres Plugin anlegen

1. Verzeichnis `<kategorie>/<plugin>/` mit `Makefile`, `pkg-descr` und `src/` anlegen.
2. Doku unter `docs/<plugin>/` ablegen, Englisch als `<name>.md` und Deutsch als
   `<name>.de.md`, jeweils mit Dateinamen in der eigenen Sprache und Link zur anderen.
3. Plugin oben in der Tabelle eintragen.

Der Workflow baut alle Plugins des Repos automatisch mit. Einschränkungen des Bauskripts:
[Paketbau](docs/certs-monitoring/paketbau.de.md#technik).

## Lizenz

[BSD-2-Clause](LICENSE)
