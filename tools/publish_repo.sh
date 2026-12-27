#!/bin/sh
# Lädt das gebaute pkg-Repository in die Generic Package Registry von Forgejo.
#
# Umgebungsvariablen:
#   REGISTRY_URL    z. B. https://git.example.com/api/packages/<org>/generic/opnsense/latest
#   REGISTRY_TOKEN  Zugriffstoken mit dem Recht write:package
# Aufruf: tools/publish_repo.sh [verzeichnis]
set -eu

DIR=${1:-work/repo}
: "${REGISTRY_URL:?fehlt}" "${REGISTRY_TOKEN:?fehlt}"

# Token über stdin statt als Argument, damit er nicht in der Prozessliste steht
request()
{
	printf 'header = "Authorization: token %s"\n' "${REGISTRY_TOKEN}" |
	    curl -sS -K - --retry 3 -o /dev/null -w '%{http_code}' "${@}"
}

upload()
{
	NAME=$(basename "${1}")

	# Vorhandene Dateien lassen sich nicht überschreiben, nur löschen
	CODE=$(request -X DELETE "${REGISTRY_URL}/${NAME}")
	case ${CODE} in
	204|404) ;;
	*) echo "FEHLER: ${NAME} löschen: HTTP ${CODE}" >&2; exit 1 ;;
	esac

	CODE=$(request -T "${1}" "${REGISTRY_URL}/${NAME}")
	if [ "${CODE}" != 201 ]; then
		echo "FEHLER: ${NAME} hochladen: HTTP ${CODE}" >&2
		exit 1
	fi
	echo "${NAME} veröffentlicht"
}

# Erst die Pakete, dann der Katalog, der auf sie verweist
for FILE in "${DIR}"/os-*.pkg "${DIR}/meta.conf" "${DIR}/data.pkg" "${DIR}/packagesite.pkg"; do
	upload "${FILE}"
done
