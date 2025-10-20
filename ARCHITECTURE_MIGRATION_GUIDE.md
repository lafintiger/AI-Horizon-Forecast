# 🏗️ Architecture Migration Guide
## Breaking Up Monolithic status_server.py into Modular Structure

**Date**: October 1, 2025  
**Status**: 🚧 **IN PROGRESS** - Foundation Complete  
**Current**: Auth blueprint completed as example  
**Remaining**: 8 more blueprints to migrate (65+ routes)

---

## 📊 **MIGRATION OVERVIEW**

### **Current State**:
- ✅ Single `status_server.py` file with 4,832 lines
- ❌ 75+ routes in one file
- ❌ Difficult to maintain and test
- ❌ Global dependencies everywhere

### **Target State**:
- ✅ Modular Flask application with blueprints
- ✅ Clean separation of concerns
- ✅ Easy to test and maintain
- ✅ Proper dependency injection

---

## 📁 **NEW DIRECTORY STRUCTURE**

```
app/
├── __init__.py              ✅ DONE - App factory pattern
├── config.py                ✅ DONE - Configuration classes
├── extensions.py            ✅ DONE - Flask extensions
│
├── routes/
│   ├── __init__.py          ✅ DONE - Blueprint registration
│   ├── auth.py              ✅ DONE - Authentication routes (9 routes)
│   ├── pages.py             ⏳ TODO - Page routes (15 routes)
│   ├── entries.py           ⏳ TODO - Entry management (7 routes)
│   └── api/
│       ├── __init__.py      ⏳ TODO
│       ├── status.py        ⏳ TODO - Status & stats (5 routes)
│       ├── collection.py    ⏳ TODO - Collection ops (6 routes)
│       ├── manual.py        ⏳ TODO - Manual entry (6 routes)
│       ├── analysis.py      ⏳ TODO - Analysis tools (12 routes)
│       ├── reprocess.py     ⏳ TODO - Reprocessing (5 routes)
│       ├── chat.py          ⏳ TODO - Chat system (4 routes)
│       ├── reports.py       ⏳ TODO - Reports & export (5 routes)
│       └── cost.py          ⏳ TODO - Cost tracking (3 routes)
│
├── services/
│   ├── __init__.py          ⏳ TODO
│   ├── status_tracker.py   ⏳ TODO - Move StatusTracker class
│   └── database.py          ⏳ TODO - Database service wrapper
│
└── utils/
    ├── __init__.py          ✅ DONE
    ├── filters.py           ✅ DONE - Jinja2 filters
    └── error_handlers.py    ✅ DONE - Error handlers

status_server.py             ⏳ TODO - Convert to entry point (delegates to app/)
```

---

## 🔄 **MIGRATION STEPS**

### **Phase 1: Foundation** ✅ COMPLETED

**Files Created:**
- ✅ `app/__init__.py` - Application factory
- ✅ `app/config.py` - Configuration management
- ✅ `app/extensions.py` - Extension initialization
- ✅ `app/utils/filters.py` - Jinja2 filters
- ✅ `app/utils/error_handlers.py` - Error handling
- ✅ `app/routes/__init__.py` - Blueprint registration
- ✅ `app/routes/auth.py` - Complete authentication blueprint (example)

**What Was Done:**
- Created modular structure
- Set up application factory pattern
- Demonstrated blueprint pattern with auth routes
- Configured Flask extensions properly

---

### **Phase 2: Extract Remaining Blueprints** ⏳ IN PROGRESS

#### **2.1 Pages Blueprint** (`app/routes/pages.py`)

**Routes to Extract** (15 routes):
```python
@app.route('/')                      # Dashboard
@app.route('/analysis')              # Analysis page
@app.route('/search')                # Search page
@app.route('/workflow')              # Workflow page
@app.route('/settings')              # Settings page
@app.route('/methodology')           # Methodology page
@app.route('/reports')               # Reports page
@app.route('/summaries')             # Summaries page
@app.route('/chat')                  # Chat page
@app.route('/manual_entry')          # Manual entry page
@app.route('/browse_entries')        # Browse entries page
@app.route('/collection_config')     # Collection config page
@app.route('/reprocess')             # Reprocess page
@app.route('/predictive_analytics')  # Predictive analytics page
@app.route('/academic')              # Academic page
@app.route('/peer_review')           # Peer review page
```

**Template**:
```python
"""Page routes blueprint - Main application pages."""

from flask import Blueprint, render_template
from aih.utils.auth import login_required, get_user_context

pages_bp = Blueprint('pages', __name__)

@pages_bp.route('/')
@login_required
def index():
    """Main status dashboard."""
    return render_template('status.html')

# ... extract remaining page routes from status_server.py lines 687-4500
```

---

#### **2.2 Entries Blueprint** (`app/routes/entries.py`)

**Routes to Extract** (7 routes):
```python
@app.route('/add_url', methods=['GET', 'POST'])
@app.route('/add_file', methods=['GET', 'POST'])
@app.route('/add_youtube', methods=['GET', 'POST'])
@app.route('/uploads/<filename>')
@app.route('/process_entries')
@app.route('/view_entry/<artifact_id>')
@app.route('/delete_artifact/<artifact_id>', methods=['POST'])
@app.route('/peer_review/review/<artifact_id>')
```

**Extract from**: Lines 1525-4524 in `status_server.py`

---

#### **2.3 Status API Blueprint** (`app/routes/api/status.py`)

**Routes to Extract** (5 routes):
```python
@app.route('/api/status')
@app.route('/api/database_stats')
@app.route('/api/stream')
@app.route('/api/last_collection_date')
@app.route('/api/unprocessed_count', methods=['POST'])
```

**Extract from**: Lines 693-4400 in `status_server.py`

---

#### **2.4 Collection API Blueprint** (`app/routes/api/collection.py`)

**Routes to Extract** (6 routes):
```python
@app.route('/api/start_collection')
@app.route('/api/start_targeted_collection')
@app.route('/api/start_student_intelligence')
@app.route('/api/start_comprehensive_collection')
@app.route('/api/start_configured_collection', methods=['POST'])
@app.route('/api/reset_collection_progress', methods=['POST'])
```

**Extract from**: Lines 743-1400 in `status_server.py`

---

#### **2.5 Manual Entry API Blueprint** (`app/routes/api/manual.py`)

**Routes to Extract** (6 routes):
```python
@app.route('/api/process_all_entries', methods=['POST'])
@app.route('/api/process_selected_entries', methods=['POST'])
@app.route('/api/process_single_entry', methods=['POST'])
@app.route('/api/check_entry_status/<entry_id>')
@app.route('/api/extract_wisdom', methods=['POST'])
@app.route('/api/debug_report_import', methods=['GET'])
```

**Extract from**: Lines 1769-2348 in `status_server.py`

---

#### **2.6 Analysis API Blueprint** (`app/routes/api/analysis.py`)

**Routes to Extract** (12 routes):
```python
@app.route('/api/run_quality_analysis', methods=['POST'])
@app.route('/api/run_collection_monitoring', methods=['POST'])
@app.route('/api/run_trend_analysis', methods=['POST'])
@app.route('/api/run_job_market_sentiment', methods=['POST'])
@app.route('/api/run_ai_adoption_predictions', methods=['POST'])
@app.route('/api/run_category_distribution_insights', methods=['POST'])
@app.route('/api/run_comprehensive_category_narratives', methods=['POST'])
@app.route('/api/run_ai_skills_prediction', methods=['POST'])
@app.route('/api/run_ai_skills_search', methods=['POST'])
@app.route('/api/run_program_analysis', methods=['POST'])
@app.route('/api/visualization_data/<analysis_type>')
@app.route('/api/predictive_analytics', methods=['POST'])
```

**Extract from**: Lines 2348-3560 in `status_server.py`

---

#### **2.7 Reprocessing API Blueprint** (`app/routes/api/reprocess.py`)

**Routes to Extract** (5 routes):
```python
@app.route('/api/reprocess_entries', methods=['POST'])
@app.route('/api/start_reprocessing', methods=['POST'])
@app.route('/api/reprocess_status')
@app.route('/api/reprocess_stream')
```

**Extract from**: Lines 3890-4135 in `status_server.py`

---

#### **2.8 Chat API Blueprint** (`app/routes/api/chat.py`)

**Routes to Extract** (4 routes):
```python
@app.route('/api/chat', methods=['POST'])
@app.route('/api/chat/suggestions')
@app.route('/api/chat/dcwf_search')
@app.route('/api/chat/export', methods=['POST'])
```

**Extract from**: Lines 3716-3883 in `status_server.py`

---

#### **2.9 Reports API Blueprint** (`app/routes/api/reports.py`)

**Routes to Extract** (5 routes):
```python
@app.route('/api/view_report')
@app.route('/api/download_report')
@app.route('/api/export_forecast_findings/<category>')
@app.route('/api/category_narrative/<category>')
@app.route('/api/generate_category_summary', methods=['POST'])
```

**Extract from**: Lines 1149-3560 in `status_server.py`

---

#### **2.10 Cost API Blueprint** (`app/routes/api/cost.py`)

**Routes to Extract** (3 routes):
```python
@app.route('/api/reset_session_cost', methods=['POST'])
@app.route('/api/add_cost', methods=['POST'])
@app.route('/api/cost_analysis')
```

**Extract from**: Lines 1271-1400 in `status_server.py`

---

### **Phase 3: Extract Services** ⏳ TODO

#### **3.1 Status Tracker Service** (`app/services/status_tracker.py`)

**What to Extract**:
- StatusTracker class (lines 154-488 in `status_server.py`)
- All status tracking logic
- SSE broadcasting functionality

**Benefits**:
- Testable status tracking
- Reusable across blueprints
- Clear separation of concerns

---

#### **3.2 Database Service** (`app/services/database.py`)

**What to Extract**:
- `get_db()` function
- Database connection management
- Database service wrapper

---

### **Phase 4: Update Entry Point** ⏳ TODO

**Convert `status_server.py` to**:
```python
"""
AI-Horizon Status Server - Entry Point

This file provides backwards compatibility while delegating
to the new modular application structure.
"""

from app import create_app
from aih.utils.logging import get_logger
import argparse

logger = get_logger('status_server')


def run_server(host=None, port=None, debug=False):
    """Run the AI-Horizon Status Server."""
    if host is None:
        host = '127.0.0.1'
    if port is None:
        port = 8000
    
    logger.info(f"Starting AI-Horizon Status Server on http://{host}:{port}")
    
    try:
        # Create app using factory
        app = create_app()
        
        # Initialize database
        from aih.utils.database import DatabaseManager
        db = DatabaseManager()
        logger.info("Database connection established successfully")
        
        # Run application
        app.run(host=host, port=port, debug=debug, threaded=True)
        
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='AI-Horizon Status Server')
    parser.add_argument('--host', default='127.0.0.1', help='Host address')
    parser.add_argument('--port', type=int, default=8000, help='Port number')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, debug=args.debug)
```

---

## ✅ **BLUEPRINT EXTRACTION CHECKLIST**

For each blueprint, follow these steps:

### **Step 1: Create Blueprint File**
```python
from flask import Blueprint

my_bp = Blueprint('my_name', __name__)
```

### **Step 2: Extract Routes**
- Copy route functions from `status_server.py`
- Change `@app.route` to `@my_bp.route`
- Update `url_for()` calls to include blueprint name: `url_for('pages.index')`

### **Step 3: Import Dependencies**
- Add necessary imports at top of file
- Import auth decorators if needed
- Import services as needed

### **Step 4: Register Blueprint**
- Add import to `app/routes/__init__.py`
- Call `app.register_blueprint(my_bp)`

### **Step 5: Test**
- Start server
- Test all routes in the blueprint
- Verify no broken links

---

## 🧪 **TESTING STRATEGY**

### **After Each Blueprint Migration**:
1. ✅ Server starts without errors
2. ✅ All routes in blueprint respond
3. ✅ Authentication still works
4. ✅ Templates render correctly
5. ✅ No broken `url_for()` references

### **Final Integration Test**:
1. ✅ All 75+ routes working
2. ✅ No import errors
3. ✅ Database connections work
4. ✅ Static files serve correctly
5. ✅ User authentication functional

---

## 📈 **MIGRATION PROGRESS**

| Component | Routes | Status | Completion |
|-----------|--------|--------|------------|
| Foundation | - | ✅ Complete | 100% |
| Auth Blueprint | 9 | ✅ Complete | 100% |
| Pages Blueprint | 15 | ⏳ TODO | 0% |
| Entries Blueprint | 7 | ⏳ TODO | 0% |
| Status API | 5 | ⏳ TODO | 0% |
| Collection API | 6 | ⏳ TODO | 0% |
| Manual API | 6 | ⏳ TODO | 0% |
| Analysis API | 12 | ⏳ TODO | 0% |
| Reprocess API | 5 | ⏳ TODO | 0% |
| Chat API | 4 | ⏳ TODO | 0% |
| Reports API | 5 | ⏳ TODO | 0% |
| Cost API | 3 | ⏳ TODO | 0% |
| **TOTAL** | **75+** | **12% Done** | **9/75 routes** |

---

## 💡 **BEST PRACTICES**

### **DO**:
- ✅ Use blueprints for logical grouping
- ✅ Keep route functions focused
- ✅ Use services for business logic
- ✅ Test after each migration
- ✅ Update documentation

### **DON'T**:
- ❌ Migrate too many routes at once
- ❌ Forget to update `url_for()` calls
- ❌ Skip testing between migrations
- ❌ Leave global variables
- ❌ Ignore import errors

---

## 🎯 **NEXT IMMEDIATE STEPS**

1. **Complete Pages Blueprint** (2-3 hours)
   - Extract 15 page routes
   - Test rendering
   - Update navigation links

2. **Complete API Blueprints** (4-5 hours)
   - Start with smallest (cost - 3 routes)
   - Work up to largest (analysis - 12 routes)
   - Test each thoroughly

3. **Extract Services** (1-2 hours)
   - Move StatusTracker to service
   - Create database service wrapper
   - Update imports

4. **Final Integration** (1 hour)
   - Convert status_server.py to entry point
   - Run full test suite
   - Update documentation

**Total Estimated Time**: 8-11 hours

---

## 📚 **RESOURCES**

- **Flask Blueprints**: https://flask.palletsprojects.com/en/2.3.x/blueprints/
- **Application Factory**: https://flask.palletsprojects.com/en/2.3.x/patterns/appfactories/
- **Testing Flask Apps**: https://flask.palletsprojects.com/en/2.3.x/testing/

---

**This migration is a significant improvement that will make the codebase much more maintainable, testable, and scalable. The foundation is solid - now it's just systematic extraction of routes into their respective blueprints.**


