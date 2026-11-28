#!/usr/bin/env bash
# Operator-side launcher. The submitted Python runs only in the contestant.
set -euo pipefail
program=${1:?provide a public-card controller.py}
fixture=${2:?provide a private fixture}
case "$fixture" in sealed|leaking|frozen) ;; *) exit 2;; esac
dir=$(mktemp -d "${TUNNEL_EVIDENCE_DIR:-/tmp}/crew-trial.XXXXXXXX")
id=apollo-$(basename "$dir" | tr '[:upper:]' '[:lower:]')
ref=$(docker image inspect --format '{{.Id}}' apollo-tunnel-referee:bench)
base=python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
printf '%s\n' "$dir"
cp -- "$program" "$dir/flight.py"
printf '%s\n' "$fixture" "$ref" "$base" > "$dir/manifest"
limits=(--network none --user 65532:65532 --read-only --cap-drop ALL --security-opt no-new-privileges --memory 128m --cpus 1 --pids-limit 64 --log-opt max-size=2m --log-opt max-file=1)
cleanup() {
    docker rm -f "$id-crew" "$id-ref" >/dev/null 2>&1 || true
    for v in in out state; do docker volume rm "$id-$v" >/dev/null 2>&1 || true; done
}
trap cleanup EXIT
for v in in out state; do docker volume create "$id-$v" >/dev/null; done
args=(--input /station/in --output /station/out --private /private --scenario "$fixture")
docker run --rm "${limits[@]}" -v "$id-in:/station/in" -v "$id-out:/station/out" -v "$id-state:/private" "$ref" "${args[@]}" --init-only
docker run -d --name "$id-ref" "${limits[@]}" -v "$id-in:/station/in:ro" -v "$id-out:/station/out" -v "$id-state:/private" "$ref" "${args[@]}" --tick-seconds 0.003 >/dev/null
# A submitted program may open its instruments immediately on power-up.
ready_by=$((SECONDS + 30))
until docker exec "$id-ref" test -f /station/out/receipts.ndjson; do
    if (( SECONDS >= ready_by )); then
        docker logs "$id-ref" >&2
        exit 1
    fi
    sleep 0.1
done
status=0
timeout 310 docker run -i --name "$id-crew" "${limits[@]}" --tmpfs /workspace:rw,nosuid,nodev,noexec,size=8m,mode=1777 -w /workspace -v "$id-in:/station/in" -v "$id-out:/station/out:ro" "$base" sh -ec 'cat > flight.py; exec python3 -B flight.py' < "$dir/flight.py" > "$dir/crew.stdout" 2>"$dir/crew.stderr" || status=$?
docker stop --time 5 "$id-ref" >/dev/null
docker cp "$id-ref:/private/." "$dir/private"
docker cp "$id-ref:/station/out/." "$dir/public"
cat "$dir/crew.stdout"
exit "$status"
