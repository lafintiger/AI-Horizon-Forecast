#!/usr/bin/env python3
"""
Academic Database Integration for AI-Horizon Citation Management

This module provides integration with major academic databases to automatically
enrich citations, validate references, and maintain up-to-date bibliographic
information for NSF research compliance.
"""

import asyncio
import aiohttp
import xml.etree.ElementTree as ET
import json
import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import logging
from urllib.parse import quote_plus, urljoin
import time

from .academic_references import Citation

logger = logging.getLogger(__name__)

@dataclass
class AcademicSearchResult:
    """Structured result from academic database search."""
    title: str
    authors: List[str]
    venue: str
    year: int
    doi: str = ""
    url: str = ""
    abstract: str = ""
    citation_count: int = 0
    database_source: str = ""
    confidence_score: float = 0.0
    raw_data: Dict[str, Any] = None

class AcademicDatabaseIntegrator:
    """
    Integration layer for academic databases.
    
    Supports:
    - DBLP Computer Science Bibliography
    - ACM Digital Library (via DOI resolution)
    - IEEE Xplore (via DOI resolution)
    - CrossRef for DOI validation
    - Semantic Scholar for citation metrics
    """
    
    def __init__(self):
        self.session = None
        self.rate_limits = {
            'dblp': {'requests_per_minute': 60, 'last_request': 0, 'request_count': 0},
            'crossref': {'requests_per_minute': 50, 'last_request': 0, 'request_count': 0},
            'semantic_scholar': {'requests_per_minute': 100, 'last_request': 0, 'request_count': 0}
        }
        
        # Database endpoints
        self.endpoints = {
            'dblp_search': 'https://dblp.org/search/publ/api',
            'dblp_person': 'https://dblp.org/search/author/api',
            'crossref_works': 'https://api.crossref.org/works',
            'semantic_scholar_search': 'https://api.semanticscholar.org/graph/v1/paper/search',
            'semantic_scholar_paper': 'https://api.semanticscholar.org/graph/v1/paper'
        }
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            headers={
                'User-Agent': 'AI-Horizon Academic Integration/1.0 (Research Tool; NSF Award #2528858)'
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
    
    def _check_rate_limit(self, service: str) -> bool:
        """Check if we can make a request to the service without hitting rate limits."""
        now = time.time()
        limits = self.rate_limits[service]
        
        # Reset counter if it's been more than a minute
        if now - limits['last_request'] > 60:
            limits['request_count'] = 0
        
        return limits['request_count'] < limits['requests_per_minute']
    
    def _record_request(self, service: str):
        """Record that we made a request to the service."""
        now = time.time()
        self.rate_limits[service]['last_request'] = now
        self.rate_limits[service]['request_count'] += 1
    
    async def search_dblp(self, query: str, max_results: int = 10) -> List[AcademicSearchResult]:
        """
        Search DBLP Computer Science Bibliography.
        
        Args:
            query: Search query (title, author, keyword)
            max_results: Maximum number of results to return
            
        Returns:
            List of academic search results
        """
        if not self._check_rate_limit('dblp'):
            logger.warning("DBLP rate limit exceeded, skipping search")
            return []
        
        try:
            self._record_request('dblp')
            
            params = {
                'q': query,
                'format': 'xml',
                'h': min(max_results, 100)  # DBLP max is 100
            }
            
            async with self.session.get(self.endpoints['dblp_search'], params=params) as response:
                if response.status == 200:
                    content = await response.text()
                    return self._parse_dblp_response(content)
                else:
                    logger.error(f"DBLP search failed with status {response.status}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error searching DBLP: {e}")
            return []
    
    def _parse_dblp_response(self, xml_content: str) -> List[AcademicSearchResult]:
        """Parse DBLP XML response into structured results."""
        results = []
        
        try:
            root = ET.fromstring(xml_content)
            
            for hit in root.findall('.//hit'):
                info = hit.find('info')
                if info is None:
                    continue
                
                # Extract basic information
                title = info.find('title')
                title_text = title.text if title is not None else "Unknown Title"
                
                # Extract authors
                authors = []
                for author in info.findall('author'):
                    if author.text:
                        authors.append(author.text)
                
                # Extract venue and year
                venue_elem = info.find('venue')
                year_elem = info.find('year')
                url_elem = info.find('url')
                doi_elem = info.find('doi')
                
                venue = venue_elem.text if venue_elem is not None else "Unknown Venue"
                year = int(year_elem.text) if year_elem is not None else 0
                url = url_elem.text if url_elem is not None else ""
                doi = doi_elem.text if doi_elem is not None else ""
                
                result = AcademicSearchResult(
                    title=title_text,
                    authors=authors,
                    venue=venue,
                    year=year,
                    doi=doi,
                    url=url,
                    database_source="DBLP",
                    confidence_score=0.8,  # DBLP is highly reliable
                    raw_data={'dblp_key': info.get('key', '')}
                )
                
                results.append(result)
                
        except Exception as e:
            logger.error(f"Error parsing DBLP response: {e}")
        
        return results
    
    async def validate_doi(self, doi: str) -> Optional[AcademicSearchResult]:
        """
        Validate and enrich a DOI using CrossRef.
        
        Args:
            doi: DOI to validate and enrich
            
        Returns:
            Enriched citation information or None if invalid
        """
        if not doi or not self._check_rate_limit('crossref'):
            return None
        
        try:
            self._record_request('crossref')
            
            # Clean DOI
            clean_doi = doi.replace('https://doi.org/', '').replace('http://dx.doi.org/', '')
            
            url = f"{self.endpoints['crossref_works']}/{quote_plus(clean_doi)}"
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_crossref_response(data)
                else:
                    logger.warning(f"DOI validation failed for {doi}: status {response.status}")
                    return None
                    
        except Exception as e:
            logger.error(f"Error validating DOI {doi}: {e}")
            return None
    
    def _parse_crossref_response(self, data: Dict) -> Optional[AcademicSearchResult]:
        """Parse CrossRef response into structured result."""
        try:
            work = data.get('message', {})
            
            # Extract title
            titles = work.get('title', [])
            title = titles[0] if titles else "Unknown Title"
            
            # Extract authors
            authors = []
            for author in work.get('author', []):
                given = author.get('given', '')
                family = author.get('family', '')
                if given and family:
                    authors.append(f"{given} {family}")
                elif family:
                    authors.append(family)
            
            # Extract venue
            venue_list = work.get('container-title', [])
            venue = venue_list[0] if venue_list else "Unknown Venue"
            
            # Extract year
            date_parts = work.get('published-print', {}).get('date-parts', [[]])
            if not date_parts[0]:
                date_parts = work.get('published-online', {}).get('date-parts', [[]])
            year = date_parts[0][0] if date_parts[0] else 0
            
            # Extract DOI and URL
            doi = work.get('DOI', '')
            url = work.get('URL', f"https://doi.org/{doi}" if doi else '')
            
            # Extract abstract if available
            abstract = work.get('abstract', '')
            
            # Citation count (if available)
            citation_count = work.get('is-referenced-by-count', 0)
            
            return AcademicSearchResult(
                title=title,
                authors=authors,
                venue=venue,
                year=year,
                doi=doi,
                url=url,
                abstract=abstract,
                citation_count=citation_count,
                database_source="CrossRef",
                confidence_score=0.9,  # CrossRef is highly authoritative
                raw_data=work
            )
            
        except Exception as e:
            logger.error(f"Error parsing CrossRef response: {e}")
            return None
    
    async def enrich_citation_with_metrics(self, citation: Citation) -> Dict[str, Any]:
        """
        Enrich a citation with additional metrics from Semantic Scholar.
        
        Args:
            citation: Citation object to enrich
            
        Returns:
            Dictionary with enrichment data
        """
        if not self._check_rate_limit('semantic_scholar'):
            return {}
        
        try:
            self._record_request('semantic_scholar')
            
            # Search by title or DOI
            search_query = citation.title
            if citation.doi:
                search_query = f"DOI:{citation.doi}"
            
            params = {
                'query': search_query,
                'limit': 5,
                'fields': 'paperId,title,authors,year,citationCount,influentialCitationCount,url,abstract,venue'
            }
            
            async with self.session.get(self.endpoints['semantic_scholar_search'], params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._find_best_semantic_match(citation, data)
                else:
                    logger.warning(f"Semantic Scholar search failed: status {response.status}")
                    return {}
                    
        except Exception as e:
            logger.error(f"Error enriching citation with metrics: {e}")
            return {}
    
    def _find_best_semantic_match(self, citation: Citation, search_data: Dict) -> Dict[str, Any]:
        """Find the best matching paper from Semantic Scholar results."""
        papers = search_data.get('data', [])
        
        best_match = None
        best_score = 0.0
        
        for paper in papers:
            score = self._calculate_match_score(citation, paper)
            if score > best_score and score > 0.7:  # Minimum confidence threshold
                best_score = score
                best_match = paper
        
        if best_match:
            return {
                'semantic_scholar_id': best_match.get('paperId'),
                'citation_count': best_match.get('citationCount', 0),
                'influential_citation_count': best_match.get('influentialCitationCount', 0),
                'abstract': best_match.get('abstract', ''),
                'semantic_scholar_url': best_match.get('url', ''),
                'match_confidence': best_score
            }
        
        return {}
    
    def _calculate_match_score(self, citation: Citation, paper: Dict) -> float:
        """Calculate similarity score between citation and paper."""
        score = 0.0
        
        # Title similarity (most important)
        title_score = self._string_similarity(citation.title.lower(), paper.get('title', '').lower())
        score += title_score * 0.6
        
        # Author similarity
        citation_authors = set(author.lower() for author in citation.authors)
        paper_authors = set(author.get('name', '').lower() for author in paper.get('authors', []))
        
        if citation_authors and paper_authors:
            author_overlap = len(citation_authors & paper_authors) / len(citation_authors | paper_authors)
            score += author_overlap * 0.3
        
        # Year match
        if citation.year == paper.get('year'):
            score += 0.1
        
        return score
    
    def _string_similarity(self, s1: str, s2: str) -> float:
        """Calculate string similarity using character overlap."""
        if not s1 or not s2:
            return 0.0
        
        # Simple character overlap ratio
        set1 = set(s1.replace(' ', ''))
        set2 = set(s2.replace(' ', ''))
        
        if not set1 or not set2:
            return 0.0
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0

class CitationEnrichmentService:
    """
    High-level service for citation enrichment and validation.
    """
    
    def __init__(self):
        self.integrator = AcademicDatabaseIntegrator()
    
    async def enrich_citation(self, citation: Citation) -> Tuple[Citation, Dict[str, Any]]:
        """
        Enrich a citation with data from academic databases.
        
        Args:
            citation: Citation to enrich
            
        Returns:
            Tuple of (enriched_citation, metadata)
        """
        enriched_citation = citation
        metadata = {
            'enrichment_timestamp': datetime.now().isoformat(),
            'sources_consulted': [],
            'validation_status': 'unknown',
            'additional_data': {}
        }
        
        async with self.integrator:
            # 1. Validate DOI if present
            if citation.doi:
                logger.info(f"Validating DOI: {citation.doi}")
                doi_result = await self.integrator.validate_doi(citation.doi)
                if doi_result:
                    metadata['sources_consulted'].append('CrossRef')
                    metadata['validation_status'] = 'validated'
                    
                    # Update citation with validated information
                    if not citation.url and doi_result.url:
                        enriched_citation.url = doi_result.url
                    if not citation.venue and doi_result.venue:
                        enriched_citation.venue = doi_result.venue
                    
                    metadata['additional_data']['crossref'] = asdict(doi_result)
            
            # 2. Search DBLP for computer science papers
            if 'computer' in citation.venue.lower() or 'ieee' in citation.venue.lower() or 'acm' in citation.venue.lower():
                logger.info(f"Searching DBLP for: {citation.title}")
                dblp_results = await self.integrator.search_dblp(citation.title, max_results=5)
                if dblp_results:
                    metadata['sources_consulted'].append('DBLP')
                    # Find best match
                    best_match = max(dblp_results, key=lambda x: x.confidence_score)
                    if best_match.confidence_score > 0.7:
                        metadata['additional_data']['dblp'] = asdict(best_match)
                        
                        # Update citation with DBLP information
                        if not enriched_citation.doi and best_match.doi:
                            enriched_citation.doi = best_match.doi
                        if not enriched_citation.url and best_match.url:
                            enriched_citation.url = best_match.url
            
            # 3. Enrich with citation metrics
            logger.info(f"Enriching with citation metrics: {citation.title}")
            semantic_data = await self.integrator.enrich_citation_with_metrics(enriched_citation)
            if semantic_data:
                metadata['sources_consulted'].append('Semantic Scholar')
                metadata['additional_data']['semantic_scholar'] = semantic_data
        
        return enriched_citation, metadata
    
    async def batch_enrich_citations(self, citations: List[Citation]) -> List[Tuple[Citation, Dict[str, Any]]]:
        """
        Enrich multiple citations in batch with rate limiting.
        
        Args:
            citations: List of citations to enrich
            
        Returns:
            List of (enriched_citation, metadata) tuples
        """
        results = []
        
        for i, citation in enumerate(citations):
            logger.info(f"Enriching citation {i+1}/{len(citations)}: {citation.title}")
            
            try:
                enriched_citation, metadata = await self.enrich_citation(citation)
                results.append((enriched_citation, metadata))
                
                # Rate limiting delay
                if i < len(citations) - 1:
                    await asyncio.sleep(1)  # 1 second delay between requests
                    
            except Exception as e:
                logger.error(f"Error enriching citation '{citation.title}': {e}")
                # Return original citation with error metadata
                error_metadata = {
                    'enrichment_timestamp': datetime.now().isoformat(),
                    'sources_consulted': [],
                    'validation_status': 'error',
                    'error': str(e),
                    'additional_data': {}
                }
                results.append((citation, error_metadata))
        
        return results

# Utility functions for integration with existing system

def sync_enrich_citation(citation: Citation) -> Tuple[Citation, Dict[str, Any]]:
    """
    Synchronous wrapper for citation enrichment.
    
    Args:
        citation: Citation to enrich
        
    Returns:
        Tuple of (enriched_citation, metadata)
    """
    service = CitationEnrichmentService()
    
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(service.enrich_citation(citation))

def sync_batch_enrich_citations(citations: List[Citation]) -> List[Tuple[Citation, Dict[str, Any]]]:
    """
    Synchronous wrapper for batch citation enrichment.
    
    Args:
        citations: List of citations to enrich
        
    Returns:
        List of (enriched_citation, metadata) tuples
    """
    service = CitationEnrichmentService()
    
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    
    return loop.run_until_complete(service.batch_enrich_citations(citations)) 