# API contract: os-certs-monitoring

**English** · [Deutsch](api-vertrag.de.md)

Last updated: 2026-12-30, `api_version` 2

**Contents:**
[Request](#request) ·
[Response](#response) ·
[Fields](#fields) ·
[Status values](#status-values) ·
[Errors](#errors) ·
[Changes](#changes)

Binding for all programs that query the endpoint, such as the Icinga check plugin
(separate repository).

## Request

`GET /api/certs_monitoring/certificates/list`, authenticated via HTTP Basic Auth (API key
as the user name, secret as the password).

**The path must match exactly.** The privilege check compares the complete request URL. A
trailing slash or a parameter (`?x=1`) results in `403`.

## Response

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

## Fields

| Field | Type | Meaning |
|---|---|---|
| `type` | String | `cert` or `ca` |
| `uuid` | String | unique identifier; `descr` can occur more than once |
| `descr` | String | description from the web interface |
| `commonname` | String | common name, can be empty |
| `valid_from`, `valid_to` | Integer or `null` | Unix time in seconds |
| `in_use` | Boolean | in use according to OPNsense; for `ca` derived from the reference counter `refcount` |
| `status` | String | `readable`, `csr` or `invalid` |

**Do not filter by `in_use`:** Certificates that only belong to a user, such as VPN client
certificates, are marked with a person symbol in the web interface and have
`in_use` = `false` here.

## Status values

| `status` | Meaning | Recommendation for monitoring |
|---|---|---|
| `readable` | certificate is readable, **even if expired** | evaluate `valid_to` |
| `csr` | pending certificate signing request, no expiry date | ignore |
| `invalid` | not a readable certificate | report as unknown, so that the entry does not silently drop out of monitoring |

Expired certificates remain in the list.

## Errors

| HTTP status | Cause |
|---|---|
| `302` | no credentials sent, redirect to the login page |
| `401` | wrong API key or secret, user disabled or expired |
| `403` | privilege missing, source network not allowed or path differs |
| `405` | method other than `GET` |

## Changes

Incompatible changes increase `api_version`. Clients should report an unknown version as
an error.

| `api_version` | Plugin | Change |
|---|---|---|
| 1 | 0.1 | initial version |
| 2 | 0.2 | status value `ok` renamed to `readable`, because it says nothing about validity |
