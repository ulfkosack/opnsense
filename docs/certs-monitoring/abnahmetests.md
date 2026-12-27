# Abnahmetests: os-certs-monitoring

Stand: 27.12.2026

**Inhalt:**
[Zugangsdaten](#zugangsdaten) ·
[Abruf](#abruf) ·
[Gegenprobe](#gegenprobe) ·
[Checkliste](#checkliste)

Nach der [Installation](installation.md), jeweils auf Community und Business Edition, und nach größeren OPNsense-Updates durchführen.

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

## Abruf

`<opnsense-host>` anpassen:

```bash
curl -sS -K opnsense.curlrc https://<opnsense-host>/api/certs_monitoring/certificates/list | jq .
```

## Gegenprobe

Die Schlüssel dürfen nicht erreichbar sein (erwartet: zweimal `403`). `<opnsense-host>`
anpassen:

```bash
curl -sS -o /dev/null -w '%{http_code}\n' -K opnsense.curlrc https://<opnsense-host>/api/trust/cert/search
curl -sS -o /dev/null -w '%{http_code}\n' -K opnsense.curlrc https://<opnsense-host>/api/trust/ca/search
```

## Checkliste

- [ ] Anzahl der Einträge stimmt mit *Trust → Certificates* und *Authorities* überein
- [ ] Ablaufdaten stimmen mit der Weboberfläche überein
- [ ] Jeder Eintrag hat genau die acht Felder aus dem [API-Vertrag](api-vertrag.md)
- [ ] Antwort enthält weder `PRIVATE KEY` noch `prv`, `prv_payload`, `crt` oder `csr_payload`
- [ ] `/api/trust/cert/search` und `/api/trust/ca/search` liefern `403`
- [ ] Falsches Secret liefert `401`
- [ ] Zugriff von einer anderen IP als dem Monitoring-Server liefert `403`
- [ ] `POST` auf den Endpunkt liefert `405`
- [ ] Abgelaufenes Zertifikat und offene CSR werden richtig dargestellt
- [ ] `/conf/config.xml` ist nach den Abrufen unverändert
