# Abnahmetests: os-certs-monitoring

[English](acceptance-tests.md) · **Deutsch**

Stand: 30.12.2026

**Inhalt:**
[Zugangsdaten](#zugangsdaten) ·
[Abruf](#abruf) ·
[Gegenprobe](#gegenprobe) ·
[Checkliste](#checkliste)

Nach der [Installation](installation.de.md), jeweils auf Community und Business Edition, und nach größeren OPNsense-Updates durchführen.

## Zugangsdaten

Auf dem Monitoring-Server eine leere Datei nur für den eigenen Benutzer anlegen, damit die
Zugangsdaten nicht in der Prozessliste stehen:

```bash
install -m 600 /dev/null opnsense.curlrc
```

Mit einem Editor diese Zeile eintragen, `<key>` und `<secret>` anpassen:

```text
user = "<key>:<secret>"
```

Beide Werte stehen in der Datei, die beim Erzeugen des API-Keys heruntergeladen wurde.
Jeweils alles nach dem ersten Gleichheitszeichen übernehmen, auch Zeichen wie `/` und `+`.
Beispiel mit erfundenen Werten:

```text
key=/AbCdEf123/GhIjKl+456
secret=E+D/MnOpQr789/StUvWx/
```

Daraus wird:

```text
user = "/AbCdEf123/GhIjKl+456:E+D/MnOpQr789/StUvWx/"
```

## Abruf

Alle Beispielausgaben in diesem Dokument enthalten erfundene Werte (`example.com`,
`192.0.2.0/24`).

Adresse der Firewall im Terminal setzen, `<opnsense-host>` anpassen. Die folgenden Befehle
verwenden sie im selben Terminal:

```bash
HOST='<opnsense-host>'
```

**Status und verwendete Quelladresse anzeigen:**

```bash
LISTE="https://$HOST/api/certs_monitoring/certificates/list"
curl -sS -o /dev/null -K opnsense.curlrc -w 'eigene IP: %{local_ip}\nStatus:    %{http_code}\n' "$LISTE"
```

Beispielausgabe:

```text
eigene IP: 192.0.2.10
Status:    200
```

Bei `403` fehlt das Recht, die Mitgliedschaft in der Gruppe, oder die angezeigte Adresse
liegt nicht in den **Source Networks** der Gruppe.

**Daten abrufen:**

```bash
curl -sS -K opnsense.curlrc "$LISTE" | jq .
```

Beispielausgabe mit offener CSR und abgelaufener CA (letzter Eintrag):

```json
{
  "api_version": 2,
  "items": [
    {
      "type": "cert",
      "uuid": "6f0c1a52-0000-4000-8000-000000000001",
      "descr": "Web GUI 2026",
      "commonname": "opnsense.example.com",
      "valid_from": 1788249600,
      "valid_to": 1851408000,
      "in_use": true,
      "status": "readable"
    },
    {
      "type": "cert",
      "uuid": "6f0c1a52-0000-4000-8000-000000000002",
      "descr": "VPN Client",
      "commonname": "client01",
      "valid_from": 1740819600,
      "valid_to": 1803891600,
      "in_use": false,
      "status": "readable"
    },
    {
      "type": "cert",
      "uuid": "6f0c1a52-0000-4000-8000-000000000003",
      "descr": "Pending CSR",
      "commonname": "csr.example.com",
      "valid_from": null,
      "valid_to": null,
      "in_use": false,
      "status": "csr"
    },
    {
      "type": "ca",
      "uuid": "6f0c1a52-0000-4000-8000-000000000004",
      "descr": "Example Root CA",
      "commonname": "Example Root CA",
      "valid_from": 1577836800,
      "valid_to": 2208988800,
      "in_use": true,
      "status": "readable"
    },
    {
      "type": "ca",
      "uuid": "6f0c1a52-0000-4000-8000-000000000005",
      "descr": "Old Root CA",
      "commonname": "Old Root CA",
      "valid_from": 1597492800,
      "valid_to": 1755172800,
      "in_use": false,
      "status": "readable"
    }
  ]
}
```

**Ablaufdaten in lesbarer Form**, zum Vergleich mit der Weboberfläche:

```bash
curl -sS -K opnsense.curlrc "$LISTE" | jq -r '.items[] | [.type, (.valid_to | if . then todate else "-" end), .descr] | @tsv'
```

Beispielausgabe. Die Zeiten sind in UTC, die Weboberfläche zeigt dagegen die Zeitzone der
Firewall:

```text
cert    2028-09-01T08:00:00Z    Web GUI 2026
cert    2027-03-01T09:00:00Z    VPN Client
cert    -       Pending CSR
ca      2040-01-01T00:00:00Z    Example Root CA
ca      2025-08-14T12:00:00Z    Old Root CA
```

## Gegenprobe

Die Schlüssel dürfen nicht erreichbar sein, und falsche Anfragen müssen abgewiesen werden.
Im selben Terminal ausführen:

```bash
code() { curl -sS -o /dev/null -w '%{http_code}\n' "$@"; }
echo -n "Zertifikate (403): ";       code -K opnsense.curlrc "https://$HOST/api/trust/cert/search"
echo -n "CAs (403): ";               code -K opnsense.curlrc "https://$HOST/api/trust/ca/search"
echo -n "POST (405): ";              code -K opnsense.curlrc -X POST -d '' "$LISTE"
echo -n "Falscher Zugang (401): ";   code -u falsch:falsch "$LISTE"
echo -n "Schlüsselfelder (0): ";     curl -sS -K opnsense.curlrc "$LISTE" | grep -cE 'PRIVATE KEY|"(prv|prv_payload|crt|csr_payload)"'
```

Erwartete Ausgabe, in Klammern steht jeweils der Sollwert:

```text
Zertifikate (403): 403
CAs (403): 403
POST (405): 405
Falscher Zugang (401): 401
Schlüsselfelder (0): 0
```

Vollständige Antwort auf eine abgewiesene Anfrage, zum Beispiel von einer Adresse außerhalb
der Quellnetze:

```json
{
  "status": 403,
  "message": "Forbidden"
}
```

**Konfiguration unverändert:** In der Shell der Firewall die letzte Änderung anzeigen und
nach Änderungen des Monitoring-Benutzers suchen:

```sh
grep -A 4 '<revision>' /conf/config.xml
grep -l '<username>certs-monitoring' /conf/config.xml /conf/backup/*.xml
```

Beispielausgabe. Die letzte Änderung stammt von einem Administrator, der zweite Befehl gibt
nichts aus:

```text
  <revision>
    <username>admin@192.0.2.20</username>
    <description>group "certs-monitoring" changed</description>
    <time>1788250000.12</time>
  </revision>
```

## Checkliste

- [ ] Anzahl der Einträge stimmt mit *Trust → Certificates* und *Authorities* überein
- [ ] Ablaufdaten stimmen mit der Weboberfläche überein
- [ ] Jeder Eintrag hat genau die acht Felder aus dem [API-Vertrag](api-vertrag.de.md)
- [ ] Antwort enthält weder `PRIVATE KEY` noch `prv`, `prv_payload`, `crt` oder `csr_payload`
- [ ] `/api/trust/cert/search` und `/api/trust/ca/search` liefern `403`
- [ ] Falsches Secret liefert `401`
- [ ] Zugriff von einer anderen IP als dem Monitoring-Server liefert `403`
- [ ] `POST` auf den Endpunkt liefert `405`
- [ ] Abgelaufenes Zertifikat und offene CSR werden richtig dargestellt
- [ ] `/conf/config.xml` ist nach den Abrufen unverändert
