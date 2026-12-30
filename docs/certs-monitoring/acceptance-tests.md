# Acceptance tests: os-certs-monitoring

**English** · [Deutsch](abnahmetests.de.md)

Last updated: 2026-12-30

**Contents:**
[Credentials](#credentials) ·
[Request](#request) ·
[Counter-check](#counter-check) ·
[Checklist](#checklist)

Run these tests after the [installation](installation.md), on both the Community and the
Business Edition, and after major OPNsense updates.

## Credentials

On the monitoring server, create an empty file that only your own user can read, so that
the credentials do not show up in the process list:

```bash
install -m 600 /dev/null opnsense.curlrc
```

Add this line with an editor, replacing `<key>` and `<secret>`:

```text
user = "<key>:<secret>"
```

Both values are in the file downloaded when the API key was created. Use everything after
the first equals sign, including characters such as `/` and `+`. Example with made-up
values:

```text
key=/AbCdEf123/GhIjKl+456
secret=E+D/MnOpQr789/StUvWx/
```

This becomes:

```text
user = "/AbCdEf123/GhIjKl+456:E+D/MnOpQr789/StUvWx/"
```

## Request

All example outputs in this document contain made-up values (`example.com`, `192.0.2.0/24`).

Set the address of the firewall in the terminal, replacing `<opnsense-host>`. The following
commands use it in the same terminal:

```bash
HOST='<opnsense-host>'
```

**Show the status and the source address used:**

```bash
LIST="https://$HOST/api/certs_monitoring/certificates/list"
curl -sS -o /dev/null -K opnsense.curlrc -w 'own IP: %{local_ip}\nstatus: %{http_code}\n' "$LIST"
```

Example output:

```text
own IP: 192.0.2.10
status: 200
```

With `403`, either the privilege or the group membership is missing, or the address shown
is not within the **Source Networks** of the group.

**Retrieve the data:**

```bash
curl -sS -K opnsense.curlrc "$LIST" | jq .
```

Example output with a pending CSR and an expired CA (last entry):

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

**Expiry dates in readable form**, for comparison with the web interface:

```bash
curl -sS -K opnsense.curlrc "$LIST" | jq -r '.items[] | [.type, (.valid_to | if . then todate else "-" end), .descr] | @tsv'
```

Example output. The times are in UTC, whereas the web interface shows the time zone of the
firewall:

```text
cert    2028-09-01T08:00:00Z    Web GUI 2026
cert    2027-03-01T09:00:00Z    VPN Client
cert    -       Pending CSR
ca      2040-01-01T00:00:00Z    Example Root CA
ca      2025-08-14T12:00:00Z    Old Root CA
```

## Counter-check

The keys must not be accessible, and wrong requests must be rejected. Run this in the same
terminal:

```bash
code() { curl -sS -o /dev/null -w '%{http_code}\n' "$@"; }
echo -n "Certificates (403): ";      code -K opnsense.curlrc "https://$HOST/api/trust/cert/search"
echo -n "CAs (403): ";               code -K opnsense.curlrc "https://$HOST/api/trust/ca/search"
echo -n "POST (405): ";              code -K opnsense.curlrc -X POST -d '' "$LIST"
echo -n "Wrong credentials (401): "; code -u wrong:wrong "$LIST"
echo -n "Key fields (0): ";          curl -sS -K opnsense.curlrc "$LIST" | grep -cE 'PRIVATE KEY|"(prv|prv_payload|crt|csr_payload)"'
```

Expected output, the expected value is shown in brackets:

```text
Certificates (403): 403
CAs (403): 403
POST (405): 405
Wrong credentials (401): 401
Key fields (0): 0
```

The complete response to a rejected request, for example from an address outside the source
networks:

```json
{
  "status": 403,
  "message": "Forbidden"
}
```

**Configuration unchanged:** In the shell of the firewall, show the last change and search
for changes made by the monitoring user:

```sh
grep -A 4 '<revision>' /conf/config.xml
grep -l '<username>certs-monitoring' /conf/config.xml /conf/backup/*.xml
```

Example output. The last change comes from an administrator, and the second command prints
nothing:

```text
  <revision>
    <username>admin@192.0.2.20</username>
    <description>group "certs-monitoring" changed</description>
    <time>1788250000.12</time>
  </revision>
```

## Checklist

- [ ] The number of entries matches *Trust → Certificates* and *Authorities*
- [ ] The expiry dates match the web interface
- [ ] Every entry has exactly the eight fields from the [API contract](api-contract.md)
- [ ] The response contains neither `PRIVATE KEY` nor `prv`, `prv_payload`, `crt` or `csr_payload`
- [ ] `/api/trust/cert/search` and `/api/trust/ca/search` return `403`
- [ ] A wrong secret returns `401`
- [ ] Access from an IP other than the monitoring server returns `403`
- [ ] `POST` to the endpoint returns `405`
- [ ] An expired certificate and a pending CSR are represented correctly
- [ ] `/conf/config.xml` is unchanged after the requests
