from __future__ import annotations

from typing import Any

from Backend.diagnostic_session import DiagnosticSession, SessionState, STATE_ORDER


class SessionManager:
    def __init__(self) -> None:
        self._sessions: dict[str, DiagnosticSession] = {}

    def create_session(self) -> DiagnosticSession:
        session = DiagnosticSession()
        self._sessions[session.session_id] = session
        return session

    def get_session(self, session_id: str) -> DiagnosticSession | None:
        return self._sessions.get(session_id)

    def require_session(self, session_id: str) -> DiagnosticSession:
        session = self.get_session(session_id)
        if session is None:
            raise KeyError(f"Session '{session_id}' not found.")
        return session

    def reset_session(self, session_id: str) -> DiagnosticSession:
        session = self.require_session(session_id)
        session.state = SessionState.NO_SESSION
        session.file_id = None
        session.target_column = None
        session.layer1_result = None
        session.layer2_result = None
        session.layer3_result = None
        session.layer4_result = None
        session.touch()
        return session

    def transition(self, session: DiagnosticSession, new_state: SessionState, *, allow_same: bool = True) -> DiagnosticSession:
        current_rank = STATE_ORDER[session.state]
        target_rank = STATE_ORDER[new_state]

        if allow_same and current_rank == target_rank:
            session.touch()
            return session

        if target_rank < current_rank:
            raise ValueError(f"Invalid backward transition from {session.state.value} to {new_state.value}.")

        if target_rank - current_rank > 1:
            raise ValueError(f"Invalid skipped transition from {session.state.value} to {new_state.value}.")

        session.state = new_state
        session.touch()
        return session

    def require_min_state(self, session: DiagnosticSession, required_state: SessionState) -> None:
        if STATE_ORDER[session.state] < STATE_ORDER[required_state]:
            raise ValueError(
                f"Session must be at least in state {required_state.value}, current state is {session.state.value}."
            )

    def set_file(self, session: DiagnosticSession, file_id: str) -> DiagnosticSession:
        if session.state != SessionState.NO_SESSION:
            raise ValueError("A new file can only be uploaded in NO_SESSION. Start a new session or reset the current one.")

        session.file_id = file_id
        session.target_column = None
        session.layer1_result = None
        session.layer2_result = None
        session.layer3_result = None
        session.layer4_result = None
        self.transition(session, SessionState.DATA_UPLOADED)
        return session

    def set_target(self, session: DiagnosticSession, target_column: str) -> DiagnosticSession:
        if session.state not in {SessionState.DATA_UPLOADED, SessionState.TARGET_SELECTED}:
            raise ValueError("Target column can only be selected after data upload and before Layer 1 execution.")

        session.target_column = target_column
        if session.state == SessionState.DATA_UPLOADED:
            self.transition(session, SessionState.TARGET_SELECTED)
        else:
            session.touch()
        return session

    def set_layer_result(self, session: DiagnosticSession, layer_name: str, result: dict[str, Any]) -> DiagnosticSession:
        if layer_name == "layer1":
            if session.state != SessionState.TARGET_SELECTED:
                raise ValueError("Layer 1 can only run after target selection.")
            session.layer1_result = result
            self.transition(session, SessionState.LAYER1_DONE)
        elif layer_name == "layer2":
            if session.state != SessionState.LAYER1_DONE:
                raise ValueError("Layer 2 can only run after Layer 1 is complete.")
            session.layer2_result = result
            self.transition(session, SessionState.LAYER2_DONE)
        elif layer_name == "layer3":
            if session.state != SessionState.LAYER2_DONE:
                raise ValueError("Layer 3 can only run after Layer 2 is complete.")
            session.layer3_result = result
            self.transition(session, SessionState.LAYER3_DONE)
        elif layer_name == "layer4":
            if session.state != SessionState.LAYER3_DONE:
                raise ValueError("Layer 4 can only run after Layer 3 is complete.")
            session.layer4_result = result
            self.transition(session, SessionState.LAYER4_DONE)
        else:
            raise ValueError(f"Unsupported layer '{layer_name}'.")
        return session


session_manager = SessionManager()
