"""Search and query tools for the memory graph server."""

import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from dataclasses import asdict
from collections import defaultdict


class OptimizedSearchEngine:
    """Optimized search engine with caching and indexing."""
    
    def __init__(self, knowledge_graph):
        """Initialize search engine with knowledge graph reference."""
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)
        
        # Search result cache (LRU-like)
        self._search_cache = {}
        self._cache_max_size = 100
        self._cache_hits = 0
        self._cache_misses = 0
    
    def advanced_search(self, query: str, limit: int = 10, min_score: float = 0.1):
        """Optimized advanced search with caching and improved scoring."""
        # Check cache first
        cache_key = f"{query}:{limit}:{min_score}"
        if cache_key in self._search_cache:
            self._cache_hits += 1
            self.logger.debug(f"Cache hit for query: '{query}'")
            return self._search_cache[cache_key]
        
        self._cache_misses += 1
        self.logger.debug(f"Cache miss for query: '{query}' (hits: {self._cache_hits}, misses: {self._cache_misses})")
        
        # Perform search
        results = self._perform_optimized_search(query, limit, min_score)
        
        # Cache results (with size limit)
        if len(self._search_cache) >= self._cache_max_size:
            # Remove oldest entry (simple FIFO)
            oldest_key = next(iter(self._search_cache))
            del self._search_cache[oldest_key]
        
        self._search_cache[cache_key] = results
        return results
    
    def _perform_optimized_search(self, query: str, limit: int, min_score: float):
        """Perform the actual search with optimized algorithms."""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        # Fast path: exact name match
        if query_lower in [name.lower() for name in self.kg.entities.keys()]:
            exact_matches = [
                name for name in self.kg.entities.keys() 
                if name.lower() == query_lower
            ]
            if exact_matches:
                entity_name = exact_matches[0]
                entity = self.kg.entities[entity_name]
                related_entities = [
                    rel.to_entity for rel in self.kg.relation_index.get(entity_name, [])
                ][:5]
                
                # Robust import handling for SearchResult
                try:
                    from main_optimized import SearchResult
                except ImportError:
                    try:
                        from main import SearchResult
                    except ImportError:
                        try:
                            from memory_graph_server.main import SearchResult
                        except ImportError:
                            # Fallback - define SearchResult locally
                            from dataclasses import dataclass
                            from typing import List
                            @dataclass
                            class SearchResult:
                                entity_name: str
                                entity_type: str  
                                match_score: float
                                match_reason: str
                                observations: List[str]
                                related_entities: List[str]
                return [SearchResult(
                    entity_name=entity_name,
                    entity_type=entity.entity_type,
                    match_score=10.0,
                    match_reason="exact_name_match",
                    observations=entity.observations[:3],
                    related_entities=related_entities
                )]
        
        # Use word-based index for faster search
        candidate_entities = set()
        
        # Find candidates using observation index
        for word in query_words:
            if word in self.kg.observation_index:
                candidate_entities.update(self.kg.observation_index[word])
        
        # If no word matches, fall back to all entities (for partial matches)
        if not candidate_entities:
            candidate_entities = set(self.kg.entities.keys())
        
        # Score candidates
        results = []
        for entity_name in candidate_entities:
            if entity_name not in self.kg.entities:
                continue
                
            entity = self.kg.entities[entity_name]
            score = self._calculate_entity_score(entity_name, entity, query_lower, query_words)
            
            if score >= min_score:
                # Get related entities
                related_entities = [
                    rel.to_entity for rel in self.kg.relation_index.get(entity_name, [])
                ][:5]
                
                # Robust import handling for SearchResult
                try:
                    from main_optimized import SearchResult
                except ImportError:
                    try:
                        from main import SearchResult
                    except ImportError:
                        try:
                            from memory_graph_server.main import SearchResult
                        except ImportError:
                            # Fallback - define SearchResult locally
                            from dataclasses import dataclass
                            from typing import List
                            @dataclass
                            class SearchResult:
                                entity_name: str
                                entity_type: str  
                                match_score: float
                                match_reason: str
                                observations: List[str]
                                related_entities: List[str]
                result = SearchResult(
                    entity_name=entity_name,
                    entity_type=entity.entity_type,
                    match_score=score,
                    match_reason=self._get_match_reason(entity_name, entity, query_lower, query_words),
                    observations=entity.observations[:3],
                    related_entities=related_entities
                )
                results.append(result)
        
        # Sort by score and limit results
        results.sort(key=lambda x: x.match_score, reverse=True)
        return results[:limit]
    
    def _calculate_entity_score(self, entity_name: str, entity, query_lower: str, query_words: set) -> float:
        """Calculate relevance score for an entity."""
        score = 0.0
        
        # Name matching (highest weight)
        if query_lower == entity_name.lower():
            score += 10.0
        elif query_lower in entity_name.lower():
            score += 5.0
        
        # Entity type matching
        if query_lower in entity.entity_type.lower():
            score += 3.0
        
        # Tag matching
        for tag in entity.tags:
            if query_lower in tag.lower():
                score += 2.0
        
        # Observation matching (optimized)
        observation_score = 0.0
        for obs in entity.observations:
            obs_lower = obs.lower()
            if query_lower in obs_lower:
                observation_score += 1.0
            
            # Word overlap scoring (more efficient)
            obs_words = set(obs_lower.split())
            word_overlap = len(query_words.intersection(obs_words))
            if word_overlap > 0:
                observation_score += word_overlap * 0.5
        
        score += min(observation_score, 5.0)  # Cap observation score
        
        # Metadata matching
        for key, value in entity.metadata.items():
            if isinstance(value, str) and query_lower in value.lower():
                score += 0.5
        
        # Apply confidence multiplier
        score *= entity.confidence_score
        
        return score
    
    def _get_match_reason(self, entity_name: str, entity, query_lower: str, query_words: set) -> str:
        """Get detailed match reason for debugging."""
        reasons = []
        
        if query_lower == entity_name.lower():
            reasons.append("exact_name_match")
        elif query_lower in entity_name.lower():
            reasons.append("partial_name_match")
        
        if query_lower in entity.entity_type.lower():
            reasons.append("entity_type_match")
        
        tag_matches = sum(1 for tag in entity.tags if query_lower in tag.lower())
        if tag_matches > 0:
            reasons.append(f"tag_match_x{tag_matches}")
        
        observation_matches = sum(1 for obs in entity.observations if query_lower in obs.lower())
        if observation_matches > 0:
            reasons.append(f"observation_match_x{observation_matches}")
        
        metadata_matches = sum(
            1 for value in entity.metadata.values() 
            if isinstance(value, str) and query_lower in value.lower()
        )
        if metadata_matches > 0:
            reasons.append("metadata_match")
        
        return ", ".join(reasons) if reasons else "word_match"
    
    def get_cache_stats(self) -> Dict[str, int]:
        """Get search cache statistics."""
        return {
            "cache_size": len(self._search_cache),
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "hit_rate": self._cache_hits / (self._cache_hits + self._cache_misses) if (self._cache_hits + self._cache_misses) > 0 else 0
        }
    
    def clear_cache(self):
        """Clear search cache."""
        self._search_cache.clear()
        self.logger.info("Search cache cleared")


class SearchTools:
    """Tools for searching and querying the knowledge graph."""
    
    def __init__(self, knowledge_graph):
        """Initialize with knowledge graph reference."""
        self.kg = knowledge_graph
        self.logger = logging.getLogger(__name__)
        self.search_engine = OptimizedSearchEngine(knowledge_graph)
    
    def search_nodes(self, query: str) -> str:
        """Advanced search for nodes with scoring and ranking."""
        try:
            results = self.search_engine.advanced_search(query)
            search_results = [asdict(result) for result in results]
            
            response = {
                "query": query,
                "total_results": len(search_results),
                "results": search_results,
                "search_timestamp": datetime.now().isoformat(),
                "cache_stats": self.search_engine.get_cache_stats()
            }
            
            self.logger.info(f"Search query '{query}' returned {len(search_results)} results")
            return json.dumps(response, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to search nodes: {e}")
            return f"Error searching nodes: {str(e)}"
    
    def advanced_search_with_options(self, query: str, limit: int = 10, min_score: float = 0.1) -> str:
        """Advanced search with configurable options."""
        try:
            results = self.search_engine.advanced_search(query, limit, min_score)
            search_results = [asdict(result) for result in results]
            
            response = {
                "query": query,
                "search_options": {
                    "limit": limit,
                    "min_score": min_score
                },
                "total_results": len(search_results),
                "results": search_results,
                "search_timestamp": datetime.now().isoformat(),
                "performance_stats": self.search_engine.get_cache_stats()
            }
            
            self.logger.info(f"Advanced search '{query}' with limit={limit}, min_score={min_score} returned {len(search_results)} results")
            return json.dumps(response, indent=2, ensure_ascii=False)
        except Exception as e:
            self.logger.error(f"Failed to perform advanced search: {e}")
            return f"Error in advanced search: {str(e)}"