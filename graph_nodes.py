import asyncio
from typing import Dict, Any, Callable
from graph_engine import GraphState

async def observe_node(state: GraphState) -> GraphState:
    """Runs the stop/oracle command inside the sandbox."""
    # In a real implementation, this would spawn the oracle process
    # For now, it updates the state based on mock or real evaluation
    state.iterations_count = getattr(state, "iterations_count", 0) + 1
    
    # Store artifact of observation
    state.artifacts.append({"type": "observation", "iteration": state.iterations_count, "result": "pending"})
    return state

async def plan_node(state: GraphState) -> GraphState:
    """Analyzes the observation and creates an actionable plan."""
    plan_details = f"Plan for iteration {getattr(state, 'iterations_count', 0)}"
    state.claims.append({"type": "plan", "content": plan_details})
    return state

async def implement_node(state: GraphState) -> GraphState:
    """Executes the plan by writing code patches."""
    # Dummy swarm execution example for parallel tasks (e.g., auditing multiple files)
    # This demonstrates the 'Parallel Swarm' capability
    async def dummy_worker(s: GraphState, task: str):
        await asyncio.sleep(0.1)
        return f"Completed {task}"
        
    # Example of swarm usage
    # s = await state.run_swarm(state, dummy_worker, ["task1", "task2"])
    
    state.versions.append({"version": getattr(state, "iterations_count", 0), "changes": "patched files"})
    return state

async def audit_node(state: GraphState) -> GraphState:
    """Evaluates the implemented changes against the goal."""
    state.evaluations.append({"iteration": getattr(state, "iterations_count", 0), "score": 80})
    return state

def routing_condition(state: GraphState) -> str:
    """Decides the next node based on current evaluations."""
    it_count = getattr(state, "iterations_count", 0)
    if it_count >= state.max_iterations:
        return "stop"
    
    # If the latest evaluation is 100, we can stop
    if state.evaluations and state.evaluations[-1]["score"] >= 100:
        return "stop"
        
    return "continue"

def build_lwt_graph():
    """Constructs the DAG for LLM Walkie-Talkie."""
    from graph_engine import StateGraph
    
    graph = StateGraph()
    graph.add_node("Observe", observe_node)
    graph.add_node("Plan", plan_node)
    graph.add_node("Implement", implement_node)
    graph.add_node("Audit", audit_node)
    
    graph.set_entry_point("Observe")
    
    # Define edges
    graph.add_edge("Observe", "Plan")
    graph.add_edge("Plan", "Implement")
    graph.add_edge("Implement", "Audit")
    
    # Define conditional routing from Audit
    graph.add_conditional_edge(
        "Audit",
        routing_condition,
        {
            "continue": "Observe",
            "stop": "__end__"
        }
    )
    
    return graph
