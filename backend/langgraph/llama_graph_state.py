"""Enhanced GraphState for LangGraph orchestration with Llama-3.1-8B on NPU.

This module defines the state object for the LangGraph workflow that
orchestrates local Llama-3.1-8B-Instruct inference on Ryzen AI NPU.
"""

from typing import TypedDict, List, Dict, Any, Optional


class LlamaGraphState(TypedDict):
    """State object for LangGraph workflow with NPU orchestration.
    
    This TypedDict defines the structure of state that flows through
    the LangGraph nodes, tracking messages, NPU metrics, and execution flow.
    
    Attributes:
        messages: List of conversation messages (user prompts and model responses)
        current_node: Name of the currently executing node
        npu_metrics: Real-time NPU telemetry data from xrt-smi
        inference_result: Result from NPU inference
        error: Any error that occurred during execution
        metadata: Additional metadata about the execution
    """
    messages: List[Dict[str, str]]  # [{"role": "user/assistant", "content": "..."}]
    current_node: str
    npu_metrics: Dict[str, Any]  # Real-time NPU telemetry
    inference_result: Optional[str]
    error: Optional[str]
    metadata: Dict[str, Any]
