# Architektur: os-certs-monitoring

[English](architecture.md) · **Deutsch**

Stand: 30.12.2026

**Inhalt:**
[Ziel](#ziel) ·
[Ausgangslage](#ausgangslage) ·
[Aufbau](#aufbau) ·
[Regeln](#regeln) ·
[Prüfstand](#prüfstand) ·
[Offene Punkte](#offene-punkte) ·
[Quellen](#quellen)

## Ziel

Das Plugin erweitert die OPNsense-API um einen **nur lesenden** Endpunkt mit den
Ablaufdaten aller Zertifikate und CAs aus *System → Trust*. Ein **eigenes Recht** gibt
nur diesen Endpunkt frei. Das Plugin ist an kein bestimmtes Monitoring gebunden: Jedes
System, das HTTPS und JSON beherrscht, kann die Daten abrufen. Das Icinga-Check-Plugin
entsteht in einem eigenen Repo.

Nicht Teil der ersten Version: Weboberfläche, Menüeintrag, eigene Einstellungen,
schreibende Aktionen und weitere Checks.

## Ausgangslage

- Der vorhandene Endpunkt `/api/trust/cert/search` liefert zwar `valid_to`, aber auch die
  **privaten Schlüssel im Klartext** (`prv`, `prv_payload`).
- Das zugehörige Recht „System: Trust: Certificates“ gilt für `api/trust/cert/*` und
  erlaubt damit auch Ändern und Löschen.
- Ein API-Key mit diesem Recht gehört deshalb nicht auf einen Monitoring-Server.

## Aufbau

```text
Monitoring (z. B. Icinga)
   │  HTTPS, API-Key des Benutzers "certs-monitoring"
   ▼
/api/certs_monitoring/certificates/list     ← Recht aus ACL.xml
   │  CertificatesController::listAction()
   ▼
OPNsense\Trust\Cert und OPNsense\Trust\Ca    ← Core-Modelle, nur gelesen
```

Aus `certs_monitoring` in der URL macht der Router den Namespace `CertsMonitoring`.

## Regeln

1. **Nur Positivliste:** Jedes Ausgabefeld wird einzeln benannt. Niemals `searchBase()`,
   `getNodes()` oder ganze Datensätze ausgeben, sonst gelangen die privaten Schlüssel in
   die Antwort.
2. **Nur lesen:** Controller erben von `ApiControllerBase`, nicht von
   `ApiMutableModelControllerBase`. Letztere ist für schreibende Zugriffe gedacht.
3. **Keine Bewertung im Plugin:** Schwellwerte und Filter gehören ins Monitoring.
4. **Recht ohne Platzhalter:** In `ACL.xml` steht der genaue Pfad, kein `*`. Ein weiterer
   Endpunkt bekommt ein eigenes Recht.
5. **Modelle vollständig laden:** `new Cert()` und `new Ca()` ohne `true` als Parameter
   aufrufen. Beim verzögerten Laden (`lazyload`) überspringt das Zertifikatsmodell das
   Auslesen, und `valid_to` sowie `in_use` bleiben leer.

## Prüfstand

Am 27.12.2026 auf einer frischen Test-VM mit OPNsense 26.7.11p3 (Community) geprüft. Die
Paketquellen (Forgejo-Registry, GitHub-Release) waren lokal nachgebildet.

| Prüfung | Ergebnis |
|---|---|
| Plugin in der Liste, Installation, Update und Entfernen über die Firmware-Funktionen | erfüllt |
| Recht erscheint sofort nach der Installation, keine Warnungen | erfüllt |
| Installation im strengen TLS-Modus der Business Edition | erfüllt |
| Download eines Releases vom echten GitHub im strengen TLS-Modus | erfüllt |
| signierter Katalog wird angenommen, fremder Schlüssel und verändertes Paket abgelehnt | erfüllt (OPNsense 26.7 mit pkg 2.8.4) |
| [Abnahmetests](abnahmetests.de.md) mit eingeschränktem Benutzer | erfüllt |
| defektes Zertifikat (`invalid`) | nur im lokalen Test mit dem Core-Quellcode, erfüllt |

Am 30.12.2026 mit den echten Releases von GitHub geprüft (0.1, wenn nicht anders angegeben):

| Prüfung | Ergebnis |
|---|---|
| Release: Signaturen, Fingerabdruck, Prüfsummen und Paketinhalt | erfüllt |
| Paketquelle eintragen und Installation auf der Business Edition 26.10.1p1, strenger TLS-Modus | erfüllt |
| Abruf über IPv6 (`200`), falsche Zugangsdaten (`401`), `POST` (`405`) | erfüllt |
| Trust-Endpunkte gesperrt (`403`), keine Schlüsselfelder in der Ausgabe | erfüllt |
| Zugriff von einer Adresse außerhalb der Quellnetze (`403`) | erfüllt |
| abgelaufene CA wird ausgegeben (`valid_to` in der Vergangenheit, `status` `ok`, ab 0.2 `readable`) | erfüllt |
| Update von 0.1 auf 0.2 über die Weboberfläche, strenger TLS-Modus | erfüllt |
| Antwort von 0.2: `api_version` 2, `status` `readable` | erfüllt |
| Anzahl, Ablaufdaten und `in_use` stimmen mit der Weboberfläche überein | erfüllt |
| `config.xml` nach den Abrufen unverändert | erfüllt |
| offene CSR | nicht geprüft, auf der Firewall nicht vorhanden |

## Offene Punkte

- [x] Geheimnisse und Variable in Forgejo einrichten, siehe
      [Paketbau](paketbau.de.md#einmalige-einrichtung).
- [x] Workflow auf dem Forgejo-Runner ausführen und erstes Release veröffentlichen.
- [x] Installation auf der Business Edition 26.10.1.
- [x] Abnahmetests auf der Business Edition 26.10.1 (außer offener CSR).
- [x] Version 0.2 veröffentlichen und das Update über die Weboberfläche prüfen.
- [ ] Nach größeren OPNsense-Updates die Abnahmetests wiederholen, da das Plugin interne
      Core-Klassen nutzt.

## Quellen

- [Beispiel-Plugin „Hello World“](https://github.com/opnsense/plugins/tree/master/devel/helloworld)
- [Anleitung zum Beispiel-Plugin](https://docs.opnsense.org/development/examples/helloworld.html)
- [OPNsense-API verwenden](https://docs.opnsense.org/development/how-tos/api.html)
- [Core: `CertController.php`](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/controllers/OPNsense/Trust/Api/CertController.php)
- [Core: `CertificatesField.php`](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/models/OPNsense/Trust/FieldTypes/CertificatesField.php)
- [Core: `ACL.php`](https://github.com/opnsense/core/blob/master/src/opnsense/mvc/app/models/OPNsense/Core/ACL.php)
