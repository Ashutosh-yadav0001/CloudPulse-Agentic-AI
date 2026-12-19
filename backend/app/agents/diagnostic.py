"""
CloudPulse Enterprise Agentic SRE & Cloud Support Hub
DiagnosticAgent — Safe read-only diagnostic probes for Cloud/DevOps/SRE contexts.
Covers: Docker socket, Kubernetes cluster reachability, AWS credentials, and corporate SSL proxy.
"""
from typing import Dict, Any
import os
import shutil


class DiagnosticAgent:
    """
    Executes safe, read-only diagnostic checks for CloudPulse SRE & Cloud domains.
    Never executes arbitrary commands or asks for passwords.
    All probes are informational — they inspect environment state, not modify it.
    """

    @staticmethod
    def run_docker_diagnostics(message: str) -> Dict[str, Any]:
        """
        Probes Docker environment for common access and daemon issues.
        Checks: docker binary, socket permissions, user group membership.
        """
        checks = []

        # 1. Docker binary present
        docker_bin = shutil.which("docker")
        checks.append({
            "check": "Docker binary available in PATH",
            "status": "Passed" if docker_bin else "Failed",
            "detail": f"Found at {docker_bin}" if docker_bin else "docker not found in PATH — install Docker Desktop or docker-ce",
        })

        # 2. Docker socket exists
        socket_path = "/var/run/docker.sock"
        socket_exists = os.path.exists(socket_path)
        checks.append({
            "check": f"Docker socket exists ({socket_path})",
            "status": "Passed" if socket_exists else "Warning",
            "detail": (
                "Socket present — check permissions with: ls -la /var/run/docker.sock"
                if socket_exists
                else "Socket not found — Docker daemon may not be running. Run: sudo systemctl start docker"
            ),
        })

        # 3. User group hint
        checks.append({
            "check": "Current user docker group membership",
            "status": "Info",
            "detail": "Run `groups` or `id` to verify. If 'docker' is missing, run: sudo usermod -aG docker $USER && newgrp docker",
        })

        # 4. DOCKER_HOST env var
        docker_host = os.environ.get("DOCKER_HOST", "")
        checks.append({
            "check": "DOCKER_HOST environment variable",
            "status": "Info",
            "detail": f"DOCKER_HOST={docker_host!r}" if docker_host else "Not set — using default unix:///var/run/docker.sock",
        })

        return {
            "probe_name": "Docker Environment & Socket Access Probe",
            "checks_performed": checks,
            "recommended_fix": (
                "Most common fix: sudo usermod -aG docker $USER && newgrp docker. "
                "In CI/CD: ensure runner user is in docker group or chmod 666 /var/run/docker.sock. "
                "See SOP-DOCKER-SOCK-002 for full resolution steps."
            ),
        }

    @staticmethod
    def run_kubernetes_diagnostics(message: str) -> Dict[str, Any]:
        """
        Probes Kubernetes environment — kubectl binary, kubeconfig, and cluster connectivity hints.
        """
        checks = []

        # 1. kubectl binary
        kubectl_bin = shutil.which("kubectl")
        checks.append({
            "check": "kubectl binary available",
            "status": "Passed" if kubectl_bin else "Failed",
            "detail": f"Found at {kubectl_bin}" if kubectl_bin else "kubectl not found. Install from https://kubernetes.io/docs/tasks/tools/",
        })

        # 2. KUBECONFIG env var
        kubeconfig = os.environ.get("KUBECONFIG", os.path.expanduser("~/.kube/config"))
        kubeconfig_exists = os.path.exists(kubeconfig)
        checks.append({
            "check": "kubeconfig file exists",
            "status": "Passed" if kubeconfig_exists else "Warning",
            "detail": f"kubeconfig at: {kubeconfig}" if kubeconfig_exists else f"kubeconfig not found at {kubeconfig}. Run: aws eks update-kubeconfig OR az aks get-credentials",
        })

        # 3. Namespace hint from message
        ns_hint = "default"
        if "namespace" in message.lower() or "-n " in message:
            import re
            m = re.search(r'-n\s+(\S+)', message)
            if m:
                ns_hint = m.group(1)
        checks.append({
            "check": "Target namespace detected",
            "status": "Info",
            "detail": f"Detected namespace hint: '{ns_hint}'. Always pass -n <namespace> explicitly with kubectl commands.",
        })

        # 4. Common kubectl commands tip
        checks.append({
            "check": "Recommended triage commands",
            "status": "Info",
            "detail": (
                "kubectl get pods -n <ns> -o wide | "
                "kubectl describe pod <pod> -n <ns> | "
                "kubectl logs <pod> -n <ns> --previous | "
                "kubectl get events -n <ns> --sort-by=.lastTimestamp"
            ),
        })

        return {
            "probe_name": "Kubernetes Environment & Cluster Connectivity Probe",
            "checks_performed": checks,
            "recommended_fix": (
                "For CrashLoopBackOff: kubectl logs <pod> --previous to see crash reason. "
                "For OOMKilled: increase memory limits in Deployment spec. "
                "See SOP-K8S-CRASHLOOP-001 and SOP-K8S-INGRESS-007 for full runbooks."
            ),
        }

    @staticmethod
    def run_aws_credentials_diagnostics(message: str) -> Dict[str, Any]:
        """
        Probes AWS credential configuration — env vars, config file, and STS hint.
        """
        checks = []

        # 1. AWS CLI binary
        aws_bin = shutil.which("aws")
        checks.append({
            "check": "AWS CLI binary available",
            "status": "Passed" if aws_bin else "Warning",
            "detail": f"Found at {aws_bin}" if aws_bin else "aws CLI not found. Install from https://aws.amazon.com/cli/",
        })

        # 2. AWS env vars (masked)
        access_key = os.environ.get("AWS_ACCESS_KEY_ID", "")
        session_token = os.environ.get("AWS_SESSION_TOKEN", "")
        checks.append({
            "check": "AWS_ACCESS_KEY_ID environment variable",
            "status": "Passed" if access_key else "Warning",
            "detail": f"Set (AKIA****{access_key[-4:]})" if access_key else "Not set — using ~/.aws/credentials or instance role",
        })
        checks.append({
            "check": "AWS_SESSION_TOKEN (STS temporary credentials)",
            "status": "Info" if session_token else "Info",
            "detail": "Session token present (STS assumed-role credentials)" if session_token else "No session token — using long-term IAM user keys or instance profile",
        })

        # 3. AWS config file
        aws_config = os.path.expanduser("~/.aws/config")
        checks.append({
            "check": "~/.aws/config file exists",
            "status": "Passed" if os.path.exists(aws_config) else "Warning",
            "detail": "AWS config present" if os.path.exists(aws_config) else "No ~/.aws/config — run `aws configure` or set env vars",
        })

        # 4. Recommended verification
        checks.append({
            "check": "Recommended verification command",
            "status": "Info",
            "detail": "Run: aws sts get-caller-identity — to confirm which identity/role is active and whether token is valid",
        })

        return {
            "probe_name": "AWS Credentials & IAM Configuration Probe",
            "checks_performed": checks,
            "recommended_fix": (
                "If token expired: re-run `aws sts assume-role` or use OIDC federation for CI/CD. "
                "For cross-account errors: verify trust policy on the target role allows the source account. "
                "See SOP-AWS-IAM-STS-003 for full resolution steps."
            ),
        }

    @staticmethod
    def run_proxy_ssl_diagnostics(message: str) -> Dict[str, Any]:
        """
        Probes corporate SSL proxy configuration — env vars, CA bundle hints.
        """
        checks = []

        # 1. Proxy env vars
        http_proxy = os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy", "")
        https_proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy", "")
        checks.append({
            "check": "HTTP_PROXY environment variable",
            "status": "Passed" if http_proxy else "Warning",
            "detail": f"HTTP_PROXY={http_proxy}" if http_proxy else "Not set — may need HTTP_PROXY=http://proxy.corp:8080",
        })
        checks.append({
            "check": "HTTPS_PROXY environment variable",
            "status": "Passed" if https_proxy else "Warning",
            "detail": f"HTTPS_PROXY={https_proxy}" if https_proxy else "Not set — SSL traffic may not route through corporate proxy",
        })

        # 2. CA bundle
        ssl_cert_file = os.environ.get("SSL_CERT_FILE", "")
        requests_ca = os.environ.get("REQUESTS_CA_BUNDLE", "")
        checks.append({
            "check": "SSL_CERT_FILE / REQUESTS_CA_BUNDLE",
            "status": "Passed" if (ssl_cert_file or requests_ca) else "Warning",
            "detail": f"SSL_CERT_FILE={ssl_cert_file or requests_ca}" if (ssl_cert_file or requests_ca) else "Not set — Python/curl may reject Zscaler MITM cert. Export: REQUESTS_CA_BUNDLE=/path/to/zscaler-root.pem",
        })

        # 3. System CA bundle
        ca_bundle_paths = [
            "/etc/ssl/certs/ca-certificates.crt",  # Debian/Ubuntu
            "/etc/pki/tls/certs/ca-bundle.crt",    # RHEL/CentOS
        ]
        found_ca = next((p for p in ca_bundle_paths if os.path.exists(p)), None)
        checks.append({
            "check": "System CA certificate bundle",
            "status": "Passed" if found_ca else "Warning",
            "detail": f"Found at {found_ca}" if found_ca else "System CA bundle not found — corporate CA may not be installed",
        })

        return {
            "probe_name": "Corporate SSL Proxy & CA Certificate Probe",
            "checks_performed": checks,
            "recommended_fix": (
                "Add corporate CA: sudo cp zscaler-root.crt /usr/local/share/ca-certificates/ && sudo update-ca-certificates. "
                "For Python: pip config set global.cert /path/to/ca.pem. "
                "For Docker: copy cert to /etc/docker/certs.d/<registry>/ca.crt. "
                "NEVER use --insecure or PYTHONHTTPSVERIFY=0. See SOP-PROXY-CERT-006."
            ),
        }
