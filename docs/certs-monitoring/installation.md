# Installation: os-certs-monitoring

**English** · [Deutsch](installation.de.md)

Last updated: 2026-12-30

**Contents:**
[Requirements](#requirements) ·
[Setting up the package repository](#setting-up-the-package-repository) ·
[Installing the plugin](#installing-the-plugin) ·
[Privileges and API key](#privileges-and-api-key) ·
[Removal](#removal) ·
[Development: copying files](#development-copying-files)

## Requirements

| Edition | Version | Status |
|---|---|---|
| Community | 26.7.11 | tested |
| Business | 26.10.1 (based on Community 26.7.10) | tested on 26.10.1p1, see [test status](architecture.md#test-status) |

- The firewall can reach `github.com` and `*.githubusercontent.com` via HTTPS (TCP 443).
- The firewall itself is up to date. OPNsense only installs plugins if no update of the
  base system is pending.

## Setting up the package repository

Once per firewall. After that, installation and updates are done in the web interface.
There is no form for this setup, only the console or SSH.

**1. Store the signing key:** The firewall only accepts packages whose catalogue is signed
with this key. The fingerprint is the SHA256 checksum of `keys/opnsense.pub`:

```sh
mkdir -p /usr/local/etc/pkg/fingerprints/EDVNet/trusted
cat > /usr/local/etc/pkg/fingerprints/EDVNet/trusted/opnsense << 'EOF'
function: "sha256"
fingerprint: "955e63ee5493fc6b86dd00ca8a17941a1945aec320302bc12e426379a65838c4"
EOF
```

**2. Add the repository:**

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

The file name must match the name in the first line. Because of the lower priority,
packages from OPNsense take precedence.

**3. Check the repository:**

```sh
pkg update -f -r EDVNet
```

Example output:

```text
Updating EDVNet repository catalogue...
Fetching meta.conf: 100%     167 B   0.2 kB/s    00:01
Fetching data: 100%    1992 B   2.0 kB/s    00:01
Processing entries: 100%
EDVNet repository update completed. 1 packages processed.
EDVNet is up to date.
```

`No trusted public keys found` means that the fingerprint does not match.

Neither file is part of the configuration backup. After reinstalling the firewall, they
have to be created again.

## Installing the plugin

1. Open *System → Firmware → Plugins* and enable the display of community plugins.
   OPNsense always classifies plugins from third-party repositories this way.
2. Click **+** next to `os-certs-monitoring`.

Example output (shortened), `***DONE***` at the end indicates completion:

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

New versions appear under *System → Firmware → Updates* together with the other updates.
Example output of an update (shortened):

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

Please note:

- **A broken package repository also blocks OPNsense updates.** If GitHub is unreachable
  or the signature is invalid, OPNsense reports `Error updating repositories!` and aborts
  package updates. In that case, temporarily set `enabled: no` in `EDVNet.conf`. The
  installed plugin keeps working.
- **“Reinstall” does not work**, because OPNsense only searches its own repository for
  this. Use the console instead:

```sh
pkg install -f os-certs-monitoring
```

## Privileges and API key

In the web interface under *System → Access*:

1. Create the group `certs-monitoring` and assign only the privilege
   **“Monitoring: Certificates (read-only)”**.
2. In the group, enter the IP of the monitoring server under **Source Networks**, for a
   single server with `/32` (IPv4) or `/128` (IPv6). The field is available from 25.7 on.

   ![Group certs-monitoring with privilege and source networks](bilder/gruppe-certs-monitoring.png)

   **The networks in the image are only examples:** `192.0.2.0/24` and `2001:db8::/32` are
   reserved for documentation (RFC 5737 and RFC 3849) and must be replaced with your own
   addresses. Otherwise the monitoring server is rejected with `403`.

   If both the server and the firewall have IPv6, requests usually use it. In that case,
   enter both addresses of the server. The status query under
   [Request](acceptance-tests.md#request) shows which address it uses.
3. Create the user `certs-monitoring` and assign it only to this group under **Group
   membership**. Leave **Privileges** empty: the network restriction of the group does not
   apply to privileges assigned directly to the user. Leave the login shell at “Default”,
   so that the user has no shell access.

   ![User certs-monitoring with group, without privileges of its own](bilder/benutzer-certs-monitoring.png)

   The user does not need a password for the requests, it only authenticates with the API
   key. Instead of setting one yourself, you can tick **Scrambled Password**: OPNsense then
   sets a random password that nobody knows.
4. Create the API key: in the user list, in the row of `certs-monitoring`, click the
   **second button from the left** (ticket symbol, “Create and download API key for this
   user”) and confirm the prompt.

   ![Buttons in the user row, the second from the left creates the API key](bilder/api-key-button.png)

   The browser downloads a file `<hostname>_certs-monitoring_apikey.txt` containing `key=`
   and `secret=`. **The secret is only shown this one time.** Store both values safely, for
   example in a password manager, then delete the file and do not add it to Git. If the
   secret is lost, delete the key on the *ApiKeys* tab and create a new one.

Continue with the [acceptance tests](acceptance-tests.md).

## Removal

Delete the plugin in the web interface under *System → Firmware → Plugins*. Also delete the
user, API key and group if they are no longer needed.

Remove the package repository:

```sh
rm /usr/local/etc/pkg/repos/EDVNet.conf
rm -r /usr/local/etc/pkg/fingerprints/EDVNet
```

## Development: copying files

Only for code changes on a test firewall, not in addition to the package. Create a snapshot
first. Run this on your workstation in the root directory of this repository, replacing
`<opnsense-host>` (requires SSH access as `root`):

```bash
tar -C sysutils/certs-monitoring/src --owner=0 --group=0 --mode='u=rwX,go=rX' -cf - opnsense | ssh root@<opnsense-host> 'tar -C /usr/local -xpf -'
```

`--mode` is important: the archive also contains existing directories such as
`/usr/local/opnsense`. Without this option, they would get the permissions from the
workstation.

Then check the syntax on the OPNsense and delete the privilege cache:

```sh
php -l /usr/local/opnsense/mvc/app/controllers/OPNsense/CertsMonitoring/Api/CertificatesController.php
rm -f /var/lib/php/tmp/opnsense_acl_cache.json
```

Remove the copied files again:

```sh
rm -r /usr/local/opnsense/mvc/app/controllers/OPNsense/CertsMonitoring
rm -r /usr/local/opnsense/mvc/app/models/OPNsense/CertsMonitoring
rm -f /var/lib/php/tmp/opnsense_acl_cache.json
```
