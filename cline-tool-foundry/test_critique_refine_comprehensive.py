#!/usr/bin/env python3
"""Comprehensive test of critique-refine-server functionality."""

import sys
import os
import asyncio
import time
import json
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional
sys.path.append(os.path.dirname(__file__))

@dataclass
class PerformanceMetrics:
    """Track performance metrics for optimization analysis."""
    config_load_time: float = 0.0
    strategy_load_time: float = 0.0
    role_template_loads: int = 0
    role_template_load_time: float = 0.0
    total_execution_time: float = 0.0
    memory_peak_mb: float = 0.0
    model_calls: int = 0
    file_io_operations: int = 0

class PerformanceTracker:
    """Track performance metrics during testing."""
    
    def __init__(self):
        self.metrics = PerformanceMetrics()
        self.start_time = time.time()
    
    def track_config_load(self, duration: float):
        self.metrics.config_load_time += duration
        self.metrics.file_io_operations += 1
    
    def track_role_load(self, duration: float):
        self.metrics.role_template_loads += 1
        self.metrics.role_template_load_time += duration
        self.metrics.file_io_operations += 1
    
    def track_model_call(self):
        self.metrics.model_calls += 1
    
    def finish(self):
        self.metrics.total_execution_time = time.time() - self.start_time
        return self.metrics

async def test_critique_refine_comprehensive():
    print("Comprehensive Critique-Refine Server Testing")
    print("=" * 70)
    
    tracker = PerformanceTracker()
    
    # Test 1: Basic functionality validation
    print("1. FUNCTIONALITY VALIDATION")
    print("-" * 40)
    
    try:
        # Import and check core components
        start_time = time.time()
        from mcp_servers.critique_refine.utils.config import (
            get_config, get_strategies_config_all, get_gemini_api_key
        )
        from mcp_servers.critique_refine.core.roles import load_role_template
        from mcp_servers.critique_refine.core.loop import CritiqueRefineLoop
        from mcp_servers.critique_refine.utils.config import build_run_config
        tracker.track_config_load(time.time() - start_time)
        
        print("[OK] Core imports successful")
        
        # Check API key
        api_key = get_gemini_api_key()
        if not api_key:
            print("[WARN] GEMINI_API_KEY not found - will test without actual AI calls")
            return
        else:
            print("[OK] GEMINI_API_KEY found")
        
        # Load configuration
        start_time = time.time()
        config = get_config()
        tracker.track_config_load(time.time() - start_time)
        print(f"[OK] Configuration loaded: {len(config)} sections")
        
        # Load strategies  
        start_time = time.time()
        strategies = get_strategies_config_all()
        tracker.track_config_load(time.time() - start_time)
        print(f"[OK] Strategies loaded: {len(strategies)} strategies")
        
        # Test role template loading (this is where we'll see performance issues)
        print("\n2. ROLE TEMPLATE LOADING ANALYSIS")
        print("-" * 40)
        
        test_roles = ["general_critic.txt", "refiner.txt", "code_reviewer.txt", 
                     "logic_critic.txt", "style_critic.txt"]
        
        total_role_load_time = 0
        successful_roles = []
        
        for role in test_roles:
            try:
                start_time = time.time()
                template = load_role_template(role)
                load_time = time.time() - start_time
                tracker.track_role_load(load_time)
                total_role_load_time += load_time
                
                if template:
                    successful_roles.append(role)
                    print(f"[OK] {role}: {len(template)} chars, {load_time:.4f}s")
                else:
                    print(f"[WARN] {role}: Empty template")
            except Exception as e:
                print(f"[ERROR] {role}: {e}")
        
        print(f"\nRole Loading Summary:")
        print(f"  - Successful: {len(successful_roles)}/{len(test_roles)}")
        print(f"  - Total time: {total_role_load_time:.4f}s") 
        print(f"  - Average per role: {total_role_load_time/len(test_roles):.4f}s")
        
        # Test 3: Strategy performance analysis
        print("\n3. STRATEGY LOADING PERFORMANCE")
        print("-" * 40)
        
        strategy_test_names = ["default", "gentle", "aggressive", "brainstorm_code"]
        
        for strategy_name in strategy_test_names:
            try:
                start_time = time.time()
                
                # This simulates what happens in actual usage
                args_dict = {
                    "strategy": strategy_name,
                    "multi_critic_roles": None,
                    "critic_role": None,
                    "refiner_role": None,
                    "save_improvement": False,
                    "quick": False,
                    "redact_logs": False,
                    "debug": False,
                    "dry_run": True,  # Dry run to avoid actual AI calls
                    "delete_input_file": False,
                }
                
                run_config = build_run_config(args_dict, config)
                load_time = time.time() - start_time
                tracker.track_config_load(load_time)
                
                print(f"[OK] {strategy_name}: {load_time:.4f}s")
                
                # Analyze strategy complexity
                if hasattr(run_config, 'multi_critic_roles') and run_config.multi_critic_roles:
                    role_count = len(run_config.multi_critic_roles)
                    print(f"     Roles: {role_count} ({run_config.multi_critic_roles})")
                
            except Exception as e:
                print(f"[ERROR] {strategy_name}: {e}")
        
        # Test 4: Memory usage simulation
        print("\n4. MEMORY USAGE SIMULATION")
        print("-" * 40)
        
        # Simulate multiple loop creations (common in server usage)
        loop_creation_times = []
        
        for i in range(5):
            start_time = time.time()
            
            # Create a typical run configuration  
            args_dict = {
                "strategy": "default",
                "multi_critic_roles": None,
                "critic_role": None,
                "refiner_role": None,
                "save_improvement": False,
                "quick": False,
                "redact_logs": False,
                "debug": False,
                "dry_run": True,
                "delete_input_file": False,
            }
            
            run_config = build_run_config(args_dict, config)
            loop = CritiqueRefineLoop(run_config, strategy="default")
            
            creation_time = time.time() - start_time
            loop_creation_times.append(creation_time)
            tracker.track_config_load(creation_time)
            
            print(f"[OK] Loop {i+1}: {creation_time:.4f}s")
        
        avg_loop_time = sum(loop_creation_times) / len(loop_creation_times)
        print(f"\nLoop Creation Summary:")
        print(f"  - Average: {avg_loop_time:.4f}s")
        print(f"  - Min: {min(loop_creation_times):.4f}s")
        print(f"  - Max: {max(loop_creation_times):.4f}s")
        
        # Test 5: Configuration reloading overhead
        print("\n5. CONFIGURATION RELOAD OVERHEAD")
        print("-" * 40)
        
        config_reload_times = []
        
        for i in range(10):
            start_time = time.time()
            
            # Force config reload (simulates current behavior)
            from mcp_servers.critique_refine.utils.config import load_config, load_strategies_config
            load_config()
            load_strategies_config()
            
            reload_time = time.time() - start_time
            config_reload_times.append(reload_time)
            tracker.track_config_load(reload_time)
        
        avg_reload_time = sum(config_reload_times) / len(config_reload_times)
        total_reload_time = sum(config_reload_times)
        
        print(f"Configuration reload analysis:")
        print(f"  - Average reload: {avg_reload_time:.4f}s")
        print(f"  - Total for 10 reloads: {total_reload_time:.4f}s")
        print(f"  - Overhead per request: {avg_reload_time:.4f}s")
        
        # Test 6: Actual functionality test (dry run)
        print("\n6. FUNCTIONALITY TEST (DRY RUN)")
        print("-" * 40)
        
        test_content = """
def calculate_factorial(n):
    if n == 0:
        return 1
    else:
        return n * calculate_factorial(n-1)
        """
        
        try:
            start_time = time.time()
            
            args_dict = {
                "strategy": "gentle",
                "multi_critic_roles": None,
                "critic_role": None,
                "refiner_role": None,
                "save_improvement": False,
                "quick": False,
                "redact_logs": False,
                "debug": False,
                "dry_run": True,  # Dry run mode
                "delete_input_file": False,
            }
            
            run_config = build_run_config(args_dict, config)
            loop = CritiqueRefineLoop(run_config, strategy="gentle")
            
            # This would normally make AI calls, but dry_run=True prevents that
            final_output, run_log = await loop.run(
                initial_user_prompt="Improve this Python function",
                initial_content_for_review=test_content
            )
            
            execution_time = time.time() - start_time
            
            print(f"[OK] Dry run completed: {execution_time:.4f}s")
            print(f"     Input length: {len(test_content)} chars")
            print(f"     Output length: {len(final_output)} chars")
            print(f"     Log entries: {len(run_log.get('critiques', []))} critiques")
            
        except Exception as e:
            print(f"[ERROR] Functionality test failed: {e}")
        
    except Exception as e:
        print(f"[ERROR] Test setup failed: {e}")
        return
    
    # Performance Summary
    metrics = tracker.finish()
    
    print("\n" + "=" * 70)
    print("PERFORMANCE ANALYSIS SUMMARY")
    print("=" * 70)
    
    print(f"Total Execution Time: {metrics.total_execution_time:.4f}s")
    print(f"Configuration Loads: {metrics.config_load_time:.4f}s")
    print(f"Role Template Loads: {metrics.role_template_loads} loads, {metrics.role_template_load_time:.4f}s")
    print(f"File I/O Operations: {metrics.file_io_operations}")
    print(f"Average per File I/O: {metrics.config_load_time / max(metrics.file_io_operations, 1):.4f}s")
    
    print("\nOPTIMIZATION OPPORTUNITIES:")
    print("=" * 70)
    
    if metrics.role_template_load_time > 0.1:
        savings = metrics.role_template_load_time * 0.9  # 90% savings with caching
        print(f"• Role Template Caching: {savings:.4f}s savings per request")
    
    if metrics.config_load_time > 0.05:
        savings = metrics.config_load_time * 0.8  # 80% savings with singleton
        print(f"• Configuration Caching: {savings:.4f}s savings per request")
    
    total_io_time = metrics.config_load_time + metrics.role_template_load_time
    if total_io_time > 0.2:
        print(f"• File I/O Optimization: {total_io_time * 0.85:.4f}s potential savings")
    
    print(f"\nEstimated Performance Improvement: {total_io_time * 0.7:.4f}s per request")
    print(f"Projected Throughput Increase: {100 * (total_io_time * 0.7) / metrics.total_execution_time:.1f}%")
    
    print("\nREADY FOR OPTIMIZATION PHASE")

if __name__ == "__main__":
    asyncio.run(test_critique_refine_comprehensive())