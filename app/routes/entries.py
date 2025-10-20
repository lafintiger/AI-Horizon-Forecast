"""Entry management routes blueprint."""

from datetime import datetime
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, current_app
import json

from aih.utils.auth import login_required, permission_required
from aih.utils.database import DatabaseManager
from app.services.status_tracker import get_status_tracker

entries_bp = Blueprint('entries', __name__)

_db_instance = None
_status_instance = None
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx', 'doc'}

def get_db():
    global _db_instance
    if _db_instance is None:
        _db_instance = DatabaseManager()
    return _db_instance

def get_status():
    global _status_instance
    if _status_instance is None:
        _status_instance = get_status_tracker(get_db())
    return _status_instance

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@entries_bp.route('/add_url', methods=['GET', 'POST'])
@login_required
@permission_required('manual_entry')
def add_url():
    """Add URL manually."""
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        title = request.form.get('title', '').strip() or url
        db = get_db()
        artifact_data = {
            'id': f"manual_url_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'url': url,
            'title': title,
            'content': f"Manual URL entry: {url}",
            'source_type': 'manual_url',
            'collected_at': datetime.now(),
            'metadata': {'entry_method': 'manual_url'}
        }
        db.save_artifact(artifact_data)
        flash('URL added successfully', 'success')
        return redirect(url_for('pages.manual_entry'))
    return render_template('add_url.html')

@entries_bp.route('/add_file', methods=['GET', 'POST'])
@login_required
@permission_required('manual_entry')
def add_file():
    """Add file manually."""
    if request.method == 'POST':
        file = request.files.get('file')
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            unique_filename = f"{timestamp}_{filename}"
            file_path = Path(current_app.config['UPLOAD_FOLDER']) / unique_filename
            file.save(str(file_path))
            db = get_db()
            artifact_data = {
                'id': f"manual_file_{timestamp}",
                'url': f"file://uploads/{unique_filename}",
                'title': request.form.get('title', filename),
                'content': f"File: {filename}",
                'source_type': 'manual_file',
                'collected_at': datetime.now(),
                'metadata': {'entry_method': 'manual_file', 'file_path': str(file_path)}
            }
            db.save_artifact(artifact_data)
            flash('File uploaded successfully', 'success')
            return redirect(url_for('pages.manual_entry'))
    return render_template('add_file.html')

@entries_bp.route('/add_youtube', methods=['GET', 'POST'])
@login_required
@permission_required('manual_entry')
def add_youtube():
    """Add YouTube video."""
    if request.method == 'POST':
        url = request.form.get('url', '').strip()
        title = request.form.get('title', '').strip() or url
        db = get_db()
        artifact_data = {
            'id': f"manual_youtube_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'url': url,
            'title': title,
            'content': f"YouTube: {url}",
            'source_type': 'manual_youtube',
            'collected_at': datetime.now(),
            'metadata': {'entry_method': 'manual_youtube'}
        }
        db.save_artifact(artifact_data)
        flash('YouTube video added successfully', 'success')
        return redirect(url_for('pages.manual_entry'))
    return render_template('add_youtube.html')

@entries_bp.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    """Serve uploaded files."""
    return send_from_directory(current_app.config['UPLOAD_FOLDER'], filename)

@entries_bp.route('/view_entry/<artifact_id>')
@login_required
@permission_required('view_all')
def view_entry(artifact_id):
    """View entry details."""
    db = get_db()
    artifact = db.get_artifact_by_id(artifact_id)
    if not artifact:
        return "Artifact not found", 404
    metadata = json.loads(artifact.get('raw_metadata', '{}')) if artifact.get('raw_metadata') else {}
    return render_template('view_entry.html', artifact=artifact, metadata=metadata)

@entries_bp.route('/delete_artifact/<artifact_id>', methods=['POST'])
@login_required
@permission_required('edit_all')
def delete_artifact(artifact_id):
    """Delete artifact."""
    db = get_db()
    if db.delete_artifact(artifact_id):
        flash('Deleted successfully', 'success')
    else:
        flash('Delete failed', 'error')
    return redirect(url_for('pages.browse_entries'))

@entries_bp.route('/peer_review/review/<artifact_id>')
@login_required
@permission_required('run_analysis')
def review_article(artifact_id):
    """Review article."""
    db = get_db()
    artifact = db.get_artifact_by_id(artifact_id)
    if not artifact:
        flash('Article not found', 'error')
        return redirect(url_for('pages.peer_review'))
    return render_template('peer_review_article.html', artifact=artifact)

