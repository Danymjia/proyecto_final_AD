from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from models import Estudiante

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('tareas.listar_tareas'))

    if request.method == 'POST':
        login_identifier = request.form.get('login_identifier', '').strip()
        password = request.form.get('password', '').strip()

        if not login_identifier or not password:
            flash('Por favor ingrese su código/email y contraseña.', 'danger')
            return render_template('login.html')

        # Buscar por código o por email
        estudiante = Estudiante.query.filter(
            (Estudiante.codigo == login_identifier) | (Estudiante.email == login_identifier)
        ).first()

        if estudiante and estudiante.check_password(password):
            login_user(estudiante)
            flash(f'¡Bienvenido/a, {estudiante.nombre}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('tareas.listar_tareas'))
        else:
            flash('Credenciales inválidas. Verifique su código/email y contraseña.', 'danger')

    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Ha cerrado sesión correctamente.', 'info')
    return redirect(url_for('auth.login'))
