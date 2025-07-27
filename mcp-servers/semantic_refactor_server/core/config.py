"""
Configuration management for semantic-refactor server.

Centralizes configuration constants and provides environment variable support.
"""

import os
from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class SemanticRefactorConfig:
    """Configuration for semantic refactor server."""
    
    # Complexity thresholds
    max_function_complexity: int = 15
    max_class_complexity: int = 20
    high_complexity_threshold: int = 10
    
    # Performance analysis thresholds
    loop_nesting_threshold: int = 3
    function_length_threshold: int = 50
    parameter_count_threshold: int = 6
    
    # Unused symbol detection
    confidence_threshold: float = 0.8
    unused_import_threshold: int = 5
    
    # AST analysis limits
    max_file_size: int = 1024 * 1024  # 1MB
    analysis_timeout: int = 30  # seconds
    
    # Caching settings
    cache_enabled: bool = True
    cache_ttl: int = 300  # 5 minutes
    cache_max_entries: int = 100
    
    # Pattern detection settings
    min_pattern_confidence: float = 0.7
    enable_experimental_patterns: bool = False
    
    # Refactoring suggestions
    max_suggestions_per_type: int = 10
    include_low_priority_suggestions: bool = False
    
    # Output formatting
    detailed_output: bool = False
    include_source_lines: bool = True
    max_source_context_lines: int = 5
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.max_function_complexity <= 0:
            raise ValueError("max_function_complexity must be positive")
        
        if self.confidence_threshold < 0 or self.confidence_threshold > 1:
            raise ValueError("confidence_threshold must be between 0 and 1")
        
        if self.analysis_timeout <= 0:
            raise ValueError("analysis_timeout must be positive")
    
    @classmethod
    def from_env(cls) -> 'SemanticRefactorConfig':
        """Create configuration from environment variables."""
        config = cls()
        
        # Override with environment variables if present
        env_mappings = {
            'SEMANTIC_MAX_FUNCTION_COMPLEXITY': 'max_function_complexity',
            'SEMANTIC_MAX_CLASS_COMPLEXITY': 'max_class_complexity',
            'SEMANTIC_HIGH_COMPLEXITY_THRESHOLD': 'high_complexity_threshold',
            'SEMANTIC_CONFIDENCE_THRESHOLD': 'confidence_threshold',
            'SEMANTIC_ANALYSIS_TIMEOUT': 'analysis_timeout',
            'SEMANTIC_CACHE_ENABLED': 'cache_enabled',
            'SEMANTIC_DETAILED_OUTPUT': 'detailed_output'
        }
        
        for env_var, config_attr in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value is not None:
                # Type conversion based on the default value type
                default_value = getattr(config, config_attr)
                if isinstance(default_value, bool):
                    setattr(config, config_attr, env_value.lower() == 'true')
                elif isinstance(default_value, int):
                    setattr(config, config_attr, int(env_value))
                elif isinstance(default_value, float):
                    setattr(config, config_attr, float(env_value))
                else:
                    setattr(config, config_attr, env_value)
        
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            field.name: getattr(self, field.name)
            for field in self.__dataclass_fields__.values()
        }
    
    def update(self, **kwargs) -> 'SemanticRefactorConfig':
        """Create new configuration with updated values."""
        config_dict = self.to_dict()
        config_dict.update(kwargs)
        
        # Filter out unknown keys
        valid_keys = {field.name for field in self.__dataclass_fields__.values()}
        filtered_dict = {k: v for k, v in config_dict.items() if k in valid_keys}
        
        return self.__class__(**filtered_dict)


# Global configuration instance
_global_config: Optional[SemanticRefactorConfig] = None


def get_config() -> SemanticRefactorConfig:
    """Get the global configuration instance."""
    global _global_config
    
    if _global_config is None:
        _global_config = SemanticRefactorConfig.from_env()
    
    return _global_config


def set_config(config: SemanticRefactorConfig) -> None:
    """Set the global configuration instance."""
    global _global_config
    _global_config = config


def reset_config() -> None:
    """Reset to default configuration."""
    global _global_config
    _global_config = None


# Predefined configuration profiles
STRICT_CONFIG = SemanticRefactorConfig(
    max_function_complexity=10,
    max_class_complexity=15,
    high_complexity_threshold=8,
    confidence_threshold=0.9,
    include_low_priority_suggestions=False,
    detailed_output=True
)

LENIENT_CONFIG = SemanticRefactorConfig(
    max_function_complexity=25,
    max_class_complexity=35,
    high_complexity_threshold=15,
    confidence_threshold=0.6,
    include_low_priority_suggestions=True,
    detailed_output=False
)

PERFORMANCE_CONFIG = SemanticRefactorConfig(
    cache_enabled=True,
    cache_ttl=600,  # 10 minutes
    cache_max_entries=500,
    analysis_timeout=60,
    enable_experimental_patterns=False,
    include_source_lines=False
)


def get_profile_config(profile: str) -> SemanticRefactorConfig:
    """Get a predefined configuration profile."""
    profiles = {
        'strict': STRICT_CONFIG,
        'lenient': LENIENT_CONFIG,
        'performance': PERFORMANCE_CONFIG
    }
    
    if profile not in profiles:
        raise ValueError(f"Unknown profile: {profile}. Available: {list(profiles.keys())}")
    
    return profiles[profile]