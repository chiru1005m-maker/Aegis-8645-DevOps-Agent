"""NPU Inference Node for LangGraph orchestration.

This module implements the npu_inference node that processes user prompts
using Llama-3.1-8B-Instruct on AMD Ryzen AI NPU via VitisAIExecutionProvider.
"""

import logging
import time
from typing import Dict, Any
from backend.langgraph.llama_graph_state import LlamaGraphState
from backend.config import settings
from backend.npu.engine import get_shared_engine

logger = logging.getLogger(__name__)


def npu_inference(state: LlamaGraphState) -> LlamaGraphState:
    """Execute NPU inference using Llama-3.1-8B-Instruct.
    
    This node processes the user's message using the local Llama model
    running on AMD Ryzen AI NPU with VitisAIExecutionProvider (X1 target).
    
    Args:
        state: Current LlamaGraphState with messages
        
    Returns:
        Updated LlamaGraphState with inference result and NPU stats
    """
    logger.info("=" * 70)
    logger.info("NODE: NPU Inference")
    logger.info("=" * 70)
    
    # Update current node
    state['current_node'] = 'npu_inference'
    
    try:
        # Get the last user message
        messages = state.get('messages', [])
        if not messages:
            logger.warning("No messages in state")
            state['error'] = "No messages to process"
            return state
        
        # Find the last user message
        user_message = None
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                user_message = msg.get('content', '')
                break
        
        if not user_message:
            logger.warning("No user message found")
            state['error'] = "No user message found"
            return state
        
        logger.info(f"Processing user message: {user_message[:100]}...")
        
        # Initialize NPU inference engine
        # This uses VitisAIExecutionProvider with X1 target for Hawk Point NPU
        max_length = int(state.get('metadata', {}).get('max_length', 512))
        engine = get_shared_engine(
            model_path=settings.model_path,
            use_mock=settings.mock_mode
        )
        
        # Check if we're in hardware mode
        if engine._mock_mode:
            logger.warning("Engine is in MOCK mode (no model file)")
            logger.warning("NPU hardware is configured but waiting for model")
        else:
            logger.info("Engine is in HARDWARE mode")
            logger.info("Using NPU Hawk Point with VitisAIExecutionProvider")
        
        # Run inference on NPU
        logger.info("Running NPU inference...")
        start_time = time.time()
        
        response, npu_stats = engine.run_inference(user_message, max_length=max_length)
        
        inference_time = (time.time() - start_time) * 1000
        
        logger.info(f"Inference completed in {inference_time:.2f}ms")
        logger.info(f"  NPU Latency: {npu_stats.get('latency_ms', 0):.2f}ms")
        util = npu_stats.get('utilization_percent')
        util_str = f"{util:.1f}%" if isinstance(util, (int, float)) else "N/A"
        logger.info(f"  NPU Utilization: {util_str}")
        
        # Update state with inference result
        state['inference_result'] = response
        
        # Add assistant message to conversation
        state['messages'].append({
            'role': 'assistant',
            'content': response
        })
        
        # Store initial NPU stats (will be updated by metrics_monitor)
        state['npu_metrics'] = {
            'inference_latency_ms': npu_stats.get('latency_ms', 0),
            'inference_utilization_percent': npu_stats.get('utilization_percent'),
            'provider': npu_stats.get('provider', engine.provider_name),
            'model_name': npu_stats.get('model_name', engine.model_name),
            'tokens_per_sec': npu_stats.get('tokens_per_sec'),
            'ttft_ms': npu_stats.get('ttft_ms'),
            'simulated': bool(npu_stats.get('simulated', False)),
            'inference_time_ms': inference_time,
            'timestamp': time.time()
        }
        
        # Update metadata
        metadata = dict(state.get('metadata', {}))
        metadata['last_inference_time'] = inference_time
        metadata['provider'] = npu_stats.get('provider', engine.provider_name)
        metadata['model_name'] = npu_stats.get('model_name', engine.model_name)
        metadata['tokens_per_sec'] = npu_stats.get('tokens_per_sec')
        metadata['ttft_ms'] = npu_stats.get('ttft_ms')
        metadata['simulated'] = bool(npu_stats.get('simulated', False))
        metadata['model_mode'] = 'mock' if metadata['simulated'] else 'hardware'
        state['metadata'] = metadata
        
        logger.info("NPU inference node completed successfully")
        
        return state
        
    except Exception as e:
        logger.error(f"Error in NPU inference node: {e}", exc_info=True)
        state['error'] = f"NPU inference failed: {str(e)}"
        state['inference_result'] = None
        return state
