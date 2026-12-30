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

## Request

Show the status and the source address used (expected: `200`), replacing
`<opnsense-host>`:

```bash
curl -sS -o /dev/null -K opnsense.curlrc -w 'own IP: %{local_ip}\nstatus: %{http_code}\n' https://<opnsense-host>/api/certs_monitoring/certificates/list
```

With `403`, either the privilege or the group membership is missing, or the address shown
is not within the **Source Networks** of the group.

Retrieve the data, replacing `<opnsense-host>`:

```bash
curl -sS -K opnsense.curlrc https://<opnsense-host>/api/certs_monitoring/certificates/list | jq .
```

## Counter-check

The keys must not be accessible (expected: `403` twice). Replace `<opnsense-host>`:

```bash
curl -sS -o /dev/null -w '%{http_code}\n' -K opnsense.curlrc https://<opnsense-host>/api/trust/cert/search
curl -sS -o /dev/null -w '%{http_code}\n' -K opnsense.curlrc https://<opnsense-host>/api/trust/ca/search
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
