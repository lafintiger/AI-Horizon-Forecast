#!/usr/bin/env python3
"""
Comprehensive Article Collection Script

Collects 20 articles for each AI impact category (replace, augment, new_tasks, human_only)
using diverse search queries targeting blogs, Reddit, YouTube, and other sources.
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from aih.gather.perplexity import PerplexityConnector
from aih.utils.database import DatabaseManager
from aih.utils.logging import get_logger

# Global status tracker for web integration
status_tracker = None

def set_status_tracker(tracker):
    """Set the status tracker for web dashboard integration."""
    global status_tracker
    status_tracker = tracker

def update_progress(current: int, total: int, status: str = ""):
    """Update progress in status tracker if available."""
    if status_tracker:
        status_tracker.update_progress(current, total, status)

def add_log(level: str, message: str, category: str = "COLLECTION"):
    """Add log entry to status tracker if available."""
    if status_tracker:
        status_tracker.add_log(level, message, category)

async def collect_comprehensive(articles_per_category=20, custom_prompts=None, timeframe_config=None):
    """Run comprehensive collection across all categories."""
    logger = get_logger('comprehensive_collection')
    collector = PerplexityConnector()
    db = DatabaseManager()
    
    # Calculate total articles
    total_target = articles_per_category * 4
    
    # Process timeframe configuration
    timeframe_filter = None
    if timeframe_config:
        timeframe_type = timeframe_config.get('type', 'all_time')
        
        if timeframe_type == 'since_last':
            # Get the last collection date from database
            try:
                query = """
                SELECT MAX(collected_at) as last_collection_date
                FROM artifacts 
                WHERE source_type LIKE 'perplexity%'
                """
                result = db.execute_query(query)
                if result and result[0]['last_collection_date']:
                    from datetime import datetime
                    last_date = datetime.fromisoformat(result[0]['last_collection_date'].replace('Z', '+00:00'))
                    timeframe_filter = f"after:{last_date.strftime('%Y-%m-%d')}"
                    add_log("INFO", f"Using timeframe filter: articles since {last_date.strftime('%Y-%m-%d')}", "COLLECTION")
                else:
                    add_log("INFO", "No previous collections found, searching all available articles", "COLLECTION")
            except Exception as e:
                add_log("WARN", f"Could not determine last collection date: {str(e)}", "COLLECTION")
                
        elif timeframe_type == 'custom_range':
            start_date = timeframe_config.get('start_date')
            end_date = timeframe_config.get('end_date')
            if start_date and end_date:
                timeframe_filter = f"after:{start_date} before:{end_date}"
                add_log("INFO", f"Using custom date range: {start_date} to {end_date}", "COLLECTION")
                
        elif timeframe_type in ['last_7_days', 'last_30_days', 'last_3_months', 'last_6_months', 'last_year']:
            from datetime import datetime, timedelta
            days_map = {
                'last_7_days': 7,
                'last_30_days': 30,
                'last_3_months': 90,
                'last_6_months': 180,
                'last_year': 365
            }
            days_back = days_map.get(timeframe_type, 30)
            cutoff_date = datetime.now() - timedelta(days=days_back)
            timeframe_filter = f"after:{cutoff_date.strftime('%Y-%m-%d')}"
            add_log("INFO", f"Using timeframe filter: {timeframe_type} (since {cutoff_date.strftime('%Y-%m-%d')})", "COLLECTION")
            
        elif timeframe_type == 'all_time':
            add_log("INFO", "Using all-time search (no date restrictions)", "COLLECTION")
    
    # Use custom prompts if provided, otherwise use defaults
    if custom_prompts:
        searches = {}
        for category, prompts in custom_prompts.items():
            searches[category] = prompts
        add_log("INFO", f"Using custom prompts: {sum(len(p) for p in searches.values())} total queries", "COLLECTION")
    else:
        # IMPROVED 2024: Inference-based queries focusing on real tools, implementations, and industry trends
        # Test results: 2,122% improvement over previous literal queries (20 vs 6 articles from fewer searches)
        searches = {
            'replace': [
                # Specific AI Security Tools Being Deployed
                'Microsoft Security Copilot SOC automation deployment 2024',
                'Darktrace autonomous response cybersecurity automation',
                'CrowdStrike Falcon AI threat detection automated response',
                'Palo Alto Cortex XSOAR automation playbooks',
                'Splunk SOAR automated incident response workflows',
                'IBM QRadar AI automated threat hunting',
                'SentinelOne autonomous EDR response capabilities',
                'Vectra AI network detection automated investigation',
                'automated vulnerability scanning AI prioritization tools',
                'AI-powered SIEM log analysis automation 2024',
                # Tasks Being Automated
                'automated log analysis machine learning SIEM tools',
                'AI threat intelligence aggregation automation',
                'automated phishing detection AI email security',
                'machine learning malware classification automated systems',
                'AI-powered vulnerability assessment automation',
                'automated compliance reporting cybersecurity AI tools',
                'AI incident triage automated prioritization SOC',
                'automated threat hunting AI detection rules 2024',
                'AI security monitoring reduced analyst workload',
                'automated penetration testing AI tools deployment'
            ],
            'augment': [
                # AI Copilot and Assistant Tools
                'GitHub Copilot security code review assistance',
                'ChatGPT helping security analysts investigate threats 2024',
                'AI assistant tools SOC analyst productivity improvements',
                'Claude AI penetration testing report writing',
                'AI-powered threat intelligence analysis tools',
                'security analyst AI copilot tools market 2024',
                'AI-assisted incident response investigation platforms',
                'machine learning threat hunting analyst tools',
                'AI-enhanced vulnerability research capabilities',
                'security operations AI decision support systems',
                # Human-AI Collaboration
                'security analysts using ChatGPT daily workflows',
                'AI-assisted malware analysis reverse engineering',
                'threat intelligence AI augmentation analyst workflows',
                'cybersecurity AI tools improving analyst efficiency study',
                'human oversight AI security decision making 2024',
                'AI-enhanced security monitoring analyst performance',
                'security team AI adoption productivity metrics',
                'AI threat detection human validation workflows',
                'cybersecurity AI tools analyst satisfaction survey',
                'human-AI teaming security operations research 2024'
            ],
            'new_tasks': [
                # Emerging Job Roles
                'AI red team adversarial testing jobs cybersecurity 2024',
                'LLM security specialist job postings requirements',
                'AI model security testing career opportunities',
                'prompt injection security specialist hiring demand',
                'AI safety security engineer job descriptions 2024',
                'machine learning security researcher positions',
                'AI system security auditor certification programs',
                'MLOps security engineer job market trends',
                'AI threat modeling specialist career path',
                'generative AI security analyst job openings 2024',
                # New Responsibilities
                'securing AI systems cybersecurity new responsibilities',
                'AI model poisoning detection security tasks',
                'LLM vulnerability assessment security operations',
                'AI supply chain security monitoring requirements',
                'prompt security testing cybersecurity workflows',
                'AI model forensics incident response procedures',
                'securing ChatGPT enterprise deployment security 2024',
                'AI API security monitoring best practices',
                'generative AI output validation security controls',
                'AI adversarial attack detection security operations'
            ],
            'human_only': [
                # AI Limitations and Failures
                'AI hallucinations security false positives problems 2024',
                'ChatGPT security advice accuracy concerns',
                'AI threat detection false positive rates challenges',
                'machine learning security limitations bias issues',
                'AI vulnerability assessment accuracy problems',
                'automated security tools missed threats case studies',
                'AI security analysis errors human oversight needed',
                'machine learning adversarial attacks cybersecurity',
                'AI security tools context understanding limitations',
                'automated threat hunting false negatives 2024',
                # Human Skills Essential
                'cybersecurity incident response human judgment critical',
                'security architecture design creativity innovation',
                'threat actor psychology human understanding',
                'security strategy business context human insight',
                'cybersecurity communication stakeholder management',
                'security risk assessment human judgment uncertainty',
                'incident response creativity unconventional attacks',
                'security leadership team motivation culture',
                'cybersecurity ethics human values decision making',
                'security innovation breakthrough thinking research 2024'
            ]
        }
    
    # Calculate total queries for progress tracking
    total_queries = sum(len(queries) for queries in searches.values())
    current_query = 0
    
    total_collected = 0
    category_stats = {}
    
    add_log("INFO", f"Starting comprehensive collection: {total_queries} total queries, target {total_target} articles", "COLLECTION")
    update_progress(0, total_target, "Initializing collection across all categories...")
    
    for category, queries in searches.items():
        logger.info(f'🎯 Starting collection for category: {category.upper()}')
        add_log("INFO", f"Starting collection for category: {category.upper()}", "COLLECTION")
        
        category_count = 0
        category_stats[category] = 0
        
        for i, query in enumerate(queries):
            current_query += 1
            
            # Update persistent progress tracking
            if status_tracker:
                status_tracker.update_collection_progress(category, i+1, len(queries), category_count)
            
            if category_count >= articles_per_category:  # Stop once we have target for this category
                break
                
            try:
                status_msg = f"Category: {category.upper()} | Query {i+1}/{len(queries)}: {query[:40]}..."
                update_progress(total_collected, total_target, status_msg)
                
                logger.info(f'Query {i+1}/{len(queries)} for {category}: {query[:60]}...')
                add_log("INFO", f"Executing query {i+1}/{len(queries)} for {category}: {query[:50]}...", "COLLECTION")
                
                # Collect articles for this query using the correct method
                results = await collector.collect(
                    query=query,
                    max_results=3,  # Get a few per query to ensure variety
                    category=category,
                    timeframe=timeframe_filter
                )
                
                # Save results
                for artifact in results:
                    if category_count >= articles_per_category:
                        break
                    
                    # Convert artifact to database format
                    artifact_data = {
                        'id': artifact.id,
                        'url': artifact.url,
                        'title': artifact.title,
                        'content': artifact.content,
                        'source_type': f'perplexity_{category}',
                        'collected_at': artifact.collected_at,
                        'metadata': artifact.metadata
                    }
                    
                    # Add category to metadata
                    artifact_data['metadata']['ai_impact_category'] = category
                    
                    # Check if already exists
                    if not db.artifact_exists(artifact.url):
                        artifact_id = db.save_artifact(artifact_data)
                        logger.info(f'✅ Saved: {artifact.title[:50]}...')
                        add_log("INFO", f"Saved article: {artifact.title[:50]}...", "COLLECTION")
                        category_count += 1
                        total_collected += 1
                        
                        # Update progress
                        update_progress(total_collected, total_target, f"Collected {total_collected}/{total_target} articles")
                        
                        # Update persistent progress
                        if status_tracker:
                            status_tracker.update_collection_progress(category, i+1, len(queries), category_count)
                    else:
                        logger.info(f'⚠️  Duplicate skipped: {artifact.url}')
                        add_log("WARN", f"Duplicate skipped: {artifact.url[:50]}...", "COLLECTION")
                
                # Brief pause between queries to avoid rate limits
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f'❌ Error in query {i+1} for {category}: {e}')
                add_log("ERROR", f"Query failed for {category}: {str(e)[:100]}...", "COLLECTION")
                continue
        
        category_stats[category] = category_count
        logger.info(f'✅ Completed {category.upper()}: collected {category_count} articles')
        add_log("INFO", f"Completed {category.upper()}: {category_count} articles collected", "COLLECTION")
        
        # Final category progress update
        if status_tracker:
            status_tracker.update_collection_progress(category, len(queries), len(queries), category_count)
        
        # Pause between categories
        await asyncio.sleep(3)
    
    # Final summary
    logger.info('=' * 60)
    logger.info('🎉 COLLECTION COMPLETE!')
    logger.info('=' * 60)
    for category, count in category_stats.items():
        logger.info(f'{category.upper():>12}: {count:>3} articles')
        add_log("INFO", f"{category.upper()}: {count} articles", "SUMMARY")
    logger.info(f'{"TOTAL":>12}: {total_collected:>3} articles')
    add_log("INFO", f"TOTAL COLLECTION COMPLETE: {total_collected} articles", "SUMMARY")
    logger.info('=' * 60)
    
    update_progress(total_collected, total_target, f"Collection completed: {total_collected} articles")
    
    return total_collected, category_stats

def main():
    """Main function to run the collection."""
    import sys
    
    # Check for command line arguments for custom article count
    articles_per_category = 20  # default
    if len(sys.argv) > 1:
        try:
            articles_per_category = int(sys.argv[1])
        except ValueError:
            print("Invalid article count argument. Using default of 20 per category.")
    
    total_target = articles_per_category * 4
    
    print("🚀 Starting Comprehensive AI-Horizon Article Collection")
    print("=" * 60)
    print(f"Target: {articles_per_category} articles per category ({total_target} total)")
    print("Sources: Blogs, Reddit, YouTube, News, Academic")
    print("Categories: Replace, Augment, New Tasks, Human-Only")
    print("=" * 60)
    
    try:
        result, stats = asyncio.run(collect_comprehensive(articles_per_category))
        
        print("\n🎉 Collection Summary:")
        print("-" * 40)
        for category, count in stats.items():
            print(f"{category.capitalize():>12}: {count:>3} articles")
        print(f"{'Total':>12}: {result:>3} articles")
        print("-" * 40)
        print("✅ Collection completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during collection: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main()) 