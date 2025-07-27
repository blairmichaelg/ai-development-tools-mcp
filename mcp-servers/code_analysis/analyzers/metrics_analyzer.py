"""
Metrics Analyzer - Calculates comprehensive code metrics.

Extracted from analyze_code_metrics function in tools.py to reduce complexity.
"""

import json
from typing import Dict, Any
from .base_analyzer import BaseAnalyzer

try:
    from radon.metrics import mi_visit, h_visit
    from radon.complexity import cc_visit
    HAS_RADON = True
except ImportError:
    HAS_RADON = False


class MetricsAnalyzer(BaseAnalyzer):
    """Calculates comprehensive code metrics like LOC, complexity, maintainability index."""
    
    def analyze_metrics(self, file_path: str) -> str:
        """
        Calculate comprehensive code metrics.
        
        Returns metrics like LOC, complexity, maintainability index, etc.
        """
        self.validate_file_path(file_path)
        
        try:
            code = self._read_file_safely(file_path)
            lines = code.split('\n')
            
            metrics_data = {
                "file": file_path,
                "basic_metrics": {
                    "total_lines": len(lines),
                    "blank_lines": sum(1 for line in lines if line.strip() == ''),
                    "comment_lines": sum(1 for line in lines if line.strip().startswith('#')),
                    "code_lines": 0
                },
                "advanced_metrics": {}
            }
            
            # Calculate code lines (excluding blanks and comments)
            metrics_data["basic_metrics"]["code_lines"] = (
                metrics_data["basic_metrics"]["total_lines"] - 
                metrics_data["basic_metrics"]["blank_lines"] - 
                metrics_data["basic_metrics"]["comment_lines"]
            )
            
            # Add radon metrics if available
            if HAS_RADON:
                try:
                    # Cyclomatic complexity
                    complexity_data = cc_visit(code)
                    metrics_data["advanced_metrics"]["complexity"] = {
                        "total_complexity": sum(item.complexity for item in complexity_data),
                        "average_complexity": sum(item.complexity for item in complexity_data) / max(1, len(complexity_data)),
                        "max_complexity": max((item.complexity for item in complexity_data), default=0),
                        "functions": [
                            {
                                "name": item.name,
                                "complexity": item.complexity,
                                "line": item.lineno
                            }
                            for item in complexity_data
                        ]
                    }
                    
                    # Maintainability index
                    mi_score = mi_visit(code, multi=True)
                    metrics_data["advanced_metrics"]["maintainability_index"] = mi_score
                    
                    # Halstead metrics
                    halstead_data = h_visit(code)
                    metrics_data["advanced_metrics"]["halstead"] = {
                        "vocabulary": halstead_data.vocabulary,
                        "length": halstead_data.length,
                        "calculated_length": halstead_data.calculated_length,
                        "volume": halstead_data.volume,
                        "difficulty": halstead_data.difficulty,
                        "effort": halstead_data.effort,
                        "bugs": halstead_data.bugs,
                        "time": halstead_data.time
                    }
                    
                except Exception as e:
                    metrics_data["advanced_metrics"]["error"] = f"Radon analysis failed: {str(e)}"
            else:
                metrics_data["advanced_metrics"]["warning"] = "Radon not available for advanced metrics"
            
            return json.dumps(metrics_data, indent=2)
            
        except Exception as e:
            return json.dumps({"error": f"Metrics analysis failed: {str(e)}"})