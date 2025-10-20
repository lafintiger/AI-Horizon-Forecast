"""
Standard Output Schema for AI-Horizon Analysis Tools

Provides consistent, machine-readable output format for all analysis tools
to enable seamless integration with downstream systems (educational resource
discovery, curriculum generation, etc.).

All analysis tools should use these wrappers to ensure:
- Consistent structure across tools
- Version tracking
- Confidence scoring
- Machine-actionable insights
- Human-readable summaries
"""

from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict, field
from enum import Enum


class AnalysisToolType(Enum):
    """Types of analysis tools."""
    SKILLS_PREDICTION = "skills_prediction"
    PROGRAM_ANALYSIS = "program_analysis"
    CATEGORY_NARRATIVE = "category_narrative"
    TREND_ANALYSIS = "trend_analysis"
    QUALITY_ANALYSIS = "quality_analysis"
    ADOPTION_PREDICTION = "adoption_prediction"
    SENTIMENT_ANALYSIS = "sentiment_analysis"
    DISTRIBUTION_ANALYSIS = "distribution_analysis"


class ActionType(Enum):
    """Types of machine actions that can be recommended."""
    CREATE_LEARNING_RESOURCE = "create_learning_resource"
    SEARCH_EDUCATIONAL_CONTENT = "search_educational_content"
    UPDATE_CURRICULUM = "update_curriculum"
    ALERT_STAKEHOLDER = "alert_stakeholder"
    SCHEDULE_FOLLOW_UP = "schedule_follow_up"
    EXPAND_COLLECTION = "expand_collection"
    REPROCESS_CATEGORY = "reprocess_category"


class PriorityLevel(Enum):
    """Priority levels for actions and insights."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class AnalysisMetadata:
    """Metadata about the analysis execution."""
    tool_name: str
    tool_type: str
    version: str
    generated_at: str
    methodology: str
    data_sources_count: int
    confidence: float  # 0.0 to 1.0
    processing_time_seconds: Optional[float] = None
    parameters: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class MachineAction:
    """Machine-actionable recommendation."""
    action_type: str  # ActionType enum value
    priority: str  # PriorityLevel enum value
    target: str  # What to act on (skill name, category, etc.)
    rationale: str  # Why this action is recommended
    parameters: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    timeframe: Optional[str] = None  # When to execute (immediate, 1_week, 1_month)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class EducationalResourceQuery:
    """Specification for educational resource search."""
    skill_or_topic: str
    search_query: str
    target_audience: List[str]
    difficulty_level: str  # beginner, intermediate, advanced, expert
    prerequisites: List[str]
    priority: float  # 0.0 to 10.0
    resource_types: List[str]  # course, tutorial, book, certification, etc.
    preferred_free: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class VisualizationData:
    """Data formatted for visualization."""
    chart_type: str  # bar, line, pie, scatter, heatmap
    title: str
    data: Dict[str, Any]  # Chart-specific data structure
    description: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class HumanSummary:
    """Human-readable summary of findings."""
    executive_summary: str
    key_findings: List[str]
    recommendations: List[str]
    limitations: Optional[List[str]] = None
    next_steps: Optional[List[str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class StandardAnalysisOutput:
    """
    Standard wrapper for all analysis tool outputs.
    
    Provides consistent structure for:
    - Metadata (what, when, how confident)
    - Results (tool-specific findings)
    - Machine actions (what downstream systems should do)
    - Educational queries (for resource discovery)
    - Visualization data (for dashboards)
    - Human summary (for reports)
    
    Usage:
        output = StandardAnalysisOutput(
            metadata=AnalysisMetadata(...),
            results={"skill_predictions": [...]},
            tool_type=AnalysisToolType.SKILLS_PREDICTION
        )
        
        # Add machine actions
        output.add_action(
            action_type=ActionType.CREATE_LEARNING_RESOURCE,
            priority=PriorityLevel.CRITICAL,
            target="prompt_engineering",
            rationale="High demand, low supply"
        )
        
        # Add educational query
        output.add_educational_query(
            skill_or_topic="prompt_engineering",
            search_query="prompt engineering for cybersecurity free courses",
            target_audience=["security_analysts"],
            difficulty_level="beginner"
        )
        
        # Get final output
        json_output = output.to_dict()
    """
    
    def __init__(
        self,
        metadata: AnalysisMetadata,
        results: Dict[str, Any],
        tool_type: AnalysisToolType
    ):
        """
        Initialize standard output wrapper.
        
        Args:
            metadata: Analysis metadata
            results: Tool-specific results
            tool_type: Type of analysis tool
        """
        self.metadata = metadata
        self.results = results
        self.tool_type = tool_type
        self.machine_actions: List[MachineAction] = []
        self.educational_queries: List[EducationalResourceQuery] = []
        self.visualizations: List[VisualizationData] = []
        self.human_summary: Optional[HumanSummary] = None
    
    def add_action(
        self,
        action_type: ActionType,
        priority: PriorityLevel,
        target: str,
        rationale: str,
        parameters: Optional[Dict[str, Any]] = None,
        confidence: float = 1.0,
        timeframe: Optional[str] = None
    ) -> None:
        """Add a machine-actionable recommendation."""
        action = MachineAction(
            action_type=action_type.value,
            priority=priority.value,
            target=target,
            rationale=rationale,
            parameters=parameters or {},
            confidence=confidence,
            timeframe=timeframe
        )
        self.machine_actions.append(action)
    
    def add_educational_query(
        self,
        skill_or_topic: str,
        search_query: str,
        target_audience: List[str],
        difficulty_level: str,
        prerequisites: Optional[List[str]] = None,
        priority: float = 5.0,
        resource_types: Optional[List[str]] = None,
        preferred_free: bool = True
    ) -> None:
        """Add an educational resource search specification."""
        query = EducationalResourceQuery(
            skill_or_topic=skill_or_topic,
            search_query=search_query,
            target_audience=target_audience,
            difficulty_level=difficulty_level,
            prerequisites=prerequisites or [],
            priority=priority,
            resource_types=resource_types or ["course", "tutorial", "documentation"],
            preferred_free=preferred_free
        )
        self.educational_queries.append(query)
    
    def add_visualization(
        self,
        chart_type: str,
        title: str,
        data: Dict[str, Any],
        description: Optional[str] = None
    ) -> None:
        """Add visualization data."""
        viz = VisualizationData(
            chart_type=chart_type,
            title=title,
            data=data,
            description=description
        )
        self.visualizations.append(viz)
    
    def set_human_summary(
        self,
        executive_summary: str,
        key_findings: List[str],
        recommendations: List[str],
        limitations: Optional[List[str]] = None,
        next_steps: Optional[List[str]] = None
    ) -> None:
        """Set human-readable summary."""
        self.human_summary = HumanSummary(
            executive_summary=executive_summary,
            key_findings=key_findings,
            recommendations=recommendations,
            limitations=limitations,
            next_steps=next_steps
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary for JSON serialization.
        
        Returns:
            Complete structured output
        """
        output = {
            "metadata": self.metadata.to_dict(),
            "tool_type": self.tool_type.value,
            "results": self.results,
            "machine_actions": [action.to_dict() for action in self.machine_actions],
            "educational_queries": [query.to_dict() for query in self.educational_queries],
            "visualizations": [viz.to_dict() for viz in self.visualizations]
        }
        
        if self.human_summary:
            output["human_summary"] = self.human_summary.to_dict()
        
        return output
    
    def get_high_priority_actions(self) -> List[MachineAction]:
        """Get only critical and high priority actions."""
        return [
            action for action in self.machine_actions
            if action.priority in [PriorityLevel.CRITICAL.value, PriorityLevel.HIGH.value]
        ]
    
    def get_educational_queries_by_priority(self, min_priority: float = 7.0) -> List[EducationalResourceQuery]:
        """Get educational queries above a priority threshold."""
        return [
            query for query in self.educational_queries
            if query.priority >= min_priority
        ]


def create_skills_prediction_output(
    predictions: Dict[str, Any],
    version: str = "2.0",
    confidence: float = 0.85,
    processing_time: Optional[float] = None,
    parameters: Optional[Dict[str, Any]] = None
) -> StandardAnalysisOutput:
    """
    Helper to create standardized output for AI Skills Prediction tool.
    
    Args:
        predictions: Original predictions from the tool
        version: Tool version
        confidence: Overall confidence in predictions
        processing_time: Time taken for analysis
        parameters: Analysis parameters used
    
    Returns:
        Standardized analysis output
    """
    metadata = AnalysisMetadata(
        tool_name="AI Skills Prediction",
        tool_type=AnalysisToolType.SKILLS_PREDICTION.value,
        version=version,
        generated_at=datetime.now().isoformat(),
        methodology="multi_dimensional_scoring",
        data_sources_count=predictions.get('articles_analyzed', 0),
        confidence=confidence,
        processing_time_seconds=processing_time,
        parameters=parameters
    )
    
    output = StandardAnalysisOutput(
        metadata=metadata,
        results=predictions,
        tool_type=AnalysisToolType.SKILLS_PREDICTION
    )
    
    # Auto-generate educational queries from critical skills
    if 'comprehensive_analysis' in predictions:
        analysis = predictions['comprehensive_analysis']
        
        # Add queries for top skills
        for skill in analysis.get('top_skills', [])[:10]:  # Top 10 skills
            if skill.get('learning_priority') in ['critical', 'high']:
                output.add_educational_query(
                    skill_or_topic=skill['skill'],
                    search_query=f"{skill['skill']} for cybersecurity free courses tutorials 2025",
                    target_audience=["security_analysts", "cybersecurity_professionals"],
                    difficulty_level=skill.get('difficulty_level', 'intermediate'),
                    prerequisites=skill.get('prerequisites', []),
                    priority=skill.get('demand_level', 5.0),
                    resource_types=["course", "tutorial", "documentation", "certification"]
                )
                
                # Add machine action for critical skills
                if skill.get('learning_priority') == 'critical':
                    output.add_action(
                        action_type=ActionType.CREATE_LEARNING_RESOURCE,
                        priority=PriorityLevel.CRITICAL,
                        target=skill['skill'],
                        rationale=f"High demand ({skill.get('demand_level', 'N/A')}/10), "
                                 f"critical priority, {skill.get('urgency', 'N/A')}/10 urgency",
                        confidence=confidence
                    )
    
    return output


def create_program_analysis_output(
    program_results: Dict[str, Any],
    version: str = "1.0",
    confidence: float = 0.90,
    processing_time: Optional[float] = None
) -> StandardAnalysisOutput:
    """
    Helper to create standardized output for PROGRAM Analysis tool.
    
    Args:
        program_results: Original results from PROGRAM tool
        version: Tool version
        confidence: Overall confidence
        processing_time: Time taken
    
    Returns:
        Standardized analysis output
    """
    metadata = AnalysisMetadata(
        tool_name="AI-Horizon PROGRAM",
        tool_type=AnalysisToolType.PROGRAM_ANALYSIS.value,
        version=version,
        generated_at=datetime.now().isoformat(),
        methodology="forecast_to_educational_resources",
        data_sources_count=program_results.get('learning_needs_identified', 0),
        confidence=confidence,
        processing_time_seconds=processing_time,
        parameters={"category": program_results.get('category')}
    )
    
    output = StandardAnalysisOutput(
        metadata=metadata,
        results=program_results,
        tool_type=AnalysisToolType.PROGRAM_ANALYSIS
    )
    
    # Convert learning needs to educational queries
    for need in program_results.get('learning_needs', []):
        output.add_educational_query(
            skill_or_topic=need['skill_area'],
            search_query=need.get('perplexity_search_query', need['skill_area']),
            target_audience=need.get('target_audience', ['cybersecurity_professionals']),
            difficulty_level=need.get('difficulty_level', 'intermediate'),
            prerequisites=need.get('prerequisite_skills', []),
            priority=need.get('learning_priority', 5.0),
            resource_types=["course", "tutorial", "book", "certification"]
        )
        
        # Add action for high-priority needs
        if need.get('urgency_level') in ['critical', 'high']:
            output.add_action(
                action_type=ActionType.SEARCH_EDUCATIONAL_CONTENT,
                priority=PriorityLevel.CRITICAL if need.get('urgency_level') == 'critical' else PriorityLevel.HIGH,
                target=need['skill_area'],
                rationale=need.get('description', 'High priority learning need identified'),
                confidence=confidence,
                timeframe="immediate"
            )
    
    return output


def create_category_narrative_output(
    narrative_results: Dict[str, Any],
    version: str = "1.0",
    confidence: float = 0.88
) -> StandardAnalysisOutput:
    """
    Helper to create standardized output for Category Narratives tool.
    
    Args:
        narrative_results: Original narrative results
        version: Tool version
        confidence: Overall confidence
    
    Returns:
        Standardized analysis output
    """
    metadata = AnalysisMetadata(
        tool_name="Category Narratives",
        tool_type=AnalysisToolType.CATEGORY_NARRATIVE.value,
        version=version,
        generated_at=datetime.now().isoformat(),
        methodology="llm_synthesis_with_citations",
        data_sources_count=len(narrative_results.get('citations', [])),
        confidence=confidence,
        parameters={"category": narrative_results.get('category')}
    )
    
    output = StandardAnalysisOutput(
        metadata=metadata,
        results=narrative_results,
        tool_type=AnalysisToolType.CATEGORY_NARRATIVE
    )
    
    # Extract educational needs from themes
    for theme in narrative_results.get('key_themes', []):
        if isinstance(theme, dict) and 'theme' in theme:
            output.add_educational_query(
                skill_or_topic=theme['theme'],
                search_query=f"{theme['theme']} cybersecurity training resources",
                target_audience=["cybersecurity_professionals"],
                difficulty_level="intermediate",
                prerequisites=[],
                priority=theme.get('importance', 5.0),
                resource_types=["course", "article", "whitepaper"]
            )
    
    return output

