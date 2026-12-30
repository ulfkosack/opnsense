# API-Vertrag: os-certs-monitoring

[English](api-contract.md) · **Deutsch**

Stand: 30.12.2026, `api_version` 2

**Inhalt:**
[Anfrage](#anfrage) ·
[Antwort](#antwort) ·
[Felder](#felder) ·
[Statuswerte](#statuswerte) ·
[Fehler](#fehler) ·
[Änderungen](#änderungen)

Verbindlich für alle Programme, die den Endpunkt abfragen, z. B. das Icinga-Check-Plugin
(eigenes Repo).

## Anfrage

`GET /api/certs_monitoring/certificates/list`, Anmeldung per HTTP Basic Auth (API-Key
als Benutzer, Secret als Passwort).

**Der Pfad muss exakt stimmen.** Die Rechteprüfung vergleicht die vollständige
Anfrage-URL. Ein angehängter Schrägstrich oder Parameter (`?x=1`) führt zu `403`.

## Antwort

```json
{
  "api_version": 2,
  "items": [
    {
      "type": "cert",
      "uuid": "6f0c1a52-0000-0000-0000-000000000001",
      "descr": "VPN Server",
      "commonname": "vpn.example.com",
      "valid_from": 1767225600,
      "valid_to": 1798761600,
      "in_use": true,
      "status": "readable"
    }
  ]
}
```

## Felder

| Feld | Typ | Bedeutung |
|---|---|---|
| `type` | String | `cert` oder `ca` |
| `uuid` | String | eindeutige Kennung; `descr` kann mehrfach vorkommen |
| `descr` | String | Beschreibung aus der Weboberfläche |
| `commonname` | String | Common Name, kann leer sein |
| `valid_from`, `valid_to` | Integer oder `null` | Unix-Zeit in Sekunden |
| `in_use` | Boolean | wird laut OPNsense verwendet; bei `ca` aus dem Referenzzähler `refcount` |
| `status` | String | `readable`, `csr` oder `invalid` |

**Nicht nach `in_use` filtern:** Zertifikate, die nur einem Benutzer gehören, z. B. für
VPN-Clients, zeigt die Weboberfläche mit einem Personensymbol an. Hier haben sie
`in_use` = `false`.

## Statuswerte

| `status` | Bedeutung | Empfehlung für das Monitoring |
|---|---|---|
| `readable` | Zertifikat lesbar, **auch wenn abgelaufen** | `valid_to` bewerten |
| `csr` | offene Zertifikatsanforderung, kein Ablaufdatum | ignorieren |
| `invalid` | kein lesbares Zertifikat | als unbekannt melden, damit der Eintrag nicht unbemerkt aus der Überwachung fällt |

Abgelaufene Zertifikate bleiben in der Liste.

## Fehler

| HTTP-Status | Ursache |
|---|---|
| `302` | keine Anmeldung mitgeschickt, Weiterleitung zur Anmeldeseite |
| `401` | API-Key oder Secret falsch, Benutzer gesperrt oder abgelaufen |
| `403` | Recht fehlt, Quellnetz nicht erlaubt oder Pfad weicht ab |
| `405` | andere Methode als `GET` |

## Änderungen

Inkompatible Änderungen erhöhen `api_version`. Abfragende Programme sollen eine
unbekannte Version als Fehler melden.

| `api_version` | Plugin | Änderung |
|---|---|---|
| 1 | 0.1 | erste Fassung |
| 2 | 0.2 | Statuswert `ok` heißt jetzt `readable`, weil er nichts über die Gültigkeit sagt |
