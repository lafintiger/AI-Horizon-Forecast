#!/usr/bin/env python3
"""
Fix url_for() calls in templates to use blueprint-prefixed endpoints.

This script updates all template files to use the new blueprint structure.
"""

import re
from pathlib import Path

# Mapping of old endpoints to new blueprint.endpoint format
URL_MAPPINGS = {
    "url_for('index')": "url_for('pages.index')",
    "url_for('login')": "url_for('auth.login')",
    "url_for('logout')": "url_for('auth.logout')",
    "url_for('access_denied')": "url_for('auth.access_denied')",
    "url_for('user_management')": "url_for('auth.user_management')",
    "url_for('manual_entry')": "url_for('pages.manual_entry')",
    "url_for('browse_entries')": "url_for('pages.browse_entries')",
    "url_for('analysis')": "url_for('pages.analysis')",
    "url_for('reports')": "url_for('pages.reports')",
    "url_for('summaries')": "url_for('pages.summaries')",
    "url_for('chat')": "url_for('pages.chat')",
    "url_for('workflow')": "url_for('pages.workflow')",
    "url_for('methodology')": "url_for('pages.methodology')",
    "url_for('reprocess')": "url_for('pages.reprocess')",
    "url_for('cost_analysis')": "url_for('pages.cost_analysis')",
    "url_for('settings')": "url_for('pages.settings')",
    "url_for('search')": "url_for('pages.search')",
    "url_for('predictive_analytics')": "url_for('pages.predictive_analytics')",
    "url_for('academic')": "url_for('pages.academic')",
    "url_for('peer_review')": "url_for('pages.peer_review')",
    "url_for('collection_config')": "url_for('pages.collection_config')",
    # Entry routes
    "url_for('add_url')": "url_for('entries.add_url')",
    "url_for('add_file')": "url_for('entries.add_file')",
    "url_for('add_youtube')": "url_for('entries.add_youtube')",
    "url_for('view_entry'": "url_for('entries.view_entry'",
    "url_for('delete_artifact'": "url_for('entries.delete_artifact'",
    "url_for('uploaded_file'": "url_for('entries.uploaded_file'",
}

def fix_template_file(template_path):
    """Fix url_for() calls in a single template file."""
    try:
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        changes_made = 0
        
        # Apply all mappings
        for old_pattern, new_pattern in URL_MAPPINGS.items():
            if old_pattern in content:
                content = content.replace(old_pattern, new_pattern)
                changes_made += 1
        
        # Only write if changes were made
        if content != original_content:
            with open(template_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"✅ Fixed {template_path.name}: {changes_made} replacements")
            return True
        else:
            return False
            
    except Exception as e:
        print(f"❌ Error fixing {template_path}: {e}")
        return False

def main():
    """Fix all template files."""
    templates_dir = Path('templates')
    
    if not templates_dir.exists():
        print("❌ Templates directory not found!")
        return
    
    print("🔧 Fixing url_for() calls in templates...")
    print("=" * 50)
    
    fixed_count = 0
    total_count = 0
    
    for template_file in templates_dir.glob('*.html'):
        total_count += 1
        if fix_template_file(template_file):
            fixed_count += 1
    
    print("=" * 50)
    print(f"📊 Summary: Fixed {fixed_count} out of {total_count} template files")
    print("")
    
    if fixed_count > 0:
        print("✅ Template fixes complete! Restart the server to apply changes.")
    else:
        print("ℹ️  No templates needed fixing.")

if __name__ == '__main__':
    main()


