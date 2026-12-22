"""
End User Session Management

DEMO ONLY - NOT FOR PRODUCTION USE
Synthetic applicant state is separate from the Entra session.
"""

import uuid
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
import json
from typing import Any, Dict, Optional

from app.config import load_settings
from app.pilot_state import PilotState


@dataclass
class EndUserProfile:
    """End user profile created during mock login."""
    first_name: str
    last_name: str
    date_of_birth: date
    biological_sex: str = "unknown"  # 'male', 'female', 'unknown'
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"
    
    @property
    def age(self) -> int:
        return (date.today() - self.date_of_birth).days // 365


@dataclass
class EndUserSession:
    """
    End user session state.
    
    Tracks the user's progress through the demo flow:
    1. Login (creates user profile)
    2. Apple Health connection (synthetic data)
    3. Application creation
    4. Risk analysis
    """
    session_id: str
    user_id: str
    profile: EndUserProfile
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    owner_object_id: str = "local-demo"
    
    # Flow state
    apple_health_connected: bool = False
    apple_health_data: Optional[Dict[str, Any]] = None
    apple_health_consent_timestamp: Optional[datetime] = None
    
    # Application state
    application_id: Optional[str] = None
    application_created_at: Optional[datetime] = None
    
    # Analysis state
    risk_analysis_completed: bool = False
    risk_analysis_workflow_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary for API responses."""
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "profile": {
                "first_name": self.profile.first_name,
                "last_name": self.profile.last_name,
                "full_name": self.profile.full_name,
                "date_of_birth": self.profile.date_of_birth.isoformat(),
                "age": self.profile.age,
                "biological_sex": self.profile.biological_sex,
            },
            "created_at": self.created_at.isoformat(),
            "apple_health_connected": self.apple_health_connected,
            "apple_health_consent_timestamp": (
                self.apple_health_consent_timestamp.isoformat() 
                if self.apple_health_consent_timestamp else None
            ),
            "application_id": self.application_id,
            "application_created_at": (
                self.application_created_at.isoformat()
                if self.application_created_at else None
            ),
            "risk_analysis_completed": self.risk_analysis_completed,
            "risk_analysis_workflow_id": self.risk_analysis_workflow_id,
            "flow_state": self._get_flow_state(),
        }
    
    def _get_flow_state(self) -> str:
        """Determine current state in the user flow."""
        if self.risk_analysis_completed:
            return "completed"
        if self.application_id:
            return "application_created"
        if self.apple_health_connected:
            return "health_connected"
        return "logged_in"


class EndUserSessionStore:
    """
    Persist synthetic session state under the signed-in user's partition.
    """

    @staticmethod
    def _state() -> PilotState:
        return PilotState(load_settings().app.storage_root)
    
    def create_session(
        self,
        first_name: str,
        last_name: str,
        date_of_birth: date,
        biological_sex: str = "unknown",
        owner_object_id: str = "local-demo",
    ) -> EndUserSession:
        """
        Create a new end-user session.
        
        Args:
            first_name: User's first name
            last_name: User's last name
            date_of_birth: User's date of birth
            biological_sex: Biological sex for actuarial purposes
            
        Returns:
            New EndUserSession object
        """
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        user_id = f"eu_{uuid.uuid4().hex[:8]}"
        
        profile = EndUserProfile(
            first_name=first_name,
            last_name=last_name,
            date_of_birth=date_of_birth,
            biological_sex=biological_sex,
        )
        
        session = EndUserSession(
            session_id=session_id,
            user_id=user_id,
            profile=profile,
            owner_object_id=owner_object_id,
        )
        self.update_session(session)
        return session

    def get_session(self, session_id: str, owner_object_id: str = "local-demo") -> Optional[EndUserSession]:
        record = self._state().get("session", owner_object_id, session_id)
        if record is None:
            return None
        profile = record.pop("profile")
        profile["date_of_birth"] = date.fromisoformat(profile["date_of_birth"])
        for name in ("created_at", "apple_health_consent_timestamp", "application_created_at"):
            if record.get(name):
                record[name] = datetime.fromisoformat(record[name])
        return EndUserSession(profile=EndUserProfile(**profile), **record)

    def update_session(self, session: EndUserSession) -> None:
        payload = json.loads(json.dumps(asdict(session), default=lambda value: value.isoformat()))
        self._state().put("session", session.owner_object_id, session.session_id, payload)

    def delete_session(self, session_id: str, owner_object_id: str = "local-demo") -> bool:
        return self._state().delete("session", owner_object_id, session_id)


# Global session store instance
user_session_store = EndUserSessionStore()
