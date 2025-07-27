"""
Configuration Manager - Centralized configuration handling
"""

import os
import yaml
import json
from pathlib import Path
from typing import Dict, Any, Optional
import logging

from ..models import TestExecutionConfig, TestFramework


class ConfigManager:
    """Centralized configuration management for test runner."""
    
    def __init__(self, config_path: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.config_path = config_path or self._find_config_file()
        self.config_data: Dict[str, Any] = {}
        self.load_config()
    
    def _find_config_file(self) -> Optional[str]:
        """Find configuration file in standard locations."""
        possible_paths = [
            "config.yaml",
            "config.yml", 
            ".test-runner.yaml",
            ".test-runner.yml",
            "test-runner.config.yaml",
            "pyproject.toml"  # For future TOML support
        ]
        
        for path in possible_paths:
            if Path(path).exists():
                return path
        
        return None
    
    def load_config(self):
        """Load configuration from file or use defaults."""
        if self.config_path and Path(self.config_path).exists():
            try:
                with open(self.config_path, 'r') as f:
                    if self.config_path.endswith(('.yaml', '.yml')):
                        self.config_data = yaml.safe_load(f) or {}
                    elif self.config_path.endswith('.json'):
                        self.config_data = json.load(f)
                
                self.logger.info(f"Loaded configuration from {self.config_path}")
            except Exception as e:
                self.logger.warning(f"Failed to load config from {self.config_path}: {e}")
                self.config_data = {}
        else:
            self.logger.info("Using default configuration")
            self.config_data = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            'execution': {
                'max_workers': 4,
                'worker_timeout': 300,
                'default_timeout': 60,
                'max_retries': 2,
                'retry_on_failure': True
            },
            'discovery': {
                'test_patterns': ['test_*.py', '*_test.py'],
                'test_directories': ['tests', 'test'],
                'max_depth': 10
            },
            'coverage': {
                'enabled': True,
                'minimum_threshold': 80.0,
                'branch_coverage': True
            },
            'performance': {
                'enabled': True,
                'profile_memory': True,
                'slow_test_threshold': 5.0
            },
            'reporting': {
                'formats': ['terminal', 'json'],
                'output_directory': 'test-reports'
            }
        }
    
    def get_execution_config(self) -> TestExecutionConfig:
        """Get test execution configuration."""
        exec_config = self.config_data.get('execution', {})
        
        return TestExecutionConfig(
            parallel=exec_config.get('parallel', True),
            max_workers=exec_config.get('max_workers'),
            timeout=exec_config.get('default_timeout'),
            retry_failed=exec_config.get('retry_on_failure', True),
            max_retries=exec_config.get('max_retries', 2),
            coverage_enabled=self.config_data.get('coverage', {}).get('enabled', True),
            coverage_threshold=self.config_data.get('coverage', {}).get('minimum_threshold'),
            branch_coverage=self.config_data.get('coverage', {}).get('branch_coverage', True),
            profile_performance=self.config_data.get('performance', {}).get('enabled', False),
            memory_profiling=self.config_data.get('performance', {}).get('profile_memory', False),
            output_formats=self.config_data.get('reporting', {}).get('formats', ['terminal']),
            output_directory=self.config_data.get('reporting', {}).get('output_directory'),
            verbose=exec_config.get('verbose', False)
        )
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by key path (e.g., 'execution.timeout')."""
        keys = key.split('.')
        value = self.config_data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any):
        """Set configuration value by key path."""
        keys = key.split('.')
        config = self.config_data
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def save_config(self, path: Optional[str] = None):
        """Save current configuration to file."""
        save_path = path or self.config_path or "config.yaml"
        
        try:
            with open(save_path, 'w') as f:
                yaml.dump(self.config_data, f, default_flow_style=False, sort_keys=True)
            
            self.logger.info(f"Configuration saved to {save_path}")
        except Exception as e:
            self.logger.error(f"Failed to save configuration: {e}")
            raise