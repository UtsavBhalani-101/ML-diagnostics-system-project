"""
Session-scoped FastAPI backend for the diagnostics workflow.
"""
import json
import os
import re
from typing import Any, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from Backend.diagnostic_session import DiagnosticSession, SessionState
from Backend.file_support_check import (
    get_supported_extensions,
    load_dataframe_from_file,
    validate_and_load,
)
from Backend.session_manager import session_manager
from engine.Layer_1.pipeline import run_pipeline as run_layer1_pipeline
from engine.Layer_2.run_layer_2 import run_layer_2
from engine.Layer_3.recommendations import generate_layer_3_recommendations
from engine.Layer_4.decision import generate_layer_4_decision
from engine.Layer_5.pipeline import run_conditional_modeling


UPLOAD_DIR = "uploads"
RESULTS_DIR = "results"
os.makedirs(UPLOAD_DIR, exist_ok=True)
for layer_dir in ("layer_1", "layer_2", "layer_3", "layer_4", "layer_5"):
    os.makedirs(os.path.join(RESULTS_DIR, layer_dir), exist_ok=True)


def _layer_output_path(layer_name: str, session_id: str) -> str:
    return os.path.join(RESULTS_DIR, layer_name, f"{session_id}.json")


class ErrorResponse(BaseModel):
    detail: str


class FileValidationResponse(BaseModel):
    is_valid: bool
    filename: str
    extension: str
    saved: bool = False
    error: Optional[str] = None
    session_id: str
    state: str
    current_state: str
    current_layer: str


class SupportedExtensionsResponse(BaseModel):
    extensions: list[str]
    count: int


class SessionResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    file_id: Optional[str]
    target_column: Optional[str]
    layer1_result: Optional[dict[str, Any]]
    layer2_result: Optional[dict[str, Any]]
    layer3_result: Optional[dict[str, Any]]
    layer4_result: Optional[dict[str, Any]]
    layer5_result: Optional[dict[str, Any]]
    created_at: str
    last_updated: str


class SessionRequest(BaseModel):
    session_id: str = Field(..., min_length=1)


class TargetColumnRequest(SessionRequest):
    target_column: str = Field(..., min_length=1)

    @field_validator("target_column")
    @classmethod
    def validate_column_name(cls, v: str) -> str:
        pattern = r"^[a-zA-Z_][a-zA-Z0-9_\s\-\.]*$"
        if not re.match(pattern, v.strip()):
            raise ValueError(
                f"Invalid column name format: '{v}'. "
                "Column names must start with a letter or underscore and contain only "
                "letters, numbers, underscores, spaces, hyphens, or dots."
            )
        return v.strip()


class TargetColumnResponse(BaseModel):
    valid: bool
    target_column: str
    message: str
    available_columns: Optional[List[str]] = None
    state: str
    current_state: str
    current_layer: str


class DatasetColumnsResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    filename: str
    columns: List[str]
    column_count: int
    suggested_target: str


class Layer1OutputResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    data_loaded: bool
    shape: list[int]
    signals: dict[str, Any]
    logic: list[dict[str, Any]]
    final_output: dict[str, Any]
    status: str


class Layer2OutputResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    overall_status: str
    score: float
    critical_count: int
    warning_count: int
    phase_a: dict[str, Any]
    phase_b: dict[str, Any]
    summary: dict[str, Any]


class Layer3OutputResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    recommendations: List[dict[str, Any]]


class Layer4OutputResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    final_decision: str
    confidence: str
    reasoning: List[str]


class ModelResultItem(BaseModel):
    name: str
    metrics: dict[str, Any]
    status: str


class VisualizationPayload(BaseModel):
    type: str
    labels: Optional[List[str]] = None
    matrix: Optional[List[List[int]]] = None
    points: Optional[List[dict[str, float]]] = None


class Layer5OutputResponse(BaseModel):
    session_id: str
    state: str
    current_state: str
    current_layer: str
    task: Optional[str] = None
    status: str
    warning: Optional[str] = None
    models: List[ModelResultItem]
    best_model: Optional[str] = None
    best_model_valid: bool = False
    visualization: Optional[VisualizationPayload] = None
    insight: str
    baseline_rmse: Optional[float] = None
    target_std: Optional[float] = None


def can_run_model(decision: str) -> bool:
    normalized = str(decision).upper().strip()
    return normalized in {"WARNING", "PROCEED"}


def _session_to_response(session: DiagnosticSession) -> SessionResponse:
    return SessionResponse(**session.to_dict())


def _payload_with_session(payload: dict[str, Any], session: DiagnosticSession) -> dict[str, Any]:
    session_data = session.to_dict()
    return {
        **payload,
        "session_id": session_data["session_id"],
        "state": session_data["state"],
        "current_state": session_data["current_state"],
        "current_layer": session_data["current_layer"],
    }


def _require_session(session_id: str) -> DiagnosticSession:
    try:
        return session_manager.require_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


def _require_file_path(session: DiagnosticSession) -> str:
    if not session.file_id:
        raise HTTPException(status_code=400, detail="Session has no uploaded file.")

    file_path = os.path.join(UPLOAD_DIR, session.file_id)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=400, detail="Uploaded file no longer exists for this session.")
    return file_path


def _enforce_min_state(session: DiagnosticSession, required_state: SessionState) -> None:
    try:
        session_manager.require_min_state(session, required_state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


app = FastAPI(
    title="ML Diagnostics API",
    description="Session-scoped API for validating and analyzing machine learning datasets",
    version="2.0.0",
    redirect_slashes=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3001",
        "http://localhost:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def home():
    return {
        "message": "Welcome to ML Diagnostics API",
        "version": "2.0.0",
        "description": "Session-based API for validating and analyzing machine learning datasets",
        "endpoints": {
            "POST /sessions/new": "Create a new diagnostics session",
            "GET /sessions/{session_id}": "Fetch session state and stored results",
            "POST /sessions/{session_id}/reset": "Reset a session back to NO_SESSION",
            "POST /validate-file": "Upload and validate a data file for a session",
            "GET /dataset-columns": "View columns in uploaded dataset",
            "POST /set-target-column": "Set the target column for analysis",
            "POST /run-analysis": "Run Layer 1 analysis",
            "GET /layer-1-output": "Get Layer 1 results",
            "POST /diagnostics/layer2": "Run Layer 2 feature diagnostics",
            "GET /layer-2-output": "Get Layer 2 results",
            "POST /diagnostics/layer3": "Generate Layer 3 recommendations",
            "GET /layer-3-output": "Get Layer 3 results",
            "POST /diagnostics/layer4": "Generate Layer 4 readiness decision",
            "GET /layer-4-output": "Get Layer 4 results",
            "POST /diagnostics/layer5": "Run Layer 5 conditional baseline models",
            "GET /layer-5-output": "Get Layer 5 results",
        },
        "workflow": [
            "NO_SESSION -> DATA_UPLOADED -> TARGET_SELECTED -> LAYER1_DONE -> LAYER2_DONE -> LAYER3_DONE -> LAYER4_DONE -> MODEL_EXECUTED"
        ],
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/sessions/new", response_model=SessionResponse)
async def create_session() -> SessionResponse:
    session = session_manager.create_session()
    return _session_to_response(session)


@app.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str) -> SessionResponse:
    session = _require_session(session_id)
    return _session_to_response(session)


@app.post("/sessions/{session_id}/reset", response_model=SessionResponse)
async def reset_session(session_id: str) -> SessionResponse:
    session = _require_session(session_id)

    if session.file_id:
        file_path = os.path.join(UPLOAD_DIR, session.file_id)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    for layer_name in ("layer_1", "layer_2", "layer_3", "layer_4", "layer_5"):
        output_path = _layer_output_path(layer_name, session.session_id)
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except OSError:
                pass

    session = session_manager.reset_session(session_id)
    return _session_to_response(session)


@app.get("/supported-extensions", response_model=SupportedExtensionsResponse)
async def supported_extensions() -> SupportedExtensionsResponse:
    extensions = get_supported_extensions()
    return SupportedExtensionsResponse(extensions=extensions, count=len(extensions))


@app.post("/validate-file", response_model=FileValidationResponse)
async def validate_file(
    session_id: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
) -> FileValidationResponse:
    if file is None:
        raise HTTPException(status_code=400, detail="No file provided. Upload the dataset as multipart field 'file'.")

    session = _require_session(session_id.strip()) if session_id and session_id.strip() else session_manager.create_session()

    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    try:
        content = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {exc}") from exc

    result = validate_and_load(content, file.filename)
    saved = False

    if result["is_valid"]:
        stored_filename = f"{session.session_id}__{file.filename}"
        file_path = os.path.join(UPLOAD_DIR, stored_filename)

        try:
            with open(file_path, "wb") as f:
                f.write(content)
            session_manager.set_file(session, stored_filename)
            saved = True
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            result["error"] = f"File valid but failed to save: {exc}"

    return FileValidationResponse(
        **result,
        saved=saved,
        session_id=session.session_id,
        state=session.state.value,
        current_state=session.state.value,
        current_layer=session.to_dict()["current_layer"],
    )


@app.get("/dataset-columns", response_model=DatasetColumnsResponse)
async def get_dataset_columns(session_id: str) -> DatasetColumnsResponse:
    session = _require_session(session_id)
    _enforce_min_state(session, SessionState.DATA_UPLOADED)

    file_path = _require_file_path(session)

    try:
        df = load_dataframe_from_file(file_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to read dataset columns: {exc}") from exc

    columns = df.columns.tolist()
    return DatasetColumnsResponse(
        session_id=session.session_id,
        state=session.state.value,
        current_state=session.state.value,
        current_layer=session.to_dict()["current_layer"],
        filename=session.file_id or "",
        columns=columns,
        column_count=len(columns),
        suggested_target=columns[-1] if columns else "",
    )


@app.post("/set-target-column", response_model=TargetColumnResponse)
async def set_target_column(request: TargetColumnRequest) -> TargetColumnResponse:
    session = _require_session(request.session_id)
    _enforce_min_state(session, SessionState.DATA_UPLOADED)
    file_path = _require_file_path(session)

    try:
        df = load_dataframe_from_file(file_path)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to validate target column: {exc}") from exc

    columns = df.columns.tolist()
    target_col = request.target_column

    if target_col in columns:
        try:
            session_manager.set_target(session, target_col)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return TargetColumnResponse(
            valid=True,
            target_column=target_col,
            message=f"Target column '{target_col}' found and set successfully.",
            available_columns=None,
            state=session.state.value,
            current_state=session.state.value,
            current_layer=session.to_dict()["current_layer"],
        )

    lower_columns = {col.lower(): col for col in columns}
    if target_col.lower() in lower_columns:
        actual_col = lower_columns[target_col.lower()]
        try:
            session_manager.set_target(session, actual_col)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return TargetColumnResponse(
            valid=True,
            target_column=actual_col,
            message=f"Target column found as '{actual_col}' (case-insensitive match).",
            available_columns=None,
            state=session.state.value,
            current_state=session.state.value,
            current_layer=session.to_dict()["current_layer"],
        )

    return TargetColumnResponse(
        valid=False,
        target_column=target_col,
        message=f"Target column '{target_col}' not found in the dataset. Please choose from available columns.",
        available_columns=columns,
        state=session.state.value,
        current_state=session.state.value,
        current_layer=session.to_dict()["current_layer"],
    )


@app.post("/run-analysis", response_model=Layer1OutputResponse)
async def run_analysis(request: SessionRequest) -> Layer1OutputResponse:
    session = _require_session(request.session_id)
    file_path = _require_file_path(session)

    try:
        result = run_layer1_pipeline(file_path)
        if "shape" in result and isinstance(result["shape"], tuple):
            result["shape"] = list(result["shape"])
        session_manager.set_layer_result(session, "layer1", result)
        with open(_layer_output_path("layer_1", session.session_id), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=4, default=str)
        return Layer1OutputResponse(**_payload_with_session(result, session))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Layer 1 execution failed: {exc}") from exc


@app.get("/layer-1-output", response_model=Layer1OutputResponse)
async def get_layer1_output(session_id: str) -> Layer1OutputResponse:
    session = _require_session(session_id)
    _enforce_min_state(session, SessionState.LAYER1_DONE)

    if session.layer1_result is not None:
        return Layer1OutputResponse(**_payload_with_session(session.layer1_result, session))

    output_path = _layer_output_path("layer_1", session.session_id)
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail=f"Layer 1 output file not found at: {output_path}")

    with open(output_path, "r", encoding="utf-8") as f:
        output_data = json.load(f)
    session.layer1_result = output_data
    session.touch()
    return Layer1OutputResponse(**_payload_with_session(output_data, session))


@app.post("/diagnostics/layer2", response_model=Layer2OutputResponse)
async def run_layer2_diagnostics(request: SessionRequest) -> Layer2OutputResponse:
    session = _require_session(request.session_id)
    file_path = _require_file_path(session)

    if not session.target_column:
        raise HTTPException(status_code=400, detail="Target column must be selected before running Layer 2.")

    try:
        df = load_dataframe_from_file(file_path)
        result = run_layer_2(df, session.target_column)
        session_manager.set_layer_result(session, "layer2", result)
        with open(_layer_output_path("layer_2", session.session_id), "w", encoding="utf-8") as f:
            json.dump(result, f, indent=4, default=str)
        return Layer2OutputResponse(**_payload_with_session(result, session))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Layer 2 diagnostics failed: {exc}") from exc


@app.get("/layer-2-output", response_model=Layer2OutputResponse)
async def get_layer2_output(session_id: str) -> Layer2OutputResponse:
    session = _require_session(session_id)
    _enforce_min_state(session, SessionState.LAYER2_DONE)

    if session.layer2_result is not None:
        return Layer2OutputResponse(**_payload_with_session(session.layer2_result, session))

    output_path = _layer_output_path("layer_2", session.session_id)
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail=f"Layer 2 output file not found at: {output_path}")

    with open(output_path, "r", encoding="utf-8") as f:
        output_data = json.load(f)
    session.layer2_result = output_data
    session.touch()
    return Layer2OutputResponse(**_payload_with_session(output_data, session))


@app.post("/diagnostics/layer3", response_model=Layer3OutputResponse)
async def run_layer3_diagnostics(request: SessionRequest) -> Layer3OutputResponse:
    session = _require_session(request.session_id)
    _enforce_min_state(session, SessionState.LAYER2_DONE)

    if session.layer1_result is None or session.layer2_result is None:
        raise HTTPException(status_code=400, detail="Layer 1 and Layer 2 results are required before running Layer 3.")

    try:
        output = generate_layer_3_recommendations(session.layer1_result.get("final_output", {}), session.layer2_result)
        session_manager.set_layer_result(session, "layer3", output)
        with open(_layer_output_path("layer_3", session.session_id), "w", encoding="utf-8") as f:
            json.dump(output, f, indent=4, default=str)
        return Layer3OutputResponse(**_payload_with_session(output, session))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Layer 3 recommendation generation failed: {exc}") from exc


@app.get("/layer-3-output", response_model=Layer3OutputResponse)
async def get_layer3_output(session_id: str) -> Layer3OutputResponse:
    session = _require_session(session_id)
    _enforce_min_state(session, SessionState.LAYER3_DONE)

    if session.layer3_result is not None:
        return Layer3OutputResponse(**_payload_with_session(session.layer3_result, session))

    output_path = _layer_output_path("layer_3", session.session_id)
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail=f"Layer 3 output file not found at: {output_path}")

    with open(output_path, "r", encoding="utf-8") as f:
        output_data = json.load(f)
    session.layer3_result = output_data
    session.touch()
    return Layer3OutputResponse(**_payload_with_session(output_data, session))


@app.post("/diagnostics/layer4", response_model=Layer4OutputResponse)
async def run_layer4_decision(request: SessionRequest) -> Layer4OutputResponse:
    session = _require_session(request.session_id)
    _enforce_min_state(session, SessionState.LAYER3_DONE)

    if session.layer1_result is None or session.layer2_result is None or session.layer3_result is None:
        raise HTTPException(status_code=400, detail="Layer 1, Layer 2, and Layer 3 results are required before running Layer 4.")

    try:
        output = generate_layer_4_decision(session.layer1_result, session.layer2_result, session.layer3_result)
        session_manager.set_layer_result(session, "layer4", output)
        with open(_layer_output_path("layer_4", session.session_id), "w", encoding="utf-8") as f:
            json.dump(output, f, indent=4, default=str)
        return Layer4OutputResponse(**_payload_with_session(output, session))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Layer 4 decision generation failed: {exc}") from exc


@app.get("/layer-4-output", response_model=Layer4OutputResponse)
async def get_layer4_output(session_id: str) -> Layer4OutputResponse:
    session = _require_session(session_id)
    _enforce_min_state(session, SessionState.LAYER4_DONE)

    if session.layer4_result is not None:
        return Layer4OutputResponse(**_payload_with_session(session.layer4_result, session))

    output_path = _layer_output_path("layer_4", session.session_id)
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail=f"Layer 4 output file not found at: {output_path}")

    with open(output_path, "r", encoding="utf-8") as f:
        output_data = json.load(f)
    session.layer4_result = output_data
    session.touch()
    return Layer4OutputResponse(**_payload_with_session(output_data, session))


@app.post("/diagnostics/models", response_model=Layer5OutputResponse)
async def run_layer5_models(request: SessionRequest) -> Layer5OutputResponse:
    session = _require_session(request.session_id)
    _enforce_min_state(session, SessionState.LAYER4_DONE)

    if session.layer4_result is None:
        raise HTTPException(status_code=400, detail="Layer 4 decision is required before running Layer 5.")

    if not session.target_column:
        raise HTTPException(status_code=400, detail="A target column is required before running Layer 5.")

    file_path = _require_file_path(session)

    try:
        df = load_dataframe_from_file(file_path)
        decision = session.layer4_result.get("final_decision", "BLOCK")
        if not can_run_model(decision):
            raise HTTPException(status_code=400, detail="Modeling is disabled due to critical data issues")

        session_manager.prepare_model_execution(session)
        output = run_conditional_modeling(df, session.target_column, decision)
        session_manager.set_layer_result(session, "layer5", output)
        with open(_layer_output_path("layer_5", session.session_id), "w", encoding="utf-8") as f:
            json.dump(output, f, indent=4, default=str)
        return Layer5OutputResponse(**_payload_with_session(output, session))
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Layer 5 conditional modeling failed: {exc}") from exc


@app.get("/models-output", response_model=Layer5OutputResponse)
async def get_layer5_output(session_id: str) -> Layer5OutputResponse:
    session = _require_session(session_id)
    _enforce_min_state(session, SessionState.MODEL_EXECUTED)

    if session.layer5_result is not None:
        return Layer5OutputResponse(**_payload_with_session(session.layer5_result, session))

    output_path = _layer_output_path("layer_5", session.session_id)
    if not os.path.exists(output_path):
        raise HTTPException(status_code=404, detail=f"Layer 5 output file not found at: {output_path}")

    with open(output_path, "r", encoding="utf-8") as f:
        output_data = json.load(f)
    session.layer5_result = output_data
    session.touch()
    return Layer5OutputResponse(**_payload_with_session(output_data, session))
