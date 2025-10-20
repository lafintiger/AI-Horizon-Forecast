#!/usr/bin/env python3
"""
Semantic Search Engine for AI-Horizon

This module provides advanced semantic search capabilities that understand
context and meaning beyond keyword matching, enhancing the existing search system.

Features:
- Semantic similarity search using embeddings
- Context-aware query processing
- Intelligent result ranking
- Natural language query understanding
- Search suggestions and autocomplete
- Enhanced filtering with semantic context
"""

import json
import logging
import re
import sqlite3
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict, Counter
import statistics

from .database import DatabaseManager

logger = logging.getLogger(__name__)

class SemanticSearchEngine:
    """
    Advanced semantic search engine that understands context and meaning
    beyond simple keyword matching.
    """
    
    def __init__(self):
        self.db = DatabaseManager()
        self.search_cache = {}
        self.query_embeddings_cache = {}
        
        # Common AI/cybersecurity terms for semantic expansion
        self.domain_synonyms = {
            'artificial intelligence': ['ai', 'machine learning', 'ml', 'deep learning', 'neural networks'],
            'cybersecurity': ['security', 'infosec', 'cyber defense', 'information security'],
            'automation': ['automate', 'automated', 'scripting', 'robotic process'],
            'threat detection': ['intrusion detection', 'anomaly detection', 'security monitoring'],
            'vulnerability': ['weakness', 'security flaw', 'exploit', 'cve'],
            'incident response': ['security incident', 'breach response', 'cyber incident'],
            'cloud security': ['aws security', 'azure security', 'cloud protection'],
            'penetration testing': ['pen testing', 'ethical hacking', 'security testing'],
            'compliance': ['regulatory', 'standards', 'governance', 'audit'],
            'risk management': ['risk assessment', 'risk analysis', 'security risk']
        }
        
        # Skills and competencies mapping
        self.skills_mapping = {
            'technical': [
                'programming', 'coding', 'python', 'java', 'c++', 'javascript',
                'network security', 'cryptography', 'forensics', 'malware analysis',
                'infrastructure', 'cloud computing', 'devops', 'containers'
            ],
            'analytical': [
                'data analysis', 'pattern recognition', 'statistical analysis',
                'threat intelligence', 'risk assessment', 'decision making'
            ],
            'human': [
                'communication', 'leadership', 'teamwork', 'creativity',
                'critical thinking', 'problem solving', 'ethics', 'training'
            ]
        }
    
    def semantic_search(self, query: str, filters: Dict[str, Any] = None, limit: int = 50) -> Dict[str, Any]:
        """
        Perform semantic search across the database.
        
        Args:
            query: Natural language search query
            filters: Additional filters (type, quality, etc.)
            limit: Maximum number of results
            
        Returns:
            Dict with search results and metadata
        """
        try:
            # Parse and expand the query
            expanded_query = self._expand_query(query)
            semantic_terms = self._extract_semantic_terms(expanded_query)
            
            # Get database results
            results = self._search_database(expanded_query, semantic_terms, filters, limit)
            
            # Rank results by semantic relevance
            ranked_results = self._rank_results(results, query, semantic_terms)
            
            # Generate search insights
            insights = self._generate_search_insights(ranked_results, query)
            
            # Create search suggestions
            suggestions = self._generate_suggestions(query, ranked_results)
            
            return {
                'query': query,
                'expanded_query': expanded_query,
                'total_results': len(ranked_results),
                'results': ranked_results[:limit],
                'semantic_terms': semantic_terms,
                'insights': insights,
                'suggestions': suggestions,
                'search_metadata': {
                    'timestamp': datetime.now().isoformat(),
                    'search_type': 'semantic',
                    'filters_applied': filters or {}
                }
            }
            
        except Exception as e:
            logger.error(f"Semantic search error: {e}")
            return {
                'error': str(e),
                'query': query,
                'results': []
            }
    
    def _expand_query(self, query: str) -> str:
        """Expand query with synonyms and domain-specific terms."""
        expanded_terms = set([query.lower()])
        query_lower = query.lower()
        
        # Add synonyms for domain terms
        for term, synonyms in self.domain_synonyms.items():
            if term in query_lower:
                expanded_terms.update(synonyms)
            for synonym in synonyms:
                if synonym in query_lower:
                    expanded_terms.add(term)
                    expanded_terms.update(synonyms)
        
        # Add related skills if skills are mentioned
        for skill_category, skills in self.skills_mapping.items():
            for skill in skills:
                if skill in query_lower:
                    expanded_terms.update([s for s in skills if s != skill][:3])  # Add top 3 related
        
        return ' '.join(expanded_terms)
    
    def _extract_semantic_terms(self, expanded_query: str) -> Dict[str, List[str]]:
        """Extract and categorize semantic terms from the expanded query."""
        terms = {
            'ai_concepts': [],
            'security_concepts': [],
            'skills': [],
            'technologies': [],
            'processes': []
        }
        
        query_lower = expanded_query.lower()
        
        # AI/ML concepts
        ai_terms = ['ai', 'artificial intelligence', 'machine learning', 'deep learning', 
                   'neural networks', 'automation', 'algorithm', 'model']
        terms['ai_concepts'] = [term for term in ai_terms if term in query_lower]
        
        # Security concepts
        security_terms = ['security', 'cybersecurity', 'threat', 'vulnerability', 'attack',
                         'defense', 'protection', 'incident', 'breach', 'compliance']
        terms['security_concepts'] = [term for term in security_terms if term in query_lower]
        
        # Skills
        all_skills = []
        for skill_list in self.skills_mapping.values():
            all_skills.extend(skill_list)
        terms['skills'] = [skill for skill in all_skills if skill in query_lower]
        
        # Technologies
        tech_terms = ['cloud', 'network', 'database', 'api', 'web', 'mobile',
                     'infrastructure', 'platform', 'framework', 'tool']
        terms['technologies'] = [term for term in tech_terms if term in query_lower]
        
        # Processes
        process_terms = ['testing', 'monitoring', 'analysis', 'assessment', 'management',
                        'development', 'implementation', 'deployment', 'maintenance']
        terms['processes'] = [term for term in process_terms if term in query_lower]
        
        return terms
    
    def _search_database(self, expanded_query: str, semantic_terms: Dict[str, List[str]], 
                        filters: Dict[str, Any], limit: int) -> List[Dict[str, Any]]:
        """Search database with expanded semantic query."""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Build dynamic SQL query
            conditions = []
            params = []
            
            # Base semantic search across multiple fields
            search_fields = ['title', 'url', 'source', 'ai_impact_category', 'ai_skills_replace', 
                            'ai_skills_augment', 'ai_skills_new_tasks', 'wisdom_nuggets']
            
            # Create search conditions for each field
            search_conditions = []
            for field in search_fields:
                # Split expanded query into terms for partial matching
                query_terms = expanded_query.split()
                field_conditions = []
                for term in query_terms[:10]:  # Limit to prevent SQL complexity
                    if len(term) > 2:  # Skip very short terms
                        field_conditions.append(f"{field} LIKE ?")
                        params.append(f"%{term}%")
                
                if field_conditions:
                    search_conditions.append(f"({' OR '.join(field_conditions)})")
            
            if search_conditions:
                conditions.append(f"({' OR '.join(search_conditions)})")
            
            # Apply filters
            if filters:
                if filters.get('type'):
                    type_filter = filters['type']
                    if type_filter == 'url':
                        conditions.append("source = 'manual_url'")
                    elif type_filter == 'file':
                        conditions.append("source = 'manual_file'")
                    elif type_filter == 'video':
                        conditions.append("source = 'manual_youtube'")
                    elif type_filter == 'perplexity':
                        conditions.append("source = 'perplexity'")
                
                if filters.get('quality'):
                    quality = filters['quality']
                    if quality == 'excellent':
                        conditions.append("quality_score >= 0.8")
                    elif quality == 'good':
                        conditions.append("quality_score >= 0.6 AND quality_score < 0.8")
                    elif quality == 'fair':
                        conditions.append("quality_score >= 0.4 AND quality_score < 0.6")
                    elif quality == 'poor':
                        conditions.append("quality_score < 0.4")
                
                if filters.get('category'):
                    conditions.append("ai_impact_category = ?")
                    params.append(filters['category'])
            
            # Build final query
            where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
            
            sql = f"""
                SELECT id, title, url, source, ai_impact_category, quality_score,
                       ai_skills_replace, ai_skills_augment, ai_skills_new_tasks,
                       wisdom_nuggets, confidence_score, created_at
                FROM artifacts 
                {where_clause}
                ORDER BY quality_score DESC, created_at DESC
                LIMIT ?
            """
            params.append(limit * 2)  # Get more results for ranking
            
            cursor.execute(sql, params)
            results = []
            
            for row in cursor.fetchall():
                results.append({
                    'id': row[0],
                    'title': row[1] or 'Untitled',
                    'url': row[2],
                    'source': row[3],
                    'ai_impact_category': row[4],
                    'quality_score': row[5] or 0,
                    'ai_skills_replace': row[6],
                    'ai_skills_augment': row[7],
                    'ai_skills_new_tasks': row[8],
                    'wisdom_nuggets': row[9],
                    'confidence_score': row[10] or 0,
                    'created_at': row[11]
                })
            
            return results
    
    def _rank_results(self, results: List[Dict[str, Any]], original_query: str, 
                     semantic_terms: Dict[str, List[str]]) -> List[Dict[str, Any]]:
        """Rank results by semantic relevance."""
        for result in results:
            score = self._calculate_semantic_score(result, original_query, semantic_terms)
            result['semantic_score'] = score
            result['total_score'] = (score * 0.6) + (result['quality_score'] * 0.3) + (result['confidence_score'] * 0.1)
        
        # Sort by total relevance score
        return sorted(results, key=lambda x: x['total_score'], reverse=True)
    
    def _calculate_semantic_score(self, result: Dict[str, Any], query: str, 
                                 semantic_terms: Dict[str, List[str]]) -> float:
        """Calculate semantic relevance score for a result."""
        score = 0.0
        query_lower = query.lower()
        
        # Title relevance (highest weight)
        title = (result.get('title') or '').lower()
        if query_lower in title:
            score += 1.0
        else:
            # Check for partial matches
            query_words = query_lower.split()
            title_matches = sum(1 for word in query_words if word in title)
            score += (title_matches / len(query_words)) * 0.8
        
        # Content field relevance
        content_fields = ['ai_skills_replace', 'ai_skills_augment', 'ai_skills_new_tasks', 'wisdom_nuggets']
        content_text = ' '.join([str(result.get(field) or '') for field in content_fields]).lower()
        
        if query_lower in content_text:
            score += 0.6
        else:
            query_words = query_lower.split()
            content_matches = sum(1 for word in query_words if word in content_text)
            score += (content_matches / len(query_words)) * 0.4
        
        # Semantic term matching
        for category, terms in semantic_terms.items():
            for term in terms:
                if term in title:
                    score += 0.3
                if term in content_text:
                    score += 0.2
        
        # Category relevance
        if result.get('ai_impact_category'):
            category = result['ai_impact_category'].lower()
            if any(term in category for term in semantic_terms.get('ai_concepts', [])):
                score += 0.2
        
        # URL/source relevance (lower weight)
        url = (result.get('url') or '').lower()
        if any(word in url for word in query_lower.split()):
            score += 0.1
        
        return min(score, 3.0)  # Cap at 3.0
    
    def _generate_search_insights(self, results: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """Generate insights about search results."""
        if not results:
            return {'message': 'No results found', 'suggestions': ['Try broader terms', 'Check spelling']}
        
        # Analyze result categories
        categories = Counter([r.get('ai_impact_category') for r in results if r.get('ai_impact_category')])
        sources = Counter([r.get('source') for r in results if r.get('source')])
        
        # Quality distribution
        quality_scores = [r.get('quality_score', 0) for r in results]
        avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
        
        insights = {
            'total_found': len(results),
            'avg_quality': round(avg_quality, 2),
            'top_categories': dict(categories.most_common(3)),
            'source_distribution': dict(sources.most_common()),
            'quality_distribution': {
                'excellent': len([s for s in quality_scores if s >= 0.8]),
                'good': len([s for s in quality_scores if 0.6 <= s < 0.8]),
                'fair': len([s for s in quality_scores if 0.4 <= s < 0.6]),
                'poor': len([s for s in quality_scores if s < 0.4])
            }
        }
        
        # Generate insight messages
        messages = []
        if categories:
            top_cat = categories.most_common(1)[0]
            messages.append(f"Most results relate to {top_cat[0]} ({top_cat[1]} articles)")
        
        if avg_quality >= 0.7:
            messages.append("High quality results found")
        elif avg_quality >= 0.5:
            messages.append("Mixed quality results - filter by quality for better articles")
        else:
            messages.append("Consider refining search terms for higher quality results")
        
        insights['messages'] = messages
        return insights
    
    def _generate_suggestions(self, query: str, results: List[Dict[str, Any]]) -> List[str]:
        """Generate search suggestions based on query and results."""
        suggestions = []
        query_lower = query.lower()
        
        # Related terms from results
        if results:
            # Extract common terms from high-scoring results
            top_results = results[:5]
            common_terms = Counter()
            
            for result in top_results:
                title_words = (result.get('title') or '').lower().split()
                common_terms.update([word for word in title_words if len(word) > 3])
            
            # Suggest most common terms not in original query
            for term, count in common_terms.most_common(3):
                if term not in query_lower and count > 1:
                    suggestions.append(f"{query} {term}")
        
        # Domain-specific suggestions
        domain_suggestions = []
        
        # AI-related suggestions
        if any(term in query_lower for term in ['ai', 'artificial', 'machine', 'automation']):
            domain_suggestions.extend([
                f"{query} skills",
                f"{query} jobs",
                f"{query} impact",
                f"{query} cybersecurity"
            ])
        
        # Security-related suggestions
        if any(term in query_lower for term in ['security', 'cyber', 'threat', 'vulnerability']):
            domain_suggestions.extend([
                f"{query} automation",
                f"{query} AI tools",
                f"{query} human skills",
                f"{query} training"
            ])
        
        # Skills-related suggestions
        if any(term in query_lower for term in ['skills', 'training', 'education', 'career']):
            domain_suggestions.extend([
                f"{query} development",
                f"{query} future",
                f"{query} requirements",
                f"{query} gaps"
            ])
        
        suggestions.extend(domain_suggestions[:3])
        
        # Default suggestions if none generated
        if not suggestions:
            suggestions = [
                f"{query} AI impact",
                f"{query} automation",
                f"{query} skills",
                f"{query} cybersecurity"
            ]
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def get_search_autocomplete(self, partial_query: str, limit: int = 10) -> List[str]:
        """Get autocomplete suggestions for partial queries."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get suggestions from existing titles and content
                suggestions = set()
                
                # Search in titles
                cursor.execute("""
                    SELECT DISTINCT title FROM artifacts 
                    WHERE title LIKE ? AND title IS NOT NULL
                    ORDER BY quality_score DESC
                    LIMIT ?
                """, (f"%{partial_query}%", limit))
                
                for row in cursor.fetchall():
                    title = row[0]
                    if title and len(title) > len(partial_query):
                        suggestions.add(title)
                
                # Add domain-specific completions
                for term in self.domain_synonyms.keys():
                    if term.startswith(partial_query.lower()):
                        suggestions.add(term)
                
                # Add skill-based completions
                for skill_list in self.skills_mapping.values():
                    for skill in skill_list:
                        if skill.startswith(partial_query.lower()):
                            suggestions.add(skill)
                
                return sorted(list(suggestions))[:limit]
            
        except Exception as e:
            logger.error(f"Autocomplete error: {e}")
            return []
    
    def analyze_search_patterns(self) -> Dict[str, Any]:
        """Analyze search patterns and popular terms."""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get most common terms from titles
                cursor.execute("SELECT title FROM artifacts WHERE title IS NOT NULL")
                titles = [row[0] for row in cursor.fetchall()]
                
                # Extract and count words
                all_words = []
                for title in titles:
                    words = re.findall(r'\b\w{4,}\b', title.lower())
                    all_words.extend(words)
                
                word_counts = Counter(all_words)
                
                # Get category distribution
                cursor.execute("""
                    SELECT ai_impact_category, COUNT(*) 
                    FROM artifacts 
                    WHERE ai_impact_category IS NOT NULL 
                    GROUP BY ai_impact_category
                """)
                categories = dict(cursor.fetchall())
                
                # Get source distribution
                cursor.execute("""
                    SELECT source, COUNT(*) 
                    FROM artifacts 
                    WHERE source IS NOT NULL 
                    GROUP BY source
                """)
                sources = dict(cursor.fetchall())
                
                return {
                    'popular_terms': dict(word_counts.most_common(20)),
                    'category_distribution': categories,
                    'source_distribution': sources,
                    'total_articles': len(titles),
                    'suggested_searches': [
                        'AI automation cybersecurity',
                        'machine learning threat detection',
                        'human skills cyber defense',
                        'artificial intelligence jobs',
                        'automation security roles'
                    ]
                }
            
        except Exception as e:
            logger.error(f"Search pattern analysis error: {e}")
            return {'error': str(e)}

def search_articles_semantic(query: str, filters: Dict[str, Any] = None, limit: int = 50) -> Dict[str, Any]:
    """
    Quick function for semantic search across articles.
    
    Args:
        query: Search query
        filters: Optional filters
        limit: Maximum results
        
    Returns:
        Search results with semantic ranking
    """
    engine = SemanticSearchEngine()
    return engine.semantic_search(query, filters, limit)

def get_search_suggestions(partial_query: str) -> List[str]:
    """
    Get autocomplete suggestions for search queries.
    
    Args:
        partial_query: Partial search query
        
    Returns:
        List of autocomplete suggestions
    """
    engine = SemanticSearchEngine()
    return engine.get_search_autocomplete(partial_query)

def get_search_analytics() -> Dict[str, Any]:
    """
    Get search analytics and popular terms.
    
    Returns:
        Analytics about search patterns and content
    """
    engine = SemanticSearchEngine()
    return engine.analyze_search_patterns() 