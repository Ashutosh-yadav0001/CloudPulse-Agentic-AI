"""
CloudPulse Enterprise Agentic SRE & Cloud Support Hub — Seed Knowledge Base
8 authoritative DevOps/SRE runbooks covering Kubernetes, Docker, AWS IAM/STS,
Terraform State Lock, GitHub Actions, Corporate SSL/Proxy, K8s Ingress, and
Azure Service Principal lifecycle.
"""

INITIAL_KNOWLEDGE_ARTICLES = [
    # ──────────────────────────────────────────────────────────────────────────
    # 1. Kubernetes Pod CrashLoopBackOff & OOMKilled
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-K8S-CRASHLOOP-001",
        "title": "Kubernetes Pod CrashLoopBackOff & OOMKilled (Exit Code 137) — Diagnosis & Resolution",
        "product": "Kubernetes",
        "category": "Container / SRE",
        "subcategory": "Pod Lifecycle",
        "audience": "All CloudPulse Engineers",
        "version": "2.0",
        "effective_date": "2026-08-01",
        "review_date": "2027-08-01",
        "owner": "CloudPulse Kubernetes SRE Team",
        "source": "CloudPulse K8s Operations Runbook v2.0 — Internal SRE Wiki",
        "symptoms": [
            "Pod status shows CrashLoopBackOff",
            "Exit code 137 (OOMKilled) in pod events",
            "Container keeps restarting in a tight loop",
            "kubectl get pods shows 0/1 RUNNING with high RESTARTS count",
            "Application works locally but crashes inside cluster",
            "Liveness probe failure causing restart loop",
        ],
        "procedure": """\
### Phase 1 — Rapid Triage (< 2 minutes)

**Step 1: Identify pod status and restart count**
```bash
kubectl get pods -n <namespace> -o wide
kubectl describe pod <pod-name> -n <namespace>
```
Look for:
- `State: Waiting | Reason: CrashLoopBackOff`
- `Last State: Terminated | Exit Code: 137` → OOMKilled
- `Last State: Terminated | Exit Code: 1` → Application crash

**Step 2: Fetch logs from the last failed container**
```bash
# Current logs
kubectl logs <pod-name> -n <namespace>

# Previous container instance logs (most useful for CrashLoop)
kubectl logs <pod-name> -n <namespace> --previous
```

**Step 3: Check pod events**
```bash
kubectl get events -n <namespace> --sort-by='.lastTimestamp' | grep <pod-name>
```

---

### Phase 2 — OOMKilled Resolution (Exit Code 137)

**Diagnosis:**
```bash
kubectl top pod <pod-name> -n <namespace>
kubectl describe pod <pod-name> -n <namespace> | grep -A5 "Limits\|Requests"
```

**Fix: Increase memory limits in the Deployment manifest**
```yaml
resources:
  requests:
    memory: "256Mi"
    cpu: "250m"
  limits:
    memory: "512Mi"   # Increase from previous value
    cpu: "500m"
```

Apply the change:
```bash
kubectl apply -f deployment.yaml
# OR patch in-place (temporary, prefer manifest approach)
kubectl patch deployment <name> -n <namespace> -p \
  '{"spec":{"template":{"spec":{"containers":[{"name":"<container>","resources":{"limits":{"memory":"512Mi"}}}]}}}}'
```

---

### Phase 3 — Application Crash Resolution (Exit Code 1)

**Common causes and fixes:**

1. **Missing environment variable / secret:**
```bash
kubectl exec -it <pod-name> -n <namespace> -- env | grep <VAR_NAME>
# If missing, verify the secret/configmap exists:
kubectl get secret <secret-name> -n <namespace>
kubectl describe configmap <configmap-name> -n <namespace>
```

2. **Image pull issue / wrong tag:**
```bash
kubectl describe pod <pod-name> | grep -A2 "Image\|Reason"
# Fix: ensure image tag exists in registry
kubectl set image deployment/<name> <container>=<image>:<correct-tag> -n <namespace>
```

3. **Liveness probe too aggressive (restarting healthy pods):**
```yaml
livenessProbe:
  httpGet:
    path: /healthz
    port: 8080
  initialDelaySeconds: 30   # Give app time to start
  periodSeconds: 10
  failureThreshold: 5        # Increase tolerance
```

---

### Phase 4 — Verify Resolution
```bash
kubectl rollout status deployment/<name> -n <namespace>
kubectl get pods -n <namespace> -w
# Wait for 0 restarts and Running state
kubectl logs <pod-name> -n <namespace> | tail -20
```
""",
        "escalation_criteria": "Escalate to Kubernetes SRE team if: (1) OOM persists after doubling memory limits, (2) pod crashes with exit code 139 (segfault) indicating binary/kernel issue, (3) crash affects >2 replicas simultaneously indicating a cluster-level node pressure event.",
        "security_notes": "Never exec into production pods to modify files. All config changes must go through GitOps (PR → merge → ArgoCD sync). Increasing memory limits beyond node allocatable capacity requires cluster admin approval.",
        "status": "Approved",
        "tags": ["kubernetes", "k8s", "crashloopbackoff", "oomkilled", "pod", "exit-code-137", "liveness-probe", "memory-limits", "sre"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 2. Docker Socket Permission Denied
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-DOCKER-SOCK-002",
        "title": "Docker Socket Permission Denied (/var/run/docker.sock) — Resolution Runbook",
        "product": "Docker",
        "category": "Container / SRE",
        "subcategory": "Docker Daemon Access",
        "audience": "All CloudPulse Engineers",
        "version": "1.5",
        "effective_date": "2026-07-15",
        "review_date": "2027-07-15",
        "owner": "CloudPulse DevOps Platform Team",
        "source": "CloudPulse Docker Daemon Operations Guide v1.5",
        "symptoms": [
            "Error: permission denied while trying to connect to the Docker daemon socket at unix:///var/run/docker.sock",
            "Got permission denied while trying to connect to the Docker daemon",
            "docker: Got permission denied when running docker commands",
            "CI/CD pipeline fails with docker socket access error",
            "docker ps returns permission denied even after installation",
        ],
        "procedure": """\
### Root Cause Analysis

The `/var/run/docker.sock` socket is owned by the `docker` group. The current user is not a member of the `docker` group.

**Verify the issue:**
```bash
ls -la /var/run/docker.sock
# Expected: srw-rw---- 1 root docker 0 ... /var/run/docker.sock
groups   # Check current user's groups
id       # Check UID and group memberships
```

---

### Fix 1 — Add User to docker Group (Recommended for Developer Workstations)

```bash
sudo usermod -aG docker $USER
# IMPORTANT: Log out and log back in, OR run:
newgrp docker
# Verify:
docker ps
```

> **Note:** The group change takes effect only in new shell sessions. If using SSH, reconnect after the change.

---

### Fix 2 — CI/CD Pipeline / GitHub Actions Runner

If the error occurs in a GitHub Actions self-hosted runner or CI environment:

```yaml
# In your GitHub Actions workflow YAML:
jobs:
  build:
    runs-on: self-hosted
    steps:
      - name: Fix docker socket permissions
        run: sudo chmod 666 /var/run/docker.sock
        # OR ensure runner user is in docker group (preferred)
```

Permanent fix on the runner host:
```bash
sudo usermod -aG docker <runner-service-user>
# Restart the runner service:
sudo systemctl restart actions.runner.<org>-<name>.service
```

---

### Fix 3 — Docker-in-Docker (DinD) Context

If running inside a container (CI/DinD scenario):
```yaml
# docker-compose.yml or K8s pod spec — mount the socket
volumes:
  - /var/run/docker.sock:/var/run/docker.sock
# AND set correct group:
security_context:
  supplementalGroups: [999]  # GID of docker group on host
```

---

### Fix 4 — Rootless Docker (Security-Hardened Environments)

If sudo access is unavailable (production-like environment):
```bash
# Install rootless Docker
dockerd-rootless-setuptool.sh install
export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock
docker ps  # Should work without sudo
```

---

### Verify Resolution
```bash
docker ps
docker run --rm hello-world
docker info | grep "Server Version"
```
""",
        "escalation_criteria": "Escalate to DevOps Platform team if: (1) socket permissions reset after every reboot (systemd override needed), (2) environment is using a custom container runtime (containerd/podman) rather than Docker, (3) SELinux or AppArmor policies are blocking socket access.",
        "security_notes": "NEVER run `sudo chmod 777 /var/run/docker.sock` on shared systems — this grants any process on the host unrestricted Docker access (equivalent to root). Use group membership instead. On production nodes, restrict Docker socket access to CI service accounts only via ACLs.",
        "status": "Approved",
        "tags": ["docker", "socket", "permission-denied", "docker.sock", "cicd", "runner", "rootless-docker", "dind"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 3. AWS STS AssumeRole Token Expiration & Cross-Account Policy
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-AWS-IAM-STS-003",
        "title": "AWS STS AssumeRole Token Expiration & Cross-Account IAM Policy Errors",
        "product": "AWS Cloud",
        "category": "Access / IAM",
        "subcategory": "STS / AssumeRole",
        "audience": "All CloudPulse Engineers",
        "version": "2.2",
        "effective_date": "2026-09-01",
        "review_date": "2027-09-01",
        "owner": "CloudPulse IAM Security Team",
        "source": "CloudPulse AWS IAM & STS Operations Runbook v2.2",
        "symptoms": [
            "ExpiredTokenException: The security token included in the request is expired",
            "AccessDenied: User is not authorized to perform sts:AssumeRole",
            "InvalidClientTokenId: The security token included in the request is invalid",
            "An error occurred (AccessDenied) when calling the AssumeRole operation",
            "AWS CLI returns credentials expired error in CI/CD pipeline",
            "Cross-account role assumption fails with policy error",
        ],
        "procedure": """\
### Phase 1 — Identify the Credential Source

```bash
# Check which credentials are active
aws sts get-caller-identity
# If expired:  ExpiredTokenException
# If wrong:    AccessDenied or InvalidClientTokenId

# Check credential chain
aws configure list
# Look for: access_key, secret_key, token — source: env or ~/.aws/credentials
```

---

### Fix 1 — Refresh STS Credentials (Local Dev / CI)

**Option A: Re-assume the role manually**
```bash
# Assume role and export credentials
CREDS=$(aws sts assume-role \
  --role-arn "arn:aws:iam::<ACCOUNT_ID>:role/<ROLE_NAME>" \
  --role-session-name "cloudpulse-session-$(date +%s)" \
  --duration-seconds 3600 \
  --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' \
  --output text)

export AWS_ACCESS_KEY_ID=$(echo $CREDS | awk '{print $1}')
export AWS_SECRET_ACCESS_KEY=$(echo $CREDS | awk '{print $2}')
export AWS_SESSION_TOKEN=$(echo $CREDS | awk '{print $3}')

# Verify
aws sts get-caller-identity
```

**Option B: Use aws-vault or credential_process (recommended for teams)**
```bash
# Install aws-vault
brew install aws-vault   # macOS
# Configure
aws-vault add cloudpulse-dev
aws-vault exec cloudpulse-dev -- aws s3 ls
```

---

### Fix 2 — Cross-Account Policy Error (AccessDenied on AssumeRole)

**Check trust policy on the target role:**
```bash
aws iam get-role --role-name <ROLE_NAME> \
  --query 'Role.AssumeRolePolicyDocument' --output json
```

Expected trust policy for cross-account:
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {
      "AWS": "arn:aws:iam::<SOURCE_ACCOUNT_ID>:role/<SOURCE_ROLE>"
    },
    "Action": "sts:AssumeRole",
    "Condition": {
      "StringEquals": {
        "sts:ExternalId": "cloudpulse-external-id"
      }
    }
  }]
}
```

**Check source role's identity policy:**
```bash
aws iam list-attached-role-policies --role-name <SOURCE_ROLE>
aws iam get-role-policy --role-name <SOURCE_ROLE> --policy-name <POLICY>
```

The source role needs:
```json
{
  "Effect": "Allow",
  "Action": "sts:AssumeRole",
  "Resource": "arn:aws:iam::<TARGET_ACCOUNT>:role/<TARGET_ROLE>"
}
```

---

### Fix 3 — GitHub Actions / CI Pipeline Credentials

**Use OIDC (recommended — no static keys):**
```yaml
# .github/workflows/deploy.yml
permissions:
  id-token: write
  contents: read

steps:
  - name: Configure AWS credentials
    uses: aws-actions/configure-aws-credentials@v4
    with:
      role-to-assume: arn:aws:iam::<ACCOUNT_ID>:role/CloudPulse-GitHubActions-Role
      aws-region: us-east-1
```

**OIDC Trust policy on the IAM role:**
```json
{
  "Principal": {
    "Federated": "arn:aws:iam::<ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
  },
  "Action": "sts:AssumeRoleWithWebIdentity",
  "Condition": {
    "StringEquals": {
      "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
    },
    "StringLike": {
      "token.actions.githubusercontent.com:sub": "repo:cloudpulse-org/*:*"
    }
  }
}
```

---

### Verify Resolution
```bash
aws sts get-caller-identity
aws iam list-roles --max-items 5
```
""",
        "escalation_criteria": "Escalate to IAM Security Team if: (1) MFA is required for AssumeRole but CI pipeline has no MFA device, (2) SCP (Service Control Policy) at organization level is blocking the role assumption, (3) the error is `InvalidClientTokenId` indicating wrong account or deleted IAM user.",
        "security_notes": "NEVER store AWS_ACCESS_KEY_ID/SECRET_ACCESS_KEY in GitHub repository secrets as plaintext long-term keys. Use OIDC federation for CI/CD. Rotate all static IAM user keys every 90 days. Enable CloudTrail in all regions to audit AssumeRole calls.",
        "status": "Approved",
        "tags": ["aws", "iam", "sts", "assumerole", "crossaccount", "expired-token", "oidc", "github-actions", "credentials"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 4. Terraform DynamoDB State Lock Resolution
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-TF-STATE-LOCK-004",
        "title": "Terraform DynamoDB State Lock — Diagnosis & Safe Resolution",
        "product": "Terraform",
        "category": "Infrastructure / Deployment",
        "subcategory": "State Management",
        "audience": "All CloudPulse Engineers",
        "version": "1.8",
        "effective_date": "2026-06-15",
        "review_date": "2027-06-15",
        "owner": "CloudPulse DevOps Platform Team",
        "source": "CloudPulse Terraform State Operations Runbook v1.8",
        "symptoms": [
            "Error acquiring the state lock",
            "Lock Info: ID: <uuid>, Operation: OperationTypeApply",
            "Terraform state file is locked by another process",
            "terraform apply hangs indefinitely waiting for lock",
            "DynamoDB lock table shows stale lock entry",
            "CI/CD pipeline stuck after previous plan/apply failed",
        ],
        "procedure": """\
### Understanding the Lock

Terraform uses a DynamoDB table to prevent concurrent state modifications. When a `terraform apply` or `terraform plan` is interrupted (CTRL+C, CI timeout, pod kill), the lock entry is NOT automatically removed.

---

### Phase 1 — Confirm the Lock

```bash
terraform plan
# Will output:
# Error: Error acquiring the state lock
# Lock Info:
#   ID:        8f4d2a1b-...
#   Path:      s3://cloudpulse-tf-state/env/prod/terraform.tfstate
#   Operation: OperationTypeApply
#   Who:       runner@ci-host
#   Created:   2026-09-19 10:23:41.1234
```

**Check DynamoDB lock table directly:**
```bash
aws dynamodb scan \
  --table-name cloudpulse-terraform-locks \
  --query 'Items[*].[LockID.S, Info.S]' \
  --output table
```

---

### Phase 2 — Determine if Lock is Safe to Remove

Before unlocking, verify NO active Terraform process holds the lock:

```bash
# Check if any CI/CD job is currently running a plan/apply
# Check your CI system (GitHub Actions, Jenkins) for running jobs
# Look at the "Who" field in the lock output — is that process still alive?

# On the locking host (if accessible):
ps aux | grep terraform
```

**If the process is dead/gone → safe to remove the lock.**

---

### Phase 3 — Remove the Lock

**Option A: Terraform force-unlock (preferred)**
```bash
terraform force-unlock <LOCK_ID>
# Example:
terraform force-unlock 8f4d2a1b-3c4d-5e6f-7a8b-9c0d1e2f3a4b
# Type 'yes' when prompted
```

**Option B: Direct DynamoDB delete (if terraform CLI unavailable)**
```bash
aws dynamodb delete-item \
  --table-name cloudpulse-terraform-locks \
  --key '{"LockID": {"S": "cloudpulse-tf-state/env/prod/terraform.tfstate"}}'
```

---

### Phase 4 — Verify State Integrity Before Re-applying

```bash
# Check state file is not corrupted
terraform state list

# If state shows partial changes (apply was mid-flight when killed):
terraform plan   # Review diff carefully — look for unexpected changes

# If state is corrupt (binary garbage or 0 bytes):
# Restore from S3 versioning
aws s3api list-object-versions \
  --bucket cloudpulse-tf-state \
  --prefix env/prod/terraform.tfstate \
  --query 'Versions[:5].[VersionId,LastModified]'

aws s3api get-object \
  --bucket cloudpulse-tf-state \
  --key env/prod/terraform.tfstate \
  --version-id <PREVIOUS_VERSION_ID> \
  terraform.tfstate.bak
```

---

### Phase 5 — Re-apply

```bash
terraform init   # Ensure backend is configured
terraform plan -out=tf.plan
terraform apply tf.plan
```
""",
        "escalation_criteria": "Escalate to DevOps Platform team if: (1) state file is corrupted and no S3 versions are available, (2) DynamoDB table is missing or has wrong key schema, (3) multiple engineers are simultaneously trying to apply and the lock system is not preventing conflicts (misconfigured backend).",
        "security_notes": "Never delete the state file directly. Always use `terraform force-unlock` with the exact Lock ID. After unlocking, run `terraform plan` to review drift before applying. Ensure the S3 bucket has versioning enabled and MFA delete configured for production state buckets.",
        "status": "Approved",
        "tags": ["terraform", "state-lock", "dynamodb", "force-unlock", "tfstate", "s3", "backend", "cicd"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 5. GitHub Actions Self-Hosted Runner Offline & Docker-in-Docker
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-GHA-RUNNER-005",
        "title": "GitHub Actions Self-Hosted Runner Offline & Docker-in-Docker Failures",
        "product": "GitHub Actions",
        "category": "CI/CD Pipeline",
        "subcategory": "Runner Management",
        "audience": "All CloudPulse Engineers",
        "version": "2.1",
        "effective_date": "2026-08-10",
        "review_date": "2027-08-10",
        "owner": "CloudPulse DevOps Platform Team",
        "source": "CloudPulse GitHub Actions Runner Ops Runbook v2.1",
        "symptoms": [
            "GitHub Actions runner shows 'Offline' status in Settings > Actions > Runners",
            "Workflow queued but never picked up (stuck in 'Queued' state)",
            "Runner exits with: 'Runner lost communication with the server'",
            "DinD (Docker-in-Docker) builds fail: 'Cannot connect to the Docker daemon'",
            "self-hosted runner fails to start after host reboot",
            "github-actions-runner service not found",
        ],
        "procedure": """\
### Part A — Runner is Offline (Not Picking Up Jobs)

**Step 1: Check runner service status on the host**
```bash
# On the runner host VM/server:
sudo systemctl status actions.runner.<ORG>-<RUNNER_NAME>.service

# If service doesn't exist (runner registered but not installed as service):
cd /opt/actions-runner
./run.sh &  # Start manually (temporary)
```

**Step 2: Reinstall as systemd service (permanent fix)**
```bash
cd /opt/actions-runner

# Stop any running instance
sudo ./svc.sh stop

# Uninstall and reinstall
sudo ./svc.sh uninstall
sudo ./svc.sh install
sudo ./svc.sh start

# Verify
sudo systemctl status actions.runner.*.service
```

**Step 3: Runner token expired (registration token, not PAT)**
```bash
# In GitHub UI: Settings > Actions > Runners > "New self-hosted runner"
# Copy the new registration token, then re-register:
cd /opt/actions-runner
./config.sh remove --token <OLD_TOKEN>
./config.sh \
  --url https://github.com/<ORG>/<REPO> \
  --token <NEW_TOKEN> \
  --name cloudpulse-runner-01 \
  --labels self-hosted,linux,x64 \
  --unattended
sudo ./svc.sh install
sudo ./svc.sh start
```

---

### Part B — Docker-in-Docker (DinD) Build Failures

**Symptom:** `Cannot connect to the Docker daemon at unix:///var/run/docker.sock` inside a container job.

**Fix 1: Mount Docker socket (simplest)**
```yaml
# .github/workflows/build.yml
jobs:
  docker-build:
    runs-on: self-hosted
    steps:
      - uses: actions/checkout@v4
      - name: Build Docker image
        run: docker build -t myapp:${{ github.sha }} .
        # Ensure runner user is in 'docker' group on host (see SOP-DOCKER-SOCK-002)
```

**Fix 2: Use Docker DinD service container (GitHub-hosted style)**
```yaml
jobs:
  docker-build:
    runs-on: self-hosted
    services:
      dind:
        image: docker:24-dind
        options: --privileged
        env:
          DOCKER_TLS_CERTDIR: ""
    env:
      DOCKER_HOST: tcp://dind:2375
    steps:
      - uses: actions/checkout@v4
      - name: Build
        run: docker build -t myapp:${{ github.sha }} .
```

**Fix 3: Use Kaniko (rootless builds, no Docker daemon)**
```yaml
      - name: Build with Kaniko
        uses: int128/kaniko-action@v1
        with:
          push: true
          tags: ghcr.io/${{ github.repository }}:${{ github.sha }}
```

---

### Part C — Verify Runner Health
```bash
# Check runner version
cd /opt/actions-runner && ./run.sh --version

# Tail runner logs
sudo journalctl -u actions.runner.*.service -f --lines=50

# Check connectivity to GitHub
curl -I https://api.github.com
curl -I https://github.com
```
""",
        "escalation_criteria": "Escalate to DevOps Platform team if: (1) runner is behind a corporate proxy that is blocking api.github.com or objects.githubusercontent.com, (2) runner host is running out of disk space (Docker layer cache bloat — needs `docker system prune`), (3) runner token rotation is needed at organisation level (requires GitHub Admin).",
        "security_notes": "Never expose the runner registration token in logs. Self-hosted runners should run as a non-root service account. Use runner groups to restrict which repositories can use organisation-level runners. Enable audit logging in GitHub for all runner configuration changes.",
        "status": "Approved",
        "tags": ["github-actions", "runner", "self-hosted", "offline", "dind", "docker-in-docker", "cicd", "kaniko", "systemd"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 6. Corporate Proxy SSL Handshake & Zscaler CA Bundle
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-PROXY-CERT-006",
        "title": "Corporate Proxy SSL Handshake Failure & Zscaler CA Bundle Injection",
        "product": "Developer Tools",
        "category": "Network / Proxy",
        "subcategory": "TLS / Certificate Trust",
        "audience": "All CloudPulse Engineers",
        "version": "1.6",
        "effective_date": "2026-07-01",
        "review_date": "2027-07-01",
        "owner": "CloudPulse Network & Security Team",
        "source": "CloudPulse Corporate Network & TLS Operations Runbook v1.6",
        "symptoms": [
            "SSL: CERTIFICATE_VERIFY_FAILED error in Python/pip/curl",
            "unable to get local issuer certificate",
            "certificate signed by unknown authority",
            "x509: certificate signed by unknown authority in Go/Docker",
            "npm ERR! certificate has expired or self-signed certificate in certificate chain",
            "curl: (60) SSL certificate problem: unable to get local issuer certificate",
            "Docker pull fails with x509 error behind Zscaler",
        ],
        "procedure": """\
### Root Cause

Corporate proxies (Zscaler, BlueCoat, Netskope) perform SSL inspection (MITM) by re-signing all HTTPS traffic with their own CA certificate. Tools that bundle their own trust store (Python, Node.js, Docker, Go) reject this re-signed certificate.

---

### Phase 1 — Obtain the Corporate CA Certificate

```bash
# Extract from system trust store (Linux)
ls /usr/local/share/ca-certificates/   # Ubuntu/Debian
ls /etc/pki/ca-trust/source/anchors/   # RHEL/CentOS

# Export Zscaler CA using openssl
openssl s_client -connect example.com:443 -showcerts 2>/dev/null \
  | awk '/BEGIN CERTIFICATE/,/END CERTIFICATE/' > /tmp/corporate-ca.pem

# On corporate Mac
security find-certificate -a -p /Library/Keychains/System.keychain \
  | grep -A50 "Zscaler" > /tmp/corporate-ca.pem
```

---

### Phase 2 — Fix by Tool

**Python / pip:**
```bash
# Temporary (per command):
pip install <package> --cert /path/to/corporate-ca.pem

# Permanent (add to pip config):
pip config set global.cert /path/to/corporate-ca.pem

# For requests library:
export REQUESTS_CA_BUNDLE=/path/to/corporate-ca.pem

# For Python ssl:
export SSL_CERT_FILE=/path/to/corporate-ca.pem
```

**Node.js / npm:**
```bash
npm config set cafile /path/to/corporate-ca.pem
# OR:
export NODE_EXTRA_CA_CERTS=/path/to/corporate-ca.pem
```

**Docker:**
```bash
# Create docker cert directory for the registry
sudo mkdir -p /etc/docker/certs.d/<registry-host>/
sudo cp /path/to/corporate-ca.pem /etc/docker/certs.d/<registry-host>/ca.crt

# For global Docker daemon trust:
sudo cp /path/to/corporate-ca.pem /usr/local/share/ca-certificates/zscaler-root.crt
sudo update-ca-certificates
sudo systemctl restart docker
```

**Go binaries (Terraform, kubectl, etc.):**
```bash
# Go uses the OS trust store — updating system certs is sufficient
sudo cp /path/to/corporate-ca.pem /usr/local/share/ca-certificates/zscaler-root.crt
sudo update-ca-certificates
# OR set:
export SSL_CERT_DIR=/etc/ssl/certs
export SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt
```

**curl:**
```bash
curl --cacert /path/to/corporate-ca.pem https://example.com
# OR globally:
echo 'capath=/etc/ssl/certs' >> ~/.curlrc
```

---

### Phase 3 — Docker Build / CI Pipeline

In `Dockerfile` or CI workflow, inject the CA at build time:
```dockerfile
FROM ubuntu:22.04
COPY zscaler-root.crt /usr/local/share/ca-certificates/
RUN update-ca-certificates
```

In GitHub Actions:
```yaml
- name: Trust corporate CA
  run: |
    sudo cp ${{ secrets.CORP_CA_CERT }} /usr/local/share/ca-certificates/corp-ca.crt
    sudo update-ca-certificates
```

---

### Verify
```bash
curl -v https://registry.npmjs.org 2>&1 | grep "SSL connection\|Verify"
python3 -c "import urllib.request; urllib.request.urlopen('https://pypi.org')"
docker pull alpine
```
""",
        "escalation_criteria": "Escalate to Network & Security team if: (1) Zscaler root CA changes and tools start failing across the entire team simultaneously, (2) some endpoints are bypassed (not inspected) and the inconsistency causes build failures, (3) mutual TLS (mTLS) authentication is involved rather than just server-side certs.",
        "security_notes": "Never use `--insecure` / `-k` / `PYTHONHTTPSVERIFY=0` / `NODE_TLS_REJECT_UNAUTHORIZED=0` in production pipelines or shared environments. These disable ALL TLS validation. Use CA bundle injection instead. Disabling TLS validation violates the security policy and will trigger a security review.",
        "status": "Approved",
        "tags": ["ssl", "tls", "proxy", "zscaler", "certificate", "ca-bundle", "x509", "pip", "docker", "npm", "curl", "corporate-network"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 7. Kubernetes Ingress 502/504 & Readiness Probe Failure
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-K8S-INGRESS-007",
        "title": "Kubernetes Ingress 502/504 Gateway Errors & Readiness Probe Failures",
        "product": "Kubernetes",
        "category": "Container / SRE",
        "subcategory": "Ingress / Service Mesh",
        "audience": "All CloudPulse Engineers",
        "version": "2.0",
        "effective_date": "2026-08-20",
        "review_date": "2027-08-20",
        "owner": "CloudPulse Kubernetes SRE Team",
        "source": "CloudPulse K8s Ingress & Networking Runbook v2.0",
        "symptoms": [
            "Ingress returns 502 Bad Gateway",
            "Ingress returns 504 Gateway Timeout",
            "curl returns upstream connect error or disconnect/reset before headers",
            "Pod shows 0/1 READY — readiness probe failing",
            "Service endpoints show empty or no pods",
            "External DNS resolves but app is unreachable",
        ],
        "procedure": """\
### Decision Tree

```
502 Bad Gateway → upstream pod is crashing or refusing connections
504 Gateway Timeout → upstream pod is too slow, or no healthy endpoints
0/1 READY → readiness probe failing → pod exists but not in service endpoints
```

---

### Phase 1 — Verify Service → Pod Connectivity

**Step 1: Check endpoint slice**
```bash
kubectl get endpoints <service-name> -n <namespace>
# If ENDPOINTS shows <none> → no pods match the selector or all are NotReady
```

**Step 2: Check pod readiness**
```bash
kubectl get pods -n <namespace> -l app=<app-label>
# Look for 0/1 READY — readiness probe failing

kubectl describe pod <pod-name> -n <namespace> | grep -A10 "Readiness\|Conditions"
```

**Step 3: Diagnose readiness probe**
```bash
# Test the probe path manually from inside the pod
kubectl exec -it <pod-name> -n <namespace> -- \
  wget -qO- http://localhost:<PORT>/readyz
# OR for TCP probe:
kubectl exec -it <pod-name> -n <namespace> -- \
  nc -zv localhost <PORT>
```

If probe endpoint returns error → application startup issue (check logs):
```bash
kubectl logs <pod-name> -n <namespace> --previous
```

---

### Phase 2 — Fix Readiness Probe

**Too aggressive (app not ready before probe fires):**
```yaml
readinessProbe:
  httpGet:
    path: /readyz
    port: 8080
  initialDelaySeconds: 20    # Give app 20s to start
  periodSeconds: 5
  successThreshold: 1
  failureThreshold: 3
```

**Wrong port or path:**
```bash
kubectl describe svc <service-name> -n <namespace>
# Verify 'Port' and 'TargetPort' match pod's containerPort
```

---

### Phase 3 — Fix Ingress → Service Routing

**Check Ingress rules:**
```bash
kubectl describe ingress <ingress-name> -n <namespace>
# Verify: host, path, service name, and service port
```

**Check ingress-nginx controller logs:**
```bash
kubectl logs -n ingress-nginx \
  $(kubectl get pods -n ingress-nginx -l app.kubernetes.io/name=ingress-nginx -o jsonpath='{.items[0].metadata.name}') \
  --tail=50 | grep -i "error\|502\|504\|upstream"
```

**Common fixes:**

1. **Service port mismatch:**
```yaml
# Ingress backend:
backend:
  service:
    name: myapp-svc
    port:
      number: 80   # Must match Service spec.ports[].port, NOT targetPort
```

2. **Missing service selector / wrong labels:**
```bash
kubectl get svc myapp-svc -n <namespace> -o yaml | grep -A5 selector
kubectl get pods -n <namespace> --show-labels | grep app=myapp
# Labels on pods must match service selector exactly
```

3. **504 due to slow startup — increase proxy timeout:**
```yaml
# Ingress annotation (nginx):
metadata:
  annotations:
    nginx.ingress.kubernetes.io/proxy-connect-timeout: "60"
    nginx.ingress.kubernetes.io/proxy-send-timeout: "120"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "120"
```

---

### Phase 4 — Verify End-to-End
```bash
# Test directly against pod (bypasses Ingress)
kubectl port-forward pod/<pod-name> 8080:8080 -n <namespace>
curl http://localhost:8080/readyz

# Test via service (bypasses Ingress)
kubectl port-forward svc/<service-name> 8080:80 -n <namespace>
curl http://localhost:8080/

# Test via Ingress
curl -H "Host: <ingress-host>" http://<INGRESS_CONTROLLER_IP>/
```
""",
        "escalation_criteria": "Escalate to Kubernetes SRE team if: (1) ingress-nginx controller itself is crashing or OOMKilled (cluster-level issue), (2) 502s only occur intermittently and only for specific pods (network policy or CNI plugin issue), (3) service mesh (Istio/Linkerd) sidecar injection is interfering with the readiness probe.",
        "security_notes": "Ensure readiness probe paths do not expose sensitive information (stack traces, internal IPs, credentials). Use separate `/readyz` and `/healthz` endpoints — readiness for traffic routing, liveness for restart decisions. Do not expose metrics or debug endpoints via Ingress without authentication.",
        "status": "Approved",
        "tags": ["kubernetes", "k8s", "ingress", "502", "504", "readiness-probe", "nginx-ingress", "gateway-timeout", "service-mesh", "endpoints"],
        "usage_count": 0,
    },

    # ──────────────────────────────────────────────────────────────────────────
    # 8. Azure Service Principal Secret Expiration & Key Vault Access
    # ──────────────────────────────────────────────────────────────────────────
    {
        "article_id": "SOP-AZURE-SP-008",
        "title": "Azure Service Principal Secret Expiration & Key Vault Access Issues",
        "product": "Azure DevOps",
        "category": "Access / IAM",
        "subcategory": "Service Principal / Key Vault",
        "audience": "All CloudPulse Engineers",
        "version": "1.9",
        "effective_date": "2026-09-05",
        "review_date": "2027-09-05",
        "owner": "CloudPulse IAM Security Team",
        "source": "CloudPulse Azure Identity & Key Vault Operations Runbook v1.9",
        "symptoms": [
            "AADSTS7000215: Invalid client secret provided",
            "AADSTS700016: Application with identifier was not found in the tenant",
            "ClientSecretCredential.get_token failed: Client secret is expired",
            "Key Vault access denied: The user, group or application does not have secrets get permission",
            "Terraform azurerm provider: Error building AzureRM Client: Secret expired",
            "GitHub Actions Azure login step fails with client secret error",
        ],
        "procedure": """\
### Phase 1 — Confirm Secret Expiration

```bash
# Install Azure CLI if not present
az login

# List service principal credentials and their expiry
az ad app credential list \
  --id <APPLICATION_CLIENT_ID> \
  --query '[*].[keyId, endDateTime, displayName]' \
  --output table
```

If `endDateTime` is in the past → secret is expired.

---

### Phase 2 — Rotate the Service Principal Secret

**Step 1: Create a new client secret**
```bash
az ad app credential reset \
  --id <APPLICATION_CLIENT_ID> \
  --append \
  --years 1 \
  --display-name "cloudpulse-rotation-$(date +%Y%m%d)" \
  --query '{clientId: appId, clientSecret: password, tenantId: tenant}'
```

> **IMPORTANT:** Copy the `clientSecret` value NOW — Azure will not show it again.

**Step 2: Update the secret in all consumers**

In GitHub Actions:
- Go to: Repository → Settings → Secrets → Actions
- Update `AZURE_CLIENT_SECRET` with the new value

In Azure Key Vault:
```bash
az keyvault secret set \
  --vault-name cloudpulse-kv \
  --name "sp-client-secret" \
  --value "<NEW_SECRET>"
```

In Terraform:
```bash
# Update in .env or CI variables:
export ARM_CLIENT_SECRET="<NEW_SECRET>"
# OR in terraform.tfvars:
client_secret = "<NEW_SECRET>"
```

In Kubernetes Secret:
```bash
kubectl create secret generic azure-sp-secret \
  --from-literal=client-secret=<NEW_SECRET> \
  -n <namespace> \
  --dry-run=client -o yaml | kubectl apply -f -
```

**Step 3: Delete old expired secret**
```bash
az ad app credential delete \
  --id <APPLICATION_CLIENT_ID> \
  --key-id <OLD_KEY_ID>
```

---

### Phase 3 — Key Vault Access Denied

```bash
# Check current access policies
az keyvault show --name cloudpulse-kv \
  --query "properties.accessPolicies[*].[objectId, permissions]" \
  --output table

# Grant the service principal secret read access
az keyvault set-policy \
  --name cloudpulse-kv \
  --spn <APPLICATION_CLIENT_ID> \
  --secret-permissions get list

# If using RBAC model (not access policies):
az role assignment create \
  --role "Key Vault Secrets User" \
  --assignee <APPLICATION_CLIENT_ID> \
  --scope /subscriptions/<SUB_ID>/resourceGroups/<RG>/providers/Microsoft.KeyVault/vaults/cloudpulse-kv
```

---

### Phase 4 — Switch to Managed Identity (Recommended Long-Term)

Managed identities eliminate the need to manage client secrets:

```bash
# Enable system-assigned managed identity on AKS / Azure VM
az vm identity assign --name <VM_NAME> --resource-group <RG>

# Grant it Key Vault access
IDENTITY_OBJ_ID=$(az vm show --name <VM_NAME> --resource-group <RG> \
  --query "identity.principalId" --output tsv)

az keyvault set-policy \
  --name cloudpulse-kv \
  --object-id $IDENTITY_OBJ_ID \
  --secret-permissions get list
```

In application code, use DefaultAzureCredential (no secrets needed):
```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(vault_url="https://cloudpulse-kv.vault.azure.net/", credential=credential)
secret = client.get_secret("db-connection-string")
```

---

### Verify Resolution
```bash
# Test new secret works
az login \
  --service-principal \
  --username <CLIENT_ID> \
  --password <NEW_SECRET> \
  --tenant <TENANT_ID>

az keyvault secret show --name "sp-client-secret" --vault-name cloudpulse-kv
```
""",
        "escalation_criteria": "Escalate to IAM Security Team if: (1) the Application registration itself is deleted (AADSTS700016) — requires Azure AD admin to restore or recreate, (2) Key Vault is in a locked-down VNet and the service principal needs private endpoint access, (3) Conditional Access policies are blocking the service principal login from CI/CD IP ranges.",
        "security_notes": "Set Azure AD alerts for service principal secret expiry at 30 days and 7 days before expiration. Never store client secrets in code repositories or application config files — always use Key Vault references or environment variables injected at runtime. Prefer Managed Identity over client secrets for all Azure-hosted workloads. Rotate secrets immediately if they appear in logs or are suspected to be compromised.",
        "status": "Approved",
        "tags": ["azure", "service-principal", "client-secret", "key-vault", "managed-identity", "iam", "aad", "rotation", "terraform", "github-actions"],
        "usage_count": 0,
    },
]
