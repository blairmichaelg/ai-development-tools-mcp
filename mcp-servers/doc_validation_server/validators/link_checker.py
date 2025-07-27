"""
Link checker for documentation files.

Validates internal and external links in Markdown, RST, and other documentation files.
"""

import re
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass
from urllib.parse import urlparse, urljoin
import asyncio
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    import urllib.request
    import urllib.error

from ..core import get_config, get_cache
from ..core.errors import ValidationError, NetworkError, handle_validation_errors
from .base_validator import BaseValidator

logger = logging.getLogger(__name__)


@dataclass
class LinkInfo:
    """Information about a link found in documentation."""
    url: str
    text: str
    line_number: int
    column: int
    is_external: bool
    is_anchor: bool = False
    anchor_target: Optional[str] = None
    context: Optional[str] = None  # Surrounding text for context


@dataclass
class LinkResult:
    """Result of checking a single link."""
    link: LinkInfo
    status: str  # valid, invalid, unreachable, timeout, unknown
    status_code: Optional[int] = None
    error_message: Optional[str] = None
    response_time: Optional[float] = None
    redirect_url: Optional[str] = None
    suggestions: List[str] = None
    
    def __post_init__(self):
        if self.suggestions is None:
            self.suggestions = []


class LinkExtractor:
    """Extracts links from various document formats."""
    
    def __init__(self):
        # Markdown link patterns
        self.markdown_patterns = {
            'inline': re.compile(r'\[([^\]]*)\]\(([^)]+)\)', re.MULTILINE),
            'reference': re.compile(r'\[([^\]]*)\]\[([^\]]*)\]', re.MULTILINE),
            'reference_def': re.compile(r'^\[([^\]]+)\]:\s*(.+)$', re.MULTILINE),
            'autolink': re.compile(r'<(https?://[^>]+)>', re.MULTILINE),
            'bare_url': re.compile(r'(?<![\(\[])https?://[^\s\)]+(?![\)\]])', re.MULTILINE)
        }
        
        # RST link patterns
        self.rst_patterns = {
            'inline': re.compile(r'`([^`]+)\s*<([^>]+)>`_', re.MULTILINE),
            'reference': re.compile(r'([^\s]+)_', re.MULTILINE),
            'reference_def': re.compile(r'^\.\.\s+_([^:]+):\s*(.+)$', re.MULTILINE),
            'external': re.compile(r'^\.\.\s+_([^:]+):\s*(https?://[^\s]+)', re.MULTILINE)
        }
        
        # HTML link patterns (for HTML in docs)
        self.html_patterns = {
            'anchor': re.compile(r'<a\s+[^>]*href=["\']([^"\']+)["\'][^>]*>([^<]*)</a>', re.MULTILINE | re.IGNORECASE),
            'img': re.compile(r'<img\s+[^>]*src=["\']([^"\']+)["\']', re.MULTILINE | re.IGNORECASE)
        }
    
    def extract_links(self, content: str, file_format: str, file_path: str) -> List[LinkInfo]:
        """Extract all links from content based on format."""
        links = []
        
        if file_format == 'markdown':
            links.extend(self._extract_markdown_links(content, file_path))
        elif file_format == 'rst':
            links.extend(self._extract_rst_links(content, file_path))
        
        # Always check for HTML links (can be embedded in any format)
        links.extend(self._extract_html_links(content, file_path))
        
        return links
    
    def _extract_markdown_links(self, content: str, file_path: str) -> List[LinkInfo]:
        """Extract links from Markdown content."""
        links = []
        lines = content.split('\n')
        
        # Track reference definitions
        reference_definitions = {}
        for match in self.markdown_patterns['reference_def'].finditer(content):
            reference_definitions[match.group(1).lower()] = match.group(2).strip()
        
        # Extract inline links
        for line_num, line in enumerate(lines, 1):
            # Inline links: [text](url)
            for match in self.markdown_patterns['inline'].finditer(line):
                url = match.group(2).strip()
                text = match.group(1).strip()
                
                links.append(LinkInfo(
                    url=url,
                    text=text,
                    line_number=line_num,
                    column=match.start(),
                    is_external=self._is_external_url(url),
                    is_anchor=url.startswith('#'),
                    anchor_target=url[1:] if url.startswith('#') else None,
                    context=line.strip()
                ))
            
            # Reference links: [text][ref]
            for match in self.markdown_patterns['reference'].finditer(line):
                ref_key = match.group(2).lower() if match.group(2) else match.group(1).lower()
                if ref_key in reference_definitions:
                    url = reference_definitions[ref_key]
                    text = match.group(1).strip()
                    
                    links.append(LinkInfo(
                        url=url,
                        text=text,
                        line_number=line_num,
                        column=match.start(),
                        is_external=self._is_external_url(url),
                        is_anchor=url.startswith('#'),
                        anchor_target=url[1:] if url.startswith('#') else None,
                        context=line.strip()
                    ))
            
            # Autolinks: <http://example.com>
            for match in self.markdown_patterns['autolink'].finditer(line):
                url = match.group(1)
                
                links.append(LinkInfo(
                    url=url,
                    text=url,
                    line_number=line_num,
                    column=match.start(),
                    is_external=True,
                    context=line.strip()
                ))
            
            # Bare URLs (if enabled)
            for match in self.markdown_patterns['bare_url'].finditer(line):
                url = match.group(0)
                
                links.append(LinkInfo(
                    url=url,
                    text=url,
                    line_number=line_num,
                    column=match.start(),
                    is_external=True,
                    context=line.strip()
                ))
        
        return links
    
    def _extract_rst_links(self, content: str, file_path: str) -> List[LinkInfo]:
        """Extract links from reStructuredText content."""
        links = []
        lines = content.split('\n')
        
        # Track reference definitions
        reference_definitions = {}
        for match in self.rst_patterns['reference_def'].finditer(content):
            reference_definitions[match.group(1).lower()] = match.group(2).strip()
        
        for line_num, line in enumerate(lines, 1):
            # Inline links: `text <url>`_
            for match in self.rst_patterns['inline'].finditer(line):
                text = match.group(1).strip()
                url = match.group(2).strip()
                
                links.append(LinkInfo(
                    url=url,
                    text=text,
                    line_number=line_num,
                    column=match.start(),
                    is_external=self._is_external_url(url),
                    is_anchor=url.startswith('#'),
                    anchor_target=url[1:] if url.startswith('#') else None,
                    context=line.strip()
                ))
        
        return links
    
    def _extract_html_links(self, content: str, file_path: str) -> List[LinkInfo]:
        """Extract links from HTML content."""
        links = []
        lines = content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Anchor tags
            for match in self.html_patterns['anchor'].finditer(line):
                url = match.group(1).strip()
                text = match.group(2).strip()
                
                links.append(LinkInfo(
                    url=url,
                    text=text,
                    line_number=line_num,
                    column=match.start(),
                    is_external=self._is_external_url(url),
                    is_anchor=url.startswith('#'),
                    anchor_target=url[1:] if url.startswith('#') else None,
                    context=line.strip()
                ))
            
            # Image sources
            for match in self.html_patterns['img'].finditer(line):
                url = match.group(1).strip()
                
                links.append(LinkInfo(
                    url=url,
                    text=f"[Image: {url}]",
                    line_number=line_num,
                    column=match.start(),
                    is_external=self._is_external_url(url),
                    context=line.strip()
                ))
        
        return links
    
    def _is_external_url(self, url: str) -> bool:
        """Check if URL is external (has scheme)."""
        parsed = urlparse(url)
        return bool(parsed.scheme)


class LinkChecker(BaseValidator):
    """
    Link checker for documentation files.
    
    Validates both internal and external links in various documentation formats.
    Provides detailed reports on broken links and suggestions for fixes.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        self.cache = get_cache()
        self.extractor = LinkExtractor()
        
        # Configuration
        self.check_external_links = self.config.get('check_external_links', True)
        self.link_timeout = self.config.get('link_timeout', 10)
        self.max_concurrent_checks = self.config.get('max_concurrent_checks', 10)
        self.follow_redirects = self.config.get('follow_redirects', True)
        self.allowed_status_codes = self.config.get('allowed_status_codes', [200, 301, 302, 303, 307, 308])
        
        # User agent for external requests
        self.user_agent = self.config.get('user_agent', 'DocValidation-LinkChecker/1.0')
        
        # Cache for external link results to avoid repeated checks
        self.external_cache_ttl = self.config.get('external_cache_ttl', 3600)  # 1 hour
    
    @property
    def name(self) -> str:
        return "link_checker"
    
    @property
    def supported_extensions(self) -> List[str]:
        return ['.md', '.rst', '.txt', '.html', '.htm']
    
    def check_dependencies(self) -> List[str]:
        """Check if required dependencies are available."""
        missing = []
        
        try:
            import aiohttp
        except ImportError:
            missing.append('aiohttp')
        
        try:
            import asyncio
        except ImportError:
            missing.append('asyncio')
        
        return missing
    
    @handle_validation_errors
    def validate(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """
        Check all links in a documentation file.
        
        Args:
            file_path: Path to documentation file
            **kwargs: Additional validation parameters
            
        Returns:
            Dictionary with link validation results
        """
        # Use cache for link checking results
        def compute_link_check():
            return self._check_file_links(file_path, **kwargs)
        
        return self.cache.get_or_compute(
            file_path=file_path,
            validator_name=self.name,
            compute_func=compute_link_check,
            extra_params={
                'check_external': self.check_external_links,
                'timeout': self.link_timeout,
                **kwargs
            }
        )
    
    def _check_file_links(self, file_path: str, **kwargs) -> Dict[str, Any]:
        """Check all links in a single file."""
        path = Path(file_path)
        
        if not path.exists():
            raise ValidationError(f"File not found: {file_path}")
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            raise ValidationError(f"Cannot read file: {e}")
        
        # Determine file format
        file_format = self._detect_format(path)
        
        # Extract all links
        links = self.extractor.extract_links(content, file_format, file_path)
        
        if not links:
            return self._create_empty_results(file_path)
        
        logger.info(f"Found {len(links)} links in {file_path}")
        
        # Check links
        results = []
        
        # Check internal links first (fast)
        internal_links = [link for link in links if not link.is_external]
        if internal_links:
            internal_results = self._check_internal_links(internal_links, file_path)
            results.extend(internal_results)
        
        # Check external links if enabled
        external_links = [link for link in links if link.is_external]
        if external_links and self.check_external_links:
            external_results = asyncio.run(self._check_external_links_async(external_links))
            results.extend(external_results)
        elif external_links and not self.check_external_links:
            # Skip external links but still include them in results
            for link in external_links:
                results.append(LinkResult(
                    link=link,
                    status='skipped',
                    error_message='External link checking disabled'
                ))
        
        # Generate summary
        summary = self._generate_summary(results)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(results, file_path)
        
        return {
            'file_path': file_path,
            'file_format': file_format,
            'total_links': len(links),
            'checked_links': len([r for r in results if r.status != 'skipped']),
            'summary': summary,
            'results': [self._result_to_dict(r) for r in results],
            'suggestions': suggestions,
            'check_timestamp': self._get_timestamp(),
            'configuration': {
                'check_external_links': self.check_external_links,
                'link_timeout': self.link_timeout,
                'follow_redirects': self.follow_redirects
            }
        }
    
    def _detect_format(self, path: Path) -> str:
        """Detect document format from file extension."""
        suffix = path.suffix.lower()
        
        if suffix in ['.md', '.markdown']:
            return 'markdown'
        elif suffix in ['.rst', '.txt']:
            return 'rst'
        elif suffix in ['.html', '.htm']:
            return 'html'
        else:
            return 'unknown'
    
    def _check_internal_links(self, links: List[LinkInfo], base_file: str) -> List[LinkResult]:
        """Check internal links (file paths and anchors)."""
        results = []
        base_path = Path(base_file).parent
        
        for link in links:
            if link.is_anchor:
                # Check anchor within same file
                result = self._check_anchor_link(link, base_file)
            else:
                # Check file path link
                result = self._check_file_link(link, base_path)
            
            results.append(result)
        
        return results
    
    def _check_anchor_link(self, link: LinkInfo, file_path: str) -> LinkResult:
        """Check if anchor target exists in the file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            return LinkResult(
                link=link,
                status='invalid',
                error_message=f"Cannot read file to check anchor: {e}"
            )
        
        if not link.anchor_target:
            return LinkResult(
                link=link,
                status='invalid',
                error_message="Empty anchor target"
            )
        
        # Look for anchor target in content
        # This is a simplified check - could be enhanced for different formats
        anchor_found = False
        anchor_patterns = [
            f'#{link.anchor_target}',  # Direct anchor
            f'id="{link.anchor_target}"',  # HTML id
            f"id='{link.anchor_target}'",  # HTML id with single quotes
            f'name="{link.anchor_target}"',  # HTML name
            f"name='{link.anchor_target}'",  # HTML name with single quotes
        ]
        
        # Also check for heading that would generate this anchor
        heading_text = link.anchor_target.replace('-', ' ').replace('_', ' ')
        
        for pattern in anchor_patterns:
            if pattern in content:
                anchor_found = True
                break
        
        # Check for markdown headings that would generate this anchor
        if not anchor_found:
            # Simple heading check (markdown)
            lines = content.split('\n')
            for line in lines:
                if line.strip().startswith('#'):
                    heading = line.strip().lstrip('#').strip()
                    # Generate anchor from heading (simplified)
                    generated_anchor = heading.lower().replace(' ', '-').replace('_', '-')
                    generated_anchor = re.sub(r'[^\w\-]', '', generated_anchor)
                    if generated_anchor == link.anchor_target:
                        anchor_found = True
                        break
        
        if anchor_found:
            return LinkResult(link=link, status='valid')
        else:
            suggestions = [f"Check if heading or anchor '{link.anchor_target}' exists in the document"]
            return LinkResult(
                link=link,
                status='invalid',
                error_message=f"Anchor target '{link.anchor_target}' not found",
                suggestions=suggestions
            )
    
    def _check_file_link(self, link: LinkInfo, base_path: Path) -> LinkResult:
        """Check if file path exists."""
        try:
            # Handle relative paths
            if not Path(link.url).is_absolute():
                target_path = base_path / link.url
            else:
                target_path = Path(link.url)
            
            # Resolve path
            try:
                resolved_path = target_path.resolve()
            except Exception:
                return LinkResult(
                    link=link,
                    status='invalid',
                    error_message=f"Cannot resolve path: {link.url}"
                )
            
            if resolved_path.exists():
                if resolved_path.is_file():
                    return LinkResult(link=link, status='valid')
                elif resolved_path.is_dir():
                    # Check for index files
                    index_files = ['index.html', 'index.md', 'README.md', 'readme.md']
                    for index_file in index_files:
                        if (resolved_path / index_file).exists():
                            return LinkResult(
                                link=link,
                                status='valid',
                                suggestions=[f"Links to directory with {index_file}"]
                            )
                    
                    return LinkResult(
                        link=link,
                        status='invalid',
                        error_message="Path is a directory without index file",
                        suggestions=["Add an index.html or README.md file to the directory"]
                    )
            else:
                # Suggest similar files
                suggestions = self._suggest_similar_files(target_path, base_path)
                
                return LinkResult(
                    link=link,
                    status='invalid',
                    error_message=f"File not found: {resolved_path}",
                    suggestions=suggestions
                )
                
        except Exception as e:
            return LinkResult(
                link=link,
                status='invalid',
                error_message=f"Error checking file link: {e}"
            )
    
    async def _check_external_links_async(self, links: List[LinkInfo]) -> List[LinkResult]:
        """Check external links asynchronously."""
        if AIOHTTP_AVAILABLE:
            return await self._check_external_links_aiohttp(links)
        else:
            return self._check_external_links_urllib(links)
    
    async def _check_external_links_aiohttp(self, links: List[LinkInfo]) -> List[LinkResult]:
        """Check external links using aiohttp."""
        results = []
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(self.max_concurrent_checks)
        
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.link_timeout),
            headers={'User-Agent': self.user_agent}
        ) as session:
            
            tasks = []
            for link in links:
                task = self._check_single_external_link_aiohttp(session, semaphore, link)
                tasks.append(task)
            
            # Wait for all tasks to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Handle exceptions
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    processed_results.append(LinkResult(
                        link=links[i],
                        status='invalid',
                        error_message=f"Unexpected error: {result}"
                    ))
                else:
                    processed_results.append(result)
            
            return processed_results
    
    def _check_external_links_urllib(self, links: List[LinkInfo]) -> List[LinkResult]:
        """Check external links using urllib (fallback)."""
        results = []
        
        with ThreadPoolExecutor(max_workers=min(self.max_concurrent_checks, len(links))) as executor:
            futures = {executor.submit(self._check_single_external_link_urllib, link): link 
                      for link in links}
            
            for future in as_completed(futures):
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    link = futures[future]
                    results.append(LinkResult(
                        link=link,
                        status='invalid',
                        error_message=f"Unexpected error: {e}"
                    ))
        
        return results
    
    async def _check_single_external_link_aiohttp(self, session, semaphore, link: LinkInfo) -> 'LinkResult':
        """Check a single external link."""
        async with semaphore:
            # Check cache first for external links
            cache_key = f"external_link_{hash(link.url)}"
            
            try:
                import time
                start_time = time.time()
                
                async with session.head(link.url, allow_redirects=self.follow_redirects) as response:
                    response_time = time.time() - start_time
                    
                    if response.status in self.allowed_status_codes:
                        result = LinkResult(
                            link=link,
                            status='valid',
                            status_code=response.status,
                            response_time=response_time
                        )
                        
                        # Check for redirects
                        if response.status in [301, 302, 303, 307, 308]:
                            redirect_url = str(response.url) if response.url != link.url else None
                            result.redirect_url = redirect_url
                            if redirect_url:
                                result.suggestions.append(f"Consider updating link to {redirect_url}")
                        
                        return result
                    else:
                        return LinkResult(
                            link=link,
                            status='invalid',
                            status_code=response.status,
                            response_time=response_time,
                            error_message=f"HTTP {response.status}: {response.reason}"
                        )
                        
            except asyncio.TimeoutError:
                return LinkResult(
                    link=link,
                    status='timeout',
                    error_message=f"Request timed out after {self.link_timeout}s"
                )
                
            except aiohttp.ClientError as e:
                return LinkResult(
                    link=link,
                    status='unreachable',
                    error_message=f"Network error: {e}"
                )
                
            except Exception as e:
                return LinkResult(
                    link=link,
                    status='invalid',
                    error_message=f"Unexpected error: {e}"
                )
    
    def _check_single_external_link_urllib(self, link: LinkInfo) -> 'LinkResult':
        """Check a single external link using urllib (fallback)."""
        try:
            import time
            start_time = time.time()
            
            # Create request with user agent
            request = urllib.request.Request(link.url, headers={'User-Agent': self.user_agent})
            
            with urllib.request.urlopen(request, timeout=self.link_timeout) as response:
                response_time = time.time() - start_time
                status_code = response.getcode()
                
                if status_code in self.allowed_status_codes:
                    return LinkResult(
                        link=link,
                        status='valid',
                        status_code=status_code,
                        response_time=response_time
                    )
                else:
                    return LinkResult(
                        link=link,
                        status='invalid',
                        status_code=status_code,
                        response_time=response_time,
                        error_message=f"HTTP {status_code}"
                    )
                    
        except urllib.error.HTTPError as e:
            return LinkResult(
                link=link,
                status='invalid',
                status_code=e.code,
                error_message=f"HTTP {e.code}: {e.reason}"
            )
            
        except urllib.error.URLError as e:
            return LinkResult(
                link=link,
                status='unreachable',
                error_message=f"Network error: {e.reason}"
            )
            
        except Exception as e:
            return LinkResult(
                link=link,
                status='invalid',
                error_message=f"Unexpected error: {e}"
            )
    
    def _suggest_similar_files(self, target_path: Path, base_path: Path) -> List[str]:
        """Suggest similar files when target is not found."""
        suggestions = []
        
        try:
            # Get the directory and filename
            target_dir = target_path.parent
            target_name = target_path.name
            
            if target_dir.exists():
                # Look for similar files in the same directory
                similar_files = []
                for file in target_dir.iterdir():
                    if file.is_file():
                        # Simple similarity check based on name
                        if target_name.lower() in file.name.lower() or file.name.lower() in target_name.lower():
                            similar_files.append(file)
                
                if similar_files:
                    relative_files = []
                    for file in similar_files[:3]:  # Limit to 3 suggestions
                        try:
                            relative_path = file.relative_to(base_path)
                            relative_files.append(str(relative_path))
                        except ValueError:
                            relative_files.append(str(file))
                    
                    suggestions.append(f"Similar files found: {', '.join(relative_files)}")
            
            # Check if file exists with different extension
            for ext in ['.md', '.rst', '.txt', '.html']:
                alt_path = target_path.with_suffix(ext)
                if alt_path.exists():
                    try:
                        relative_path = alt_path.relative_to(base_path)
                        suggestions.append(f"File exists with different extension: {relative_path}")
                    except ValueError:
                        suggestions.append(f"File exists with different extension: {alt_path}")
                    break
        
        except Exception:
            pass  # Ignore errors in suggestion generation
        
        return suggestions
    
    def _generate_summary(self, results: List[LinkResult]) -> Dict[str, Any]:
        """Generate summary statistics."""
        total = len(results)
        valid = len([r for r in results if r.status == 'valid'])
        invalid = len([r for r in results if r.status == 'invalid'])
        unreachable = len([r for r in results if r.status == 'unreachable'])
        timeout = len([r for r in results if r.status == 'timeout'])
        skipped = len([r for r in results if r.status == 'skipped'])
        
        return {
            'total_links': total,
            'valid_links': valid,
            'invalid_links': invalid,
            'unreachable_links': unreachable,
            'timeout_links': timeout,
            'skipped_links': skipped,
            'success_rate': (valid / total * 100) if total > 0 else 0.0,
            'issues_found': invalid + unreachable + timeout
        }
    
    def _generate_suggestions(self, results: List[LinkResult], file_path: str) -> List[str]:
        """Generate overall suggestions for improvement."""
        suggestions = []
        
        invalid_links = [r for r in results if r.status in ['invalid', 'unreachable', 'timeout']]
        
        if invalid_links:
            suggestions.append(f"Fix {len(invalid_links)} broken links in {Path(file_path).name}")
        
        redirects = [r for r in results if r.redirect_url]
        if redirects:
            suggestions.append(f"Update {len(redirects)} redirected links to their final destinations")
        
        external_issues = [r for r in results if r.link.is_external and r.status != 'valid']
        if external_issues:
            suggestions.append(f"Review {len(external_issues)} external links that may be temporary issues")
        
        return suggestions
    
    def _result_to_dict(self, result: LinkResult) -> Dict[str, Any]:
        """Convert LinkResult to dictionary."""
        return {
            'url': result.link.url,
            'text': result.link.text,
            'line_number': result.link.line_number,
            'column': result.link.column,
            'is_external': result.link.is_external,
            'is_anchor': result.link.is_anchor,
            'anchor_target': result.link.anchor_target,
            'context': result.link.context,
            'status': result.status,
            'status_code': result.status_code,
            'error_message': result.error_message,
            'response_time': result.response_time,
            'redirect_url': result.redirect_url,
            'suggestions': result.suggestions
        }
    
    def _create_empty_results(self, file_path: str) -> Dict[str, Any]:
        """Create empty results when no links found."""
        return {
            'file_path': file_path,
            'file_format': self._detect_format(Path(file_path)),
            'total_links': 0,
            'checked_links': 0,
            'summary': {
                'total_links': 0,
                'valid_links': 0,
                'invalid_links': 0,
                'unreachable_links': 0,
                'timeout_links': 0,
                'skipped_links': 0,
                'success_rate': 100.0,
                'issues_found': 0
            },
            'results': [],
            'suggestions': [],
            'check_timestamp': self._get_timestamp(),
            'configuration': {
                'check_external_links': self.check_external_links,
                'link_timeout': self.link_timeout,
                'follow_redirects': self.follow_redirects
            }
        }
    
    def _get_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime
        return datetime.now().isoformat()