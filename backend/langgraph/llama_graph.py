"""LangGraph orchestration for Llama-3.1-8B on Ryzen AI NPU.

This module creates and configures the LangGraph workflow that orchestrates
local Llama-3.1-8B-Instruct inference on AMD Ryzen AI NPU with real-time
telemetry monitoring.
"""

import logging
from langgraph.graph import StateGraph, END
from backend.langgraph.llama_graph_state import LlamaGraphState
from backend.langgraph.npu_inference_node import npu_inference
from backend.langgraph.metrics_monitor_node import metrics_monitor

logger = logging.getLogger(__name__)


def create_llama_graph() -> StateGraph:
    """Create LangGraph workflow for NPU-based Llama inference.
    
    This function builds a LangGraph StateGraph that orchestrates:
    1. NPU Inference: Processes user prompts using Llama-3.1-8B on NPU
    2. Metrics Monitor: Collects real-time NPU telemetry using xrt-smi
    
    The graph ensures that every inference triggers a telemetry refresh,
    providing real-time NPU metrics to the UI.
    
    Returns:
        Compiled StateGraph ready for execution
    """
    logger.info("Creating LangGraph workflow for Llama-3.1-8B on NPU")
    
    # Create the graph with LlamaGraphState
    workflow = StateGraph(LlamaGraphState)
    
    # Add nodes
    workflow.add_node("npu_inference", npu_inference)
    workflow.add_node("metrics_monitor", metrics_monitor)
    
    # Define edges
    # Start -> NPU Inference
    workflow.set_entry_point("npu_inference")
    
    # NPU Inference -> Metrics Monitor
    # Every inference triggers telemetry collection
    workflow.add_edge("npu_inference", "metrics_monitor")
    
    # Metrics Monitor -> END
    workflow.add_edge("metrics_monitor", END)
    
    # Compile the graph
    app = workflow.compile()
    
    logger.info("LangGraph workflow created successfully")
    logger.info("  Entry point: npu_inference")
    logger.info("  Flow: npu_inference -> metrics_monitor -> END")
    
    return app


def run_llama_inference(user_message: str, max_length: int = 512) -> dict:
    """Run Llama inference with NPU telemetry monitoring.
    
    This is a convenience function that creates the graph, executes it
    with a user message, and returns the complete state with inference
    result and NPU metrics.
    
    Args:
        user_message: User's input message/prompt
        
    Returns:
        Dictionary containing:
            - inference_result: Model's response
            - npu_metrics: Real-time NPU telemetry
            - messages: Full conversation history
            - metadata: Execution metadata
    """
    logger.info("=" * 70)
    logger.info("LANGGRAPH EXECUTION: Llama-3.1-8B on Ryzen AI NPU")
    logger.info("=" * 70)
    logger.info(f"User message: {user_message[:100]}...")
    
    try:
        # Create the graph
        app = create_llama_graph()
        
        # Initialize state
        initial_state: LlamaGraphState = {
            'messages': [
                {'role': 'user', 'content': user_message}
            ],
            'current_node': 'start',
            'npu_metrics': {},
            'inference_result': None,
            'error': None,
            'metadata': {
                'user_message_length': len(user_message),
                'max_length': max_length,
            }
        }
        
        # Execute the graph
        logger.info("Executing LangGraph workflow...")
        final_state = app.invoke(initial_state)
        
        # Extract results
        result = {
            'inference_result': final_state.get('inference_result'),
            'npu_metrics': final_state.get('npu_metrics', {}),
            'messages': final_state.get('messages', []),
            'metadata': final_state.get('metadata', {}),
            'error': final_state.get('error')
        }
        
        if result['error']:
            logger.error(f"Workflow completed with error: {result['error']}")
        else:
            logger.info("Workflow completed successfully")
            logger.info(f"  Inference result length: {len(result['inference_result'] or '')}")
            logger.info(f"  NPU metrics collected: {len(result['npu_metrics'])}")
        
        return result
        
    except Exception as e:
        logger.error(f"Error executing LangGraph workflow: {e}", exc_info=True)
        return {
            'inference_result': None,
            'npu_metrics': {},
            'messages': [{'role': 'user', 'content': user_message}],
            'metadata': {},
            'error': str(e)
        }
