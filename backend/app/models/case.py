from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime
from pydantic import BaseModel, Field


class ProductEnum(str, Enum):
    AWS_CLOUD = "AWS Cloud"
    KUBERNETES = "Kubernetes"
    DOCKER = "Docker"
    TERRAFORM = "Terraform"
    GITHUB_ACTIONS = "GitHub Actions"
    AZURE_DEVOPS = "Azure DevOps"
    DEVELOPER_TOOLS = "Developer Tools"
    CROSS_PRODUCT = "Cross-product"
    OTHER = "Other/Unknown"

    # Backward compatibility aliases
    CHATGPT_ENTERPRISE = "AWS Cloud"
    CODEX = "Developer Tools"
    WORK = "Kubernetes"
    OPENAI_API = "AWS Cloud"

    @classmethod
    def _missing_(cls, value):
        val_lower = str(value).lower()
        if "k8s" in val_lower or "kube" in val_lower:
            return cls.KUBERNETES
        if "docker" in val_lower:
            return cls.DOCKER
        if "aws" in val_lower:
            return cls.AWS_CLOUD
        if "azure" in val_lower:
            return cls.AZURE_DEVOPS
        if "terraform" in val_lower or "tf" in val_lower:
            return cls.TERRAFORM
        if "github" in val_lower or "action" in val_lower:
            return cls.GITHUB_ACTIONS
        if "dev" in val_lower or "tool" in val_lower:
            return cls.DEVELOPER_TOOLS
        return cls.OTHER


class CategoryEnum(str, Enum):
    ACCESS_IAM = "Access / IAM"
    CONTAINER_SRE = "Container / SRE"
    CI_CD_PIPELINE = "CI/CD Pipeline"
    INFRA_DEPLOYMENT = "Infrastructure / Deployment"
    NETWORK_PROXY = "Network / Proxy"
    AUTHENTICATION = "Authentication"
    ERROR_PERFORMANCE = "Error / Performance"
    SECURITY_PRIVACY = "Security / Privacy"
    VENDOR_OUTAGE = "Vendor / Outage"
    OTHER = "Other"

    # Backward compatibility aliases
    ACCESS = "Access / IAM"
    FEATURE_HOW_TO = "Infrastructure / Deployment"
    BILLING_CHARGEBACK = "Access / IAM"
    CODEX = "Container / SRE"
    WORK = "Container / SRE"
    API = "Access / IAM"

    @classmethod
    def _missing_(cls, value):
        val_lower = str(value).lower()
        if "iam" in val_lower or "access" in val_lower:
            return cls.ACCESS_IAM
        if "container" in val_lower or "sre" in val_lower:
            return cls.CONTAINER_SRE
        if "ci" in val_lower or "pipeline" in val_lower:
            return cls.CI_CD_PIPELINE
        if "infra" in val_lower or "deploy" in val_lower:
            return cls.INFRA_DEPLOYMENT
        if "network" in val_lower or "proxy" in val_lower:
            return cls.NETWORK_PROXY
        if "auth" in val_lower:
            return cls.AUTHENTICATION
        if "error" in val_lower or "perf" in val_lower:
            return cls.ERROR_PERFORMANCE
        if "sec" in val_lower or "priv" in val_lower:
            return cls.SECURITY_PRIVACY
        if "outage" in val_lower or "vendor" in val_lower:
            return cls.VENDOR_OUTAGE
        return cls.OTHER


class SeverityEnum(str, Enum):
    SEV1 = "Sev 1"
    SEV2 = "Sev 2"
    SEV3 = "Sev 3"
    SEV4 = "Sev 4"


class CaseStatusEnum(str, Enum):
    NEW = "New"
    AI_HANDLING = "AI Handling"
    AWAITING_USER = "Awaiting User"
    HUMAN_HANDLING = "Human Handling"
    RESOLVED = "Resolved"
    CLOSED = "Closed"
    ESCALATED = "Escalated"


class ResolutionTypeEnum(str, Enum):
    AI_RESOLVED = "AI Resolved"
    GUIDANCE_PROVIDED = "Guidance Provided"
    HUMAN_RESOLVED = "Human Resolved"
    ESCALATED = "Escalated"
    PRODUCT_ISSUE = "Product Issue"
    KNOWLEDGE_GAP = "Knowledge Gap"
    DUPLICATE = "Duplicate"
    UNABLE_TO_RESOLVE = "Unable to Resolve"

    @classmethod
    def _missing_(cls, value):
        if str(value).lower() in ["resolved by human", "human resolved"]:
            return cls.HUMAN_RESOLVED
        return cls.GUIDANCE_PROVIDED


class TargetQueueEnum(str, Enum):
    CLOUD_INFRA_L2 = "Cloud Infra L2"
    KUBERNETES_SRE = "Kubernetes SRE"
    IAM_SECURITY_TEAM = "IAM Security Team"
    DEVOPS_PLATFORM = "DevOps Platform"
    NETWORK_PROXY = "Network / Proxy"
    UNASSIGNED = "Unassigned"

    @classmethod
    def _missing_(cls, value):
        val_lower = str(value).lower()
        if "k8s" in val_lower or "kube" in val_lower or "sre" in val_lower:
            return cls.KUBERNETES_SRE
        if "cloud" in val_lower or "infra" in val_lower or "ops" in val_lower:
            return cls.CLOUD_INFRA_L2
        if "iam" in val_lower or "sec" in val_lower:
            return cls.IAM_SECURITY_TEAM
        if "devops" in val_lower or "platform" in val_lower:
            return cls.DEVOPS_PLATFORM
        if "proxy" in val_lower or "net" in val_lower:
            return cls.NETWORK_PROXY
        return cls.UNASSIGNED


# Data Models
class AgentTraceStep(BaseModel):
    agent: str
    action: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    details: Dict[str, Any] = Field(default_factory=dict)
    confidence: Optional[float] = None


class CaseEvent(BaseModel):
    event_id: Optional[str] = None
    case_id: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    event_type: str  # message, triage, diagnostic, handoff, resolve, feedback
    sender: str  # user, ai, resolver, system
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SupportCase(BaseModel):
    case_id: str
    user_id: str
    user_email: str
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    closed_at: Optional[str] = None

    product: ProductEnum = ProductEnum.OTHER
    category: CategoryEnum = CategoryEnum.OTHER
    subcategory: Optional[str] = None
    severity: SeverityEnum = SeverityEnum.SEV3
    status: CaseStatusEnum = CaseStatusEnum.NEW
    resolution_type: Optional[ResolutionTypeEnum] = None

    summary: str = ""
    user_description: str = ""
    knowledge_ids: List[str] = Field(default_factory=list)
    diagnostics: Dict[str, Any] = Field(default_factory=dict)
    
    target_queue: TargetQueueEnum = TargetQueueEnum.UNASSIGNED
    human_owner: Optional[str] = None
    resolution_text: Optional[str] = None

    feedback: Optional[Dict[str, Any]] = None
    kb_gap_flag: bool = False
    repeat_issue_key: Optional[str] = None
    trace_id: Optional[str] = None


class ChatRequest(BaseModel):
    case_id: Optional[str] = None
    message: str
    user_id: str = "ENG-98214"
    user_email: str = "dev.engineer@enterprise.com"
    user_role: str = "DevOps Engineer"
    has_chatgpt_seat: bool = True  # All CloudPulse engineers have access


class SupervisorDecision(BaseModel):
    case_id: str
    product: str
    category: str
    subcategory: Optional[str] = None
    severity: str
    confidence: float = 0.95
    next_action: str = "retrieve_knowledge"
    knowledge_required: bool = True
    human_handoff: bool = False
    resolution_type: Optional[str] = None
    user_message: str = ""


class ChatResponse(BaseModel):
    case_id: str
    reply: str
    product: ProductEnum
    category: CategoryEnum
    severity: SeverityEnum
    status: CaseStatusEnum
    resolution_type: Optional[ResolutionTypeEnum] = None
    supervisor_decision: Optional[SupervisorDecision] = None
    citations: List[Dict[str, Any]] = Field(default_factory=list)
    trace_steps: List[AgentTraceStep] = Field(default_factory=list)
    suggested_actions: List[str] = Field(default_factory=list)
    can_escalate: bool = True


class KnowledgeArticle(BaseModel):
    article_id: str
    title: str
    product: str
    category: str
    subcategory: Optional[str] = None
    audience: str = "All CloudPulse Engineers"
    version: str = "1.0"
    effective_date: str
    review_date: str
    owner: str
    source: str
    symptoms: List[str]
    procedure: str
    escalation_criteria: str
    security_notes: str
    status: str = "Approved"  # Approved, Draft, Quarantined
    tags: List[str] = Field(default_factory=list)
    usage_count: int = 0
