# Paketbau und Veröffentlichung: os-certs-monitoring

[English](packaging.md) · **Deutsch**

Stand: 27.12.2026

**Inhalt:**
[Ablauf](#ablauf) ·
[Einmalige Einrichtung](#einmalige-einrichtung) ·
[Neue Version veröffentlichen](#neue-version-veröffentlichen) ·
[Lokal bauen](#lokal-bauen) ·
[Technik](#technik) ·
[Fehlersuche](#fehlersuche)

## Ablauf

```text
Forgejo:  Push / Tag  →  Actions: prüfen und bauen
                             │  nur bei Tag: signieren
                             ├──►  Forgejo Package Registry (eigene Ablage)
                             └──►  GitHub-Release (öffentlich)
GitHub:   Quellcode über Push-Spiegel        │  HTTPS, Signaturprüfung
                                             ▼
                             Firewall: System → Firmware → Plugins
```

| Auslöser | Ergebnis |
|---|---|
| Push auf `main`, Pull Request | Pakete bauen, unsigniert als Artefakt `opnsense-repo` am Lauf |
| Tag `<plugin>-<version>` | bauen, signieren, in Forgejo und auf GitHub veröffentlichen |

Workflow: [`.forgejo/workflows/paket.yml`](../../.forgejo/workflows/paket.yml). Gebaut und
signiert wird nur in Forgejo, der private Schlüssel kommt nie zu GitHub.

## Einmalige Einrichtung

### Signaturschlüssel

Auf dem Arbeitsplatz im Hauptverzeichnis dieses Repos ein Schlüsselpaar erzeugen. Der
private Schlüssel liegt außerhalb des Repos:

```bash
(umask 077; openssl genrsa -out ~/opnsense-signing.key 4096)
mkdir -p keys
openssl pkey -in ~/opnsense-signing.key -pubout -out keys/opnsense.pub
sha256sum keys/opnsense.pub
```

- Die ausgegebene Summe ist der **Fingerabdruck** für die
  [Firewalls](installation.de.md#paketquelle-einrichten).
- `keys/opnsense.pub` committen und danach nicht mehr verändern, sonst ändert sich der
  Fingerabdruck.
- Den privaten Schlüssel im Passwortspeicher sichern und nach dem Anlegen des Geheimnisses
  vom Arbeitsplatz löschen. Geht er verloren, muss auf jeder Firewall ein neuer
  Fingerabdruck eingetragen werden.

### GitHub

1. Ein leeres, öffentliches Repository anlegen, ohne README und Lizenz.
2. Unter *Settings → Developer settings → Personal access tokens → Fine-grained tokens*
   einen Token nur für dieses Repository erzeugen, Recht *Contents: Read and write*.
   Ablaufdatum vormerken.
3. In Forgejo im Repository unter *Einstellungen → Repository* einen **Push-Spiegel** zur
   Adresse des GitHub-Repos anlegen, Anmeldung mit GitHub-Benutzername und Token. „Bei
   neuen Commits synchronisieren“ einschalten und keinen Branch-Filter setzen.

Der Spiegel löscht auf GitHub alle Branches und Tags, die es in Forgejo nicht gibt.
Änderungen deshalb nur in Forgejo vornehmen.

### Forgejo

Im Repository unter *Einstellungen → Aktionen*:

| Art | Name | Inhalt |
|---|---|---|
| Geheimnis | `PACKAGE_TOKEN` | Forgejo-Token mit `package` = Lesen und Schreiben |
| Geheimnis | `SIGNING_KEY` | vollständiger Inhalt von `opnsense-signing.key` |
| Geheimnis | `MIRROR_TOKEN` | der GitHub-Token |
| Variable | `MIRROR_REPO` | `ulfkosack/opnsense` |

Ohne `MIRROR_REPO` veröffentlicht der Workflow nur in Forgejo.

**Forgejo-Token erzeugen:** Zugriffstoken gehören zu einem Benutzer, nicht zur
Organisation. Oben rechts auf das eigene Profilbild klicken, dann *Einstellungen →
Anwendungen → Zugriffstoken*. Bei einer privaten Organisation den Token nicht auf
öffentliche Inhalte beschränken. Der Runner braucht das Label `docker`.

## Neue Version veröffentlichen

1. `PLUGIN_VERSION` im `Makefile` erhöhen, committen und pushen.
2. Tag aus Pluginname und Version setzen, `<version>` anpassen (z. B. `0.1`):

```bash
git tag certs-monitoring-<version>
git push origin certs-monitoring-<version>
```

Passt der Tag nicht zur Version im `Makefile`, bricht der Lauf ab. Eine schon
veröffentlichte Version nicht mit geändertem Inhalt erneut veröffentlichen, denn die
Firewalls bieten dafür kein Update an.

## Lokal bauen

Im Hauptverzeichnis dieses Repos. Benötigt nur Python 3 und git:

```bash
tools/build_repo.py
```

Das Ergebnis liegt unter `work/repo/`.

## Technik

- **Ein Paket für alles:** Das Plugin enthält nur PHP und XML. `PLUGIN_NO_ABI` macht es
  unabhängig von FreeBSD-Version und Architektur. Dasselbe Paket gilt für Community und
  Business Edition.
- **Eigenes Bauskript:** Das offizielle Buildsystem braucht FreeBSD, der Runner ist Linux.
  [`tools/build_repo.py`](../../tools/build_repo.py) erzeugt dasselbe Paketformat und
  dieselben Installationsskripte. Es unterstützt bewusst nur Dateien unter
  `src/opnsense/mvc/` und bricht bei allem anderen ab. Braucht ein Plugin mehr, muss das
  Skript erweitert werden.
- **Offizieller Weg bleibt möglich:** Das Plugin-Verzeichnis lässt sich weiterhin in einen
  Klon von `opnsense/plugins` kopieren und auf einer OPNsense mit `make package` bauen.
- **Signatur:** Signiert wird der Katalog (RSA 4096). Er enthält die Prüfsummen aller
  Pakete, veränderte Pakete lehnt die Firewall daher ab. Wer `SIGNING_KEY` auslesen oder
  Tags in Forgejo setzen kann, kann Code auf die Firewalls bringen. Schreibrechte
  entsprechend eng vergeben.
- **GitHub-Release:** Es enthält immer das vollständige Paketverzeichnis und wird erst
  freigeschaltet, wenn alle Dateien hochgeladen sind. Die Firewalls nutzen das jeweils
  neueste Release.

## Fehlersuche

| Meldung im Lauf | Ursache |
|---|---|
| `Tag … passt zu keinem Plugin` | Tag und `PLUGIN_VERSION` stimmen nicht überein |
| `Secret SIGNING_KEY fehlt` | Geheimnis in Forgejo nicht angelegt |
| `Schlüssel passt nicht zu …` | `SIGNING_KEY` und `keys/opnsense.pub` gehören nicht zusammen |
| `Tag … ist nicht … auf GitHub angekommen` | Push-Spiegel gestört oder GitHub-Token abgelaufen |
| `HTTP 401` beim Hochladen | `PACKAGE_TOKEN` oder `MIRROR_TOKEN` ungültig |
| `HTTP 403` beim Hochladen | Token darf dort nicht schreiben |
| `wird nicht unterstützt` | Plugin nutzt eine Funktion, die das Bauskript nicht kennt |
