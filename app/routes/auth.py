"""
Authentication routes blueprint.

Handles user login, logout, user management, and access control.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from aih.utils.auth import auth_manager, login_required, admin_required, get_user_context

# Create blueprint
auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page for user authentication."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html', error='Please enter both username and password.')
        
        # Check for rate limiting
        if auth_manager.is_user_locked_out(username):
            flash('Account temporarily locked due to multiple failed login attempts. Please try again in 15 minutes.', 'error')
            return render_template('login.html', error='Account temporarily locked due to multiple failed login attempts.')
        
        user = auth_manager.authenticate_user(username, password)
        if user:
            auth_manager.login_user(username)
            flash(f'Welcome back, {user["name"]}!', 'success')
            
            # Redirect to originally requested page or dashboard
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('pages.index'))
        else:
            flash('Invalid username or password.', 'error')
            return render_template('login.html', error='Invalid username or password.')
    
    # If user is already authenticated, redirect to dashboard
    if auth_manager.is_authenticated():
        return redirect(url_for('pages.index'))
    
    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    """Logout and clear session."""
    user = auth_manager.get_current_user()
    auth_manager.logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/access_denied')
def access_denied():
    """Access denied page for insufficient permissions."""
    user_context = get_user_context()
    return render_template('access_denied.html', **user_context)


@auth_bp.route('/user_management')
@login_required
@admin_required
def user_management():
    """User management page for admins."""
    users = auth_manager.list_users()
    user_context = get_user_context()
    return render_template('user_management.html', users=users, **user_context)


@auth_bp.route('/api/add_user', methods=['POST'])
@login_required
@admin_required
def api_add_user():
    """Add a new user."""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        role = data.get('role', '')
        name = data.get('name', '').strip()
        
        if not all([username, password, role, name]):
            return jsonify({'success': False, 'error': 'All fields are required'}), 400
        
        result = auth_manager.add_user(username, password, role, name)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500


@auth_bp.route('/api/change_password', methods=['POST'])
@login_required
def api_change_password():
    """Change current user's password."""
    try:
        data = request.get_json()
        current_password = data.get('current_password', '')
        new_password = data.get('new_password', '')
        
        if not all([current_password, new_password]):
            return jsonify({'success': False, 'error': 'All fields are required'}), 400
        
        current_user = auth_manager.get_current_user()
        if not current_user:
            return jsonify({'success': False, 'error': 'User not authenticated'}), 401
        
        result = auth_manager.change_password(current_user['username'], current_password, new_password)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500


@auth_bp.route('/api/reset_password', methods=['POST'])
@login_required
@admin_required
def api_reset_password():
    """Reset another user's password (admin only)."""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        new_password = data.get('new_password', '')
        
        if not all([username, new_password]):
            return jsonify({'success': False, 'error': 'Username and new password are required'}), 400
        
        result = auth_manager.reset_password(username, new_password)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500


@auth_bp.route('/api/delete_user', methods=['POST'])
@login_required
@admin_required
def api_delete_user():
    """Delete a user (admin only)."""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        
        if not username:
            return jsonify({'success': False, 'error': 'Username is required'}), 400
        
        # Prevent admin from deleting themselves
        current_user = auth_manager.get_current_user()
        if current_user and current_user['username'] == username:
            return jsonify({'success': False, 'error': 'Cannot delete your own account'}), 400
        
        result = auth_manager.delete_user(username)
        
        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 400
            
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500


@auth_bp.route('/api/list_users')
@login_required
@admin_required
def api_list_users():
    """Get list of all users (admin only)."""
    try:
        users = auth_manager.list_users()
        return jsonify({'success': True, 'users': users}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f'Server error: {str(e)}'}), 500


