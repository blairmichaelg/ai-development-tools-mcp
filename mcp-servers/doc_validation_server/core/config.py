"""
Configuration management for doc-validation server.

Centralizes all configuration constants and provides 
a clean interface for managing server settings.
"""

import os
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from pathlib import Path


@dataclass
class DocValidationConfig:
    """Central configuration for doc validation server."""
    
    # File processing
    max_file_size: int = 10 * 1024 * 1024  # 10MB limit
    supported_extensions: List[str] = field(default_factory=lambda: ['.py', '.md', '.rst', '.txt'])
    
    # Validation thresholds
    max_line_length: int = 100
    min_docstring_length: int = 10
    min_completeness_score: int = 50
    coverage_threshold: int = 80
    
    # Docstring settings
    supported_docstring_styles: List[str] = field(default_factory=lambda: ["google", "numpy", "sphinx"])
    default_docstring_style: str = "google"
    
    # Markdown validation
    markdown_extensions: List[str] = field(default_factory=lambda: ["tables", "fenced_code", "toc"])
    check_external_links: bool = False
    link_timeout: int = 5
    
    # RST validation  
    rst_strict_mode: bool = True
    rst_halt_level: int = 2  # Warning level
    
    # Performance settings
    cache_enabled: bool = True
    cache_ttl: int = 300  # 5 minutes
    cache_max_entries: int = 1000
    
    # Processing limits
    max_concurrent_files: int = 10
    batch_size: int = 50
    
    # Output settings
    verbose_output: bool = False
    include_suggestions: bool = True
    max_issues_per_file: int = 100
    
    # Advanced features
    enable_auto_fix: bool = False
    generate_reports: bool = True
    report_format: str = "json"  # json, markdown, html
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.default_docstring_style not in self.supported_docstring_styles:
            raise ValueError(f"Default docstring style '{self.default_docstring_style}' not in supported styles")
        
        if self.min_completeness_score < 0 or self.min_completeness_score > 100:
            raise ValueError("Completeness score must be between 0 and 100")
        
        if self.coverage_threshold < 0 or self.coverage_threshold > 100:
            raise ValueError("Coverage threshold must be between 0 and 100")
    
    @classmethod
    def from_env(cls) -> 'DocValidationConfig':
        """Create configuration from environment variables."""
        config = cls()
        
        # Override with environment variables if present
        if os.getenv('DOC_VALIDATION_MAX_LINE_LENGTH'):
            config.max_line_length = int(os.getenv('DOC_VALIDATION_MAX_LINE_LENGTH'))
        
        if os.getenv('DOC_VALIDATION_COVERAGE_THRESHOLD'): 
            config.coverage_threshold = int(os.getenv('DOC_VALIDATION_COVERAGE_THRESHOLD'))
        
        if os.getenv('DOC_VALIDATION_DEFAULT_STYLE'):
            config.default_docstring_style = os.getenv('DOC_VALIDATION_DEFAULT_STYLE')
        
        if os.getenv('DOC_VALIDATION_CACHE_ENABLED'):
            config.cache_enabled = os.getenv('DOC_VALIDATION_CACHE_ENABLED').lower() == 'true'
        
        if os.getenv('DOC_VALIDATION_VERBOSE'):
            config.verbose_output = os.getenv('DOC_VALIDATION_VERBOSE').lower() == 'true'
        
        return config
    
    @classmethod
    def from_file(cls, config_path: Path) -> 'DocValidationConfig':
        """Load configuration from YAML file."""
        import yaml
        
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f)
        
        # Create config with override values
        config = cls()
        for key, value in config_data.items():
            if hasattr(config, key):
                setattr(config, key, value)
        
        return config
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            field.name: getattr(self, field.name)
            for field in self.__dataclass_fields__.values()
        }
    
    def update(self, **kwargs) -> 'DocValidationConfig':
        """Create a new configuration with updated values."""
        config_dict = self.to_dict()
        config_dict.update(kwargs)
        
        # Filter out unknown keys
        valid_keys = {field.name for field in self.__dataclass_fields__.values()}
        filtered_dict = {k: v for k, v in config_dict.items() if k in valid_keys}
        
        return self.__class__(**filtered_dict)


# Global configuration instance
_global_config: Optional[DocValidationConfig] = None


def get_config() -> DocValidationConfig:
    """Get the global configuration instance."""
    global _global_config
    
    if _global_config is None:
        _global_config = DocValidationConfig.from_env()
    
    return _global_config


def set_config(config: DocValidationConfig) -> None:
    """Set the global configuration instance."""
    global _global_config
    _global_config = config


def reset_config() -> None:
    """Reset to default configuration."""
    global _global_config
    _global_config = None


# Quality thresholds for different validation levels
QUALITY_THRESHOLDS = {
    'strict': {
        'min_completeness_score': 80,
        'coverage_threshold': 90,
        'max_line_length': 80,
        'min_docstring_length': 20
    },
    'standard': {
        'min_completeness_score': 60,
        'coverage_threshold': 80,
        'max_line_length': 100,
        'min_docstring_length': 10
    },
    'lenient': {
        'min_completeness_score': 40,
        'coverage_threshold': 60,
        'max_line_length': 120,
        'min_docstring_length': 5
    }
}


def get_quality_config(level: str = 'standard') -> Dict[str, Any]:
    """Get quality configuration for specified level."""
    if level not in QUALITY_THRESHOLDS:
        raise ValueError(f"Unknown quality level: {level}. Available: {list(QUALITY_THRESHOLDS.keys())}")
    
    return QUALITY_THRESHOLDS[level].copy()