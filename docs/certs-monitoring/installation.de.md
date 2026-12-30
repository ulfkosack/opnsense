# Installation: os-certs-monitoring

[English](installation.md) · **Deutsch**

Stand: 30.12.2026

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
| Business | 26.10.1 (beruht auf Community 26.7.10) | auf 26.10.1p1 getestet, siehe [Prüfstand](architektur.de.md#prüfstand) |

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

Beispielausgabe:

```text
Updating EDVNet repository catalogue...
Fetching meta.conf: 100%     167 B   0.2 kB/s    00:01
Fetching data: 100%    1992 B   2.0 kB/s    00:01
Processing entries: 100%
EDVNet repository update completed. 1 packages processed.
EDVNet is up to date.
```

`No trusted public keys found` bedeutet, dass der Fingerabdruck nicht passt.

Beide Dateien sind nicht Teil der Konfigurationssicherung. Nach einer Neuinstallation der
Firewall müssen sie neu angelegt werden.

## Plugin installieren

1. *System → Firmware → Plugins* öffnen und die Anzeige der Community-Plugins einschalten.
   Plugins aus fremden Quellen stuft OPNsense immer so ein.
2. Bei `os-certs-monitoring` auf **+** klicken.

Beispielausgabe (gekürzt), `***DONE***` am Ende zeigt den Abschluss an:

```text
***GOT REQUEST TO INSTALL***
...
New packages to be INSTALLED:
        os-certs-monitoring: 0.2 [EDVNet]
...
[1/1] Installing os-certs-monitoring-0.2...
[1/1] Extracting os-certs-monitoring-0.2: ... done
Reloading plugin configuration
...
***DONE***
```

Neue Versionen erscheinen unter *System → Firmware → Updates* zusammen mit den übrigen
Updates. Beispielausgabe eines Updates (gekürzt):

```text
***GOT REQUEST TO UPDATE***
...
Installed packages to be UPGRADED:
        os-certs-monitoring: 0.1 -> 0.2 [EDVNet]
...
[1/1] Upgrading os-certs-monitoring from 0.1 to 0.2...
[1/1] Extracting os-certs-monitoring-0.2: ... done
Reloading plugin configuration
...
***DONE***
```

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
2. In der Gruppe unter **Source Networks** die IP des Monitoring-Servers eintragen, für
   einen einzelnen Server mit `/32` (IPv4) bzw. `/128` (IPv6). Das Feld gibt es ab 25.7.

   ![Gruppe certs-monitoring mit Recht und Quellnetzen](bilder/gruppe-certs-monitoring.png)

   **Die Netze im Bild sind nur Beispiele:** `192.0.2.0/24` und `2001:db8::/32` sind für
   Dokumentation reserviert (RFC 5737 und RFC 3849) und müssen durch die eigenen Adressen
   ersetzt werden. Sonst wird der Monitoring-Server mit `403` abgewiesen.

   Haben Server und Firewall IPv6, läuft der Abruf meist darüber. Dann beide Adressen des
   Servers eintragen. Mit welcher Adresse er zugreift, zeigt die Statusabfrage unter
   [Abruf](abnahmetests.de.md#abruf).
3. Benutzer `certs-monitoring` anlegen und unter **Group membership** nur dieser Gruppe
   zuordnen. **Privileges** bleibt leer: Für Rechte direkt am Benutzer gilt die
   Netzbegrenzung der Gruppe nicht. Die Login-Shell auf „Default“ lassen, dann hat der
   Benutzer keinen Shell-Zugang.

   ![Benutzer certs-monitoring mit Gruppe, ohne eigene Rechte](bilder/benutzer-certs-monitoring.png)

   Ein Passwort braucht der Benutzer für den Abruf nicht, er meldet sich nur mit dem
   API-Key an. Statt ein eigenes zu vergeben, kann **Scrambled Password** angehakt werden:
   OPNsense setzt dann ein zufälliges Passwort, das niemand kennt.
4. API-Key erzeugen: In der Benutzerliste in der Zeile von `certs-monitoring` auf den
   **zweiten Button von links** klicken (Ticket-Symbol, „Create and download API key for
   this user“) und die Rückfrage bestätigen.

   ![Buttons in der Benutzerzeile, der zweite von links erzeugt den API-Key](bilder/api-key-button.png)

   Der Browser lädt eine Datei `<hostname>_certs-monitoring_apikey.txt` mit `key=` und
   `secret=` herunter. **Das Secret wird nur dieses eine Mal ausgegeben.** Beide Werte
   sicher ablegen, zum Beispiel im Passwortmanager, danach die Datei löschen und nicht ins
   Git legen. Ist das Secret verloren, den Key im Reiter *ApiKeys* löschen und einen neuen
   erzeugen.

Weiter mit den [Abnahmetests](abnahmetests.de.md).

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
