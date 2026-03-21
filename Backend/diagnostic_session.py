from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, UTC
from enum import Enum
from typing import Any
import uuid


class SessionState(str, Enum):
    NO_SESSION = "NO_SESSION"
    DATA_UPLOADED = "DATA_UPLOADED"
    TARGET_SELECTED = "TARGET_SELECTED"
    LAYER1_DONE = "LAYER1_DONE"
    LAYER2_DONE = "LAYER2_DONE"
    LAYER3_DONE = "LAYER3_DONE"
    LAYER4_DONE = "LAYER4_DONE"
    MODEL_READY = "MODEL_READY"
    MODEL_EXECUTED = "MODEL_EXECUTED"


STATE_ORDER = {
    SessionState.NO_SESSION: 0,
    SessionState.DATA_UPLOADED: 1,
    SessionState.TARGET_SELECTED: 2,
    SessionState.LAYER1_DONE: 3,
    SessionState.LAYER2_DONE: 4,
    SessionState.LAYER3_DONE: 5,
    SessionState.LAYER4_DONE: 6,
    SessionState.MODEL_READY: 7,
    SessionState.MODEL_EXECUTED: 8,
}


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def derive_current_layer(state: SessionState) -> str:
    if state in {
        SessionState.NO_SESSION,
        SessionState.DATA_UPLOADED,
        SessionState.TARGET_SELECTED,
        SessionState.LAYER1_DONE,
    }:
        return "layer1"
    if state == SessionState.LAYER2_DONE:
        return "layer2"
    if state == SessionState.LAYER3_DONE:
        return "layer3"
    if state == SessionState.LAYER4_DONE:
        return "layer4"
    return "models"


@dataclass
class DiagnosticSession:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    state: SessionState = SessionState.NO_SESSION
    file_id: str | None = None
    target_column: str | None = None
    layer1_result: dict[str, Any] | None = None
    layer2_result: dict[str, Any] | None = None
    layer3_result: dict[str, Any] | None = None
    layer4_result: dict[str, Any] | None = None
    layer5_result: dict[str, Any] | None = None
    created_at: str = field(default_factory=now_iso)
    last_updated: str = field(default_factory=now_iso)

    def touch(self) -> None:
        self.last_updated = now_iso()

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "state": self.state.value,
            "current_state": self.state.value,
            "current_layer": derive_current_layer(self.state),
            "file_id": self.file_id,
            "target_column": self.target_column,
            "layer1_result": self.layer1_result,
            "layer2_result": self.layer2_result,
            "layer3_result": self.layer3_result,
            "layer4_result": self.layer4_result,
            "layer5_result": self.layer5_result,
            "created_at": self.created_at,
            "last_updated": self.last_updated,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DiagnosticSession":
        return cls(
            session_id=data.get("session_id") or str(uuid.uuid4()),
            state=SessionState(data.get("state") or data.get("current_state") or SessionState.NO_SESSION.value),
            file_id=data.get("file_id"),
            target_column=data.get("target_column"),
            layer1_result=data.get("layer1_result"),
            layer2_result=data.get("layer2_result"),
            layer3_result=data.get("layer3_result"),
            layer4_result=data.get("layer4_result"),
            layer5_result=data.get("layer5_result"),
            created_at=data.get("created_at") or now_iso(),
            last_updated=data.get("last_updated") or now_iso(),
        )
