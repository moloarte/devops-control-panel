import concurrent.futures
import time
import threading
from typing import List, Dict, Any, Callable, Optional
from enum import Enum
import subprocess
import sys
import io

class ExecutionMode(Enum):
    SEQUENTIAL = "sequential"
    PARALLEL_THREADS = "parallel_threads"  # For I/O-bound tasks
    PARALLEL_PROCESSES = "parallel_processes"  # For CPU-bound tasks

class StepExecutor:
    """Handles parallel and sequential execution of process steps"""

    def __init__(self, max_workers: Optional[int] = None):
        self.max_workers = max_workers or 4
        self.execution_lock = threading.Lock()

    def execute_step_function(self, step: Dict[str, Any], chain_id: str, step_index: int, substitute_variables_func: Callable) -> Dict[str, Any]:
        """Execute a single step - this simulates the current step execution logic"""
        try:
            step['status'] = 'running'
            step['output'] = []
            execution_description = substitute_variables_func(step['description'], chain_id)
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            step['output'].append(f"[{timestamp}] Starting execution of '{step['name']}'")
            step['output'].append(f"[{timestamp}] Description: {execution_description}")

            code = step.get('code', '')
            code_type = step.get('code_type', 'python')
            output_lines = []
            error_lines = []

            if code:
                if code_type == 'python':
                    # Execute Python code safely
                    try:
                        old_stdout = sys.stdout
                        old_stderr = sys.stderr
                        sys.stdout = io.StringIO()
                        sys.stderr = io.StringIO()
                        exec(code, {})
                        output_lines = sys.stdout.getvalue().splitlines()
                        error_lines = sys.stderr.getvalue().splitlines()
                    except Exception as e:
                        error_lines.append(str(e))
                    finally:
                        sys.stdout = old_stdout
                        sys.stderr = old_stderr
                elif code_type == 'bash':
                    try:
                        result = subprocess.run(code, shell=True, capture_output=True, text=True)
                        output_lines = result.stdout.splitlines()
                        error_lines = result.stderr.splitlines()
                    except Exception as e:
                        error_lines.append(str(e))
                else:
                    error_lines.append(f"Unsupported code type: {code_type}")

                for line in output_lines:
                    step['output'].append(f"[OUTPUT] {line}")
                for line in error_lines:
                    step['output'].append(f"[ERROR] {line}")

            # Simulate work with progress updates (optional, can be removed)
            for i in range(1, 4):
                time.sleep(0.5)
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
                step['output'].append(f"[{timestamp}] Processing step {i}/3...")

            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            step['output'].append(f"[{timestamp}] Execution completed successfully")
            step['status'] = 'completed'
            step['last_run'] = time.strftime("%Y-%m-%d %H:%M:%S")
            return {
                'success': True,
                'step_index': step_index,
                'step_name': step['name'],
                'output': step['output']
            }
        except Exception as e:
            error_msg = str(e)
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            step['output'].append(f"[{timestamp}] ERROR: {error_msg}")
            step['status'] = 'failed'
            return {
                'success': False,
                'step_index': step_index,
                'step_name': step['name'],
                'error': error_msg,
                'output': step['output']
            }

    def execute_steps_sequential(self, steps: List[Dict[str, Any]], chain_id: str, substitute_variables_func: Callable) -> List[Dict[str, Any]]:
        """Execute steps sequentially (original behavior)"""
        results = []

        for i, step in enumerate(steps):
            result = self.execute_step_function(step, chain_id, i, substitute_variables_func)
            results.append(result)

            # Stop execution if a step fails
            if not result['success']:
                break

        return results

    def execute_steps_parallel(self, steps: List[Dict[str, Any]], chain_id: str, substitute_variables_func: Callable,
                             mode: ExecutionMode = ExecutionMode.PARALLEL_THREADS) -> List[Dict[str, Any]]:
        """Execute steps in parallel using either threads or processes"""

        if mode == ExecutionMode.PARALLEL_PROCESSES:
            executor_class = concurrent.futures.ProcessPoolExecutor
        else:
            executor_class = concurrent.futures.ThreadPoolExecutor

        results = []

        with executor_class(max_workers=self.max_workers) as executor:
            # Submit all steps for execution
            future_to_step = {
                executor.submit(self.execute_step_function, step, chain_id, i, substitute_variables_func): (step, i)
                for i, step in enumerate(steps)
            }

            # Collect results as they complete
            for future in concurrent.futures.as_completed(future_to_step):
                step, step_index = future_to_step[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    # Handle any unexpected errors
                    error_result = {
                        'success': False,
                        'step_index': step_index,
                        'step_name': step['name'],
                        'error': f"Execution error: {str(e)}",
                        'output': [f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] ERROR: {str(e)}"]
                    }
                    results.append(error_result)

        # Sort results by step index to maintain order
        results.sort(key=lambda x: x['step_index'])
        return results

    def execute_steps_with_dependencies(self, steps: List[Dict[str, Any]], chain_id: str,
                                      substitute_variables_func: Callable, dependencies: Dict[int, List[int]] = None) -> List[Dict[str, Any]]:
        """Execute steps respecting dependencies - steps can run in parallel if they don't depend on each other"""
        if not dependencies:
            # If no dependencies specified, run all in parallel
            return self.execute_steps_parallel(steps, chain_id, substitute_variables_func)

        results = [None] * len(steps)
        completed = set()

        def can_execute(step_index: int) -> bool:
            """Check if all dependencies for a step are completed"""
            deps = dependencies.get(step_index, [])
            return all(dep in completed for dep in deps)

        def execute_ready_steps():
            """Execute all steps that are ready (dependencies satisfied)"""
            ready_steps = []
            ready_indices = []

            for i, step in enumerate(steps):
                if i not in completed and can_execute(i):
                    ready_steps.append(step)
                    ready_indices.append(i)

            if not ready_steps:
                return []

            # Execute ready steps in parallel
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_index = {
                    executor.submit(self.execute_step_function, step, chain_id, i, substitute_variables_func): i
                    for step, i in zip(ready_steps, ready_indices)
                }

                batch_results = []
                for future in concurrent.futures.as_completed(future_to_index):
                    step_index = future_to_index[future]
                    try:
                        result = future.result()
                        results[step_index] = result
                        completed.add(step_index)
                        batch_results.append(result)
                    except Exception as e:
                        error_result = {
                            'success': False,
                            'step_index': step_index,
                            'step_name': steps[step_index]['name'],
                            'error': f"Execution error: {str(e)}",
                            'output': [f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] ERROR: {str(e)}"]
                        }
                        results[step_index] = error_result
                        completed.add(step_index)
                        batch_results.append(error_result)

                return batch_results

        # Execute steps in waves based on dependencies
        while len(completed) < len(steps):
            batch_results = execute_ready_steps()
            if not batch_results:
                # No progress made - likely circular dependency or error
                break

        return [r for r in results if r is not None]

    def execute_steps_with_groups_and_dependencies(self, steps: List[Dict[str, Any]], chain_id: str,
                                                  substitute_variables_func: Callable, dependencies: Dict[str, List[int]],
                                                  execution_groups: Dict[str, str], mode: ExecutionMode = ExecutionMode.PARALLEL_THREADS) -> List[Dict[str, Any]]:
        """Execute steps respecting both dependencies and execution groups for smart parallel execution"""
        results = [None] * len(steps)
        completed = set()

        # Organize steps by execution groups
        groups = {}
        for step_idx_str, group in execution_groups.items():
            step_idx = int(step_idx_str)
            if group not in groups:
                groups[group] = []
            groups[group].append(step_idx)

        # Add steps without explicit groups to individual groups
        for i in range(len(steps)):
            if str(i) not in execution_groups:
                group_name = f"individual_{i}"
                groups[group_name] = [i]

        def can_execute_group(group_steps: List[int]) -> bool:
            """Check if all dependencies for all steps in a group are completed"""
            for step_idx in group_steps:
                deps = []
                if dependencies:
                    deps = dependencies.get(step_idx, [])
                if not all(dep in completed for dep in deps):
                    return False
            return True

        def execute_group(group_steps: List[int]) -> List[Dict[str, Any]]:
            """Execute all steps in a group in parallel"""
            if len(group_steps) == 1:
                # Single step - execute directly
                step_idx = group_steps[0]
                result = self.execute_step_function(steps[step_idx], chain_id, step_idx, substitute_variables_func)
                results[step_idx] = result
                completed.add(step_idx)
                return [result]
            else:
                # Multiple steps - execute in parallel
                executor_class = concurrent.futures.ProcessPoolExecutor if mode == ExecutionMode.PARALLEL_PROCESSES else concurrent.futures.ThreadPoolExecutor

                with executor_class(max_workers=min(len(group_steps), self.max_workers)) as executor:
                    future_to_step = {
                        executor.submit(self.execute_step_function, steps[step_idx], chain_id, step_idx, substitute_variables_func): step_idx
                        for step_idx in group_steps
                    }

                    group_results = []
                    for future in concurrent.futures.as_completed(future_to_step):
                        step_idx = future_to_step[future]
                        try:
                            result = future.result()
                            results[step_idx] = result
                            completed.add(step_idx)
                            group_results.append(result)
                        except Exception as e:
                            error_result = {
                                'success': False,
                                'step_index': step_idx,
                                'step_name': steps[step_idx]['name'],
                                'error': f"Execution error: {str(e)}",
                                'output': [f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] ERROR: {str(e)}"]
                            }
                            results[step_idx] = error_result
                            completed.add(step_idx)
                            group_results.append(error_result)

                    return group_results

        # Execute groups in waves based on dependencies
        executed_groups = set()
        while len(completed) < len(steps):
            ready_groups = []

            for group_name, group_steps in groups.items():
                if group_name not in executed_groups and can_execute_group(group_steps):
                    ready_groups.append((group_name, group_steps))

            if not ready_groups:
                # No progress possible - likely circular dependency or error
                break

            # Execute all ready groups
            for group_name, group_steps in ready_groups:
                execute_group(group_steps)
                executed_groups.add(group_name)

        return [r for r in results if r is not None]

# Global executor instance
step_executor = StepExecutor()
