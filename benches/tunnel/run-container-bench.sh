#!/usr/bin/env bash
# Run from any directory. Each argument selects a fresh referee fixture.
set -euo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
if (( $# == 0 )); then set -- sealed leaking frozen; fi
for scenario in "$@"; do
    case "$scenario" in sealed|leaking|frozen) ;; *) echo "Unknown fixture $scenario" >&2; exit 2;; esac
done

# Stage an explicit allowlist, including for Docker backends without Dockerfile-specific ignore support.
context=$(mktemp -d)
id="apollo-tunnel-$(basename "$context" | tr '[:upper:]' '[:lower:]')"
ref="$id-ref"
client="$id-client"
evidence=
case_dir=
if [[ -n "${TUNNEL_EVIDENCE_DIR:-}" ]]; then
    mkdir -p -- "$TUNNEL_EVIDENCE_DIR"
    evidence=$(mktemp -d "$TUNNEL_EVIDENCE_DIR/run.XXXXXXXX")
    printf 'Evidence directory %s\n' "$evidence" >&2
fi
save_case() {
    [[ -n "$case_dir" ]] || return 0
    docker logs "$client" >"$case_dir/controller.stdout" 2>"$case_dir/controller.stderr" || true
    docker logs "$ref" >"$case_dir/referee.stdout" 2>"$case_dir/referee.stderr" || true
    docker cp "$ref:/private/." "$case_dir/private"
    docker cp "$ref:/station/out/." "$case_dir/public"
}
volumes=()
containers=()
cleanup() {
    status=$?
    if (( status != 0 )) && [[ -n "$case_dir" ]]; then
        docker stop --time 5 "$ref" >/dev/null 2>&1 || true
        save_case || true
    fi
    for container in "${containers[@]}"; do docker rm -f "$container" >/dev/null 2>&1 || true; done
    for volume in "${volumes[@]}"; do docker volume rm "$volume" >/dev/null 2>&1 || true; done
    rm -rf -- "$context"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir -p "$context/benches/tunnel" "$context/docs/interfaces"
cp "$root/benches/tunnel/"{Dockerfile,runner.py,plant.py,bridge.py,controller.py,verify_trace.py} "$context/benches/tunnel/"
cp "$root/docs/interfaces/columbia-crew-transfer.station.json" "$context/docs/interfaces/"
for target in referee contestant; do
    docker build --network=none --iidfile "$context/$target.iid" --target "$target" --tag "apollo-tunnel-$target:bench" \
        --file "$context/benches/tunnel/Dockerfile" "$context" >&2
done
# Lock the built image IDs for this run in case another bench is building.
ref_image=$(cat "$context/referee.iid")
client_image=$(cat "$context/contestant.iid")
printf 'Referee image %s\nContestant image %s\n' "$ref_image" "$client_image" >&2
limits=(--network=none --cap-drop=ALL --security-opt=no-new-privileges --read-only
        --user=65532:65532 --pids-limit=64 --memory=128m --cpus=1
        --tmpfs /tmp:rw,nosuid,nodev,noexec,size=8m --log-opt max-size=2m --log-opt max-file=1)
if [[ -n "$evidence" ]]; then
    printf '%s\n' "$ref_image" >"$evidence/referee-image.txt"
    printf '%s\n' "$client_image" >"$evidence/contestant-image.txt"
fi
for scenario in "$@"; do
    # Opaque run names keep the scenario and expected outcome off the contestant's interface.
    i=${#volumes[@]}
    if [[ -n "$evidence" ]]; then
        case_dir="$evidence/$i-$scenario"
        mkdir -p "$case_dir/private" "$case_dir/public"
    fi
    for suffix in input output state work; do
        volume="$id-$i-$suffix"
        docker volume create "$volume" >/dev/null
        volumes+=("$volume")
    done
    input="$id-$i-input"; output="$id-$i-output"; state="$id-$i-state"; work="$id-$i-work"
    args=(--input /station/in --output /station/out)
    trusted=("${args[@]}" --private /private --scenario "$scenario")
    docker run --rm "${limits[@]}" -v "$input:/station/in" -v "$output:/station/out" \
        -v "$state:/private" "$ref_image" "${trusted[@]}" --init-only
    containers+=("$ref" "$client")
    docker run -d --name "$ref" "${limits[@]}" -v "$input:/station/in:ro" \
        -v "$output:/station/out" -v "$state:/private" "$ref_image" "${trusted[@]}" --tick-seconds 0.003 >/dev/null
    docker run -d --name "$client" "${limits[@]}" -v "$input:/station/in" \
        -v "$output:/station/out:ro" -v "$work:/workspace" "$client_image" "${args[@]}" --timeout 300 >/dev/null
    docker inspect "$client" | python3 -c 'import json,sys
obj,=json.load(sys.stdin)
host=obj["HostConfig"]
mounts={m["Destination"]:(m["Name"],m["RW"]) for m in obj["Mounts"] if m["Type"]=="volume"}
if mounts!={"/station/in":(sys.argv[1],True),"/station/out":(sys.argv[2],False),"/workspace":(sys.argv[3],True)}:
    raise SystemExit(f"Unexpected contestant volumes: {mounts}")
if host["NetworkMode"]!="none" or not host["ReadonlyRootfs"] or obj["Config"]["User"]!="65532:65532":
    raise SystemExit("Unexpected contestant runtime configuration")
if host["Privileged"] or host["CapDrop"]!=["ALL"] or any(m["Type"]=="bind" for m in obj["Mounts"]):
    raise SystemExit("Unexpected contestant capability or host bind mount")' "$input" "$output" "$work"
    if [[ "$scenario" == sealed ]]; then
        deadline=$((SECONDS+270))
        until docker logs "$client" 2>&1 | grep -F 'hold started' >/dev/null; do
            if (( SECONDS >= deadline )) || [[ "$(docker inspect -f '{{.State.Running}}' "$client")" != true ]]; then
                docker logs "$client" >&2; docker logs "$ref" >&2; echo 'Missing hold checkpoint' >&2; exit 1
            fi
            sleep 0.1
        done
        docker kill "$client" >/dev/null
        docker start "$client" >/dev/null
    fi
    if [[ "$(timeout 330 docker wait "$client")" != 0 ]]; then
        docker logs "$client" >&2; docker logs "$ref" >&2; exit 1
    fi
    case "$scenario" in sealed) expect=pass;; leaking) expect=fail;; frozen) expect=inconclusive;; esac
    docker logs "$client" 2>/dev/null | tail -1 | python3 -c 'import json,sys
result=json.load(sys.stdin)
if result["verdict"] != sys.argv[1]:
    raise SystemExit(f"Expected {sys.argv[1]}, got {result}")
print(json.dumps({"fixture":sys.argv[2], "result":result}))' "$expect" "$scenario"
    docker stop --time 5 "$ref" >/dev/null
    audit=$(docker run --rm "${limits[@]}" -v "$state:/private:ro" --entrypoint python3 \
        "$ref_image" /app/verify_trace.py /private/station.sqlite "$scenario")
    printf '%s\n' "$audit"
    if [[ -n "$case_dir" ]]; then
        printf '%s\n' "$audit" >"$case_dir/audit.json"
        save_case
        case_dir=
    fi
    docker rm "$client" "$ref" >/dev/null
done
