#!/bin/sh
# Deploys the "transcribe" demo app for a troubleshooting exercise.
# Runs as the background script of the task step, after the warm-up. Needs only kubectl and a kubeconfig.
# DONE_FILE marks that setup finished (the foreground script waits for it).
set -u
export PATH="${PATH:-}:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

apply_manifests() {
  kubectl apply -f - <<'YAML'
apiVersion: v1
kind: Namespace
metadata:
  name: transcribe
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-code
  namespace: transcribe
data:
  resp.py: |
    # Minimal Redis client: send one command, read the first reply line.
    import socket
    def call(host, *args, timeout=3):
        parts = [str(a) for a in args]
        msg = "*%d\r\n" % len(parts) + "".join("$%d\r\n%s\r\n" % (len(p), p) for p in parts)
        with socket.create_connection((host, 6379), timeout=timeout) as s:
            s.sendall(msg.encode())
            line = s.makefile("rb").readline().decode().strip()
        if not line or line[0] == "-":
            raise RuntimeError("redis error: %r" % line)
        return line[1:]
  api.py: |
    import json, os, sys
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    sys.path.insert(0, "/app")
    import resp
    HOST = os.environ.get("REDIS_HOST")
    if not HOST:
        print("FATAL: REDIS_HOST is not set, cannot reach the job queue", file=sys.stderr, flush=True)
        sys.exit(1)
    class H(BaseHTTPRequestHandler):
        def _send(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        def do_GET(self):
            try:
                if self.path == "/healthz":
                    return self._send(200, {"redis": resp.call(HOST, "PING")})
                if self.path == "/api/status":
                    return self._send(200, {"queued": int(resp.call(HOST, "LLEN", "jobs")),
                                            "done": int(resp.call(HOST, "INCRBY", "done", 0))})
                self._send(404, {"error": "not found"})
            except Exception as e:
                self._send(503, {"error": str(e)})
        def do_POST(self):
            if self.path != "/api/jobs":
                return self._send(404, {"error": "not found"})
            try:
                self._send(202, {"queued": int(resp.call(HOST, "LPUSH", "jobs", "audio.wav"))})
            except Exception as e:
                self._send(503, {"error": str(e)})
    print("api listening on :8080, queue at %s" % HOST, flush=True)
    ThreadingHTTPServer(("", 8080), H).serve_forever()
  worker.py: |
    import os, sys, time
    sys.path.insert(0, "/app")
    import resp
    HOST = os.environ["REDIS_HOST"]
    MB = int(os.environ.get("MODEL_MB", "96"))
    print("loading speech model (%d MB)" % MB, flush=True)
    model = b"m" * (MB << 20)
    print("model loaded, waiting for jobs", flush=True)
    while True:
        try:
            if resp.call(HOST, "BRPOP", "jobs", 5, timeout=10) != "-1":
                time.sleep(1)
                resp.call(HOST, "INCR", "done")
                print("job done", flush=True)
        except Exception as e:
            print("queue error: %s" % e, flush=True)
            time.sleep(2)
  nginx.conf: |
    server {
      listen 80;
      location = /health { return 200 "ok\n"; }
      location /api/ { proxy_pass http://api:8080; }
      location = / {
        default_type text/html;
        return 200 '<h1>Transcribe</h1><p>Upload audio, get text. Status: <a href="/api/status">/api/status</a></p>\n';
      }
    }
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
  namespace: transcribe
spec:
  replicas: 1
  selector: {matchLabels: {app: redis}}
  template:
    metadata: {labels: {app: redis}}
    spec:
      containers:
      - name: redis
        image: redis:7.4-alpine
        ports: [{containerPort: 6379}]
        resources:
          requests: {cpu: 50m, memory: 32Mi}
          limits: {memory: 128Mi}
        readinessProbe:
          exec: {command: [redis-cli, ping]}
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: redis
  namespace: transcribe
spec:
  selector: {app: redis}
  ports: [{port: 6379, targetPort: 6379}]
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: api-config
  namespace: transcribe
data:
  REDIS_HOSTNAME: redis
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: transcribe
spec:
  replicas: 1
  selector: {matchLabels: {app: api}}
  template:
    metadata: {labels: {app: api}}
    spec:
      containers:
      - name: api
        image: python:3.12-alpine
        command: [python, -u, /app/api.py]
        envFrom: [{configMapRef: {name: api-config}}]
        ports: [{containerPort: 8080}]
        volumeMounts: [{name: code, mountPath: /app}]
        resources:
          requests: {cpu: 50m, memory: 64Mi}
          limits: {memory: 128Mi}
        readinessProbe:
          httpGet: {path: /healthz, port: 8080}
          periodSeconds: 5
      volumes: [{name: code, configMap: {name: app-code}}]
---
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: transcribe
spec:
  selector: {app: api-server}
  ports: [{port: 8080, targetPort: 8080}]
---
apiVersion: v1
kind: ConfigMap
metadata:
  name: worker-config
  namespace: transcribe
data:
  REDIS_HOST: redis
  MODEL_MB: "96"
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: worker
  namespace: transcribe
spec:
  replicas: 1
  selector: {matchLabels: {app: worker}}
  template:
    metadata: {labels: {app: worker}}
    spec:
      containers:
      - name: worker
        image: python:3.12-alpine
        command: [python, -u, /app/worker.py]
        envFrom: [{configMapRef: {name: worker-config}}]
        volumeMounts: [{name: code, mountPath: /app}]
        resources:
          requests: {cpu: 50m, memory: 64Mi}
          limits: {memory: 64Mi}
      volumes: [{name: code, configMap: {name: app-code}}]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: frontend
  namespace: transcribe
spec:
  replicas: 1
  selector: {matchLabels: {app: frontend}}
  template:
    metadata: {labels: {app: frontend}}
    spec:
      containers:
      - name: nginx
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
        volumeMounts: [{name: conf, mountPath: /etc/nginx/conf.d}]
        resources:
          requests: {cpu: 50m, memory: 32Mi}
          limits: {memory: 128Mi}
        readinessProbe:
          httpGet: {path: /healthz, port: 80}
          periodSeconds: 5
      volumes:
      - name: conf
        configMap: {name: app-code, items: [{key: nginx.conf, path: default.conf}]}
---
apiVersion: v1
kind: Service
metadata:
  name: frontend
  namespace: transcribe
spec:
  type: NodePort
  selector: {app: frontend}
  ports: [{port: 80, targetPort: 80, nodePort: 30080}]
YAML
}

run_setup() {
  DONE_FILE="${DONE_FILE:-/tmp/.lab-ready}"
  NS=transcribe
  if [ -z "${KUBECONFIG:-}" ]; then
    if [ -f /root/.kube/config ]; then
      export KUBECONFIG=/root/.kube/config
    elif [ -f /etc/kubernetes/admin.conf ]; then
      export KUBECONFIG=/etc/kubernetes/admin.conf
    fi
  fi

  # Always release the waiting foreground script, even if a step fails.
  trap '[ -n "${KC_RUNNER_FILE:-}" ] && rm -f "$KC_RUNNER_FILE"; touch "$DONE_FILE"' EXIT
  rm -f /tmp/.lab-setup-ok

  echo "$(date -u +%FT%TZ) starting transcribe setup"
  # On Killercoda, wait until the API server answers before applying.
  for _ in $(seq 1 60); do
    kubectl get --raw /readyz >/dev/null 2>&1 && break
    sleep 2
  done

  applied=0
  for _ in 1 2 3; do
    if apply_manifests; then
      applied=1
      break
    fi
    sleep 3
  done
  if [ "$applied" -ne 1 ]; then
    echo "$(date -u +%FT%TZ) ERROR: kubectl apply failed" >&2
    return 1
  fi

  kubectl config set-context --current --namespace="$NS" >/dev/null 2>&1 || true
  touch /tmp/.lab-setup-ok

  # Wait for images to pull and initial pod states to settle before signalling ready.
  kubectl -n "$NS" rollout status deploy/redis --timeout=90s >/dev/null 2>&1 || true
  for _ in $(seq 1 45); do
    api_r=$(kubectl -n "$NS" get pods -l app=api -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}' 2>/dev/null || echo 0)
    wrk_r=$(kubectl -n "$NS" get pods -l app=worker -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}' 2>/dev/null || echo 0)
    fe_ph=$(kubectl -n "$NS" get pods -l app=frontend -o jsonpath='{.items[0].status.phase}' 2>/dev/null || echo "")
    case "$api_r" in ''|*[!0-9]*) api_r=0 ;; esac
    case "$wrk_r" in ''|*[!0-9]*) wrk_r=0 ;; esac
    if [ "$api_r" -ge 1 ] && [ "$wrk_r" -ge 1 ] && [ "$fe_ph" = "Running" ]; then
      break
    fi
    sleep 2
  done

  # Recover automatically if frontend hit a cold-boot DNS race before CoreDNS saw Service/api.
  fe_logs=$(kubectl -n "$NS" logs deploy/frontend 2>/dev/null || true)
  case "$fe_logs" in
    *'host not found in upstream "api"'*)
      kubectl -n "$NS" rollout restart deploy/frontend >/dev/null 2>&1 || true
      ;;
  esac
  echo "$(date -u +%FT%TZ) transcribe setup finished"
}

if [ "${1:-}" = "--sync" ] || [ -n "${DONE_FILE:-}" ]; then
  run_setup
elif [ -f "$0" ] && command -v setsid >/dev/null 2>&1; then
  # Killercoda's step background HTTP request times out after 15s.
  # Copy to a temp runner and detach into a new session so the HTTP call returns immediately.
  case "$(dd if="$0" bs=2 count=1 2>/dev/null || true)" in
    '#!')
      runner=$(mktemp /tmp/.lab-setup.XXXXXX)
      if cp "$0" "$runner" 2>/dev/null; then
        if KC_RUNNER_FILE="$runner" setsid -f sh "$runner" --sync </dev/null >/tmp/lab-setup.log 2>&1; then
          exit 0
        fi
      fi
      rm -f "$runner"
      ;;
  esac
  ( trap '' HUP; run_setup ) </dev/null >/tmp/lab-setup.log 2>&1 &
else
  ( trap '' HUP; run_setup ) </dev/null >/tmp/lab-setup.log 2>&1 &
fi
