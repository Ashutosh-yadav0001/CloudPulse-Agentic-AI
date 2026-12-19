import random
import uuid
from datetime import datetime, timedelta
from app.models.case import (
    SupportCase, ProductEnum, CategoryEnum, SeverityEnum,
    CaseStatusEnum, ResolutionTypeEnum, TargetQueueEnum
)
from app.database import list_cases, save_case

SAMPLE_USERS = [
    ("ENG-10291", "alex.chen@enterprise.com", "Senior DevOps Engineer"),
    ("ENG-20492", "priya.sharma@enterprise.com", "Platform SRE"),
    ("ENG-30112", "daniel.okonkwo@enterprise.com", "Cloud Infrastructure Architect"),
    ("ENG-40918", "sofia.martinez@enterprise.com", "Site Reliability Engineer"),
    ("ENG-50821", "james.kim@enterprise.com", "DevOps Team Lead"),
    ("ENG-60714", "lena.petrov@enterprise.com", "Kubernetes Engineer"),
    ("ENG-70331", "sam.patel@enterprise.com", "Full-Stack / DevOps Engineer"),
    ("ENG-80219", "taylor.nguyen@enterprise.com", "Security & IAM Engineer"),
]

CASE_TEMPLATES = [
    # Kubernetes cases
    (
        ProductEnum.KUBERNETES, CategoryEnum.CONTAINER_SRE,
        "Pod stuck in CrashLoopBackOff — Exit Code 137 (OOMKilled) in prod namespace",
        SeverityEnum.SEV1, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-K8S-CRASHLOOP-001"], TargetQueueEnum.KUBERNETES_SRE
    ),
    (
        ProductEnum.KUBERNETES, CategoryEnum.CONTAINER_SRE,
        "Deployment rollout stuck at 0/3 replicas — readiness probe returning 500",
        SeverityEnum.SEV2, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-K8S-CRASHLOOP-001", "SOP-K8S-INGRESS-007"], TargetQueueEnum.KUBERNETES_SRE
    ),
    (
        ProductEnum.KUBERNETES, CategoryEnum.CONTAINER_SRE,
        "Ingress returns 502 Bad Gateway for all routes after recent deploy",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-K8S-INGRESS-007"], TargetQueueEnum.KUBERNETES_SRE
    ),
    (
        ProductEnum.KUBERNETES, CategoryEnum.CONTAINER_SRE,
        "kubectl exec failing with 'error executing command in container'",
        SeverityEnum.SEV3, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-K8S-CRASHLOOP-001"], TargetQueueEnum.KUBERNETES_SRE
    ),
    (
        ProductEnum.KUBERNETES, CategoryEnum.INFRA_DEPLOYMENT,
        "Helm release stuck in pending-upgrade state after previous deployment failed",
        SeverityEnum.SEV2, CaseStatusEnum.HUMAN_HANDLING, ResolutionTypeEnum.ESCALATED,
        ["SOP-K8S-CRASHLOOP-001"], TargetQueueEnum.KUBERNETES_SRE
    ),

    # Docker cases
    (
        ProductEnum.DOCKER, CategoryEnum.CONTAINER_SRE,
        "Permission denied when running docker ps — /var/run/docker.sock access error",
        SeverityEnum.SEV2, CaseStatusEnum.CLOSED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-DOCKER-SOCK-002"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.DOCKER, CategoryEnum.CI_CD_PIPELINE,
        "CI pipeline Docker build fails with 'Cannot connect to the Docker daemon' on self-hosted runner",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-DOCKER-SOCK-002", "SOP-GHA-RUNNER-005"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.DOCKER, CategoryEnum.CONTAINER_SRE,
        "docker pull returns x509 certificate signed by unknown authority error",
        SeverityEnum.SEV3, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-PROXY-CERT-006"], TargetQueueEnum.DEVOPS_PLATFORM
    ),

    # AWS IAM / STS cases
    (
        ProductEnum.AWS_CLOUD, CategoryEnum.ACCESS_IAM,
        "ExpiredTokenException: STS AssumeRole fails in GitHub Actions OIDC workflow",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-AWS-IAM-STS-003"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),
    (
        ProductEnum.AWS_CLOUD, CategoryEnum.ACCESS_IAM,
        "AccessDenied: User not authorized to perform sts:AssumeRole for cross-account access",
        SeverityEnum.SEV2, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-AWS-IAM-STS-003"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),
    (
        ProductEnum.AWS_CLOUD, CategoryEnum.ACCESS_IAM,
        "S3 bucket access denied despite attached IAM policy allowing s3:GetObject",
        SeverityEnum.SEV3, CaseStatusEnum.HUMAN_HANDLING, ResolutionTypeEnum.ESCALATED,
        ["SOP-AWS-IAM-STS-003"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),

    # Terraform cases
    (
        ProductEnum.TERRAFORM, CategoryEnum.INFRA_DEPLOYMENT,
        "Terraform apply hangs — 'Error acquiring the state lock' in DynamoDB table",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-TF-STATE-LOCK-004"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.TERRAFORM, CategoryEnum.INFRA_DEPLOYMENT,
        "terraform init fails with backend configuration changed error after team migration to new S3 bucket",
        SeverityEnum.SEV3, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-TF-STATE-LOCK-004"], TargetQueueEnum.DEVOPS_PLATFORM
    ),

    # GitHub Actions cases
    (
        ProductEnum.GITHUB_ACTIONS, CategoryEnum.CI_CD_PIPELINE,
        "Self-hosted GitHub Actions runner shows Offline in repository settings",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-GHA-RUNNER-005"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.GITHUB_ACTIONS, CategoryEnum.CI_CD_PIPELINE,
        "GitHub Actions workflow queued but never picked up — runner not accepting jobs",
        SeverityEnum.SEV2, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-GHA-RUNNER-005"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.GITHUB_ACTIONS, CategoryEnum.CI_CD_PIPELINE,
        "OIDC token exchange fails in GitHub Actions AWS login step",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-AWS-IAM-STS-003", "SOP-GHA-RUNNER-005"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),

    # SSL / Network / Proxy cases
    (
        ProductEnum.DEVELOPER_TOOLS, CategoryEnum.NETWORK_PROXY,
        "pip install fails with SSL CERTIFICATE_VERIFY_FAILED behind corporate Zscaler proxy",
        SeverityEnum.SEV3, CaseStatusEnum.CLOSED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-PROXY-CERT-006"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.DEVELOPER_TOOLS, CategoryEnum.NETWORK_PROXY,
        "npm install throws 'certificate has expired' error on corporate network",
        SeverityEnum.SEV3, CaseStatusEnum.CLOSED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-PROXY-CERT-006"], TargetQueueEnum.DEVOPS_PLATFORM
    ),
    (
        ProductEnum.DEVELOPER_TOOLS, CategoryEnum.NETWORK_PROXY,
        "curl returns SSL certificate problem: unable to get local issuer certificate",
        SeverityEnum.SEV3, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-PROXY-CERT-006"], TargetQueueEnum.DEVOPS_PLATFORM
    ),

    # Azure Service Principal cases
    (
        ProductEnum.AZURE_DEVOPS, CategoryEnum.ACCESS_IAM,
        "AADSTS7000215: Invalid client secret — Azure SP secret expired in Terraform provider",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-AZURE-SP-008"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),
    (
        ProductEnum.AZURE_DEVOPS, CategoryEnum.ACCESS_IAM,
        "Key Vault access denied: Service Principal does not have secrets get permission",
        SeverityEnum.SEV2, CaseStatusEnum.CLOSED, ResolutionTypeEnum.GUIDANCE_PROVIDED,
        ["SOP-AZURE-SP-008"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),
    (
        ProductEnum.AZURE_DEVOPS, CategoryEnum.ACCESS_IAM,
        "GitHub Actions Azure login step fails with ClientSecretCredential expired error",
        SeverityEnum.SEV2, CaseStatusEnum.RESOLVED, ResolutionTypeEnum.AI_RESOLVED,
        ["SOP-AZURE-SP-008"], TargetQueueEnum.IAM_SECURITY_TEAM
    ),
]


def seed_cases(count: int = 120):
    """Seeds CloudPulse DevOps/SRE demo cases if fewer than 5 exist."""
    existing = list_cases()
    if len(existing) >= 5:
        print(f"[seed_cases] {len(existing)} cases already exist — skipping seed.")
        return

    seeded = 0
    target_count = max(count, len(CASE_TEMPLATES))
    for i in range(target_count):
        template = CASE_TEMPLATES[i % len(CASE_TEMPLATES)]
        product, category, description, severity, status, resolution, kb_ids, queue = template

        user = SAMPLE_USERS[i % len(SAMPLE_USERS)]
        user_id, user_email, user_role = user

        days_ago = random.randint(0, 60)
        hours_ago = random.randint(0, 23)
        created_at = (datetime.utcnow() - timedelta(days=days_ago, hours=hours_ago)).isoformat()
        updated_at = (datetime.utcnow() - timedelta(hours=random.randint(0, 48))).isoformat()
        closed_at = updated_at if status in [CaseStatusEnum.CLOSED, CaseStatusEnum.RESOLVED] else None

        case = SupportCase(
            case_id=f"CASE-{uuid.uuid4().hex[:8].upper()}",
            user_id=user_id,
            user_email=user_email,
            created_at=created_at,
            updated_at=updated_at,
            closed_at=closed_at,
            product=product,
            category=category,
            subcategory=None,
            severity=severity,
            status=status,
            resolution_type=resolution,
            summary=description[:120],
            user_description=description,
            knowledge_ids=kb_ids,
            target_queue=queue,
            resolution_text=(
                f"Resolved using runbook {kb_ids[0]}. Issue was diagnosed and resolved by Emma — CloudPulse SRE Copilot."
                if status == CaseStatusEnum.RESOLVED else None
            ),
        )
        save_case(case)
        seeded += 1

    print(f"[seed_cases] Seeded {seeded} CloudPulse DevOps/SRE demo cases.")


seed_historical_cases = seed_cases
