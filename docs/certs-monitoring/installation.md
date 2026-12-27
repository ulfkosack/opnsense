# Installation: os-certs-monitoring

Stand: 27.12.2026

**Inhalt:**
[Voraussetzungen](#voraussetzungen) ·
[Paketquelle einrichten](#paketquelle-einrichten) ·
[Plugin installieren](#plugin-installieren) ·
[Rechte und API-Key](#rechte-und-api-key) ·
[Entfernen](#entfernen) ·
[Entwicklung: Dateien kopieren](#entwicklung-dateien-kopieren)

## Voraussetzungen

| Edition | Version | Stand |
|---|---|---|
| Community | 26.7.11 | getestet |
| Business | 26.10.1 (beruht auf Community 26.7.10) | strenger TLS-Modus getestet, die Edition selbst noch nicht |

- Die Firewall erreicht `github.com` und `*.githubusercontent.com` per HTTPS (TCP 443).
- Die Firewall selbst ist aktuell. OPNsense installiert Plugins nur, wenn kein Update des
  Grundsystems aussteht.

## Paketquelle einrichten

Einmalig je Firewall. Danach laufen Installation und Updates über die Weboberfläche. Für
die Einrichtung gibt es keine Maske, nur die Konsole oder SSH.

**1. Signaturschlüssel hinterlegen:** Die Firewall nimmt nur Pakete an, deren Katalog mit
diesem Schlüssel signiert ist. Der Fingerabdruck ist die SHA256-Summe von
`keys/opnsense.pub`:

```sh
mkdir -p /usr/local/etc/pkg/fingerprints/EDVNet/trusted
cat > /usr/local/etc/pkg/fingerprints/EDVNet/trusted/opnsense << 'EOF'
function: "sha256"
fingerprint: "955e63ee5493fc6b86dd00ca8a17941a1945aec320302bc12e426379a65838c4"
EOF
```

**2. Quelle eintragen:**

```sh
cat > /usr/local/etc/pkg/repos/EDVNet.conf << 'EOF'
EDVNet: {
  url: "https://github.com/ulfkosack/opnsense/releases/latest/download",
  signature_type: "fingerprints",
  fingerprints: "/usr/local/etc/pkg/fingerprints/EDVNet",
  priority: 5,
  enabled: yes
}
EOF
```

Der Dateiname muss dem Namen in der ersten Zeile entsprechen. Durch die niedrigere
Priorität haben Pakete von OPNsense Vorrang.

**3. Quelle prüfen:**

```sh
pkg update -f -r EDVNet
```

`No trusted public keys found` bedeutet, dass der Fingerabdruck nicht passt.

Beide Dateien sind nicht Teil der Konfigurationssicherung. Nach einer Neuinstallation der
Firewall müssen sie neu angelegt werden.

## Plugin installieren

1. *System → Firmware → Plugins* öffnen und die Anzeige der Community-Plugins einschalten.
   Plugins aus fremden Quellen stuft OPNsense immer so ein.
2. Bei `os-certs-monitoring` auf **+** klicken.

Neue Versionen erscheinen unter *System → Firmware → Updates* zusammen mit den übrigen
Updates.

Zu beachten:

- **Gestörte Paketquelle blockiert auch OPNsense-Updates.** Ist GitHub nicht erreichbar
  oder die Signatur ungültig, meldet OPNsense `Error updating repositories!` und bricht
  Paketupdates ab. Dann in `EDVNet.conf` vorübergehend `enabled: no` setzen. Das
  installierte Plugin läuft weiter.
- **„Neu installieren“ funktioniert nicht**, weil OPNsense dafür nur in der eigenen Quelle
  sucht. Stattdessen auf der Konsole:

```sh
pkg install -f os-certs-monitoring
```

## Rechte und API-Key

In der Weboberfläche unter *System → Access*:

1. Gruppe `certs-monitoring` anlegen und nur das Recht
   **„Monitoring: Certificates (read-only)“** zuweisen.
2. In der Gruppe die erlaubten Quellnetze auf die IP des Monitoring-Servers begrenzen (im
   Quellcode `source_networks`, vorhanden ab 25.7).
3. Benutzer `certs-monitoring` anlegen und nur dieser Gruppe zuordnen. Das Recht **nicht**
   zusätzlich direkt am Benutzer vergeben, denn dort gilt die Netzbegrenzung nicht.
4. Für den Benutzer einen API-Key erzeugen. Key und Secret nicht ins Git legen.

Weiter mit den [Abnahmetests](abnahmetests.md).

## Entfernen

In der Weboberfläche unter *System → Firmware → Plugins* das Plugin löschen. Benutzer,
API-Key und Gruppe ebenfalls löschen, wenn sie nicht mehr gebraucht werden.

Paketquelle entfernen:

```sh
rm /usr/local/etc/pkg/repos/EDVNet.conf
rm -r /usr/local/etc/pkg/fingerprints/EDVNet
```

## Entwicklung: Dateien kopieren

Nur für Änderungen am Code auf einer Test-Firewall, nicht zusätzlich zum Paket. Vorher
einen Snapshot anlegen. Auf dem Arbeitsplatz im Hauptverzeichnis dieses Repos,
`<opnsense-host>` anpassen (setzt SSH-Zugang als `root` voraus):

```bash
tar -C sysutils/certs-monitoring/src --owner=0 --group=0 --mode='u=rwX,go=rX' -cf - opnsense | ssh root@<opnsense-host> 'tar -C /usr/local -xpf -'
```

`--mode` ist wichtig: Das Archiv enthält auch bestehende Ordner wie
`/usr/local/opnsense`. Ohne diese Angabe bekämen sie die Rechte vom Arbeitsplatz.

Danach auf der OPNsense die Syntax prüfen und den Rechte-Cache löschen:

```sh
php -l /usr/local/opnsense/mvc/app/controllers/OPNsense/CertsMonitoring/Api/CertificatesController.php
rm -f /var/lib/php/tmp/opnsense_acl_cache.json
```

Kopierte Dateien wieder entfernen:

```sh
rm -r /usr/local/opnsense/mvc/app/controllers/OPNsense/CertsMonitoring
rm -r /usr/local/opnsense/mvc/app/models/OPNsense/CertsMonitoring
rm -f /var/lib/php/tmp/opnsense_acl_cache.json
```
