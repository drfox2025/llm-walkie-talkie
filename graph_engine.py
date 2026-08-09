import asyncio
from typing import Dict, Any, Callable, List, Optional
from dataclasses import dataclass, field

@dataclass
class GraphState:
    """
    The shared Knowledge Graph memory layer for the multi-agent system.
    This replaces monolithic context strings with structured, durable objects.
    """
    # Memory Layer (The Knowledge Graph)
    claims: List[dict] = field(default_factory=list)
    sources: List[dict] = field(default_factory=list)
    artifacts: List[dict] = field(default_factory=list)
    evaluations: List[dict] = field(default_factory=list)
    versions: List[dict] = field(default_factory=list)
    
    # Execution Context
    goal: str = ""
    sandbox_path: str = ""
    contract: dict = field(default_factory=dict)
    
    # Internal routing state
    current_node: str = ""
    iteration_count: int = 0
    max_iterations: int = 10
    error_message: str = ""
    
    # Swarm specific
    swarm_results: List[Any] = field(default_factory=list)
    max_swarm_workers: int = 10

class StateGraph:
    """
    A lightweight, zero-dependency Directed Acyclic Graph (DAG) executor.
    Supports asynchronous execution and conditional routing.
    """
    def __init__(self):
        self.nodes: Dict[str, Callable] = {}
        self.edges: Dict[str, str] = {}
        self.conditional_edges: Dict[str, tuple] = {}
        self.entry_point: str = ""

    def add_node(self, name: str, func: Callable):
        self.nodes[name] = func

    def add_edge(self, from_node: str, to_node: str):
        self.edges[from_node] = to_node

    def add_conditional_edge(self, from_node: str, condition_func: Callable, mapping: Dict[str, str]):
        self.conditional_edges[from_node] = (condition_func, mapping)

    def set_entry_point(self, name: str):
        self.entry_point = name

    async def run(self, state: GraphState):
        current = self.entry_point
        while current and current != "__end__":
            state.current_node = current
            # Execute node
            node_func = self.nodes.get(current)
            if not node_func:
                raise ValueError(f"Node '{current}' not found in the graph.")
            
            # Allow both sync and async node functions
            if asyncio.iscoroutinefunction(node_func):
                state = await node_func(state)
            else:
                state = node_func(state)

            # Route to next node
            if current in self.conditional_edges:
                condition_func, mapping = self.conditional_edges[current]
                if asyncio.iscoroutinefunction(condition_func):
                    result = await condition_func(state)
                else:
                    result = condition_func(state)
                current = mapping.get(result, "__end__")
            else:
                current = self.edges.get(current, "__end__")

        return state

    async def run_swarm(self, state: GraphState, worker_func: Callable, tasks: List[Any]):
        """
        Runs a task across multiple workers concurrently, up to max_swarm_workers.
        This externalizes parallel search as described in the Anthropics playbook.
        """
        semaphore = asyncio.Semaphore(state.max_swarm_workers)
        
        async def bounded_worker(task):
            async with semaphore:
                if asyncio.iscoroutinefunction(worker_func):
                    return await worker_func(state, task)
                else:
                    return worker_func(state, task)
        
        results = await asyncio.gather(*(bounded_worker(t) for t in tasks))
        state.swarm_results.extend(results)
        return state
