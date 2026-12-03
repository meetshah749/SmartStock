from typing import Dict

from pydantic import BaseModel, Field


class ComponentStatus(BaseModel):
    status: str = Field(
        ..., description="Component status (healthy, degraded, unconfigured, error)"
    )
    details: str = Field(..., description="Descriptive detail of the component status")


class HealthCheckResponse(BaseModel):
    status: str = Field(..., description="Overall system health status (healthy, degraded, error)")
    app_name: str
    environment: str
    timestamp: str
    components: Dict[str, ComponentStatus]
